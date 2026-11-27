"""Build an offline viewer for a validated revision."""

from pathlib import Path

ASSETS = Path(__file__).with_name("assets")


def standalone(folder):
    mesh=(folder/"mesh.json").read_text(encoding="utf-8").replace("<","\\u003c")
    js=(ASSETS/"mesh.js").read_text(encoding="utf-8")
    (folder/"viewer.html").write_text(f"""<!doctype html>
<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MechDesign · STEP 검토</title>
<style>body{{margin:20px;font:15px system-ui;color:#193044;background:#edf3f7}} button,a,select{{margin:4px}} canvas{{display:block;width:100%;height:70vh;background:#f8fbfd;touch-action:none}}</style>
<h1>MechDesign · 3D 형상</h1>
<label>자세 <select id="poses"></select></label>
<button data-view="iso">등각</button><button data-view="top">상면</button><button data-view="front">정면</button><button data-view="right">우측</button>
<button id="plus">+</button><button id="minus">−</button><button id="fit">맞춤</button>
<a id="step" download>STEP</a><a id="drawing">2D 도면</a><a id="native" download>FCStd</a>
<canvas tabindex="0" aria-label="3D 모델"></canvas><span id="status"></span>
<script type="application/json" id="mesh">{mesh}</script>
<script>{js}
const frames=JSON.parse(document.getElementById("mesh").textContent);
const $=id=>document.getElementById(id);
const viewer=meshViewer(document.querySelector("canvas"),$("status"));
for(const pose of Object.keys(frames)) $("poses").add(new Option(pose,pose));
function load() {{
    const pose=$("poses").value;
    viewer.load(frames[pose]);
    $("step").href=pose+".step";$("native").href=pose+".FCStd";$("drawing").href=pose+"/drawing.svg";
}}
$("poses").onchange=load;
for(const button of document.querySelectorAll("[data-view]")) button.onclick=()=>viewer.view(button.dataset.view);
$("plus").onclick=()=>viewer.zoom(1.15);$("minus").onclick=()=>viewer.zoom(1/1.15);$("fit").onclick=viewer.fit;
load();
</script></html>""",encoding="utf-8")
