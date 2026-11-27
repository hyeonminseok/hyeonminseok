"""Run approved geometry templates and publish passed revisions."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from .spec import identifier, natural_plate, normalize

PACKAGE = Path(__file__).resolve().parent
IMAGE = "mechdesign-freecad"
ARTIFACTS = {"step","FCStd","svg","pdf","dxf","html","json"}


def json_file(path):
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def revisions(root,project):
    folder=root/identifier(project)
    if folder.is_symlink():
        raise ValueError("프로젝트 폴더의 링크를 사용할 수 없습니다.")
    if not folder.is_dir():
        return []
    entries=[]
    for path in folder.iterdir():
        suffix=path.name.removeprefix("rev_")
        if path.name.startswith("rev_") and suffix.isascii() and suffix.isdecimal() and path.is_dir() and not path.is_symlink():
            manifest=path/"validation.json"
            if manifest.is_file() and not manifest.is_symlink():
                report=json_file(manifest)
                if report["status"]=="PASS" and report["project"]==project:
                    entries.append((int(suffix),path,report))
    return sorted(entries)


def runtime(python=None,module_dir=None):
    if python:
        return Path(python).resolve(),str(Path(module_dir).resolve()) if module_dir else ""
    if sys.platform.startswith("linux") and Path("/usr/lib/freecad/lib/FreeCAD.so").is_file():
        return Path("/usr/bin/python3"),"/usr/lib/freecad/lib"
    if sys.platform=="win32":
        found=max(Path(os.environ.get("ProgramFiles",r"C:\Program Files")).glob("FreeCAD*/bin/python.exe"),default=None)
        if found:
            return found,str(found.parent)
    raise RuntimeError("FreeCAD와 호환되는 Python을 --freecad-python 및 --freecad-module-dir로 지정하세요.")


def worker(out,request_data,backend,python,module_dir):
    if backend=="docker":
        name="mechdesign-"+uuid4().hex
        uid=os.getuid() if hasattr(os,"getuid") else 1000
        gid=os.getgid() if hasattr(os,"getgid") else 1000
        command=["docker","run","--pull","never","--rm","-i","--name",name,"--network","none","--read-only",
                 "--cap-drop","ALL","--security-opt","no-new-privileges","--memory","2g","--cpus","2",
                 "--pids-limit","128","--tmpfs","/tmp:rw,noexec,nosuid,size=128m","--user",f"{uid}:{gid}",
                 "--mount",f"type=bind,src={PACKAGE},dst=/app/mechdesign,readonly",
                 "--mount",f"type=bind,src={out},dst=/out","--workdir","/app",
                 "-e","PYTHONPATH=/usr/lib/freecad/lib","-e","XDG_CONFIG_HOME=/tmp",
                 "-e","XDG_CACHE_HOME=/tmp","--entrypoint","/usr/bin/python3",IMAGE,
                 "-B","-m","mechdesign.worker","","/out"]
        env=None
    elif backend=="native":
        executable,modules=runtime(python,module_dir)
        command=[str(executable),"-I","-B",str(PACKAGE/"worker.py"),modules,str(out)]
        env={key:os.environ[key] for key in ("SYSTEMROOT","WINDIR","PATH","LANG") if key in os.environ}
        env.update({key:str(out) for key in ("XDG_CONFIG_HOME","XDG_CACHE_HOME","XDG_DATA_HOME","TMP","TEMP","APPDATA","LOCALAPPDATA")})
    else:
        raise ValueError("Unknown CAD backend")
    try:
        result=subprocess.run(command,input=json.dumps(request_data),capture_output=True,text=True,
                              encoding="utf-8",errors="replace",timeout=120,cwd=out,env=env)
    except subprocess.TimeoutExpired:
        if backend=="docker":
            subprocess.run(["docker","rm","-f",name],capture_output=True,timeout=10)
        raise RuntimeError("FreeCAD 실행 제한 시간 120초를 초과했습니다.") from None
    if result.returncode:
        raise RuntimeError((result.stderr.strip() or result.stdout.strip())[-800:])


def generate(root,data,backend="docker",python=None,module_dir=None):
    if not isinstance(data,dict) or data.keys()-{"project","kind","parameters","request"}:
        raise ValueError("지원하는 설계 명세를 입력하세요.")
    project=identifier(data.get("project"))
    kind=data.get("kind","plate")
    values=data.get("parameters",{})
    if data.get("request"):
        if kind!="plate":
            raise ValueError("자연어 요구는 베이스 플레이트에서 사용할 수 있습니다.")
        values=natural_plate(data["request"])
    normalize(kind,values)
    folder=root/project
    if folder.is_symlink():
        raise ValueError("프로젝트 폴더의 링크를 사용할 수 없습니다.")
    folder.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".pending-",dir=folder) as tmp:
        temporary=Path(tmp)
        payload=temporary/"export"
        payload.mkdir()
        worker(payload,{"project":project,"kind":kind,"parameters":values},backend,python,module_dir)
        report=json_file(payload/"validation.json")
        if report["status"]!="PASS":
            misses=[c["name"] for rows in report["checks"].values() for c in rows if c["status"]!="PASS"]
            raise RuntimeError("형상 검증 실패 · "+", ".join(misses))
        atomic_json(payload/"spec.json",{"project":project,"kind":kind,"parameters":values})
        from .viewer import standalone

        standalone(payload)
        n=max((number for number,_,_ in revisions(root,project)),default=0)+1
        while True:
            destination=folder/f"rev_{n:03}"
            try:
                payload.rename(destination)
            except OSError:
                if destination.exists():
                    n+=1
                    continue
                raise
            break
    return {"revision":n,**report}
