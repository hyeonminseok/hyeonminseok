"""Concept solids and dimensional targets used by the FreeCAD worker."""

import FreeCAD as App
import Part


def block(dx,dy,dz,x,y,z):
    return Part.makeBox(dx,dy,dz,App.Vector(x,y,z))


def plate(p):
    l,w,t,d,e=(p[k] for k in ("length","width","thickness","diameter","offset"))
    body=block(l,w,t,0,0,0)
    for x in (e,l-e):
        for y in (e,w-e):
            hole=Part.makeCylinder(d/2,t+2,App.Vector(x,y,-1))
            body=body.cut(hole)
    return {"BASE_PLATE":body}


def stage(p, fraction):
    l,w,t,s=(p[k] for k in ("length","width","thickness","stroke"))
    x=(fraction-.5)*s
    return {
        "BASE":block(l,w,t,-l/2,-w/2,0),
        "GUIDE_L":block(l-60,22,16,-l/2+30,-61,t),
        "GUIDE_R":block(l-60,22,16,-l/2+30,39,t),
        "CARRIAGE":block(160,140,16,x-80,-70,t+16),
        "SERVO":block(45,42,14,-l/2+7,-21,t),
    }


def cutting(p):
    length,t,terrace=(p[k] for k in ("cut_length","material_thickness","terrace"))
    stripper=block(length+20,44,12,-length/2-10,-22,102)
    stripper=stripper.cut(block(length+2,20,14,-length/2-1,-10,101))
    return {
        "BASE":block(length+130,230,20,-length/2-65,-115,0),
        "SERVO_Z":block(56,56,50,-28,-28,20),
        "LOWER_CUTTER":block(length,16,10,-length/2,-8,70),
        "NEST":block(length+12,48,10,-length/2-6,-68,70),
        "AL_SHEET":block(length,40,t,-length/2,terrace-40,80),
        "STRIPPER":stripper,
        "UPPER_CUTTER":block(length,16,20,-length/2,-8,128),
        "CAM":Part.makeCylinder(18,28,App.Vector(8,-14,174),App.Vector(0,1,0)),
    }


def model(kind,p,fraction):
    if kind=="plate":
        return plate(p)
    if kind=="stage":
        return stage(p,fraction)
    return cutting(p)


def nominal_checks(kind,p,items,measure):
    if kind=="plate":
        shape=items["BASE_PLATE"]
        box=shape.BoundBox
        for axis,dim in zip("XYZ",("length","width","thickness")):
            measure(dim,p[dim],getattr(box,axis+"Length"))
        holes=sorted((f.Surface.Center.x,f.Surface.Center.y,2*f.Surface.Radius)
                     for f in shape.Faces if isinstance(f.Surface,Part.Cylinder))
        measure("hole_count",4,len(holes))
        expected=sorted((x,y,p["diameter"]) for x in (p["offset"],p["length"]-p["offset"])
                        for y in (p["offset"],p["width"]-p["offset"]))
        for index,(target,actual) in enumerate(zip(expected,holes),1):
            for axis,want,got in zip(("x","y","diameter"),target,actual):
                measure(f"hole_{index}.{axis}",want,got)
    elif kind=="stage":
        for axis,dim in zip("XYZ",("length","width","thickness")):
            measure(dim,p[dim],getattr(items["BASE"].BoundBox,axis+"Length"))
    else:
        measure("cut_length",p["cut_length"],items["UPPER_CUTTER"].BoundBox.XLength)
        measure("material_thickness",p["material_thickness"],items["AL_SHEET"].BoundBox.ZLength)
        measure("terrace",p["terrace"],items["AL_SHEET"].BoundBox.YMax)
