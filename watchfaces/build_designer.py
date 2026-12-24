#!/usr/bin/env python3
import json, pathlib

HTML = r"""<style>
:root{
  --bg:#0e1116; --panel:#161b22; --panel2:#1b222c; --line:#2a313c;
  --ink:#e7edf4; --muted:#8b97a7; --accent:#e8b341; --accent-ink:#160f02;
  --hidden:#5a6675; --shadow:0 10px 30px rgba(0,0,0,.45);
}
@media (prefers-color-scheme: light){
  :root{ --bg:#eceff3; --panel:#fff; --panel2:#f3f6f9; --line:#d7dde5;
    --ink:#171c23; --muted:#5c6774; --accent:#b7791f; --accent-ink:#fff;
    --hidden:#a2adba; --shadow:0 8px 24px rgba(20,30,50,.12); }
}
:root[data-theme="dark"]{ --bg:#0e1116; --panel:#161b22; --panel2:#1b222c; --line:#2a313c;
  --ink:#e7edf4; --muted:#8b97a7; --accent:#e8b341; --accent-ink:#160f02; --hidden:#5a6675; --shadow:0 10px 30px rgba(0,0,0,.45); }
:root[data-theme="light"]{ --bg:#eceff3; --panel:#fff; --panel2:#f3f6f9; --line:#d7dde5;
  --ink:#171c23; --muted:#5c6774; --accent:#b7791f; --accent-ink:#fff; --hidden:#a2adba; --shadow:0 8px 24px rgba(20,30,50,.12); }
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased;}
.mono{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-variant-numeric:tabular-nums;}
header{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:13px 20px;border-bottom:1px solid var(--line);background:var(--panel);}
.brand{display:flex;flex-direction:column;line-height:1.1;margin-right:4px;}
.brand b{font-size:16px;} .brand span{font-size:11px;color:var(--muted);letter-spacing:.14em;text-transform:uppercase;}
.spacer{flex:1}
button,label.btn{font:inherit;font-size:13px;font-weight:600;cursor:pointer;border:1px solid var(--line);background:var(--panel2);color:var(--ink);padding:8px 13px;border-radius:9px;display:inline-flex;align-items:center;gap:7px;transition:border-color .15s,background .15s,transform .05s;}
button:hover,label.btn:hover{border-color:var(--accent);}
button:active{transform:translateY(1px);}
button.primary{background:var(--accent);color:var(--accent-ink);border-color:var(--accent);}
button:focus-visible,label.btn:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px;}
.toggle{display:inline-flex;align-items:center;gap:7px;font-size:12px;color:var(--muted);user-select:none;}
input[type=checkbox]{accent-color:var(--accent);width:15px;height:15px;}
.wrap{display:grid;grid-template-columns:1fr 340px;height:calc(100vh - 60px);}
@media(max-width:900px){.wrap{grid-template-columns:1fr;height:auto;}}
.stage{display:flex;flex-direction:column;align-items:center;justify-content:flex-start;gap:16px;padding:26px;overflow:auto;background:radial-gradient(circle at 50% 38%, color-mix(in srgb,var(--accent) 7%, transparent), transparent 60%),var(--bg);}
:root{--scale:1.8;}
.watchwrap{width:calc(466px*var(--scale));height:calc(466px*var(--scale));flex:0 0 auto;}
.watch{position:relative;width:466px;height:466px;border-radius:50%;overflow:hidden;box-shadow:0 0 0 10px #0a0d12,0 0 0 12px #2a2f38,var(--shadow);background:#000;transform:scale(var(--scale));transform-origin:top left;}
.watch #face{position:absolute;inset:0;display:block;}
.watch.bgmode{cursor:grab;} .watch.bgmode:active{cursor:grabbing;}
.watch.bgmode .w{pointer-events:none;opacity:.85;}
.watch .grid,.watch .cross{position:absolute;inset:0;pointer-events:none;opacity:0;}
.watch .grid{background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);background-size:20px 20px;mix-blend-mode:overlay;}
.watch.showgrid .grid{opacity:.5;} .watch.showgrid .cross{opacity:.4;}
.watch .cross::before,.watch .cross::after{content:"";position:absolute;background:var(--accent);opacity:.5;}
.watch .cross::before{left:50%;top:0;bottom:0;width:1px;} .watch .cross::after{top:50%;left:0;right:0;height:1px;}
.w{position:absolute;display:flex;align-items:center;justify-content:center;color:#fff;white-space:nowrap;cursor:grab;border:1px dashed rgba(255,255,255,.28);border-radius:3px;text-shadow:0 1px 3px rgba(0,0,0,.9);overflow:hidden;font-weight:700;line-height:1;}
.w.icon{border-style:dotted;font-size:10px;font-weight:600;color:var(--accent);background:rgba(0,0,0,.25);}
.w.sel{border:1.5px solid var(--accent);box-shadow:0 0 0 1px rgba(0,0,0,.4);z-index:5;cursor:grabbing;}
.w.hidden{display:none;}
.w .rz{position:absolute;right:-5px;bottom:-5px;width:11px;height:11px;border-radius:2px;background:var(--accent);border:1px solid #000;cursor:nwse-resize;display:none;}
.w.sel .rz{display:block;}
.imgbar{display:flex;align-items:center;gap:16px;flex-wrap:wrap;justify-content:center;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:11px 16px;max-width:520px;}
.imgbar .grp{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--muted);}
.tbtn{border:1px solid var(--line);background:var(--panel2);color:var(--ink);width:26px;height:26px;border-radius:7px;cursor:pointer;font-weight:700;font-size:12px;}
.tbtn.on{background:var(--accent);color:var(--accent-ink);border-color:var(--accent);}
.imgbar input[type=range]{accent-color:var(--accent);width:110px;}
.imgbar b{color:var(--ink);min-width:34px;text-align:right;font-size:12px;}
.side{border-left:1px solid var(--line);background:var(--panel);display:flex;flex-direction:column;min-height:0;}
.side h3{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin:0;padding:14px 16px 8px;}
.list{overflow:auto;flex:1;min-height:120px;}
.row{display:flex;align-items:center;gap:9px;padding:7px 16px;cursor:pointer;border-left:2px solid transparent;font-size:13px;}
.row:hover{background:var(--panel2);} .row.sel{background:var(--panel2);border-left-color:var(--accent);}
.row .nm{flex:1;overflow:hidden;text-overflow:ellipsis;} .row .tag{font-size:10px;color:var(--muted);text-transform:uppercase;}
.row.off .nm,.row.off .tag{color:var(--hidden);text-decoration:line-through;}
.props{border-top:1px solid var(--line);padding:14px 16px;background:var(--panel2);}
.props .none{color:var(--muted);font-size:13px;}
.pgrid{display:grid;grid-template-columns:auto 1fr auto 1fr;gap:9px 10px;align-items:center;}
.pgrid label{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;}
.pgrid input[type=number]{width:100%;background:var(--panel);border:1px solid var(--line);color:var(--ink);border-radius:7px;padding:6px 8px;font:inherit;font-size:13px;font-variant-numeric:tabular-nums;}
.ptitle{display:flex;align-items:center;justify-content:space-between;margin-bottom:11px;}
.ptitle b{font-size:15px;} .ptitle .wt{font-size:11px;color:var(--muted);text-transform:uppercase;}
.prow2{display:flex;align-items:center;gap:10px;margin-top:11px;font-size:13px;color:var(--muted);}
.prow2 input[type=color]{width:34px;height:26px;border:1px solid var(--line);border-radius:6px;background:none;padding:1px;cursor:pointer;}
.hint{padding:10px 16px 16px;color:var(--muted);font-size:11.5px;line-height:1.5;border-top:1px solid var(--line);}
.hint kbd{font-family:ui-monospace,monospace;background:var(--panel2);border:1px solid var(--line);border-bottom-width:2px;border-radius:4px;padding:0 5px;font-size:10.5px;color:var(--ink);}
.readout{font-size:11px;color:var(--muted);} .readout b{color:var(--accent);}
</style>

<header>
  <div class="brand"><b>Dial Studio</b><span>Titan · 466 × 466</span></div>
  <label class="btn">Background<input id="bgfile" type="file" accept="image/*" hidden></label>
  <label class="btn">Load dial.json<input id="djfile" type="file" accept=".json,application/json" hidden></label>
  <label class="btn" title="Open a Titan face .bin — unpacks it, loads its layout + background, and makes it the export base">Load face .bin<input id="binfile" type="file" accept=".bin" hidden></label>
  <button id="reset">Reset layout</button>
  <label class="toggle"><input id="grid" type="checkbox"> Grid</label>
  <label class="toggle"><input id="snap" type="checkbox" checked> Snap 2px</label>
  <span class="spacer"></span>
  <span class="readout mono" id="readout">select a widget</span>
  <button id="expbg">Export background</button>
  <button id="export">Export dial.json</button>
  <button class="primary" id="expface">Export face .bin</button>
  <button id="theme" title="Toggle theme">◑</button>
</header>

<div class="wrap">
  <div class="stage">
    <div class="watchwrap"><div class="watch" id="watch">
      <canvas id="face" width="466" height="466"></canvas>
      <div class="grid"></div><div class="cross"></div>
    </div></div>
    <div class="imgbar">
      <span class="grp" id="themebar"></span>
      <label class="toggle"><input id="bgmode" type="checkbox"> Move background</label>
      <span class="grp">Zoom <input id="zoom" type="range" min="0.3" max="3" step="0.01" value="1"><b id="zoomv">1.0×</b></span>
      <span class="grp">Dim <input id="dim" type="range" min="0" max="0.85" step="0.01" value="0"><b id="dimv">0%</b></span>
      <button id="fitbg">Recenter</button>
    </div>
  </div>
  <aside class="side">
    <h3>Widgets <span class="readout" id="count"></span></h3>
    <div class="list" id="list"></div>
    <div class="props" id="props"><div class="none">Click a widget on the face to edit its position, size and color.</div></div>
    <div class="hint">
      Drag to move · corner to resize · <kbd>↑↓←→</kbd> nudge (<kbd>Shift</kbd> 10) · <kbd>Del</kbd> hide.<br>
      <b>Move background</b> on → drag the face to pan the image; use Zoom / Dim to fit it. To build an installable face, first use <b>Load face .bin</b>: its fonts and icons are reused, only the layout and background change.
    </div>
  </aside>
</div>

<script>
const TEMPLATE = __TEMPLATE_JSON__;
const DEFAULT_BG = "__DEFAULT_BG__";
const SIZE = 466;
const SCALE = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--scale'))||1;  // editor zoom of the watch
const SAMPLE = { hour:["10",46],min:["08",46],second:["30",26],apm:["AM",16],date:["27",22],
  battery:["85",20],heart:["72",20],step:["8420",20],calorie:["312",20],altitude:["120",20],
  air_pressure:["1013",20],angle:["NE",18],sunrise_sunset:["06:30",18],
  altitude_max:["max",13],altitude_min:["min",13],air_pressure_max:["max",13],air_pressure_min:["min",13],
  sport_text:["5.2km",16],sport_data_unit:["km",13] };
const FONTPX = { Time:46,Sec:26,Data:20,Small:17,num:14,distance:16 };

let items=[], sel=-1;
const bgState = { img:null, zoom:1, ox:0, oy:0, dim:0 };
let loadedArchive = null;   // set when a .bin is loaded in-browser; overrides BASE_ARCHIVE for export
let curSn = 0, dialDoc = null;      // multi-theme: active theme index + loaded dial doc
const themeImg = {};                // sn -> overridden background image for that theme
function snCount(){ return (dialDoc && dialDoc.sn_count) || 1; }
function themeColor(it){ return (it.sn_color_list && it.sn_color_list.length) ? (it.sn_color_list[curSn] ?? it.sn_color_list[0]) : it.color; }
function archiveBytes(){ return loadedArchive || (BASE_ARCHIVE ? b64ToBytes(BASE_ARCHIVE) : null); }
const watch=document.getElementById('watch'), face=document.getElementById('face');
const ctx=face.getContext('2d');
const listEl=document.getElementById('list'), propsEl=document.getElementById('props'), readout=document.getElementById('readout');

function clone(o){return JSON.parse(JSON.stringify(o));}
function coverScale(){ if(!bgState.img)return 1; return Math.max(SIZE/bgState.img.width,SIZE/bgState.img.height)*bgState.zoom; }
function drawFace(){
  ctx.clearRect(0,0,SIZE,SIZE); ctx.fillStyle='#000'; ctx.fillRect(0,0,SIZE,SIZE);
  if(bgState.img){ const s=coverScale(),dw=bgState.img.width*s,dh=bgState.img.height*s;
    ctx.drawImage(bgState.img,(SIZE-dw)/2+bgState.ox,(SIZE-dh)/2+bgState.oy,dw,dh); }
  if(bgState.dim>0){ ctx.fillStyle='rgba(0,0,0,'+bgState.dim+')'; ctx.fillRect(0,0,SIZE,SIZE); }
  circleMask(ctx);   // crop background to the round watch shape
  // pivot = box-relative centerx/centery (default = box centre)
  const piv=it=>[(it.x||0)+(it.centerx??(it.w||0)/2),(it.y||0)+(it.centery??(it.h||0)/2)];
  // arc widgets preview (auto radius from box unless radius > arc_width)
  for(const it of items){ if(it.widget!=='arc'||it.enable_hidden) continue;
    const [cx,cy]=piv(it);
    const aw=it.arc_width||6, r=(it.radius&&it.radius>aw)?it.radius:Math.min(it.w||0,it.h||0)/2-aw/2;
    if(r<=0) continue;
    const a0=((it.start_angle||0)-90)*Math.PI/180, a1=((it.end_angle||360)-90)*Math.PI/180;
    ctx.beginPath(); ctx.arc(cx,cy,r,a0,a1,it.direction===1); ctx.lineWidth=aw;
    ctx.strokeStyle=themeColor(it)||'#E8B341'; ctx.lineCap='round'; ctx.stroke();
  }
  // pointer (analog hand) preview: footprint + direction line, rotated about the pivot
  for(const it of items){ if(it.widget!=='pointer'||it.enable_hidden) continue;
    const [cx,cy]=piv(it), lx=it.centerx??(it.w||0)/2, ly=it.centery??(it.h||0)/2;
    ctx.save(); ctx.translate(cx,cy); ctx.rotate((it.rotation||0)*Math.PI/180*(it.direction===1?-1:1));
    ctx.strokeStyle=themeColor(it)||'#40C4FF'; ctx.lineWidth=2;
    ctx.strokeRect(-lx,-ly,it.w||10,it.h||10);
    ctx.beginPath(); ctx.moveTo(0,0); ctx.lineTo(0,-ly); ctx.stroke();   // tip toward far end
    ctx.restore();
    ctx.beginPath(); ctx.arc(cx,cy,3,0,7); ctx.fillStyle='#E8B341'; ctx.fill();
  }
  // curved text preview: sample chars laid along the ring at `angle` + i*angle_space
  for(const it of items){ if(it.widget!=='curved'||it.enable_hidden) continue;
    const [cx,cy]=piv(it), r=it.radius||Math.min(it.w||0,it.h||0)/2-20; if(r<=0) continue;
    const txt=(SAMPLE[it.type]&&SAMPLE[it.type][0])||'888', step=it.angle_space||6;
    ctx.save(); ctx.fillStyle=themeColor(it)||'#FFD180'; ctx.font='bold 15px system-ui'; ctx.textAlign='center'; ctx.textBaseline='middle';
    for(let i=0;i<txt.length;i++){ const a=((it.angle||0)+i*step-90)*Math.PI/180;
      ctx.save(); ctx.translate(cx+r*Math.cos(a),cy+r*Math.sin(a)); ctx.rotate(a+Math.PI/2); ctx.fillText(txt[i],0,0); ctx.restore(); }
    ctx.restore();
  }
}
function setBg(src,user){ const im=new Image(); im.onload=()=>{ bgState.img=im; if(user)themeImg[curSn]=im; bgState.ox=0; bgState.oy=0; drawFace(); }; im.src=src; }

function loadDial(dj){ items=clone(dj.item||[]); items.forEach(it=>{if(it.enable_hidden===undefined)it.enable_hidden=0;});
  dialDoc=clone(dj); curSn=dialDoc.cur_sn||0; sel=-1; updateThemeBar(); render(); }

function updateThemeBar(){ const tb=document.getElementById('themebar'); if(!tb)return;
  const n=snCount(); if(n<=1){tb.innerHTML='';return;}
  tb.innerHTML='<span>Theme</span>'+Array.from({length:n},(_,i)=>`<button class="tbtn${i===curSn?' on':''}" data-sn="${i}">${i+1}</button>`).join('');
  tb.querySelectorAll('.tbtn').forEach(b=>b.onclick=()=>setTheme(+b.dataset.sn));
}
function setTheme(sn){ curSn=sn; if(dialDoc)dialDoc.cur_sn=sn;
  if(themeImg[sn]){ bgState.img=themeImg[sn]; drawFace(); }
  else if(archiveBytes()){ try{ const {ents}=parseArchive(archiveBytes());
    const bg=ents.find(e=>new RegExp('^bg_'+sn+'_0565\\.(bmp|jpg)$','i').test(e.name));
    if(bg){ if(bg.data[0]===0x07){ const u=URL.createObjectURL(new Blob([bg.data.subarray(4)],{type:'image/jpeg'})); const im=new Image(); im.onload=()=>{bgState.img=im;drawFace();}; im.src=u; }
      else { bgState.img=decodeImageToCanvas(bg.data); } } }catch(e){} }
  updateThemeBar(); render();
}
function sampleFor(it){ if(SAMPLE[it.type])return SAMPLE[it.type]; if(it.font&&FONTPX[it.font])return[it.type,Math.min(16,FONTPX[it.font])]; return[it.type,11]; }
function isText(it){return it.widget==="text";}
function render(){
  drawFace();   // redraw canvas (bg + arc previews) so arc edits show live
  watch.querySelectorAll('.w').forEach(e=>e.remove());
  items.forEach((it,i)=>{
    const el=document.createElement('div');
    el.className='w'+(isText(it)?'':' icon')+(i===sel?' sel':'')+(it.enable_hidden?' hidden':'');
    el.style.left=it.x+'px';el.style.top=it.y+'px';el.style.width=Math.max(it.w||10,8)+'px';el.style.height=Math.max(it.h||10,8)+'px';
    const[txt,fs]=sampleFor(it); el.textContent=txt;
    if(isText(it)){el.style.fontSize=(SAMPLE[it.type]?SAMPLE[it.type][1]:(FONTPX[it.font]||16))+'px'; const wc=themeColor(it); if(wc)el.style.color=wc;
      if(it.align)el.style.justifyContent=it.align==='left'?'flex-start':(it.align==='right'?'flex-end':'center');}
    const rz=document.createElement('div');rz.className='rz';el.appendChild(rz);
    watch.appendChild(el);
    el.addEventListener('mousedown',e=>startDrag(e,i,false));
    rz.addEventListener('mousedown',e=>startDrag(e,i,true));
  });
  renderList(); renderProps();
  document.getElementById('count').textContent='· '+items.filter(x=>!x.enable_hidden).length+'/'+items.length+' shown';
}
function renderList(){ listEl.innerHTML='';
  items.forEach((it,i)=>{ const r=document.createElement('div');
    r.className='row'+(i===sel?' sel':'')+(it.enable_hidden?' off':'');
    r.innerHTML=`<input type="checkbox" ${it.enable_hidden?'':'checked'}><span class="nm">${it.type}</span><span class="tag">${it.widget}</span>`;
    r.querySelector('input').addEventListener('click',e=>{e.stopPropagation();it.enable_hidden=e.target.checked?0:1;render();});
    r.addEventListener('click',()=>{sel=i;render();}); listEl.appendChild(r); });
}
function renderProps(){
  if(sel<0){propsEl.innerHTML='<div class="none">Click a widget on the face to edit its position, size and color.</div>';readout.textContent='select a widget';return;}
  const it=items[sel];
  const selSt='background:var(--panel);border:1px solid var(--line);color:var(--ink);border-radius:7px;padding:6px 8px;font:inherit;font-size:13px;width:100%';
  const opt=(v,c)=>`<option value="${v}"${(''+c)===v?' selected':''}>${v}</option>`;
  const txtRow=isText(it)?`<div class="pgrid" style="margin-top:9px">
      <label>Align</label><select id="palign" style="${selSt}">${opt('left',it.align)}${opt('center',it.align)}${opt('right',it.align)}</select>
      <label>0-pad</label><input type="number" id="pmnw" value="${it.min_numwidth??0}"></div>`:'';
  const arcRow=it.widget==='arc'?`<div class="pgrid" style="margin-top:9px">
      <label>Arc W</label><input type="number" id="paw" value="${it.arc_width??0}">
      <label>Radius</label><input type="number" id="prad" value="${it.radius??0}">
      <label>Start°</label><input type="number" id="psa" value="${it.start_angle??0}">
      <label>End°</label><input type="number" id="pea" value="${it.end_angle??0}">
      <label>Cx</label><input type="number" id="pacx" value="${it.centerx??((it.w||0)/2)|0}">
      <label>Cy</label><input type="number" id="pacy" value="${it.centery??((it.h||0)/2)|0}">
      <label>Dir</label><input type="number" id="padir" value="${it.direction??0}" min="0" max="1">
      <label></label><span></span></div>`:'';
  const ptrRow=it.widget==='pointer'?`<div class="pgrid" style="margin-top:9px">
      <label>Rotate°</label><input type="number" id="prot" value="${it.rotation??0}">
      <label>Dir</label><input type="number" id="padir" value="${it.direction??0}" min="0" max="1">
      <label>Cx</label><input type="number" id="pacx" value="${it.centerx??((it.w||0)/2)|0}">
      <label>Cy</label><input type="number" id="pacy" value="${it.centery??((it.h||0)/2)|0}"></div>`:'';
  const curvedRow=it.widget==='curved'?`<div class="pgrid" style="margin-top:9px">
      <label>Angle°</label><input type="number" id="pang" value="${it.angle??0}">
      <label>Char°</label><input type="number" id="pangs" value="${it.angle_space??0}">
      <label>Radius</label><input type="number" id="prad" value="${it.radius??0}">
      <label>Cx</label><input type="number" id="pacx" value="${it.centerx??((it.w||0)/2)|0}">
      <label>Cy</label><input type="number" id="pacy" value="${it.centery??((it.h||0)/2)|0}"></div>`:'';
  propsEl.innerHTML=`<div class="ptitle"><b>${it.type}</b><span class="wt">${it.widget}${it.font?' · '+it.font:''}</span></div>
    <div class="pgrid"><label>X</label><input type="number" id="px" value="${it.x}"><label>Y</label><input type="number" id="py" value="${it.y}">
      <label>W</label><input type="number" id="pw" value="${it.w||0}"><label>H</label><input type="number" id="ph" value="${it.h||0}"></div>
    ${txtRow}${arcRow}${ptrRow}${curvedRow}
    <div class="prow2">${(isText(it)||it.color!==undefined||it.sn_color_list)?`<input type="color" id="pc" value="${(themeColor(it)||'#ffffff').slice(0,7)}"> <span class="mono" id="pcv">${themeColor(it)||'default'}${snCount()>1?' · theme '+(curSn+1):''}</span>${(it.color!==undefined||it.sn_color_list)?` <button id="pcx" title="reset to face default">reset</button>`:''}`:''}
      <span style="flex:1"></span><button id="phide">${it.enable_hidden?'Show':'Hide'}</button></div>`;
  const bind=(id,k)=>{const el=document.getElementById(id);if(!el)return;el.addEventListener('input',()=>{it[k]=(id==='pc')?el.value.toUpperCase():(parseInt(el.value)||0);render();const e2=document.getElementById(id);if(e2)e2.focus();});};
  bind('px','x');bind('py','y');bind('pw','w');bind('ph','h');
  const pcEl=document.getElementById('pc');
  if(pcEl)pcEl.addEventListener('input',()=>{ const v=pcEl.value.toUpperCase();
    if(snCount()>1||it.sn_color_list){ if(!it.sn_color_list)it.sn_color_list=Array(snCount()).fill(it.color||'#FFFFFF'); it.sn_color_list[curSn]=v; }
    else it.color=v; render(); const e2=document.getElementById('pc'); if(e2)e2.focus(); });
  bind('pmnw','min_numwidth');bind('paw','arc_width');bind('prad','radius');bind('psa','start_angle');bind('pea','end_angle');
  bind('pacx','centerx');bind('pacy','centery');bind('padir','direction');bind('prot','rotation');
  bind('pang','angle');bind('pangs','angle_space');
  const al=document.getElementById('palign');if(al)al.addEventListener('change',()=>{it.align=al.value;render();});
  const hb=document.getElementById('phide');if(hb)hb.onclick=()=>{it.enable_hidden=it.enable_hidden?0:1;render();};
  const cx=document.getElementById('pcx');if(cx)cx.onclick=()=>{delete it.color;delete it.sn_color_list;render();};
  readout.innerHTML=`${it.type} · x <b>${it.x}</b> y <b>${it.y}</b> · w <b>${it.w||0}</b> h <b>${it.h||0}</b>`;
}

let drag=null;
function startDrag(e,i,resize){ if(document.getElementById('bgmode').checked)return;
  e.preventDefault();e.stopPropagation();sel=i;render();
  const it=items[i];drag={i,resize,sx:e.clientX,sy:e.clientY,ox:it.x,oy:it.y,ow:it.w||10,oh:it.h||10};
  window.addEventListener('mousemove',onDrag);window.addEventListener('mouseup',endDrag);}
function snap(v){return document.getElementById('snap').checked?Math.round(v/2)*2:Math.round(v);}
function onDrag(e){ if(!drag)return;const it=items[drag.i];const dx=(e.clientX-drag.sx)/SCALE,dy=(e.clientY-drag.sy)/SCALE;
  if(drag.resize){it.w=Math.max(8,snap(drag.ow+dx));it.h=Math.max(8,snap(drag.oh+dy));}
  else{it.x=Math.max(0,Math.min(SIZE-4,snap(drag.ox+dx)));it.y=Math.max(0,Math.min(SIZE-4,snap(drag.oy+dy)));}render();}
function endDrag(){drag=null;window.removeEventListener('mousemove',onDrag);window.removeEventListener('mouseup',endDrag);}

// pan the background
let pan=null;
watch.addEventListener('mousedown',e=>{ if(!document.getElementById('bgmode').checked)return;
  pan={sx:e.clientX,sy:e.clientY,ox:bgState.ox,oy:bgState.oy};
  const mv=ev=>{bgState.ox=pan.ox+(ev.clientX-pan.sx)/SCALE;bgState.oy=pan.oy+(ev.clientY-pan.sy)/SCALE;drawFace();};
  const up=()=>{window.removeEventListener('mousemove',mv);window.removeEventListener('mouseup',up);};
  window.addEventListener('mousemove',mv);window.addEventListener('mouseup',up);});

window.addEventListener('keydown',e=>{ if(sel<0||document.activeElement.tagName==='INPUT')return;
  const it=items[sel],step=e.shiftKey?10:1;
  if(e.key==='ArrowLeft')it.x=Math.max(0,it.x-step);else if(e.key==='ArrowRight')it.x+=step;
  else if(e.key==='ArrowUp')it.y=Math.max(0,it.y-step);else if(e.key==='ArrowDown')it.y+=step;
  else if(e.key==='Delete'||e.key==='Backspace')it.enable_hidden=1;else return;
  e.preventDefault();render();});

// image controls
const zoom=document.getElementById('zoom'),dim=document.getElementById('dim');
zoom.addEventListener('input',()=>{bgState.zoom=parseFloat(zoom.value);document.getElementById('zoomv').textContent=bgState.zoom.toFixed(1)+'×';drawFace();});
dim.addEventListener('input',()=>{bgState.dim=parseFloat(dim.value);document.getElementById('dimv').textContent=Math.round(bgState.dim*100)+'%';drawFace();});
document.getElementById('fitbg').addEventListener('click',()=>{bgState.ox=0;bgState.oy=0;bgState.zoom=1;zoom.value=1;document.getElementById('zoomv').textContent='1.0×';drawFace();});
document.getElementById('bgmode').addEventListener('change',e=>watch.classList.toggle('bgmode',e.target.checked));
document.getElementById('grid').addEventListener('change',e=>watch.classList.toggle('showgrid',e.target.checked));
document.getElementById('reset').addEventListener('click',()=>{if(confirm('Reset all widget positions to the template?'))loadDial(TEMPLATE);});
document.getElementById('bgfile').addEventListener('change',e=>{const f=e.target.files[0];if(!f)return;const r=new FileReader();r.onload=()=>setBg(r.result,true);r.readAsDataURL(f);});
document.getElementById('djfile').addEventListener('change',e=>{const f=e.target.files[0];if(!f)return;const r=new FileReader();r.onload=()=>{try{loadDial(JSON.parse(r.result));}catch(err){alert('Not valid dial.json: '+err.message);}};r.readAsText(f);});
document.getElementById('binfile').addEventListener('change',e=>{const f=e.target.files[0];if(!f)return;const r=new FileReader();
  r.onload=()=>{try{
    const bytes=new Uint8Array(r.result);
    const magic=bytes[0x1e]|(bytes[0x1f]<<8)|(bytes[0x20]<<16)|(bytes[0x21]<<24);
    if((magic>>>0)!==0x5AA54321) throw new Error('not a Titan face .bin (bad magic)');
    const {hdr,ents}=parseArchive(bytes);
    let dialTxt=null,bgData=null;
    for(const en of ents){ if(en.name==='dial.json') dialTxt=new TextDecoder().decode(en.data);
      else if((isBgName(en.name))&&!bgData) bgData=en.data; }
    if(!dialTxt) throw new Error('no dial.json in archive');
    loadDial(JSON.parse(dialTxt));
    if(bgData){ bgState.ox=0;bgState.oy=0;bgState.zoom=1;bgState.dim=0;
      zoom.value=1;document.getElementById('zoomv').textContent='1.0×';dim.value=0;document.getElementById('dimv').textContent='0%';
      if(bgData[0]===0x07){ const u=URL.createObjectURL(new Blob([bgData.subarray(4)],{type:'image/jpeg'}));
        const im=new Image(); im.onload=()=>{bgState.img=im;drawFace();URL.revokeObjectURL(u);}; im.src=u;
      } else { bgState.img=decodeImageToCanvas(bgData); drawFace(); } }
    loadedArchive=bytes;   // Export face .bin now rebuilds on THIS archive
    let nm=''; for(let i=0;i<16&&bytes[i];i++)nm+=String.fromCharCode(bytes[i]);
    document.querySelector('.brand span').textContent='Titan · '+nm;
    readout.innerHTML='loaded <b>'+nm+'</b> · '+ents.length+' files · '+items.length+' widgets';
  }catch(err){alert('Load face .bin failed: '+err.message);}};
  r.readAsArrayBuffer(f);});
function download(name,blob){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();URL.revokeObjectURL(a.href);}
document.getElementById('export').addEventListener('click',()=>{const out=clone(dialDoc||TEMPLATE);out.item=items;download('dial.json',new Blob([JSON.stringify(out,null,1)],{type:'application/json'}));});
document.getElementById('expbg').addEventListener('click',()=>{ // circular 466x466 processed background (no widgets)
  renderBgToCanvas().toBlob(b=>download('background.png',b),'image/png');});
const root=document.documentElement;
document.getElementById('theme').addEventListener('click',()=>{const cur=root.getAttribute('data-theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');root.setAttribute('data-theme',cur==='dark'?'light':'dark');});

/* ---- client-side .bin builder: creek RGB565 codec + LZ4 + archive packer ---- */
const CRC_TABLE=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=(c&1)?(0xEDB88320^(c>>>1)):(c>>>1);t[n]=c>>>0;}return t;})();
function crc32(buf){let c=0xFFFFFFFF;for(let i=0;i<buf.length;i++)c=CRC_TABLE[(c^buf[i])&0xFF]^(c>>>8);return (c^0xFFFFFFFF)>>>0;}
function lz4Compress(src){ // LZ4 block (no size prefix); valid for any standard LZ4 decoder
  const MINMATCH=4,MFLIMIT=12,LASTLITERALS=5,HL=16,HSZ=1<<HL,n=src.length;
  const dst=new Uint8Array(n+((n/255)|0)+80); let dp=0;
  const ht=new Int32Array(HSZ).fill(-1);
  const r32=i=>(src[i]|(src[i+1]<<8)|(src[i+2]<<16)|(src[i+3]<<24));
  const h32=i=>(Math.imul(r32(i)|0,2654435761)>>>(32-HL));
  let anchor=0,ip=0; const mflimit=n-MFLIMIT, matchlimit=n-LASTLITERALS;
  if(n>=MFLIMIT){ ip=1;
    while(ip<mflimit){ const h=h32(ip),ref=ht[h]; ht[h]=ip;
      if(ref<0||(ip-ref)>65535||r32(ref)!==r32(ip)){ip++;continue;}
      let m=ip+MINMATCH,rr=ref+MINMATCH; while(m<matchlimit&&src[m]===src[rr]){m++;rr++;}
      const mlen=m-ip, lit=ip-anchor, tp=dp++; let tok;
      if(lit>=15){tok=0xF0;let l=lit-15;while(l>=255){dst[dp++]=255;l-=255;}dst[dp++]=l;} else tok=lit<<4;
      for(let i=0;i<lit;i++)dst[dp++]=src[anchor+i];
      const off=ip-ref; dst[dp++]=off&0xFF; dst[dp++]=(off>>8)&0xFF;
      const ml=mlen-MINMATCH; if(ml>=15){tok|=15;let l=ml-15;while(l>=255){dst[dp++]=255;l-=255;}dst[dp++]=l;} else tok|=ml;
      dst[tp]=tok; ip=m; anchor=ip; if(ip<mflimit)ht[h32(ip-2)]=ip-2;
    }
  }
  const lit=n-anchor; if(lit>=15){dst[dp++]=0xF0;let l=lit-15;while(l>=255){dst[dp++]=255;l-=255;}dst[dp++]=l;} else dst[dp++]=lit<<4;
  for(let i=0;i<lit;i++)dst[dp++]=src[anchor+i];
  return dst.subarray(0,dp);
}
function encode0565(imgData){ const w=imgData.width,h=imgData.height,d=imgData.data;
  const raw=new Uint8Array(w*h*2); let j=0;
  for(let i=0;i<w*h;i++){const r=d[i*4],g=d[i*4+1],b=d[i*4+2];const p=((r&0xF8)<<8)|((g&0xFC)<<3)|((b&0xF8)>>3);raw[j++]=p&0xFF;raw[j++]=(p>>8)&0xFF;}
  const packed=((h&0x7FF)<<13)|((w&0x7FF)<<2); const comp=lz4Compress(raw);
  const out=new Uint8Array(4+comp.length); out[0]=0x04;out[1]=packed&0xFF;out[2]=(packed>>8)&0xFF;out[3]=(packed>>16)&0xFF;out.set(comp,4); return out;
}
function b64ToBytes(b64){const bin=atob(b64);const u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);return u;}
function lz4Decompress(src,rawLen){ const dst=new Uint8Array(rawLen); let s=0,d=0;
  while(s<src.length){ const tok=src[s++]; let ll=tok>>4;
    if(ll===15){let b;do{b=src[s++];ll+=b;}while(b===255);}
    for(let i=0;i<ll;i++)dst[d++]=src[s++];
    if(s>=src.length)break;
    const off=src[s++]|(src[s++]<<8); let ml=tok&0xF;
    if(ml===15){let b;do{b=src[s++];ml+=b;}while(b===255);} ml+=4;
    let m=d-off; for(let i=0;i<ml;i++)dst[d++]=dst[m++]; }
  return dst;
}
function decodeImageToCanvas(data){ // creek 0x04 RGB565 / 0x18 ARGB8888 -> canvas
  const t=data[0], packed=data[1]|(data[2]<<8)|(data[3]<<16);
  const w=(packed>>2)&0x7FF, h=(packed>>13)&0x7FF;
  const c=document.createElement('canvas'); c.width=w; c.height=h;
  const cx=c.getContext('2d'); const im=cx.createImageData(w,h); const o=im.data;
  if(t===0x04){ const raw=lz4Decompress(data.subarray(4),w*h*2);
    for(let i=0,j=0;i<w*h*2;i+=2,j+=4){const p=raw[i]|(raw[i+1]<<8);const r=(p>>11)&0x1F,g=(p>>5)&0x3F,b=p&0x1F;
      o[j]=(r<<3)|(r>>2);o[j+1]=(g<<2)|(g>>4);o[j+2]=(b<<3)|(b>>2);o[j+3]=255;}
  } else if(t===0x18){ const raw=lz4Decompress(data.subarray(4),w*h*4); o.set(raw);
  } else throw new Error('unsupported image type 0x'+t.toString(16));
  cx.putImageData(im,0,0); return c;
}
function parseArchive(d){ const hdr=d.slice(0,0x2c); const dv=new DataView(d.buffer,d.byteOffset,d.byteLength);
  const n=dv.getUint16(0x25,true);          // authoritative file count (avoids over-reading type-6 data)
  let off=0x2c; const ents=[];
  for(let e=0;e<n&&off+38<=d.length;e++){ let end=off; while(end<off+30&&d[end]!==0)end++; if(end===off)break;
    let name=''; for(let k=off;k<end;k++)name+=String.fromCharCode(d[k]);
    const o=dv.getUint32(off+30,true),s=dv.getUint32(off+34,true);
    ents.push({name,data:d.slice(o,o+s)}); off+=38; }
  return {hdr,ents};
}
function buildArchive(hdr,ents){ const nn=ents.length; const table=new Uint8Array(nn*38); const tdv=new DataView(table.buffer);
  let cur=0x2c+nn*38,bodyLen=table.length; const parts=[];
  for(let i=0;i<nn;i++){const {name,data}=ents[i]; for(let k=0;k<30;k++)table[i*38+k]=k<name.length?name.charCodeAt(k):0;
    tdv.setUint32(i*38+30,cur,true); tdv.setUint32(i*38+34,data.length,true); parts.push(data); cur+=data.length; bodyLen+=data.length;}
  const body=new Uint8Array(bodyLen); body.set(table,0); let p=table.length; for(const c of parts){body.set(c,p);p+=c.length;}
  const crc=crc32(body); const out=new Uint8Array(0x2c+bodyLen); out.set(hdr,0); out.set(body,0x2c);
  const odv=new DataView(out.buffer); odv.setUint16(0x25,nn,true); odv.setUint32(0x28,crc,true); return out;
}
function circleMask(x){ x.globalCompositeOperation='destination-in'; x.fillStyle='#000'; x.beginPath(); x.arc(SIZE/2,SIZE/2,SIZE/2,0,Math.PI*2); x.fill(); x.globalCompositeOperation='source-over'; }
function renderBgToCanvas(img){ img=img||bgState.img; const c=document.createElement('canvas');c.width=SIZE;c.height=SIZE;const x=c.getContext('2d');
  x.fillStyle='#000';x.fillRect(0,0,SIZE,SIZE);
  if(img){const iw=img.width,ih=img.height,s=Math.max(SIZE/iw,SIZE/ih)*bgState.zoom,dw=iw*s,dh=ih*s;x.drawImage(img,(SIZE-dw)/2+bgState.ox,(SIZE-dh)/2+bgState.oy,dw,dh);}
  if(bgState.dim>0){x.fillStyle='rgba(0,0,0,'+bgState.dim+')';x.fillRect(0,0,SIZE,SIZE);}
  circleMask(x);   // crop the background to the round watch shape
  return c;
}
function renderBgToImageData(){ const c=renderBgToCanvas(); return c.getContext('2d').getImageData(0,0,SIZE,SIZE); }
function encodeJpeg07(canvas){ // type-0x07: 4-byte creek header + JPEG (custom photo dials)
  const jpg=b64ToBytes(canvas.toDataURL('image/jpeg',0.9).split(',')[1]);
  const w=canvas.width,h=canvas.height,packed=((h&0x7FF)<<13)|((w&0x7FF)<<2);
  const out=new Uint8Array(4+jpg.length); out[0]=0x07;out[1]=packed&0xFF;out[2]=(packed>>8)&0xFF;out[3]=(packed>>16)&0xFF;out.set(jpg,4); return out;
}
const isBgName=n=>/^bg_\d+_0565\.bmp$/i.test(n)||/^background_?\d*_?0565\.(jpg|bmp)$/i.test(n);
const isPrevName=n=>/^preview.*0565\.(bmp|jpg)$/i.test(n);
function exportFace(){ const base=archiveBytes(); if(!base){alert('Load a face .bin first: its fonts and icons are the base for the export.');return;}
  const btn=document.getElementById('expface'); btn.disabled=true; const lbl=btn.textContent; btn.textContent='Building…';
  setTimeout(()=>{ try{
    const {hdr,ents}=parseArchive(base);
    const canvas=renderBgToCanvas();
    const enc565=encode0565(canvas.getContext('2d').getImageData(0,0,SIZE,SIZE)); let enc07=null;
    const pick=e=>(e.data&&e.data[0]===0x07)?(enc07||(enc07=encodeJpeg07(canvas))):enc565;  // match original fmt
    let baseDial=null; for(const e of ents) if(e.name==='dial.json') baseDial=JSON.parse(new TextDecoder().decode(e.data));
    baseDial.item=items;                                   // keep base top-level refs, swap edited widgets
    if(snCount()>1) baseDial.cur_sn=curSn;                  // remember the selected default theme
    const dialBytes=new TextEncoder().encode(JSON.stringify(baseDial));
    const multi=snCount()>1;
    for(const e of ents){ if(e.name==='dial.json'){ e.data=dialBytes; continue; }
      if(isBgName(e.name)){
        if(multi){ const m=e.name.match(/^bg_(\d+)_/i); const sn=m?+m[1]:null;   // per-theme bg
          if(sn!==null && themeImg[sn]){ const c=renderBgToCanvas(themeImg[sn]);
            e.data=(e.data&&e.data[0]===0x07)?encodeJpeg07(c):encode0565(c.getContext('2d').getImageData(0,0,SIZE,SIZE)); }
          /* else keep this theme's original background */
        } else e.data=pick(e);
      } else if(isPrevName(e.name) && !multi){ e.data=pick(e); } }
    const bin=buildArchive(hdr,ents);
    download('face.bin',new Blob([bin],{type:'application/octet-stream'}));
    btn.textContent=lbl; btn.disabled=false;
    alert('Built face.bin — '+(bin.length/1024|0)+' KB, '+ents.length+' files.\nInstall it with: titan-watch install-face face.bin');
  }catch(err){btn.textContent=lbl;btn.disabled=false;alert('Face build failed: '+err.message);} },30);
}
document.getElementById('expface').addEventListener('click',exportFace);

if(DEFAULT_BG) setBg(DEFAULT_BG); loadDial(TEMPLATE);
</script>
"""
def render(template_json_min: str, bg_datauri: str) -> str:
    """Fill the HTML shell with a face's minified dial.json + background data URI."""
    return HTML.replace("__TEMPLATE_JSON__", template_json_min).replace("__DEFAULT_BG__", bg_datauri)


if __name__ == "__main__":
    base = pathlib.Path(__file__).parent
    tpl = json.loads((base / "template_dial.json").read_text())
    tpl_min = json.dumps(tpl, separators=(",", ":"))
    out = render(tpl_min, "")
    (base / "designer.html").write_text(out)
    print("wrote designer.html", len(out), "bytes")
