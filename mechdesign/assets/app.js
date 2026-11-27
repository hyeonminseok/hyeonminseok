"use strict";
const el = id=>document.getElementById(id);
const viewer = meshViewer(el("canvas"),el("visibility"));
const example="베이스 플레이트 100 × 80 × 10 mm. Ø8 관통홀 4개 각 모서리에서 10 mm.";
const labels={length:"길이",width:"폭",thickness:"두께",diameter:"홀 직경",offset:"모서리 거리",
              stroke:"X축 Stroke",cut_length:"절단 길이",material_thickness:"자재 두께",terrace:"잔여 테라스"};
let catalog={}, selected=null, frames={}, view="model", generation=false, loading=0;

async function api(path,data) {
    const res=await fetch(path,data ? {method:"POST",headers:{"Content-Type":"application/json"},
                                       body:JSON.stringify(data)} : {});
    const result=await res.json();
    if(!res.ok) throw new Error(result.error || res.statusText);
    return result;
}

function fields(values,provenance={}) {
    el("parameters").replaceChildren(...Object.entries(values).map(([key,value])=>{
        const label=document.createElement("label");
        label.className="field";
        const name=document.createElement("span");
        name.textContent=labels[key];
        const note=document.createElement("small");
        note.textContent=key in provenance ? "가정값 · mm" : "mm";
        name.append(note);
        const input=document.createElement("input");
        input.type="number"; input.step="any";input.required=true;input.value=value;input.dataset.parameter=key;
        if(key in provenance) input.dataset.assumed="true";
        input.addEventListener("input",()=>{delete input.dataset.assumed;note.textContent="mm";});
        label.append(name,input);
        return label;
    }));
}
function clear() {
    selected=null;
    frames={};
    el("drawing").removeAttribute("src");
    el("pose").replaceChildren();
    el("revisions").replaceChildren();
    render();
}
function render(resetMesh=false) {
    const pose=el("pose").value;
    const parts=frames[pose] || [];
    if(resetMesh) viewer.load(parts);
    const hasModel=!!selected;
    const drawing=view==="drawing" && hasModel;
    el("drawing").hidden=!drawing;
    el("canvas").hidden=drawing;
    el("camera").hidden=drawing;
    el("empty").hidden=hasModel;
    el("model-title").textContent=selected?.project || "설계 결과";
    el("state").textContent=hasModel ? "REV "+selected.revision+" · "+selected.status : "";
    el("model-view").setAttribute("aria-pressed",String(!drawing));
    el("draw-view").setAttribute("aria-pressed",String(drawing));
    el("pose-field").hidden=!hasModel || selected.poses.length===1;
    if(drawing) el("drawing").src=selected.files+pose+"/drawing.svg";
    const downloads=hasModel ? [
      ["STEP",pose+".step"],["FCStd",pose+".FCStd"],["PDF",pose+"/drawing.pdf"],
      ["DXF",pose+"/drawing.dxf"],["검증 JSON","validation.json"],["독립 3D HTML","viewer.html"]
    ] : [];
    el("downloads").replaceChildren(...downloads.map(([label,href])=>{
        const a=document.createElement("a");
        a.href=selected.files+href; a.textContent=label;
        if(href.endsWith(".html")){a.target="_blank";a.rel="noopener";} else a.download="";
        return a;
    }));
    const checks=selected?.checks?.[pose] || [];
    el("engine").textContent=hasModel ? "FreeCAD "+selected.freecad : "";
    el("summary").textContent=hasModel ? checks.filter(row=>row.status==="PASS").length+" / "+checks.length+"개 통과" : "";
    el("measurements").replaceChildren(...checks.map(row=>{
        const item=document.createElement("li");
        item.textContent=row.name+" · "+Number(row.measured.toFixed(4))+" / "+row.expected;
        return item;
    }));
    if(resetMesh || !hasModel) el("parts").replaceChildren(...parts.map(part=>{
        const li=document.createElement("li"),label=document.createElement("label"),box=document.createElement("input");
        box.type="checkbox"; box.checked=true;
        box.onchange=()=>viewer.toggle(part.name);
        label.append(box,part.name);li.append(label);return li;
    }));
}
async function load(project,revision) {
    const ticket=++loading;
    if(!project){clear();return;}
    const query=new URLSearchParams({project});
    if(revision) query.set("revision",revision);
    const data=await api("/api/project?"+query);
    const model=await api(data.files+"mesh.json");
    if(ticket!==loading) return;
    selected=data;
    frames=model;
    el("project-id").value=data.project;
    el("kind").value=data.kind;
    el("request").value="";
    el("request-field").hidden=data.kind!=="plate";
    fields(data.parameters,data.assumed);
    el("revisions").replaceChildren(...data.revisions.map(n=>new Option("Rev "+n,n)));
    el("revisions").value=data.revision;
    el("pose").replaceChildren(...data.poses.map(pose=>new Option(pose,pose)));
    render(true);
}
async function projects(preferred) {
    const names=await api("/api/projects");
    const project=preferred || (names.includes("base_plate_001") ? "base_plate_001" : names[0]);
    el("project-picker").replaceChildren(new Option("새 설계",""),...names.map(name=>new Option(name,name)));
    el("project-picker").value=project || "";
    await load(project);
}
function reportError(err){el("error").textContent=err.message;}
el("project-picker").onchange=()=>{
    el("error").textContent="";
    load(el("project-picker").value).catch(reportError);
};
el("revisions").onchange=()=>load(selected.project,el("revisions").value).catch(reportError);
el("pose").onchange=()=>render(true);
el("kind").onchange=()=>{
    el("request").value="";
    el("request-field").hidden=el("kind").value!=="plate";
    fields(catalog[el("kind").value],catalog[el("kind").value]);
};
el("example").onclick=()=>{
    el("project-id").value=el("kind").value+"_trial";
    fields(catalog[el("kind").value],catalog[el("kind").value]);
    if(el("kind").value==="plate") el("request").value=example;
};
el("model-view").onclick=()=>{view="model";render();};
el("draw-view").onclick=()=>{if(selected){view="drawing";render();}};
for(const button of document.querySelectorAll("[data-view]")) button.onclick=()=>viewer.view(button.dataset.view);
el("zoom-in").onclick=()=>viewer.zoom(1.15);
el("zoom-out").onclick=()=>viewer.zoom(1/1.15);
el("fit").onclick=()=>viewer.fit();
el("generate").onclick=async()=>{
    if(generation) return;
    const inputs=[...el("parameters").querySelectorAll("input")];
    const request=el("request").value.trim();
    if(!request && inputs.some(input=>!input.validity.valid)){
        reportError(new Error("모든 치수를 입력하세요."));return;
    }
    const payload={project:el("project-id").value.trim(),kind:el("kind").value,
                   parameters:Object.fromEntries(inputs.filter(input=>!input.dataset.assumed).map(input=>[input.dataset.parameter,input.valueAsNumber])),
                   request};
    generation=true;
    el("generate").disabled=true;
    el("error").textContent="";
    el("activity").textContent="FreeCAD 형상을 생성하고 STEP을 재검증하고 있습니다.";
    try {
        const result=await api("/api/generate",payload);
        view="model";
        await projects(result.project);
        el("activity").textContent="Revision "+result.revision+" 검증 완료";
    } catch(error){
        el("activity").textContent="";
        reportError(error);
    } finally {
        generation=false;
        el("generate").disabled=false;
    }
};
api("/api/catalog").then(data=>{catalog=data;fields(data.plate,data.plate);return projects();}).catch(reportError);
