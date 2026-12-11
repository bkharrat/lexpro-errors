"use strict";
{
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
/* a heading as HTML: escaped whole, then only its subscripts and superscripts ("NO<sub>X</sub>") made tags again */
const rich=s=>esc(s).replace(/&lt;(\/?)(sub|sup)&gt;/g,"<$1$2>");
const $=id=>document.getElementById(id);
const fmt=n=>Number(n).toLocaleString("en-US");
/* Links out go only to the official publishers of the law. build_data.py enforces the same list. */
const LINK_HOSTS=["www.ecfr.gov","www.govinfo.gov","www.federalregister.gov","constitution.congress.gov"];
const safeUrl=u=>{try{const x=new URL(u);return x.protocol==="https:"&&LINK_HOSTS.includes(x.hostname)&&!x.username&&!x.password?u:""}catch(e){return""}};

/* Plain names for Lexifina's kinds and families (from lean-us-law's README). */
const FAM={reference:["Reference","The citation doesn't lead where it should."],numbering:["Numbering","The law's own numbering is broken."],wording:["Wording","The words aren't the ones meant, though the meaning is still clear."],logic:["Logic","Read as it was meant, the law still doesn't work."],outdated:["Outdated","The law has been overtaken since it was written."]};
const FAMS=["reference","numbering","wording","logic","outdated"];
const KIND={danglingRef:"Cites something that does not exist",refToInactive:"Cites law that is repealed, reserved or moved",wrongReference:"Cites something that cannot be the one meant",duplicateDesignation:"Two subdivisions with one designation",designationGap:"A skipped designation",wrongWord:"Wrong word or word form",missingWord:"Missing word",extraWord:"Extra or repeated word",punctuation:"Punctuation, capitals or parentheses",figureSlip:"A figure that disagrees with itself",contradiction:"Two rules that cannot both be followed",gap:"A case none of the rule's branches reaches",impossibleRule:"A rule that can never apply or never be met",circular:"A definition that depends on itself",conflictingDefinition:"One term with two meanings that both apply",invertedRule:"Words that say the opposite of what is meant",expired:"A deadline long passed, worded as live",staleName:"Names an office, agency or Act that no longer exists",heldUnconstitutional:"Held unconstitutional, still in the Code as it stood"};
const BASIS={proved:["Proved in Lean","A theorem checked by Lean's kernel from the official structure."],mechanical:["Found by a mechanical check","A check of the structure, the official compiler's own note or an official table; not proved."],reading:["Found in reading","Found in a reading of the words and kept only when a second reading confirmed it; never proved."]};
const SRC={"reading, confirmed by a second reading":"","check, judged on a reading of the words":"a check flagged it and a reading of the words confirmed it","check, on the record alone":"decided on the official record alone","official compiler":"from the official compiler's own note","official table of laws held unconstitutional, and the Code's source credit":"from the official table of laws held unconstitutional and the Code's source credit","definitions compared, conflict confirmed by a second reading":"two definitions compared, the conflict confirmed by a second reading"};
const srcText=s=>s in SRC?SRC[s]:s;
const C={usc:"#c49022",cfr:"#4e9ff0",other:"#b9c7bd",logic:"#ff5a5f",ghost:"#3b5649",dim:"#2a4238"};

let S,GROUPS,GBY,LINKS,UNITS=null,famSel="",openG=null;
const cache={};
async function getJSON(p){const r=await fetch(p);if(!r.ok)throw new Error(p+" "+r.status);return r.json()}
async function faultsOf(g){if(!cache[g]){const d=await getJSON(`site-data/faults/${encodeURIComponent(g)}.json`);cache[g]=d.rows.map(r=>Object.fromEntries(d.fields.map((f,i)=>[f,r[i]])))}return cache[g]}
async function units(){if(!UNITS){const d=await getJSON("site-data/units.json");UNITS=d.rows.map(r=>({u:r[0],label:r[1],g:r[2],n:r[3],logic:r[4],proved:r[5],name:r[6]||""}))}return UNITS}
const corp=g=>g.corpus==="usc"?"usc":g.corpus==="cfr"?"cfr":"other";
const cnt=g=>famSel?g.by_family[famSel]:g.faults;

/* ---------- where the faults are ---------- */
/* What a family of faults means, from the summary: its statement, its kinds (the top few, or all) with counts, and how its faults were found. */
const lc=s=>s.charAt(0).toLowerCase()+s.slice(1);
const FOUND={proved:["were proved in Lean","was proved in Lean"],mechanical:["were found by a mechanical check","was found by a mechanical check"],reading:["were found in reading","was found in reading"]};
function famText(f,top){const ks=Object.entries(S.by_kind||{}).filter(([,v])=>v.family===f).sort((a,b)=>b[1].faults-a[1].faults),n=S.by_family[f],b={};
 for(const[,v]of ks)for(const[k,m]of Object.entries(v.by_basis||{}))b[k]=(b[k]||0)+m;
 const kl=ks.slice(0,top||ks.length).map(([k,v])=>`${lc(KIND[k]||k)} (${fmt(v.faults)})`).join("; ");
 const bs=Object.keys(FOUND).filter(k=>b[k]).sort((x,y)=>b[y]-b[x]),said=bs.map(k=>`${fmt(b[k])} ${FOUND[k][b[k]===1?1:0]}`);
 const found=bs.length===1?`All ${fmt(n)} ${FOUND[bs[0]][0]}.`:`Of the ${fmt(n)}, ${said.slice(0,-1).join(", ")}${said.length>2?",":""} and ${said[said.length-1]}.`;
 return`${FAM[f][1]} ${top&&top<ks.length?"The most common kinds":"Its kinds"}: ${kl}. ${found}`}
function drawFams(){const h=[["","All faults",S.faults],...FAMS.map(f=>[f,FAM[f][0],S.by_family[f]])].map(([k,l,n])=>`<button aria-pressed="${famSel===k}" data-f="${k}">${esc(l)} <span style="opacity:.75">${fmt(n)}</span></button>`).join("");$("fams").innerHTML=h;$("fams2").innerHTML=h;
 for(const id of["famnote","famnote2"]){const p=$(id);p.hidden=!famSel;p.innerHTML=famSel?`<b>${esc(FAM[famSel][0])} faults.</b> ${esc(famText(famSel,3))}`:""}}
function ranked(){return [...GROUPS].filter(g=>cnt(g)>0).sort((a,b)=>cnt(b)-cnt(a)||a.label.localeCompare(b.label))}
const isCodeG=g=>g.corpus==="usc"||g.corpus==="cfr";
const nameOf=g=>isCodeG(g)?g.name:g.label;
const citeOf=g=>isCodeG(g)?g.label:g.name;
const BAND={usc:"#c49022",cfr:"#4e9ff0",other:"#b9c7bd"};
function drawShelf(){const r=ranked().slice(0,18),max=cnt(r[0]||{faults:1,by_family:{}})||1;
 $("shelf-note").innerHTML=`<span>The ${r.length} titles and bodies of law with the most ${famSel?esc(FAM[famSel][0].toLowerCase())+" ":""}faults. Length shows the count. Pick one to find it on the map below.</span><span><span class="sw" style="background:${BAND.usc}"></span>U.S. Code</span><span><span class="sw" style="background:${BAND.cfr}"></span>Regulations</span><span><span class="sw" style="background:${BAND.other}"></span>Other federal law</span>`;
 $("shelf").innerHTML=r.map(g=>`<button class="book" style="--band:${BAND[corp(g)]}" data-g="${esc(g.id)}" aria-label="${esc(nameOf(g))}, ${esc(citeOf(g))}: ${fmt(cnt(g))} faults. Find it on the map."><span class="lab"><span class="bn">${esc(nameOf(g))}</span><span class="tn">${esc(citeOf(g))}</span></span><span class="vol" style="width:${(100*cnt(g)/max).toFixed(1)}%"><span class="ct">${fmt(cnt(g))}</span></span></button>`).join("")}
/* The index below the shelf: every title in numerical order, grouped by body of law,
   each tile shaded by its fault count in up to five bins taken from the counts themselves. */
const SECT=[["usc","U.S. Code","titles"],["cfr","Code of Federal Regulations","titles"],["other","Other federal law","bodies of law"]];
const OTHER_ORDER=["const","pl","pres","fr","scotus"];
function bins(){const v=GROUPS.map(cnt).filter(n=>n>0).sort((a,b)=>a-b);if(!v.length)return[];
 const nice=n=>{const p=10**Math.floor(Math.log10(n)),m=n/p;return(m<1.5?1:m<3.5?2:m<7.5?5:10)*p};
 return[...new Set([.2,.4,.6,.8].map(q=>nice(v[Math.floor(q*(v.length-1))])))].filter(x=>x>1).sort((a,b)=>a-b)}
async function drawLedger(){const q=$("lq").value.trim().toLowerCase(),t=bins(),max=Math.max(0,...GROUPS.map(cnt));
 const lvl=n=>{if(!n)return-1;let i=0;while(i<t.length&&n>=t[i])i++;return t.length?Math.round(i*4/t.length):4};
 const edges=[1,...t],lab=i=>{const lo=edges[i],hi=i+1<edges.length?edges[i+1]-1:max;return lo>=hi?fmt(lo)+(i+1<edges.length?"":"+"):`${fmt(lo)}–${fmt(hi)}`};
 $("legend").innerHTML=max?`<span>${famSel?esc(FAM[famSel][0])+" faults":"Faults"}</span><ol>${edges.map((_,i)=>`<li><i class="h${lvl(edges[i])}"></i>${lab(i)}</li>`).join("")}</ol>`:"";
 const rk=Object.fromEntries(ranked().map((g,i)=>[g.id,i+1]));
 const words=q.split(/\s+/).filter(Boolean),hit=g=>words.every(w=>(g.label+" "+g.name+" "+g.short+" "+(g.num??"")).toLowerCase().split(/[^a-z0-9.]+/).some(x=>x.startsWith(w)));
 let html="",nhit=0;
 for(const[c,title,unit]of SECT){
  const gs=GROUPS.filter(g=>corp(g)===c).sort((a,b)=>c==="other"?OTHER_ORDER.indexOf(a.id)-OTHER_ORDER.indexOf(b.id):(a.num||0)-(b.num||0));
  const sum=gs.reduce((n,g)=>n+cnt(g),0);
  html+=`<div class="sect"><h2>${title}</h2><p>${fmt(gs.length)} ${unit}, ${fmt(sum)} ${famSel?esc(FAM[famSel][0].toLowerCase())+" ":""}faults</p></div><div class="grid">`;
  for(const g of gs){const n=cnt(g),h=lvl(n),m=hit(g);if(q&&m)nhit++;
   html+=`<button class="cell ${h<0?"z":"h"+h}${c==="other"?" oth":""}${openG===g.id?" on":""}${q&&!m?" miss":""}" data-g="${esc(g.id)}" aria-expanded="${openG===g.id}" aria-label="${esc(nameOf(g))}, ${esc(citeOf(g))}: ${fmt(n)} faults">${c==="other"?"":`<span class="no">${esc(String(g.num))}</span>`}<span class="cn">${esc(nameOf(g))}</span><span class="ct">${n?fmt(n):"None"}</span></button>`}
  html+=`</div>`}
 $("lmatch").textContent=q?(nhit?`${nhit} ${nhit===1?"title matches":"titles match"}.`:"No title matches that. Try a number or a word from its name."):"";
 $("lb").innerHTML=html;
 if(openG&&GBY[openG]){const g=GBY[openG],n=cnt(g),fw=famSel?esc(FAM[famSel][0].toLowerCase())+" ":"",
  // under a family filter, the section and proved counts must be that family's: proved from by_family_basis, sections left out
  pv=famSel?g.by_family_basis?.[famSel]?.proved??0:g.by_basis.proved;
  const d=document.createElement("div");d.className="detail";d.id="detail";d.setAttribute("role","region");d.setAttribute("aria-label",nameOf(g));
  d.innerHTML=`<div class="dh"><div><h3>${esc(nameOf(g))}</h3><p>${esc(dot(citeOf(g)))} ${fmt(n)} ${fw}fault${n===1?"":"s"}${n&&!famSel&&g.units?` in ${fmt(g.units)} section${g.units===1?"":"s"}`:""}${n?`, ${pv===n?(n===1?"proved":"all proved"):pv?`${fmt(pv)} of them proved`:"none of them proved"} in Lean`:""}.${rk[g.id]?` Number ${rk[g.id]} of ${Object.keys(rk).length} by ${fw}faults.`:""}</p></div><button class="dx" aria-label="Close">×</button></div><div id="dbody">${n?"Loading its faults…":"No faults were found here."}</div>`;
  $("lb").appendChild(d);placeDetail();if(n)fillDetail(g)}}
/* Put the open title's details on the row after its tile, wherever the grid wraps. */
function placeDetail(){const d=$("detail"),c=openG&&document.querySelector(`.cell[data-g="${CSS.escape(openG)}"]`);if(!d||!c)return;
 const grid=c.parentElement,cells=[...grid.querySelectorAll(".cell")],i=cells.indexOf(c),cols=Math.max(1,getComputedStyle(grid).gridTemplateColumns.split(" ").length),end=cells[Math.min(cells.length-1,Math.floor(i/cols)*cols+cols-1)];
 if(end.nextSibling!==d)end.after(d)}
new ResizeObserver(()=>placeDetail()).observe($("lb"));
async function fillDetail(g){const el=$("dbody");if(!el)return;
 const kinds=Object.entries(g.by_kind).filter(([k])=>!famSel||S.by_kind[k].family===famSel),kmax=Math.max(...kinds.map(([,n])=>n));
 let fs;try{fs=await faultsOf(g.id)}catch(e){el.textContent="Could not load this title's faults. Reload the page to try again.";return}
 if($("dbody")!==el)return;
 const pick=fs.filter(f=>!famSel||f.family===famSel).sort((a,b)=>(b.family==="logic")-(a.family==="logic")||(b.basis==="proved")-(a.basis==="proved")).slice(0,6);
 el.innerHTML=`<div class="kinds">${kinds.map(([k,n])=>`<div class="krow"><span>${esc(KIND[k]||k)}</span><span class="cite">${fmt(n)}</span><span class="bar"><i style="width:${(n/kmax*100).toFixed(1)}%"></i></span></div>`).join("")}</div>
 <strong style="font-size:15px">${famSel?"Some of its "+FAM[famSel][0].toLowerCase()+" faults":"Some of its faults, logic faults first"}</strong>
 <ul class="flist">${pick.map(f=>`<li><span class="kind ${f.family==="logic"?"logic":""}">${esc(KIND[f.kind]||f.kind)}. ${esc(BASIS[f.basis][0])}</span><span class="cite">${esc(f.citation)}</span>${hd(f.name)?` <span class="fhn">(${rich(hd(f.name))})</span>`:""}: ${esc(f.explanation)}${safeUrl(f.official_url)?` <a href="${esc(f.official_url)}">Official text</a>`:""}</li>`).join("")}</ul>
 <button class="go" data-web="${esc(g.id)}">Show its citations</button>`}
function toggle(id,fromShelf){openG=openG===id?null:id;drawShelf();drawLedger();const d=$("detail");if(openG&&d){const c=document.querySelector(`.cell[data-g="${CSS.escape(id)}"]`);(fromShelf?c:d).scrollIntoView({block:fromShelf?"start":"nearest",behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"})}}
/* Above each example: its family (a button that turns on that filter), its kind and how it was found, from the li's data (checked against faults.csv by check_examples.py). */
for(const li of document.querySelectorAll(".exl li")){const f=li.dataset.fam,k=li.dataset.kind,b=li.dataset.basis;if(!FAM[f])continue;
 const p=document.createElement("p");p.className="ft";p.innerHTML=`<button class="famtag${f==="logic"?" logic":""}" data-f="${esc(f)}" aria-label="${esc(FAM[f][0])} fault: show only ${esc(FAM[f][0].toLowerCase())} faults below">${esc(FAM[f][0])} fault</button>: ${esc(lc(KIND[k]||k))}. ${esc(BASIS[b]?.[0]||"")}.`;li.prepend(p)}
document.querySelector(".exl").addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;
 if(b.classList.contains("famtag")){famSel=b.dataset.f;drawFams();drawShelf();drawLedger();$("fams").scrollIntoView({behavior:still.matches?"auto":"smooth",block:"center"});return}
 const li=b.closest("li");showOnMap(null,{u:li.dataset.map||li.dataset.unit,g:li.dataset.g})});
for(const id of["fams","fams2"])$(id).addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;famSel=b.dataset.f;drawFams();drawShelf();drawLedger()});
$("shelf").addEventListener("click",e=>{const b=e.target.closest(".book");if(b)showOnMap(b.dataset.g)});
$("lb").addEventListener("click",e=>{const w=e.target.closest("[data-web]");if(w){showOnMap(w.dataset.web);return}if(e.target.closest("a"))return;if(e.target.closest(".dx")){const id=openG;toggle(id);const c=document.querySelector(`.cell[data-g="${CSS.escape(id)}"]`);if(c)c.focus();return}const r=e.target.closest(".cell");if(r)toggle(r.dataset.g)});
$("lq").addEventListener("input",drawLedger);

/* ---------- the arcs ---------- */
/* Every part of federal law sits on one baseline in reading order. Each arc joins two parts that cite each other;
   faults hang below the baseline. Clicking an arc shows that arc alone, drawn from the citing side to the cited side. */
const KN={duty:["Duty","duties"],prohibition:["Prohibition","prohibitions"],penalty:["Penalty","penalties"],right:["Right","rights"],permission:["Permission","permissions"],power:["Power","powers"],exemption:["Exemption","exemptions"],definition:["Definition","definitions"],establishment:["Establishment","establishments"],appropriation:["Appropriation","appropriations"],procedure:["Procedure","procedures"],effect:["Effect","effects"],purpose:["Purpose","purposes"],other:["Other rule","other rules"]};
const ORDER={const:0,usc:1,pl:2,pres:3,cfr:4,fr:5,scotus:6};
const UNIT={usc:["section","sections"],cfr:["section","sections"],pl:["section","sections"],const:["part","parts"],pres:["instrument","instruments"],fr:["document","documents"],scotus:["decision","decisions"]};
function nOf(n,g){const s=n===1;switch(g.corpus){case"pl":return`${fmt(n)} ${s?"section":"sections"} of statutes outside the Code`;case"pres":return`${fmt(n)} presidential ${s?"instrument":"instruments"}`;case"fr":return`${fmt(n)} agency guidance ${s?"document":"documents"}`;case"scotus":return`${fmt(n)} Supreme Court ${s?"decision":"decisions"}`;case"const":return`${fmt(n)} ${s?"part":"parts"} of the Constitution`;default:return`${fmt(n)} ${s?"section":"sections"} of ${g.short}`}}
const sideOf=c=>c==="cfr"||c==="fr"?"reg":"law";
const AC={law:"#c49022",reg:"#4e9ff0",mix:"#8fa396"},HI="#f3e7c4",RED="#ff5a5f",FIELD="#13241d";
const isCode=g=>g.corpus==="usc"||g.corpus==="cfr";
const bigName=g=>isCode(g)?g.name:g.label;
const smallName=g=>isCode(g)?g.label:g.name;
const cap=s=>s.charAt(0).toUpperCase()+s.slice(1);
/* a section's official heading: "" when its source gives none, two when two sections in force share its number */
const hd=n=>Array.isArray(n)?n.join("; "):n||"";
const hdLong=n=>Array.isArray(n)?`Two sections in force share this number: ${n.join("; ")}.`:n||"";
const hdLine=(n,c="hn")=>hd(n)?`<span class="${c}">${rich(hd(n))}</span>`:"";
const inText=g=>isCode(g)?g.short:g.corpus==="const"?"the Constitution":g.corpus==="scotus"?"Supreme Court holdings":g.label.charAt(0).toLowerCase()+g.label.slice(1);
const count=(n,c)=>`${fmt(n)} ${n===1?UNIT[c][0]:UNIT[c][1]}`;
const pct=v=>v>=1?"all":v>0.99?"more than 99%":v<0.01?"less than 1%":Math.round(v*100)+"%";
const still=matchMedia("(prefers-reduced-motion: reduce)");
let WG=null,WGBY={},WL=[],TOT=null,pendingG=null,pendingSec=null,webReady=false;
const PAIRS={};
async function pairsOf(g){const k=WGBY[g]?.pairs;if(k==null)return{};if(!PAIRS[k])PAIRS[k]=getJSON(`site-data/web/pairs/${k}.json`).catch(()=>{delete PAIRS[k];return{}});return(await PAIRS[k])[g]||{}}
async function loadWeb(){if(WG)return;const[a,b]=await Promise.all([getJSON("site-data/web/groups.json"),getJSON("site-data/web/glinks.json")]);
 WG=a.filter(g=>g.sections>0).sort((x,y)=>ORDER[x.corpus]-ORDER[y.corpus]||(x.num||0)-(y.num||0));WL=b;
 for(const g of WG){g.faults=GBY[g.id]?.faults||0;WGBY[g.id]=g}}

const AX=$("arcs"),TX=$("axis"),ac=AX.getContext("2d"),tc=TX.getContext("2d");
const PADL=28,PADR=28;
const V={lv:"titles",g:null,nodes:[],arcs:[],by:[],akey:new Map(),fa:[],fby:[],fkey:new Map(),sel:null,hov:null,anim:null,k:1,off:0,data:null,maxF:1,W:0,H:0,y0:0,yF:0,dep:0,top:92,pr:PADR,dpr:1,step:1,ratio:1,ratioD:1};
const X=i=>PADL+V.off+(i+.5)*V.step*V.k;
function ell(r){const xa=X(r.a),rx=(X(r.b)-xa)/2;return[xa+rx,rx,Math.min(V.y0-V.top,rx*V.ratio)]}
/* Faults in one part that point at another hang below the line, from yF, as flatter arcs. */
function ellF(r){const xa=X(r.a),rx=(X(r.b)-xa)/2;return[xa+rx,rx,Math.min(V.dep,rx*V.ratioD)]}
const keyOf=r=>r.a*1e6+r.b;
const twinF=r=>V.fkey.get(keyOf(r))??-1,twinA=r=>V.akey.get(keyOf(r))??-1;
const below=()=>V.lv==="titles"&&V.fa.length>0;
function mkFArcs(E,n){const m=new Map();
 for(const[i,j,c,pr]of E){if(i===j)continue;const a=Math.min(i,j),b=Math.max(i,j),key=a*1e6+b;let r=m.get(key);if(!r){r={a,b,n:0,ab:0,ba:0,pr:0};m.set(key,r)}r.n+=c;r.pr+=pr;if(i===a)r.ab+=c;else r.ba+=c}
 const fa=[...m.values()].sort((x,y)=>x.n-y.n),mx=fa.length?fa[fa.length-1].n:1,fby=Array.from({length:n},()=>[]),fkey=new Map();
 fa.forEach((r,k)=>{r.t=Math.log(r.n+1)/Math.log(mx+1);fby[r.a].push(k);fby[r.b].push(k);fkey.set(keyOf(r),k)});return{fa,fby,fkey}}
function mkArcs(E,n,cls){const m=new Map();
 for(const[i,j,c]of E){if(i===j)continue;const a=Math.min(i,j),b=Math.max(i,j),key=a*1e6+b;let r=m.get(key);if(!r){r={a,b,n:0,ab:0,ba:0};m.set(key,r)}r.n+=c;if(i===a)r.ab+=c;else r.ba+=c}
 const arcs=[...m.values()].sort((x,y)=>x.n-y.n),mx=arcs.length?arcs[arcs.length-1].n:1,by=Array.from({length:n},()=>[]);
 arcs.forEach((r,k)=>{r.t=Math.log(r.n+1)/Math.log(mx+1);r.c=cls(r.a,r.b);by[r.a].push(k);by[r.b].push(k)});return{arcs,by}}
function setTitles(){const ix=new Map(WG.map((g,i)=>[g.id,i])),s=i=>sideOf(WG[i].corpus);
 const E=WL.filter(([a,b])=>ix.has(a)&&ix.has(b)).map(([a,b,c])=>[ix.get(a),ix.get(b),c]);
 Object.assign(V,{lv:"titles",g:null,data:null,nodes:WG,k:1,off:0,sel:null,hov:null,anim:null},mkArcs(E,WG.length,(a,b)=>s(a)===s(b)?s(a):"mix"));
 V.akey=new Map(V.arcs.map((r,k)=>[keyOf(r),k]));
 Object.assign(V,mkFArcs(LINKS.filter(([a,b])=>ix.has(a)&&ix.has(b)).map(([a,b,c,pr])=>[ix.get(a),ix.get(b),c,pr]),WG.length));
 V.maxF=WG.reduce((m,g)=>Math.max(m,g.faults),1)}
async function setSections(g){const d=await getJSON(`site-data/web/g/${encodeURIComponent(g)}.json`);
 d.rows=d.rows.map(r=>Object.fromEntries(d.fields.map((f,i)=>[f,r[i]])));d.index=new Map(d.rows.map((u,i)=>[u.unit,i]));
 const side=sideOf(WGBY[g].corpus);
 Object.assign(V,{lv:"sections",g,data:d,nodes:d.rows,k:1,off:0,sel:null,hov:null,anim:null,fa:[],fby:[],fkey:new Map()},mkArcs(d.edges,d.rows.length,()=>side));
 V.akey=new Map(V.arcs.map((r,k)=>[keyOf(r),k]));
 V.maxF=d.rows.reduce((m,u)=>Math.max(m,u.faults),1)}

function size(){const r=$("stage").getBoundingClientRect();if(!r.width)return;V.W=r.width;V.H=r.height;V.dpr=Math.min(2,window.devicePixelRatio||1);
 for(const c of[AX,TX]){c.width=Math.round(V.W*V.dpr);c.height=Math.round(V.H*V.dpr);c.style.width=V.W+"px";c.style.height=V.H+"px"}
 geom();redraw(true);fitHelp()}
/* The help line sits at the bottom right; where the stage is too narrow for it beside the controls, it is hidden. */
function fitHelp(){const h=$("help");h.style.visibility="";const a=h.getBoundingClientRect(),b=document.querySelector(".dock").getBoundingClientRect();
 if(a.width&&a.left<b.right+16&&a.right>b.left-16&&a.top<b.bottom&&a.bottom>b.top)h.style.visibility="hidden"}
/* Lay the line out in the part of the stage the panel leaves free: to its left on a wide screen, above it on a phone. */
function geom(){const open=$("insp").classList.contains("open");$("stage").classList.toggle("panel",open);const narrow=V.W<=700,span0=V.W-PADL-V.pr;
 const pr=PADR+(open&&!narrow?410:0);if(pr!==V.pr&&span0>0){V.off*=(V.W-PADL-pr)/span0}V.pr=pr;
 // the arcs rise no higher than the band of text above them
 const hw=V.W-(open&&!narrow?410:0);$("shead").classList.toggle("nar",!narrow&&hw<980);$("shead").classList.toggle("tight",!narrow&&hw<660);
 const hb=$("shead").getBoundingClientRect(),sb=$("stage").getBoundingClientRect();
 V.top=Math.max(narrow?96:80,Math.round(hb.bottom-sb.top)+20);
 // under the line: the arcs of faults between parts (all titles), or each section's fault bar (one title open)
 const fl=below();V.dep=fl?Math.round(Math.max(narrow?56:90,Math.min(narrow?110:190,(V.H-V.top)*0.22))):0;
 V.y0=open&&narrow?Math.round(V.H*0.55)-72-(fl?V.dep+22:88):V.H-(fl?106+V.dep:170);V.yF=V.y0+8;
 const span=V.W-PADL-V.pr;V.step=span/Math.max(1,V.nodes.length);V.ratio=2*(V.y0-V.top)/span;V.ratioD=2*V.dep/span;clampPan()}
const maxK=()=>Math.max(1,V.nodes.length/(V.lv==="titles"?12:8));
function clampPan(){const span=V.W-PADL-V.pr;V.k=Math.min(maxK(),Math.max(1,V.k));V.off=Math.min(0,Math.max(span-span*V.k,V.off))}
let raf=0,needA=false;
function redraw(arcs){if(arcs)needA=true;if(!raf)raf=requestAnimationFrame(()=>{raf=0;if(needA){needA=false;drawArcs()}drawTop()})}

function drawArcs(){const c=ac;c.setTransform(V.dpr,0,0,V.dpr,0,0);c.clearRect(0,0,V.W,V.H);
 const B=new Map();let vis=0;
 for(const r of V.arcs){const xa=X(r.a),xb=X(r.b);if(xb<-2||xa>V.W+2||(xa<-2&&xb>V.W+2))continue;const e=xa<-2||xb>V.W+2,q=Math.min(5,Math.floor(r.t*6)),key=r.c+q+(e?"e":"");let L=B.get(key);if(!L){L={c:r.c,q,e,list:[]};B.set(key,L)}L.list.push(r);if(!e)vis++}
 const base=V.lv==="titles"?0:Math.min(.45,10/Math.sqrt(vis||1));
 for(const L of[...B.values()].sort((x,y)=>x.q-y.q)){const t=(L.q+.5)/6;c.strokeStyle=AC[L.c];
  c.globalAlpha=(base?base*(0.5+t):0.05+0.5*t*t)*(L.e?0.2:1);c.lineWidth=V.lv==="titles"?0.6+2.6*t*t:0.6+1.4*t*t;c.beginPath();
  for(const r of L.list){const[cx,rx,ry]=ell(r);if(rx<.25)continue;c.moveTo(cx+rx,V.y0);c.ellipse(cx,V.y0,rx,ry,0,0,Math.PI,true)}c.stroke()}
 if(below()){const F=new Map();
  for(const r of V.fa){const xa=X(r.a),xb=X(r.b);if(xb<-2||xa>V.W+2||(xa<-2&&xb>V.W+2))continue;const e=xa<-2||xb>V.W+2,q=Math.min(5,Math.floor(r.t*6)),key=q+(e?"e":"");let L=F.get(key);if(!L){L={q,e,list:[]};F.set(key,L)}L.list.push(r)}
  c.strokeStyle=RED;
  for(const L of[...F.values()].sort((x,y)=>x.q-y.q)){const t=(L.q+.5)/6;c.globalAlpha=(0.07+0.55*t*t)*(L.e?0.2:1);c.lineWidth=0.6+2.6*t*t;c.beginPath();
   for(const r of L.list){const[cx,rx,ry]=ellF(r);if(rx<.25)continue;c.moveTo(cx+rx,V.yF);c.ellipse(cx,V.yF,rx,ry,0,0,Math.PI,false)}c.stroke()}}
 c.globalAlpha=1}

function endName(i){const u=V.nodes[i];return V.lv==="titles"?u.short:u.label}
function secTick(u){const p=WGBY[V.g].short+" ";return u.label.startsWith(p)?"§ "+u.label.slice(p.length):u.label}
function focusSet(){const s=V.sel;if(!s)return null;if(s.t==="arc"||s.t==="farc"){const r=(s.t==="arc"?V.arcs:V.fa)[s.k];return new Set([r.a,r.b])}const f=new Set([s.i]);for(const k of V.by[s.i]){const r=V.arcs[k];f.add(r.a);f.add(r.b)}for(const k of V.fby[s.i]||[]){const r=V.fa[k];f.add(r.a);f.add(r.b)}return f}
function arcPath(c,r,from,p){const[cx,rx,ry]=ell(r);c.beginPath();if(p>=1){c.moveTo(cx+rx,V.y0);c.ellipse(cx,V.y0,rx,ry,0,0,Math.PI,true)}else if(from==="a")c.ellipse(cx,V.y0,rx,ry,0,Math.PI,Math.PI+Math.PI*p,false);else c.ellipse(cx,V.y0,rx,ry,0,0,-Math.PI*p,true)}
function fPath(c,r,from,p){const[cx,rx,ry]=ellF(r),y=V.yF;c.beginPath();if(p>=1){c.moveTo(cx+rx,y);c.ellipse(cx,y,rx,ry,0,0,Math.PI,false)}else if(from==="a")c.ellipse(cx,y,rx,ry,0,Math.PI,Math.PI-Math.PI*p,true);else c.ellipse(cx,y,rx,ry,0,0,Math.PI*p,false)}
/* how far the chosen arc has been drawn, 0 to 1, while it animates from the citing side */
function grow(S){const a=V.anim;if(!a||a.k!==S.k||a.t!==S.t)return 1;let p=Math.min(1,(performance.now()-a.t0)/550);p=1-Math.pow(1-p,3);if(p<1)redraw(false);else V.anim=null;return p}
function drawTop(){const c=tc,y0=V.y0,n=V.nodes.length,w=V.step*V.k;c.setTransform(V.dpr,0,0,V.dpr,0,0);c.clearRect(0,0,V.W,V.H);if(!n)return;
 const F=focusSet(),dim=i=>F&&!F.has(i);
 if(V.lv==="titles"){for(let i=0;i<n;i++){const x=X(i);c.globalAlpha=dim(i)?.35:1;c.fillStyle=AC[sideOf(V.nodes[i].corpus)];c.fillRect(x-w/2+.5,y0+2,Math.max(1,w-1),4)}}
 else{c.globalAlpha=.9;c.fillStyle=AC[sideOf(WGBY[V.g].corpus)];const xa=Math.max(0,X(0)-w/2),xb=Math.min(V.W,X(n-1)+w/2);c.fillRect(xa,y0+2,xb-xa,4)}
 // with one title open, each section's faults hang below it as a bar; with all titles, the arcs of faults between parts hang there instead
 if(!below()){c.fillStyle=RED;const bw=Math.max(1,w*.6);
  for(let i=0;i<n;i++){const f=V.nodes[i].faults;if(!f)continue;const x=X(i);if(x<-w||x>V.W+w)continue;c.globalAlpha=dim(i)?.22:.9;c.fillRect(x-bw/2,y0+10,bw,Math.max(1.5,60*f/V.maxF))}}
 const ly=below()?V.yF+V.dep+24:y0+88;
 c.globalAlpha=1;c.font='13px "Public Sans",system-ui,sans-serif';c.fillStyle="#9fb0a6";c.textAlign="center";
 if(V.lv==="titles"){let last=-1e9;for(const[cp,t]of[["usc","U.S. Code"],["cfr","Code of Federal Regulations"]]){const ix=V.nodes.map((g,i)=>g.corpus===cp?i:-1).filter(i=>i>=0);if(ix.length){const w2=c.measureText(t).width/2,lo=Math.max(X(ix[0]),PADL+w2),hi=Math.min(X(ix[ix.length-1]),V.W-V.pr-w2),x=(lo+hi)/2;if(lo<=hi&&x-w2>last+18){c.fillText(t,x,ly);last=x+w2}}}}
 else{c.font='12px "Public Sans",system-ui,sans-serif';const m=Math.max(1,Math.ceil(96/w));let i=Math.max(0,Math.floor((-PADL-V.off)/w));i-=i%m;let last=-1e9;for(;i<n;i+=m){const x=X(i);if(x>V.W+40)break;if(x<-40)continue;const t=secTick(V.nodes[i]),w2=c.measureText(t).width/2;if(x-w2<Math.max(last+14,4)||x+w2>V.W-V.pr+PADR-4)continue;c.fillText(t,x,ly);last=x+w2}}
 const S=V.sel,H=V.hov;
 const line=(r,col,lw,al,from,p)=>{c.strokeStyle=col;c.lineWidth=lw;c.globalAlpha=al;arcPath(c,r,from,p??1);c.stroke()};
 const fline=(r,col,lw,al,from,p)=>{c.strokeStyle=col;c.lineWidth=lw;c.globalAlpha=al;fPath(c,r,from,p??1);c.stroke()};
 if(S?.t==="node"){for(const k of V.by[S.i]){const r=V.arcs[k];line(r,AC[r.c],0.9+2.6*r.t,0.4+0.6*r.t)}for(const k of V.fby[S.i]||[]){const r=V.fa[k];fline(r,RED,0.9+2.6*r.t,0.45+0.55*r.t)}}
 if(H?.t==="node"&&!S){for(const k of V.by[H.i]){const r=V.arcs[k];line(r,HI,0.6+2*r.t,0.3+0.6*r.t)}for(const k of V.fby[H.i]||[]){const r=V.fa[k];fline(r,HI,0.6+2*r.t,0.3+0.6*r.t)}}
 if(H?.t==="arc")line(V.arcs[H.k],HI,2.2,.95);
 if(H?.t==="farc")fline(V.fa[H.k],HI,2.2,.95);
 // a chosen pair shows both halves: its citations above the line and its faults below, the chosen one drawn from the citing side
 if(S?.t==="arc"){const r=V.arcs[S.k],f=twinF(r);if(f>=0){const q=V.fa[f];fline(q,RED,1.4+2*q.t,.85)}line(r,AC[r.c],3.5,1,r.ab>=r.ba?"a":"b",grow(S))}
 if(S?.t==="farc"){const r=V.fa[S.k],u=twinA(r);if(u>=0){const q=V.arcs[u];line(q,AC[q.c],1.4+2*q.t,.7)}fline(r,RED,3.5,1,r.ab>=r.ba?"a":"b",grow(S))}
 c.globalAlpha=1;const marks=[];if(S?.t==="arc"||S?.t==="farc"){const r=(S.t==="arc"?V.arcs:V.fa)[S.k];marks.push(r.a,r.b)}else if(S?.t==="node")marks.push(S.i);if(H?.t==="node"&&!marks.includes(H.i))marks.push(H.i);
 const placed=[];for(const i of marks)tag(c,i,placed)}
function tag(c,i,placed){const x=X(i),t=endName(i);c.font='15px "Libre Caslon Text",Georgia,serif';const w=c.measureText(t).width,tx=Math.min(V.W-V.pr-w/2,Math.max(PADL+w/2,x));
 let lv=0;while(placed.some(p=>p.lv===lv&&tx-w/2<p.b+10&&tx+w/2>p.a-10))lv++;placed.push({a:tx-w/2,b:tx+w/2,lv});const y=V.y0-14-lv*22;
 c.textAlign="center";c.lineJoin="round";c.lineWidth=5;c.strokeStyle=FIELD;c.strokeText(t,tx,y);c.fillStyle=HI;c.fillText(t,tx,y);
 c.beginPath();c.arc(x,V.y0+4,4.5,0,Math.PI*2);c.fillStyle=HI;c.fill();c.lineWidth=2;c.strokeStyle=FIELD;c.stroke()}

function nodeAt(x){const i=Math.floor((x-PADL-V.off)/(V.step*V.k));return i>=0&&i<V.nodes.length?i:-1}
function arcAt(x,y){if(y>V.y0+3)return-1;const s=V.sel,cand=s?.t==="node"?V.by[s.i]:s?.t==="arc"?[s.k]:null;let best=-1,bs=1e9;
 const test=k=>{const r=V.arcs[k],xa=X(r.a),xb=X(r.b);if(x<xa-8||x>xb+8||(!cand&&(xa<-2||xb>V.W+2)))return;const[cx,rx,ry]=ell(r);if(rx<.5||ry<.5)return;const dx=x-cx,dy=y-V.y0;
  const f=dx*dx/(rx*rx)+dy*dy/(ry*ry)-1,g=2*Math.sqrt(dx*dx/(rx**4)+dy*dy/(ry**4)),d=Math.abs(f)/(g||1);if(d>7)return;const sc=d-2*r.t;if(sc<bs){bs=sc;best=k}};
 if(cand)for(const k of cand)test(k);else for(let k=0;k<V.arcs.length;k++)test(k);return best}
function farcAt(x,y){if(!below()||y<V.yF+3)return-1;const s=V.sel,tw=s?.t==="arc"?twinF(V.arcs[s.k]):-1,cand=s?.t==="node"?V.fby[s.i]:s?.t==="farc"?[s.k]:s?.t==="arc"?(tw>=0?[tw]:[]):null;let best=-1,bs=1e9;
 const test=k=>{const r=V.fa[k],xa=X(r.a),xb=X(r.b);if(x<xa-8||x>xb+8||(!cand&&(xa<-2||xb>V.W+2)))return;const[cx,rx,ry]=ellF(r);if(rx<.5||ry<.5)return;const dx=x-cx,dy=y-V.yF;
  const f=dx*dx/(rx*rx)+dy*dy/(ry*ry)-1,g=2*Math.sqrt(dx*dx/(rx**4)+dy*dy/(ry**4)),d=Math.abs(f)/(g||1);if(d>7)return;const sc=d-2*r.t;if(sc<bs){bs=sc;best=k}};
 if(cand)for(const k of cand)test(k);else for(let k=0;k<V.fa.length;k++)test(k);return best}
const inZone=y=>y>=V.y0-6&&y<=(below()?V.yF+8:V.y0+80);
function pt(e){const b=TX.getBoundingClientRect();return{x:e.clientX-b.left,y:e.clientY-b.top,cx:e.clientX,cy:e.clientY}}
function tipFor(h){if(h.t==="arc"){const r=V.arcs[h.k];return`<b>${esc(endName(r.a))} and ${esc(endName(r.b))}</b><span>${fmt(r.n)} citation${r.n===1?"":"s"}. Click to see this line alone.</span>`}
 if(h.t==="farc"){const r=V.fa[h.k];return`<b>${esc(endName(r.a))} and ${esc(endName(r.b))}</b><span>${esc(fdir(r,endName))} Click to see this line alone.</span>`}
 const u=V.nodes[h.i];if(V.lv==="titles")return`<b>${esc(bigName(u))}</b><span>${esc(u.short)}. ${count(u.sections,u.corpus)}, ${fmt(u.faults)} fault${u.faults===1?"":"s"}.</span>`;
 return`<b>${esc(u.label)}</b>${hdLine(u.name)}<span>${u.rules?fmt(u.rules)+" rule"+(u.rules===1?"":"s")+" read":"No rules read"}${u.faults?`, ${fmt(u.faults)} fault${u.faults===1?"":"s"}`:""}.</span>`}
function hover(p){let h=null;if(inZone(p.y)){const i=nodeAt(p.x);if(i>=0)h={t:"node",i}}if(!h){const k=arcAt(p.x,p.y);if(k>=0&&!(V.sel?.t==="arc"&&V.sel.k===k))h={t:"arc",k}}
 if(!h){const k=farcAt(p.x,p.y);if(k>=0&&!(V.sel?.t==="farc"&&V.sel.k===k))h={t:"farc",k}}
 if(h?.t!==V.hov?.t||h?.i!==V.hov?.i||h?.k!==V.hov?.k){V.hov=h;redraw(false)}
 TX.style.cursor=h||(V.sel?.t==="arc"&&arcAt(p.x,p.y)>=0)||(V.sel?.t==="farc"&&farcAt(p.x,p.y)>=0)?"pointer":V.k>1?"grab":"";setTip(h?tipFor(h):"",p.cx,p.cy)}
function click(p){if(inZone(p.y)){const i=nodeAt(p.x);if(i>=0){selectNode(i);return}}const k=arcAt(p.x,p.y);if(k>=0){if(!(V.sel?.t==="arc"&&V.sel.k===k))selectArc(k);return}
 const f=farcAt(p.x,p.y);if(f>=0){if(!(V.sel?.t==="farc"&&V.sel.k===f))selectFArc(f);return}clearSel()}
let drag=null;
TX.addEventListener("pointerdown",e=>{drag={x:e.clientX,off:V.off,moved:false,id:e.pointerId}});
TX.addEventListener("pointermove",e=>{if(drag&&e.buttons){if(Math.abs(e.clientX-drag.x)>5){if(!drag.moved){drag.moved=true;try{TX.setPointerCapture(drag.id)}catch(_){}}}if(drag.moved&&V.k>1){V.hov=null;V.off=drag.off+(e.clientX-drag.x);clampPan();setTip("");redraw(true)}return}hover(pt(e))});
TX.addEventListener("pointerup",e=>{const d=drag;drag=null;if(d&&!d.moved)click(pt(e))});
TX.addEventListener("pointercancel",()=>{drag=null});
TX.addEventListener("pointerleave",()=>{if(!drag&&V.hov){V.hov=null;redraw(false)}setTip("")});
TX.addEventListener("wheel",e=>{if(e.ctrlKey||e.metaKey){e.preventDefault();zoomAt(pt(e).x,Math.exp(-e.deltaY*0.0018));return}
 if(Math.abs(e.deltaX)>Math.abs(e.deltaY)&&V.k>1){e.preventDefault();V.off-=e.deltaX;clampPan();redraw(true)}},{passive:false});
TX.addEventListener("keydown",e=>{const n=V.nodes.length;if(e.key==="Escape"){clearSel();return}
 if(e.key==="ArrowRight"||e.key==="ArrowLeft"){e.preventDefault();const cur=V.sel?.t==="node"?V.sel.i:V.sel?.t==="arc"?V.arcs[V.sel.k].a:V.sel?.t==="farc"?V.fa[V.sel.k].a:-1;const i=Math.max(0,Math.min(n-1,cur<0?0:cur+(e.key==="ArrowRight"?1:-1)));reveal(i);selectNode(i)}
 if(e.key==="+"||e.key==="=")zoomAt(V.W/2,1.6);if(e.key==="-")zoomAt(V.W/2,1/1.6)});
function zoomAt(x,f){V.hov=null;const k0=V.k;V.k=Math.min(maxK(),Math.max(1,V.k*f));V.off=x-PADL-(x-PADL-V.off)*(V.k/k0);clampPan();setTip("");redraw(true)}
function reveal(i){if(V.step*V.k<5){const k0=V.k;V.k=Math.min(maxK(),5/V.step);V.off=V.off*(V.k/k0)}clampPan();const mid=PADL+(V.W-PADL-V.pr)/2,x=X(i);if(x<PADL+60||x>V.W-V.pr-60){V.off+=mid-x;clampPan()}redraw(true)}

let tok=0;
function setSel(s){V.sel=s;V.hov=null;AX.style.opacity=s?.08:1;setTip("");redraw(false)}
function clearSel(){V.anim=null;setSel(null);closeInsp()}
function selectArc(k){V.anim=still.matches?null:{t:"arc",k,t0:performance.now()};setSel({t:"arc",k});const t=++tok;V.lv==="titles"?pairTitles(V.arcs[k],t,"cites"):pairSections(V.arcs[k],t);fitArc(V.arcs[k])}
function selectFArc(k){if(!V.fa[k])return;V.anim=still.matches?null:{t:"farc",k,t0:performance.now()};setSel({t:"farc",k});pairTitles(V.fa[k],++tok,"faults");fitArc(V.fa[k])}
/* Zoom out if needed so both ends of the chosen arc sit in the free part of the stage, then center it. */
function fitArc(r){const span=V.W-PADL-V.pr,need=(r.b-r.a+1)*V.step;if(need*V.k>span-60)V.k=Math.max(1,(span-60)/need);clampPan();V.off+=PADL+span/2-(X(r.a)+X(r.b))/2;clampPan();redraw(true)}
function selectNode(i){if(!(i>=0&&i<V.nodes.length))return;V.anim=null;setSel({t:"node",i});const t=++tok;V.lv==="titles"?inspectTitle(i):inspectSection(i,t)}
function openInsp(html){const b=$("insp-body");b.innerHTML=html;const was=$("insp").classList.contains("open");$("insp").classList.add("open");$("insp").scrollTop=0;if(!was){geom();redraw(true)}
 b.querySelectorAll("[data-go]").forEach(x=>x.onclick=()=>goTo(x.dataset.go,x.dataset.gg));
 b.querySelectorAll("[data-open]").forEach(x=>x.onclick=()=>openTitle(x.dataset.open));
 b.querySelectorAll("[data-pick]").forEach(x=>x.onclick=()=>selectArc(+x.dataset.pick));
 b.querySelectorAll("[data-pickf]").forEach(x=>x.onclick=()=>selectFArc(+x.dataset.pickf));
 b.querySelectorAll("[data-node]").forEach(x=>x.onclick=()=>selectNode(+x.dataset.node));
 b.querySelectorAll("[data-more]").forEach(x=>x.onclick=()=>{const t=$(x.dataset.more);t.hidden=false;x.remove()});
 b.querySelectorAll("[data-faults]").forEach(x=>x.onclick=()=>readFaults(x.dataset.faults))}
function closeInsp(){if(!$("insp").classList.contains("open"))return;$("insp").classList.remove("open");geom();redraw(true)}
$("insp-x").onclick=clearSel;
const dot=s=>/[.?!]$/.test(s)?s:s+".";
function dirLine(pn,qn,pq,qp,n){if(!qp)return dot(n===1?`It runs from ${pn} to ${qn}`:`All of them run from ${pn} to ${qn}`);return`${fmt(pq)} ${pq===1?"runs":"run"} from ${pn} to ${qn}, and ${fmt(qp)} the other way.`}
function faultLine(rec,from,to){const n=rec.fn,k=rec.fk[0];return`<p>${esc(dot(`${fmt(n)} fault${n===1?"":"s"} in ${inText(from)} ${n===1?"points":"point"} at ${inText(to)}`))}${n>1?` The most common: ${esc((KIND[k[0]]||k[0]).toLowerCase())} (${fmt(k[1])}).`:""}</p>`}

/* which way the faults between two parts point */
function fdir(r,name){const[pi,qi,pq,qp]=r.ab>=r.ba?[r.a,r.b,r.ab,r.ba]:[r.b,r.a,r.ba,r.ab];return dot(`${fmt(pq)} fault${pq===1?"":"s"} in ${name(pi)} ${pq===1?"points":"point"} at ${name(qi)}${qp?`, and ${fmt(qp)} the other way`:""}`)}
const provedLine=r=>r.pr===r.n?(r.n===1?"It was proved in Lean.":"All of them were proved in Lean."):r.pr?`${fmt(r.pr)} of them were proved in Lean.`:(r.n===1?"It was not proved in Lean.":"None of them were proved in Lean.");
function kindBars(recs){const m=new Map();for(const x of recs)for(const[k,n]of x.fk||[])m.set(k,(m.get(k)||0)+n);const l=[...m].sort((x,y)=>y[1]-x[1]),mx=l.length?l[0][1]:1;
 return`<div class="kinds pk">${l.map(([k,n])=>`<div class="krow"><span>${esc(KIND[k]||k)}</span><span class="cite">${fmt(n)}</span><span class="bar"><i style="width:${(n/mx*100).toFixed(1)}%"></i></span></div>`).join("")}</div>`}
/* A pair of parts, chosen by its arc of citations above the line ("cites") or its arc of faults below it ("faults"). */
async function pairTitles(r,t,lead){const fl=lead==="faults",ua=fl?V.arcs[twinA(r)]:r,fa=fl?r:V.fa[twinF(r)];
 const[pi,qi,pq,qp]=r.ab>=r.ba?[r.a,r.b,r.ab,r.ba]:[r.b,r.a,r.ba,r.ab],P=V.nodes[pi],Q=V.nodes[qi];
 const ends=`<ul class="ends">${[P,Q].map(g=>`<li><span class="nmx">${esc(bigName(g))}</span><span class="ctx">${esc(smallName(g))}</span></li>`).join("")}</ul>`;
 const head=ends+(fl?`<p class="tally fl"><b>${fmt(r.n)}</b><span>fault${r.n===1?"":"s"} between them</span></p><p>${esc(fdir(r,i=>inText(V.nodes[i])))} ${esc(provedLine(r))}</p>`
  :`<p class="tally"><b>${fmt(r.n)}</b><span>citation${r.n===1?"":"s"} between them</span></p><p>${esc(dirLine(inText(P),inText(Q),pq,qp,r.n))}</p>`);
 openInsp(head);const[pp,qq]=await Promise.all([pairsOf(P.id),pairsOf(Q.id)]);if(t!==tok)return;
 const a=pp[Q.id]||{},b=qq[P.id]||{},big=(a.fn||0)>=(b.fn||0)?a:b;let h=head;
 if(fl){h+=kindBars([a,b])+(big.fx?.length?faultHtml(big.fx[0]):"");
  if(ua)h+=`<h3>Citations between them</h3><p>${esc(dot(`Lexifina's build reads ${fmt(ua.n)} citation${ua.n===1?"":"s"} between ${inText(P)} and ${inText(Q)}`))}</p><button class="more" data-pick="${twinA(r)}">Read about those citations</button>`}
 else{
  if(a.n)h+=`<p>${esc(dot(`${cap(nOf(a.ns,P))} ${a.ns===1?"cites":"cite"} ${nOf(a.nt,Q)}`))} That is ${pct(a.n/P.refs_out)} of all the citations from ${esc(inText(P))} to the rest of federal law.</p>`;
  if(a.to?.length)h+=`<h3>Named most in ${esc(inText(Q))}</h3><ul>${a.to.map(([lab,n,u,nm])=>`<li class="lk"><button data-go="${esc(u)}" data-gg="${esc(Q.id)}"><span class="lt"><span class="cite">${esc(lab)}</span>${hdLine(nm)}</span><span class="c">${fmt(n)}</span></button></li>`).join("")}</ul>`;
  if(a.fn||b.fn)h+=`<h3>Faults between them</h3>${a.fn?faultLine(a,P,Q):""}${b.fn?faultLine(b,Q,P):""}${big.fx?.length?faultHtml(big.fx[0]):""}${fa?`<button class="more" data-pickf="${twinF(r)}">Read about these faults</button>`:""}`}
 h+=`<div class="acts"><button class="more" data-open="${esc(P.id)}">Open ${esc(P.short)}</button><button class="more" data-open="${esc(Q.id)}">Open ${esc(Q.short)}</button></div>`;
 openInsp(h)}
function inspectTitle(i){const g=V.nodes[i],ks=[...V.by[i]].sort((x,y)=>V.arcs[y].n-V.arcs[x].n);
 const fo=(V.fby[i]||[]).map(k=>{const r=V.fa[k];return{k,o:r.a===i?r.b:r.a,n:r.a===i?r.ab:r.ba}}).filter(x=>x.n).sort((x,y)=>y.n-x.n);
 openInsp(`<h2>${esc(bigName(g))}</h2><p class="sub2">${esc(smallName(g))}</p>
 <dl style="grid-template-columns:repeat(2,minmax(0,1fr))"><div><dt>${esc(cap(UNIT[g.corpus][1]))}</dt><dd>${fmt(g.sections)}</dd></div><div><dt>Faults found</dt><dd>${fmt(g.faults)}</dd></div></dl>
 ${ks.length?`<p>Citations tie it to ${fmt(ks.length)} other part${ks.length===1?"":"s"} of federal law.</p><h3>Tied most closely to</h3><ul>${ks.slice(0,5).map(k=>{const r=V.arcs[k],o=V.nodes[r.a===i?r.b:r.a];return`<li class="lk"><button data-pick="${k}"><span>${esc(bigName(o))}</span><span class="c">${fmt(r.n)}</span></button></li>`}).join("")}</ul><p class="note2">Citations in both directions. Pick one to see that line alone.</p>`:`<p>No citations tie it to other parts of federal law in Lexifina's build.</p>`}
 ${fo.length?`<h3>Its faults point most at</h3><ul>${fo.slice(0,3).map(x=>`<li class="lk"><button data-pickf="${x.k}"><span>${esc(bigName(V.nodes[x.o]))}</span><span class="c">${fmt(x.n)}</span></button></li>`).join("")}</ul><p class="note2">Faults in ${esc(inText(g))} that name a provision in another part. Pick one to see that line alone.</p>`:""}
 <div class="acts"><button class="act" data-open="${esc(g.id)}">Open its ${count(g.sections,g.corpus)}</button>${g.faults?`<button class="more" data-faults="${esc(g.id)}">Read its faults</button>`:""}</div>`)}

/* sections */
const rcache={};async function rulesOf(g,chunk){const k=g+"/"+chunk;if(!rcache[k])rcache[k]=await getJSON(`site-data/web/rules/${encodeURIComponent(g)}/${chunk}.json`);return rcache[k]}
function ruleHtml(r){const[k,who,what,cond,exc,when,amt,scope,path]=r;const bits=[];if(cond&&cond.length)bits.push("If "+cond.join("; "));if(exc&&exc.length)bits.push("Unless "+exc.join("; "));if(when)bits.push("When: "+when);if(amt)bits.push("Amount: "+amt);if(scope)bits.push("Applies to: "+scope);
 return`<div class="rule"><span class="k">${esc(KN[k]?.[0]||k)}${path?`, in (${esc(path.split("/").join(")("))})`:""}</span>${who?`<span class="who">${esc(who.charAt(0).toUpperCase()+who.slice(1))}:</span> `:""}${esc(what)}${bits.length?`<span class="cx">${esc(bits.join(". "))}</span>`:""}</div>`}
function officialUrl(u){const s=u.split("/").map(encodeURIComponent);let r="";if(s[2]==="cfr"&&s[4]&&s[4][0]==="s")r=`https://www.ecfr.gov/current/title-${s[3].slice(1)}/section-${s[4].slice(1)}`;else if(s[2]==="usc"&&s[4])r=`https://www.govinfo.gov/link/uscode/${s[3].slice(1)}/${s[4].slice(1)}?type=usc&year=mostrecent&link-type=html`;else if(s[2]==="pl")r=`https://www.govinfo.gov/link/plaw/${s[3]}/public/${s[4]}?link-type=html`;else if(s[2]==="fr"||(s[2]==="pres"&&["det","memo","notice"].includes(s[3])))r=`https://www.federalregister.gov/d/${s[4]}`;else{const m=s[2]==="const"&&/^(amdt|art)(\d+)$/.exec(s[3]);if(m)r=`https://constitution.congress.gov/browse/${m[1]==="amdt"?"amendment":"article"}-${m[2]}/`}return safeUrl(r)}
async function rulesFor(u){if(u.chunk<0)return null;try{return(await rulesOf(V.g,u.chunk))[u.unit]||null}catch(e){return null}}
async function inspectSection(i,t){const u=V.data.rows[i],g=WGBY[V.g],url=officialUrl(u.unit);
 const top=`<h2 class="cite">${esc(u.label)}</h2>${u.name?`<p class="hd">${rich(hdLong(u.name))}</p>`:""}<p class="sub2">${esc(bigName(g))}</p>`;
 openInsp(top);
 const rr=await rulesFor(u);const fs=u.faults?(await faultsOf(V.g)).filter(f=>f.unit===u.unit).sort((a,b)=>(b.family==="logic")-(a.family==="logic")):[];if(t!==tok)return;
 let rh;if(rr){const shown=rr.top.length,rest=u.rules-shown,kl=Object.entries(rr.kinds).map(([k,c])=>`${fmt(c)} ${c===1?KN[k][0].toLowerCase():KN[k][1]}`),kt=kl.length>1?kl.slice(0,-1).join(", ")+" and "+kl[kl.length-1]:kl[0];
  rh=`<h3>What it says</h3>${rr.top.map(ruleHtml).join("")}${rest>0?`<p class="note2">Showing ${fmt(shown)} of its ${fmt(u.rules)} rules: ${kt}.</p>`:""}<p class="note2">Rules as Lexifina's build reads them, not proved. ${url?`<a href="${esc(url)}">Read the official text</a>.`:""}</p>`}
 else rh=`<p class="note2">No rules were read for this section.${url?` <a href="${esc(url)}">Read the official text</a>.`:""}</p>`;
 const ks=V.by[i].map(k=>{const r=V.arcs[k],o=r.a===i?r.b:r.a;return{k,o,out:r.a===i?r.ab:r.ba,inn:r.a===i?r.ba:r.ab}});
 const outs=ks.filter(x=>x.out).sort((x,y)=>y.out-x.out),ins=ks.filter(x=>x.inn).sort((x,y)=>y.inn-x.inn);
 const lk=(l,f)=>l.slice(0,5).map(x=>`<li class="lk"><button data-pick="${x.k}"><span class="lt"><span class="cite">${esc(V.data.rows[x.o].label)}</span>${hdLine(V.data.rows[x.o].name)}</span><span class="c">${fmt(x[f])}</span></button></li>`).join("");
 const fh=fs.length?`<h3>${fmt(fs.length)} fault${fs.length===1?"":"s"} found here</h3>${faultHtml(fs[0],true)}${fs.length>1?`<div id="morefaults" hidden>${fs.slice(1,30).map(f=>faultHtml(f,true)).join("")}${fs.length>30?`<p class="meta">And ${fmt(fs.length-30)} more.</p>`:""}</div><button class="more" data-more="morefaults">Show the other ${fmt(fs.length-1)}</button>`:""}`:"";
 const ch=outs.length?`<h3>Cites most, in this title</h3><ul>${lk(outs,"out")}</ul>`:"";const cb=ins.length?`<h3>Cited most by, in this title</h3><ul>${lk(ins,"inn")}</ul>`:"";
 const other=u.cites>outs.length||u.cited_by>ins.length?`<p class="note2">Across all of federal law, ${fmt(u.cited_by)} ${u.cited_by===1?"section or document cites":"sections or documents cite"} it, and it cites ${u.cites?fmt(u.cites):"none"}.</p>`:"";
 openInsp(`${top}${rh}${fh}${ch}${cb}${other}`)}
async function pairSections(r,t){const R=V.data.rows,[pi,qi,pq,qp]=r.ab>=r.ba?[r.a,r.b,r.ab,r.ba]:[r.b,r.a,r.ba,r.ab],P=R[pi],Q=R[qi];
 const head=`<ul class="ends">${[P,Q].map(u=>`<li><span class="nmx">${esc(u.label)}</span>${hdLine(u.name,"ctx")}</li>`).join("")}</ul><p class="tally"><b>${fmt(r.n)}</b><span>citation${r.n===1?"":"s"} between them</span></p><p>${esc(dirLine(P.label,Q.label,pq,qp,r.n))}</p>`;
 openInsp(head);const[rp,rq]=await Promise.all([rulesFor(P),rulesFor(Q)]);
 const fs=P.faults||Q.faults?(await faultsOf(V.g)).filter(f=>(f.unit===P.unit&&f.target_unit===Q.unit)||(f.unit===Q.unit&&f.target_unit===P.unit)):[];if(t!==tok)return;
 const says=(u,rr,ix)=>{const url=officialUrl(u.unit);return`<h3>What ${esc(u.label)} says</h3>${rr&&rr.top.length?ruleHtml(rr.top[0])+(u.rules>1?`<p class="note2">The first of its ${fmt(u.rules)} rules as Lexifina's build reads them.</p>`:""):`<p class="note2">No rules were read for this section.</p>`}<p class="note2">${url?`<a href="${esc(url)}">Read the official text</a>. `:""}<button class="linkish" data-node="${ix}">See all its citations</button></p>`};
 openInsp(head+(fs.length?`<h3>Faults on this citation</h3>${fs.slice(0,3).map(f=>faultHtml(f)).join("")}`:"")+says(P,rp,pi)+says(Q,rq,qi))}
function faultHtml(f,here){return`<div class="fault ${f.family==="logic"?"logic":""}"><p class="meta">${esc(FAM[f.family][0])}: ${esc(KIND[f.kind]||f.kind)}${f.severity?`, severity ${esc(f.severity)}`:""}</p><p><span class="cite">${esc(f.citation)}</span>${!here&&hd(f.name)?`<span class="fhn blk">${rich(hd(f.name))}</span>`:""}</p><p>${esc(f.explanation)}</p>${f.words?`<p class="q">“${esc(f.words.length>260?f.words.slice(0,257)+"…":f.words)}”</p>`:""}${f.target_citation?`<p class="meta">Names ${f.target_unit&&f.target_group&&WGBY[f.target_group]?`<button class="linkish" data-go="${esc(f.target_unit)}" data-gg="${esc(f.target_group)}">${esc(f.target_citation)}</button>`:esc(f.target_citation)}</p>`:""}<p class="meta">${esc(BASIS[f.basis][0])}${srcText(f.source)?`: ${esc(srcText(f.source))}`:""}.${f.in_force?"":" The provision is not in force in Lexifina's build."}</p>${f.screen_note?`<p class="meta">Lexifina's screen of the text found reason for doubt: ${esc(f.screen_note)}</p>`:""}${safeUrl(f.official_url)?`<p class="meta"><a href="${esc(f.official_url)}">Read the official text</a></p>`:""}</div>`}

/* moving between levels */
function busy(t){$("busy").hidden=!t;$("busy").textContent=t||""}
function setTip(html,x,y){const t=$("tip");if(!html){t.hidden=true;return}t.innerHTML=html;t.hidden=false;const r=$("stage").getBoundingClientRect();t.style.left=Math.max(8,Math.min(x-r.left+14,r.width-t.offsetWidth-8))+"px";t.style.top=Math.max(8,Math.min(y-r.top+14,r.height-t.offsetHeight-8))+"px"}
function setChrome(){const g=V.g&&WGBY[V.g];$("b-titles").setAttribute("aria-pressed",V.lv==="titles");
 $("where").innerHTML=g?`${esc(bigName(g))}<small>${esc(dot(smallName(g)))} ${esc(cap(count(g.sections,g.corpus)))} in force, in order from left to right.</small>`
  :`How federal law cites itself<small>All ${fmt(WG.length)} parts in reading order, from the Constitution on the left to the Supreme Court on the right.</small>`;
 $("where").classList.toggle("top",!g);
 $("key").innerHTML=V.lv==="titles"?`<span class="kd"><span class="ln" style="background:${AC.law}"></span>Among statutes and other law</span><span class="kd"><span class="ln" style="background:${AC.reg}"></span>Among regulations and agency guidance</span><span class="kd"><span class="ln" style="background:${AC.mix}"></span>Between the two</span><span class="km"><span class="ln" style="background:${AC.mix}"></span>Citations</span><span class="kr"><span class="ln" style="background:${RED}"></span>Below the line: faults in one part that point at another</span><p class="kd">Thicker lines carry more.</p>`
  :`<span><span class="ln" style="background:${AC[sideOf(g.corpus)]}"></span>Citations between its ${esc(UNIT[g.corpus][1])}</span><span><span class="fb"></span>Faults found, under each one</span>`;
 $("help").textContent=V.lv==="titles"?"Click a line to see it alone, or a title to see all of its lines. Pinch, or scroll with Ctrl or ⌘ held, to zoom.":"Pinch, or scroll with Ctrl or ⌘ held, to zoom along the title, and drag to move. Click a line or a section.";
 if(V.W){geom();redraw(true);fitHelp()}}
async function openTitle(g){if(!WGBY[g])return;clearSel();busy("Loading the sections…");try{await setSections(g)}catch(e){busy("Could not load this title. Reload the page to try again.");return}busy("");size();setChrome()}
function showTitles(){clearSel();setTitles();size();setChrome()}
async function goTo(id,gid,label){if(!gid&&WGBY[id]){if(V.lv!=="titles")showTitles();const i=V.nodes.indexOf(WGBY[id]);if(i>=0){reveal(i);selectNode(i)}return}
 const g=gid||(await units()).find(u=>u.u===id)?.g;if(!g||!WGBY[g])return;
 if(V.lv!=="sections"||V.g!==g)await openTitle(g);if(V.g!==g)return;
 const i=V.data.index.get(id);if(i===undefined){clearSel();openInsp(`<h2 class="cite">${esc(label||id)}</h2><p class="sub2">This section is not in force in Lexifina's build, or has no number by that name.</p>`);return}
 reveal(i);selectNode(i)}
$("b-titles").onclick=()=>{if(V.lv!=="titles")showTitles()};
$("b-in").onclick=()=>zoomAt(V.W/2,1.6);$("b-out").onclick=()=>zoomAt(V.W/2,1/1.6);
$("b-reset").onclick=()=>{clearSel();V.k=1;V.off=0;clampPan();redraw(true)};
const norm=s=>s.toLowerCase().replace(/§/g,"").replace(/\bc\.?f\.?r\b\.?/g,"cfr").replace(/\bu\.?s\.?c\b\.?/g,"usc").replace(/[^a-z0-9.\-() ]/g," ").replace(/\s+/g," ").trim();
let qTimer;
$("wq").addEventListener("input",()=>{clearTimeout(qTimer);qTimer=setTimeout(search,140)});
$("wq").addEventListener("keydown",e=>{if(e.key==="Escape"){$("wres").hidden=true}if(e.key==="Enter"){const b=$("wres").querySelector("button");if(b)b.click()}});
async function search(){const raw=$("wq").value,q=norm(raw),R=$("wres");if(q.length<2){R.hidden=true;return}
 const out=[];const m=/^(\d+)\s*(usc|cfr)\s*(?:part\s*)?([0-9][\w.\-()]*)?$/.exec(q);
 if(m){const g=`${m[2]}-${m[1]}`;if(WGBY[g]){if(m[3]){const s=m[3].replace(/\(.*$/,""),unit=`/us/${m[2]}/t${m[1]}/s${s}`;out.push({id:unit,g,label:`${m[1]} ${m[2]==="usc"?"U.S.C.":"CFR"} ${s}`,meta:"Go to section"})}out.push({id:g,label:`${bigName(WGBY[g])}, ${WGBY[g].short}`,meta:count(WGBY[g].sections,WGBY[g].corpus)})}}
 for(const g of WG)if(out.length<6&&!out.some(o=>o.id===g.id)&&norm(g.label+" "+g.short+" "+g.name).includes(q))out.push({id:g.id,label:`${bigName(g)}, ${g.short}`,meta:count(g.sections,g.corpus)});
 if(!m)for(const u of(await units()))if(out.length<12&&(norm(u.label).startsWith(q)||norm(u.label).includes(" "+q)))out.push({id:u.u,g:u.g,label:u.label,meta:`${hd(u.name)?hd(u.name)+". ":""}${u.n} fault${u.n===1?"":"s"}`});
 R.hidden=false;R.innerHTML=out.length?out.map(a=>`<li><button data-id="${esc(a.id)}" data-g="${esc(a.g||"")}"><span>${esc(a.label)}</span><small>${rich(a.meta)}</small></button></li>`).join(""):`<li style="color:#9fb0a6;padding:8px 10px">Nothing matches that. Try a title number, a name, or a citation like 26 U.S.C. 61.</li>`;
 R.querySelectorAll("button").forEach(b=>b.onclick=()=>{R.hidden=true;const id=b.dataset.id,g=b.dataset.g;if(g&&id.startsWith("/us/"))goTo(id,g,b.querySelector("span").textContent);else goTo(id)})}
let webLoading=null;
async function enterWeb(){if(!webReady){if(!webLoading)webLoading=(async()=>{busy("Loading the map…");await loadWeb();busy("");
  setTitles();webReady=true;new ResizeObserver(()=>{if(!$("v-titles").hidden)size()}).observe($("stage"));if(document.fonts)document.fonts.ready.then(()=>redraw(false))})();
  try{await webLoading}catch(e){webLoading=null;busy("Could not load the map data. Reload the page to try again.");return}}
 if($("v-titles").hidden)return;
 size();setChrome();
 if(pendingG){const g=pendingG;pendingG=null;if(V.lv!=="titles")showTitles();const i=V.nodes.indexOf(WGBY[g]);if(i>=0){reveal(i);selectNode(i)}}
 if(pendingSec){const p=pendingSec;pendingSec=null;goTo(p.u,p.g)}}

/* A book on the shelf, a title's "Show its citations" or an example's "Find it on the map": select it on the map and
   bring the map into view. From another page, go home first (the hash "web" means the map). */
async function showOnMap(g,sec){pendingG=sec?null:g;pendingSec=sec||null;
 if(!$("v-titles").hidden){await enterWeb();toMap()}else location.hash="web"}
const toMap=()=>$("map").scrollIntoView({block:"start",behavior:still.matches?"auto":"smooth"});
/* From a title on the map to its faults on the Every title page. */
let wantDetail=false;
function readFaults(g){openG=g;drawLedger();wantDetail=true;location.hash="index"}

/* ---------- about ---------- */
function drawAbout(){const s=S.source,LN=LINKS.reduce((m,[,,n,pr])=>({n:m.n+n,pr:m.pr+pr}),{n:0,pr:0});
 $("about-source").innerHTML=`This build uses lean-us-law at commit <a href="${esc(s.repo)}/tree/${esc(s.commit)}"><span class="cite">${esc(s.commit.slice(0,7))}</span></a> (${esc(s.commit_date)}): ${fmt(S.faults)} faults in ${fmt(S.units_with_faults)} sections and documents. Lexifina's build covers ${fmt(S.provisions_in_force)} provisions in force across the Constitution, the U.S. Code, the Code of Federal Regulations, statutes outside the Code, presidential instruments, Supreme Court holdings and agency guidance, and proves that ${fmt(S.references_checked)} cross-references name a provision that exists and is in force.`;
 $("about-web").textContent=`Every part of federal law sits on one line in reading order: the Constitution, the U.S. Code title by title, statutes outside the Code, presidential instruments, the Code of Federal Regulations, agency guidance and Supreme Court holdings. An arc joins two parts when a provision in one names a provision in the other, as Lexifina's build reads the words and checks them against the structure of the law; it reads ${fmt(TOT.references)} citations in all. ${fmt(TOT.references_between_titles)} of them run between two different parts and are the arcs on the first view. ${fmt(TOT.references_within_titles)} run between two sections of the same part and appear when you open it. The other ${fmt(TOT.references_within_a_section)} are one paragraph of a section citing another paragraph of the same section, and are not drawn. An arc's color says whether it runs among statutes and other law, among regulations and agency guidance, or between the two, and its thickness how many citations it carries. Below the line, a red arc joins two parts when faults in one point at a provision in the other: ${fmt(LN.n)} faults, ${fmt(LN.pr)} of them proved in Lean. Almost all are citations that name a provision that does not exist, that is repealed, reserved or moved, or that cannot be the one meant; a few are laws the Supreme Court held unconstitutional, pointing at the decision. The rest of the faults are counted on the shelf and on the Every title page, under the part they are in. Opening a title lays its sections along the same line with the citations among them, and a red bar under each section counts the faults found in it. Choosing an arc shows how many citations run each way, the sections named most, and the faults in one part that point at the other. The rules shown for a section are Lexifina's reading of what it requires, forbids, allows, defines or does, out of the ${fmt(TOT.rules)} rules its build reads. They are summaries made in reading, not proofs, so each section links to the official text. The layout follows Chris Harrison and Christoph Römhild's 2007 arc diagram of the Bible's cross-references.`;
 {const on=TOT.sections_on_map_by_corpus||{},hn=TOT.sections_with_heading||{},none=c=>(on[c]||0)-(hn[c]||0),all=Object.values(on).reduce((a,b)=>a+b,0),named=Object.values(hn).reduce((a,b)=>a+b,0);
  $("about-names").textContent=`A section's name is its official heading. Those of the U.S. Code come from the Office of the Law Revision Counsel's release point 119-149, and those of the Code of Federal Regulations from the eCFR as it stood on December 3, 2026: the versions Lexifina's build read. Statutes outside the Code, presidential documents, agency guidance and Supreme Court cases carry the names Lexifina's files give them; where those files cut a name at 120 characters, the rest is taken from the same source, the Code's notes, the public law or the Federal Register. ${fmt(named)} of the ${fmt(all)} sections and documents on the map have a name. The Constitution's ${fmt(on.const||0)} provisions are known by their citations, ${fmt(none("pl"))} statute sections and ${fmt(none("scotus"))} Supreme Court holdings have no name in Lexifina's files, and ${fmt(none("cfr"))} regulation sections and appendices have no heading beyond their number or designation. Footnote marks are left out. Where Congress gave two sections in force the same number, both headings are shown.`}
 $("about-basis").innerHTML=["proved","mechanical","reading"].map(b=>`<tr><td class="cite n">${fmt(S.by_basis[b])}</td><td><strong>${esc(BASIS[b][0])}.</strong> ${esc(BASIS[b][1])}</td></tr>`).join("");
 $("about-fam").innerHTML=FAMS.map(f=>`<tr><td class="cite n">${fmt(S.by_family[f])}</td><td><strong>${esc(FAM[f][0])}.</strong> ${esc(famText(f,0))}</td></tr>`).join("")}

/* ---------- start ---------- */
function route(){const h=location.hash.slice(1),v=h==="index"||h==="about"?h:"titles";
 for(const k of["titles","index","about"]){$("v-"+k).hidden=k!==v;k===v?$("t-"+k).setAttribute("aria-current","page"):$("t-"+k).removeAttribute("aria-current")}
 setTip("");
 if(v==="titles"){if(h!=="web")scrollTo(0,0);if(S)enterWeb().then(()=>{if(h==="web")toMap()})}
 else if(v==="index"&&wantDetail){wantDetail=false;requestAnimationFrame(()=>{const d=$("detail");d?d.scrollIntoView({block:"start"}):scrollTo(0,0)})}
 else scrollTo(0,0)}
window.addEventListener("hashchange",route);
const mastH=()=>document.documentElement.style.setProperty("--mast",document.querySelector(".mast").offsetHeight+"px");mastH();window.addEventListener("resize",mastH);
(async()=>{try{[S,GROUPS,LINKS,TOT]=await Promise.all([getJSON("site-data/summary.json"),getJSON("site-data/groups.json"),getJSON("site-data/links.json"),getJSON("site-data/web/totals.json")])}
 catch(e){$("lede-p").textContent="The data did not load. If you opened this file directly, serve the folder (python3 -m http.server) and open it from there.";route();return}
 GBY=Object.fromEntries(GROUPS.map(g=>[g.id,g]));
 $("headline").textContent=`Explore ${fmt(S.faults)} faults found in federal law, including ${fmt(S.by_family.logic)} logic faults.`;
 drawFams();drawShelf();drawLedger();drawAbout();route()})();
}
