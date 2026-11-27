"""Generate, export, reload, and measure real FreeCAD/OCCT geometry."""

import json
from pathlib import Path
import sys

if __package__ in (None,""):
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))

from mechdesign.spec import identifier, normalize
from mechdesign.drawing import render


def run(data, output):
    import FreeCAD as App
    import Import
    import Part
    from itertools import combinations
    from mechdesign.geometry import model, nominal_checks

    name=identifier(data["project"])
    kind=data["kind"]
    params,provenance=normalize(kind,data["parameters"])
    poses={"home":0,"mid":.5,"end":1} if kind=="stage" else {"model":0}
    checks,frames,positions={}, {}, {}
    for pose,fraction in poses.items():
        items=model(kind,params,fraction)
        current=[]
        checks[pose]=current

        def measure(label,expected,actual,tolerance=.01):
            current.append({"name":label,"expected":expected,"measured":actual,"tolerance":tolerance,
                            "status":"PASS" if abs(expected-actual)<=tolerance else "FAIL"})

        document=App.newDocument("Concept")
        try:
            objects=[]
            for component,shape in items.items():
                obj=document.addObject("Part::Feature",component)
                obj.Label=component
                obj.Shape=shape
                objects.append(obj)
            document.recompute()
            target=output/f"{pose}.step"
            Import.export(objects,str(target))
            document.saveAs(str(output/f"{pose}.FCStd"))
        finally:
            App.closeDocument(document.Name)
        imported=App.newDocument("Reopen")
        try:
            Import.insert(str(target),imported.Name)
            imported.recompute()
            parts={obj.Label:obj.Shape.copy() for obj in imported.Objects
                   if obj.isDerivedFrom("Part::Feature") and not obj.Shape.isNull() and obj.Shape.Solids}
        finally:
            App.closeDocument(imported.Name)
        roundtrip=Part.read(str(target))
        measure("solid_count",len(items),len(roundtrip.Solids),0)
        measure("valid_solid",1,int(roundtrip.isValid()),0)
        measure("component_IDs",1,int(parts.keys()==items.keys()),0)
        for component,shape in parts.items():
            if component in items:
                measure(component+".volume_mm3",items[component].Volume,shape.Volume,.001)
        if parts.keys()==items.keys():
            nominal_checks(kind,params,parts,measure)
        for (left,a),(right,b) in combinations(parts.items(),2):
            measure(f"{left}/{right}.overlap_mm3",0,a.common(b).Volume,.001)
        if kind=="stage" and "CARRIAGE" in parts:
            center=parts["CARRIAGE"].BoundBox.Center.x
            positions[pose]=center
            measure("carriage_center_x",(fraction-.5)*params["stroke"],center)
        bbox=roundtrip.BoundBox
        extents=[bbox.XLength,bbox.YLength,bbox.ZLength]
        pose_dir=output/pose
        pose_dir.mkdir()
        render(parts,pose_dir,f"{name} | {pose}",extents)
        frame=[]
        for component,shape in parts.items():
            points,triangles=shape.tessellate(.18)
            frame.append({"name":component,"vertices":[[round(v,5) for v in point] for point in points],
                          "triangles":[list(triangle) for triangle in triangles]})
        frames[pose]=frame

    if kind=="stage" and positions.keys() >= {"home","end"}:
        measured=positions["end"]-positions["home"]
        checks["end"].append({"name":"stroke_mm","expected":params["stroke"],"measured":measured,
                              "tolerance":.01,"status":"PASS" if abs(measured-params["stroke"])<=.01 else "FAIL"})
    all_pass=all(row["status"]=="PASS" for rows in checks.values() for row in rows)
    report={"project":name,"kind":kind,"parameters":params,**provenance,"poses":list(poses),
            "checks":checks,"positions_mm":positions,"status":"PASS" if all_pass else "FAIL",
            "freecad":".".join(App.Version()[:3])}
    (output/"mesh.json").write_text(json.dumps(frames,separators=(",",":")),encoding="utf-8")
    (output/"validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")


def main():
    module_dir, directory=sys.argv[1:3]
    if module_dir:
        import os

        sys.path.insert(0,module_dir)
        library=os.add_dll_directory(module_dir) if hasattr(os,"add_dll_directory") else None
    try:
        run(json.load(sys.stdin),Path(directory))
    finally:
        if module_dir and library:
            library.close()


if __name__=="__main__":
    main()
