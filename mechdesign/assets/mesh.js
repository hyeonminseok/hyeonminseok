"use strict";
function meshViewer(canvas, heading) {
    const ctx = canvas.getContext("2d");
    const colors = ["#36938f","#7c9ab7","#7ca6be","#d99b48","#8b879e","#9db88e"];
    let parts = [], shown = new Set(), center = [0,0,0], span = 1;
    let yaw = -.48, pitch = .47, scale = 1, drag = null;
    function draw() {
        const dpr = Math.min(2, devicePixelRatio || 1);
        const width = canvas.clientWidth, height = canvas.clientHeight;
        if (!width || !height) return;
        canvas.width = Math.floor(width*dpr);
        canvas.height = Math.floor(height*dpr);
        ctx.scale(dpr,dpr);
        const ratio = Math.min(width,height)*.73*scale/span;
        const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
        const projected = [];
        for (const [index, part] of parts.entries()) {
            if (!shown.has(part.name)) continue;
            const verts = part.vertices.map(([x,y,z]) => {
                x-=center[0]; y-=center[1]; z-=center[2];
                const a=cy*x-sy*y, b=sy*x+cy*y;
                return [a,b*cp+z*sp,-b*sp+z*cp];
            });
            for (const ids of part.triangles) {
                const [a,b,c]=ids.map(i=>verts[i]);
                const cross=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
                if (Math.abs(cross)<1e-9) continue;
                projected.push({points:[a,b,c],z:(a[2]+b[2]+c[2])/3,
                                shade:cross>0 ? 1 : .71,color:colors[index%colors.length]});
            }
        }
        projected.sort((a,b)=>a.z-b.z);
        for (const tri of projected) {
            ctx.beginPath();
            for (const [i,[x,y]] of tri.points.entries()) {
                const u=width/2+x*ratio, v=height/2-y*ratio;
                if(i) ctx.lineTo(u,v); else ctx.moveTo(u,v);
            }
            ctx.closePath();
            ctx.fillStyle=ctx.strokeStyle=tri.color;
            ctx.globalAlpha=1;
            ctx.fill();
            ctx.lineWidth=.3;
            ctx.stroke();
            if(tri.shade<1) {
                ctx.fillStyle="rgba(0, 25, 40, .22)";
                ctx.fill();
            }
        }
        heading.textContent=shown.size+" / "+parts.length+" 부품";
    }
    function load(next) {
        parts=next;
        shown=new Set(parts.map(p=>p.name));
        const low=[Infinity,Infinity,Infinity], high=[-Infinity,-Infinity,-Infinity];
        for(const part of parts) for(const vertex of part.vertices) {
            for(let i=0;i<3;i++) {
                low[i]=Math.min(low[i],vertex[i]);high[i]=Math.max(high[i],vertex[i]);
            }
        }
        center=parts.length ? high.map((v,i)=>(v+low[i])/2) : [0,0,0];
        span=parts.length ? Math.max(...high.map((v,i)=>v-low[i]),1) : 1;
        scale=1;
        draw();
    }
    function view(which) {
        [yaw,pitch]={iso:[-.48,.47],top:[0,0],front:[0,Math.PI/2],right:[Math.PI/2,Math.PI/2]}[which];
        draw();
    }
    canvas.addEventListener("pointerdown",e=>{
        drag=[e.clientX,e.clientY]; canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener("pointermove",e=>{
        if (!drag) return;
        yaw+=(e.clientX-drag[0])*.008; pitch+=(e.clientY-drag[1])*.008;
        drag=[e.clientX,e.clientY]; draw();
    });
    for(const event of ["pointerup","pointercancel","lostpointercapture"]) canvas.addEventListener(event,()=>drag=null);
    function zoom(ratio) {scale=Math.min(5,Math.max(.25,scale*ratio));draw();}
    canvas.addEventListener("wheel",e=>{e.preventDefault();zoom(e.deltaY<0?1.11:1/1.11);},{passive:false});
    canvas.addEventListener("keydown",e=>{
        if(e.key==="+" || e.key==="=") zoom(1.12);
        if(e.key==="-") zoom(1/1.12);
    });
    new ResizeObserver(draw).observe(canvas);
    return {load,view,zoom,fit(){scale=1;draw();},toggle(name){
        if(shown.has(name)) shown.delete(name); else shown.add(name);
        draw();
    }};
}
