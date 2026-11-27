"""Local HTTP workbench. The CAD worker only receives a validated JSON contract."""

import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

from .spec import CATALOG, identifier
from .workflow import ARTIFACTS, generate, revisions

ASSETS=Path(__file__).with_name("assets")
TYPES={"html":"text/html; charset=utf-8","js":"text/javascript; charset=utf-8",
       "css":"text/css; charset=utf-8","json":"application/json; charset=utf-8",
       "svg":"image/svg+xml","pdf":"application/pdf","step":"model/step",
       "FCStd":"application/octet-stream","dxf":"image/vnd.dxf"}


def approved(root,project,number=None):
    choices=revisions(root,project)
    if number:
        choices=[item for item in choices if str(item[0])==number]
    if not choices:
        raise ValueError("승인된 Revision을 찾을 수 없습니다.")
    return choices[-1]


def artifact(root,url):
    bits=url.split("/")
    if len(bits) not in (5,6) or not re.fullmatch(r"rev_[0-9]+",bits[3]):
        raise ValueError("파일 경로를 확인하세요.")
    _,folder,report=approved(root,bits[2],str(int(bits[3][4:])))
    relative=bits[4:]
    name=relative[-1]
    extension=name.rsplit(".",1)[-1]
    if len(relative)==2:
        allowed=relative[0] in report["poses"] and name in {"drawing.svg","drawing.pdf","drawing.dxf"}
    else:
        allowed=name in {"mesh.json","validation.json","viewer.html"} or (
            extension in {"step","FCStd"} and name.rsplit(".",1)[0] in report["poses"])
    if not allowed or extension not in ARTIFACTS:
        raise ValueError("승인된 산출물이 아닙니다.")
    path=folder
    for part in relative:
        path/=part
        if path.is_symlink():
            raise ValueError("링크 파일은 제공되지 않습니다.")
    return path


class Handler(BaseHTTPRequestHandler):
    def __init__(self,*args,root,backend,python,module_dir,**kwargs):
        self.root=root
        self.backend=backend
        self.python=python
        self.module_dir=module_dir
        super().__init__(*args,**kwargs)

    @property
    def origin(self):
        port=self.server.server_port
        host=self.headers.get("Host","").lower()
        return f"http://{host}" if host in (f"localhost:{port}",f"127.0.0.1:{port}") else None

    def send(self,body,status,mime,attachment=None):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        if attachment:
            self.send_header("Content-Disposition",f'attachment; filename="{attachment}"')
        self.end_headers()
        self.wfile.write(body)

    def data(self,payload,status=200):
        self.send(json.dumps(payload,ensure_ascii=False,allow_nan=False).encode(),status,TYPES["json"])

    def file(self,path):
        extension=path.suffix[1:]
        download=path.name if extension in {"step","FCStd","pdf","dxf"} else None
        self.send(path.read_bytes(),200,TYPES[extension],download)

    def do_GET(self):
        if self.origin is None:
            self.data({"error":"Loopback host required"},403)
            return
        try:
            url=urlsplit(self.path)
            if url.path=="/":
                self.file(ASSETS/"index.html")
            elif url.path in {"/app.js","/mesh.js","/style.css"}:
                self.file(ASSETS/url.path[1:])
            elif url.path=="/api/catalog":
                self.data(CATALOG)
            elif url.path=="/api/projects":
                names=[p.name for p in self.root.iterdir() if p.is_dir() and not p.is_symlink()
                       and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}",p.name) and revisions(self.root,p.name)]
                self.data(sorted(names))
            elif url.path=="/api/project":
                query=parse_qs(url.query)
                project=identifier(query.get("project",[None])[0])
                number,folder,report=approved(self.root,project,query.get("revision",[None])[0])
                self.data(report|{"revision":number,"revisions":[n for n,_,_ in revisions(self.root,project)],
                                  "files":f"/files/{project}/{folder.name}/","backend":self.backend})
            elif url.path.startswith("/files/"):
                self.file(artifact(self.root,url.path))
            else:
                self.data({"error":"Resource not found"},404)
        except (OSError,ValueError,KeyError) as exc:
            self.data({"error":str(exc)},404)

    def do_POST(self):
        if self.origin is None or self.headers.get("Origin")!=self.origin:
            self.data({"error":"Same-origin request required"},403)
            return
        try:
            size=int(self.headers.get("Content-Length","0"))
            if self.path!="/api/generate" or not 0<size<=16384 or self.headers.get_content_type()!="application/json":
                raise ValueError("지원하는 설계 요청을 확인하세요.")
            data=json.loads(self.rfile.read(size))
            self.data(generate(self.root,data,self.backend,self.python,self.module_dir),201)
        except (OSError,ValueError,RuntimeError,TypeError) as exc:
            self.data({"error":str(exc)},400)


def main():
    parser=argparse.ArgumentParser(description="MechDesign local FreeCAD workbench")
    parser.add_argument("--root",type=Path,default=Path("projects"))
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--backend",choices=("docker","native"),default="docker")
    parser.add_argument("--freecad-python",type=Path)
    parser.add_argument("--freecad-module-dir",type=Path)
    args=parser.parse_args()
    if not 0<=args.port<=65535 or (args.freecad_module_dir and not args.freecad_python):
        parser.error("Check port and FreeCAD runtime arguments.")
    try:
        root=args.root.resolve()
        root.mkdir(parents=True,exist_ok=True)
        handler=partial(Handler,root=root,backend=args.backend,python=args.freecad_python,module_dir=args.freecad_module_dir)
        server=ThreadingHTTPServer(("127.0.0.1",args.port),handler)
    except OSError as exc:
        parser.exit(1,f"{exc}. Use a writable projects folder or --port 0.\n")
    with server:
        print(f"MechDesign · http://127.0.0.1:{server.server_port}",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    main()
