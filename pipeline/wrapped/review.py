"""The local contact sheet: keep, reject, swap and caption, then download selections.json."""
from __future__ import annotations

import json
from pathlib import Path

PAGE = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Choose photos</title><style>
:root{color-scheme:light}*{box-sizing:border-box}body{margin:0;font:15px/1.4 system-ui;background:#f2f1ee;color:#1d1b20}
header{position:sticky;top:0;z-index:2;background:#1d1b20;color:#fff;padding:12px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header b{font-size:18px}header span{opacity:.75}button{font:inherit;border:0;border-radius:6px;padding:7px 12px;cursor:pointer;background:#e3e0da;color:#1d1b20}
header button.main{background:#ffd23f;font-weight:700}header .sp{flex:1}main{padding:8px 20px 80px}h2{margin:28px 0 10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:14px}
.p{background:#fff;border-radius:8px;overflow:hidden;border:3px solid transparent}.p.on{border-color:#1a8f5a}.p:not(.on) img{opacity:.45}
.p img{width:100%;height:190px;object-fit:contain;background:#ddd9d2;display:block;cursor:pointer}.p .b{padding:8px;display:grid;gap:6px}
.row{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.p input{width:100%;font:inherit;padding:6px;border:1px solid #c9c5bd;border-radius:5px}
.p:not(.on) input,.p:not(.on) .swap{display:none}.m{font-size:12px;color:#6a665f}.f{background:#ffcfb8;border-radius:4px;padding:1px 6px;font-size:12px}
body.swapping .p:not(.cand):not(.from){opacity:.2;pointer-events:none}body.swapping .cand img{opacity:1;outline:4px solid #ffd23f;outline-offset:-4px}
.from{border-color:#d9480f!important}.c{background:#fff;border-radius:8px;padding:12px;margin:10px 0}.c img{height:110px;border-radius:4px;margin:6px 6px 0 0}
code{background:#e3e0da;padding:2px 5px;border-radius:4px}td{padding:3px 14px 3px 0;vertical-align:middle}td img{height:54px}</style>
<header><b id="n"></b><span id="hint">Click a photo to keep or reject it.</span><div class="sp"></div>
<button id="reset">Back to suggested</button><button class="main" id="save">Download selections.json</button></header><main id="main"></main>
<script>const D=__DATA__;
const K="wrapped-review:"+D.key,el=(t,a={},...c)=>{const e=Object.assign(document.createElement(t),a);e.append(...c);return e};
let S;try{S=JSON.parse(localStorage.getItem(K))}catch{}
const fresh=()=>({on:Object.fromEntries(D.photos.filter(p=>p.selected).map(p=>[p.id,1])),cap:Object.fromEntries(D.photos.filter(p=>p.caption).map(p=>[p.id,p.caption]))});
S=S||fresh();let from=null;const keep=()=>{localStorage.setItem(K,JSON.stringify(S))};
const month=p=>p.taken?p.taken.slice(0,7):"No date";
function draw(){const y=scrollY,m=document.getElementById("main");m.replaceChildren();document.body.classList.toggle("swapping",!!from);
 document.getElementById("n").textContent=D.photos.filter(p=>S.on[p.id]).length+" of "+D.photos.length+" kept";
 document.getElementById("hint").textContent=from?"Pick a replacement from the same month, or press Esc.":"Click a photo to keep or reject it.";
 if(D.clusters.length){m.append(el("h2",{textContent:"Places that need a name"}),el("p",{innerHTML:"Add these to <code>places.rename</code> in wrapped.config.ts, then run <code>npm run scan</code> again. Unnamed places stay off the site."}));
  for(const c of D.clusters){const d=el("div",{className:"c"},el("b",{textContent:'"'+c.key+'": "…"'}),` ${c.count} photos`,el("br"));c.thumbs.forEach(t=>d.append(el("img",{src:"thumbs/"+t})));m.append(d)}}
 let last,g;for(const p of D.photos){if(month(p)!==last){last=month(p);g=el("div",{className:"grid"});m.append(el("h2",{textContent:last}),g)}
  const on=!!S.on[p.id],cand=from&&!on&&month(p)===month(from),c=el("div",{className:"p"+(on?" on":"")+(cand?" cand":"")+(from===p?" from":"")});
  c.append(el("img",{src:"thumbs/"+p.thumb,loading:"lazy",alt:p.id,onclick(){if(from){if(cand){delete S.on[from.id];S.on[p.id]=1;from=null}}else if(on)delete S.on[p.id];else S.on[p.id]=1;keep();draw()}}));
  const b=el("div",{className:"b"}),r=el("div",{className:"row"});r.append(el("span",{className:"m",textContent:(p.taken||"").slice(0,16).replace("T"," ")+(p.place?" · "+p.place:"")}));
  p.flags.forEach(f=>r.append(el("span",{className:"f",textContent:f})));
  b.append(r,el("input",{placeholder:"Caption (optional)",value:S.cap[p.id]||"",maxLength:80,oninput(){S.cap[p.id]=this.value;keep()}}),el("button",{className:"swap",textContent:from===p?"Cancel":"Swap",onclick(){from=from===p?null:p;draw()}}));c.append(b);g.append(c)}
 if(D.skipped.length){const t=el("table");m.append(el("h2",{textContent:"Skipped files ("+D.skipped.length+")"}),t);
  D.skipped.forEach(s=>{const i=el("td");if(s.thumb)i.append(el("img",{src:"thumbs/"+s.thumb}));t.append(el("tr",{},i,el("td",{textContent:s.file}),el("td",{textContent:s.reason+(s.kept?" of "+s.kept:"")})))})}
 scrollTo(0,y)}
addEventListener("keydown",e=>{if(e.key==="Escape"&&from){from=null;draw()}});
document.getElementById("reset").onclick=()=>{if(confirm("Discard your choices and captions?")){S=fresh();keep();draw()}};
document.getElementById("save").onclick=()=>{const photos=D.photos.filter(p=>S.on[p.id]).map(p=>({id:p.id,caption:(S.cap[p.id]||"").trim()}));
 const a=el("a",{href:URL.createObjectURL(new Blob([JSON.stringify({version:1,photos},null,2)],{type:"application/json"})),download:"selections.json"});a.click()};
draw()</script></html>"""


def write_sheet(dest: Path, data: dict) -> None:
    dest.write_text(PAGE.replace("__DATA__", json.dumps(data).replace("</", "<\\/")), "utf-8")
