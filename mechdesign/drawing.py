"""Write the same FreeCAD edge projections into SVG, DXF and vector PDF."""

from html import escape


def render(parts, output, label, dimensions):
    views = (("TOP",0,1),("FRONT",0,2),("RIGHT",1,2))
    edges = [[tuple(point) for point in edge.discretize(Deflection=.08)]
             for part in parts.values() for edge in part.Edges]
    width,height = 842,595
    strokes, labels, dxf_lines = [], [(28,28,label),(28,49,"CONCEPT ONLY | mm | projected edges")], []
    for index,(name,a,b) in enumerate(views):
        projected=[[(v[a],v[b]) for v in edge] for edge in edges]
        vertices=[point for edge in projected for point in edge]
        xmin,ymin=map(min,zip(*vertices))
        xmax,ymax=map(max,zip(*vertices))
        size_x,size_y=xmax-xmin,ymax-ymin
        scale=min(237/max(size_x,1),395/max(size_y,1))
        left=28+index*272
        labels.append((left,82,name))
        labels.append((left,535,f"{size_x:.3f} x {size_y:.3f} mm"))
        for edge in projected:
            scaled=[(left+(x-xmin)*scale,491-(y-ymin)*scale) for x,y in edge]
            for first,second in zip(scaled,scaled[1:]):
                if first!=second:
                    strokes.append((*first,*second))
            offset=index*(max(dimensions)+20)
            dxf_lines.extend((name,x1-xmin+offset,y1-ymin,x2-xmin+offset,y2-ymin)
                             for (x1,y1),(x2,y2) in zip(edge,edge[1:]) if (x1,y1)!=(x2,y2))
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<g fill="none" stroke="#183247" stroke-width=".8">']
    svg.extend(f'<path d="M{x:.3f} {y:.3f}L{u:.3f} {v:.3f}"/>' for x,y,u,v in strokes)
    svg.append("</g>")
    svg.extend(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="13" fill="#183247">{escape(value)}</text>'
               for x,y,value in labels)
    svg.append("</svg>")
    (output/"drawing.svg").write_text("\n".join(svg),encoding="utf-8")

    dxf=["0","SECTION","2","HEADER","9","$ACADVER","1","AC1009",
         "9","$MEASUREMENT","70","1","9","$LUNITS","70","2","0","ENDSEC",
         "0","SECTION","2","ENTITIES"]
    for name,x,y,u,v in dxf_lines:
        dxf.extend(["0","LINE","8",name,"10",f"{x:.5f}","20",f"{y:.5f}","30","0",
                    "11",f"{u:.5f}","21",f"{v:.5f}","31","0"])
    dxf.extend(["0","ENDSEC","0","EOF"])
    (output/"drawing.dxf").write_text("\n".join(dxf)+"\n",encoding="ascii")
    pdf(output/"drawing.pdf",width,height,strokes,labels)


def pdf(path,width,height,strokes,labels):
    content=["0.12 0.23 0.31 RG 0.75 w"]
    content.extend(f"{x:.3f} {height-y:.3f} m {u:.3f} {height-v:.3f} l S" for x,y,u,v in strokes)
    content.extend(f"BT /F1 13 Tf {x} {height-y} Td ({value}) Tj ET" for x,y,value in labels)
    data="\n".join(content).encode("ascii")
    objects=[
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(data)} >>\nstream\n".encode()+data+b"\nendstream",
    ]
    buffer=bytearray(b"%PDF-1.4\n")
    offsets=[]
    for index,obj in enumerate(objects,1):
        offsets.append(len(buffer))
        buffer.extend(f"{index} 0 obj\n".encode()+obj+b"\nendobj\n")
    xref=len(buffer)
    buffer.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets:
        buffer.extend(f"{offset:010d} 00000 n \n".encode())
    buffer.extend(f"trailer\n<< /Root 1 0 R /Size 6 >>\nstartxref\n{xref}\n%%EOF\n".encode())
    path.write_bytes(buffer)
