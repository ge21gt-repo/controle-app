/* ---------- histórico: o que cada pessoa mudou ---------- */
const MESES=["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"];
const DIAS=["domingo","segunda","terça","quarta","quinta","sexta","sábado"];
const ENVN={hom:"HOM",dev:"DEV",producao:"produção"};
function dayLabel(iso){
  const [y,m,d]=iso.split("-").map(Number);
  const dt=new Date(Date.UTC(y,m-1,d,15));
  return `${DIAS[dt.getUTCDay()]}, ${d} de ${MESES[m-1]} de ${y}`;
}
function weekLabel(iso){
  const [y,w]=iso.split("-W").map(Number);
  const jan4=new Date(Date.UTC(y,0,4));
  const mon=new Date(jan4);
  mon.setUTCDate(jan4.getUTCDate()-((jan4.getUTCDay()+6)%7)+(w-1)*7);
  const sun=new Date(mon);sun.setUTCDate(mon.getUTCDate()+6);
  const a=`${mon.getUTCDate()} de ${MESES[mon.getUTCMonth()]}`;
  const b=`${sun.getUTCDate()} de ${MESES[sun.getUTCMonth()]}`;
  return `Semana de ${a} a ${b} de ${sun.getUTCFullYear()}`;
}
function hm(t){
  const d=new Date(t);
  if(Number.isNaN(d.getTime()))return "";
  return d.toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit",timeZone:"America/Sao_Paulo"});
}
function histEvents(){
  const q=norm(S.q);
  return H.filter(e=>{
    if(S.who&&personName(e.who)!==S.who)return false;
    if(S.sys&&e.plat!==S.sys)return false;
    const bucket=e.src==="pagina"?"deploy":e.src;
    if(!S.hkinds.has(bucket))return false;
    if(S.sprint&&!(e.sw||[]).includes(S.sprint)&&!(e.sps||[]).includes(S.sprint))return false;
    if(q&&!norm([e.who,e.key,e.sum,e.detail,e.repo,e.frm,e.to,e.how].join(" ")).includes(q))return false;
    return true;
  });
}
function inSprint(e,name){return (e.sw||[]).includes(name)||(e.sps||[]).includes(name)}
function groupsOf(ev){
  if(S.hgrp==="semana"){
    const m=new Map();
    ev.forEach(e=>{const k=e.week||e.day;if(!m.has(k))m.set(k,[]);m.get(k).push(e)});
    return [...m.keys()].sort((a,b)=>b.localeCompare(a)).map(k=>({id:k,title:k.includes("-W")?weekLabel(k):k,events:m.get(k)}));
  }
  if(S.hgrp==="sprint"){
    const list=(M.sprints&&M.sprints.length?M.sprints:[{name:"Quadro Sprint 7",state:"closed",end:"2026-11-24"},{name:"Quadro Sprint 8",state:"active",start:"2026-11-25"}]).filter(s=>!S.sprint||s.name===S.sprint);
    const groups=list.map(s=>{
      const dates=[s.start,s.end].filter(Boolean).map(fmt).join(" – ");
      const note=dates||(M.jira?"":"as datas desta sprint entram com a coleta do Jira");
      return {id:s.name,title:sprintLabel(s.name)+(s.state==="active"?" · ativa":s.state==="closed"?" · fechada":""),sub:note,events:ev.filter(e=>inSprint(e,s.name))};
    }).filter(g=>g.events.length);
    const placed=new Set(groups.flatMap(g=>g.events.map(e=>e.id)));
    const rest=ev.filter(e=>!placed.has(e.id));
    if(rest.length&&!S.sprint)groups.push({id:"none",title:"Fora do recorte das sprints",sub:"commits e deploys passam a cair na sprint quando o Jira informa as datas",events:rest});
    return groups;
  }
  const m=new Map();
  ev.forEach(e=>{if(!m.has(e.day))m.set(e.day,[]);m.get(e.day).push(e)});
  return [...m.keys()].sort((a,b)=>b.localeCompare(a)).map(k=>({id:k,title:dayLabel(k),events:m.get(k)}));
}
function byPerson(events){
  const m=new Map();
  events.forEach(e=>{const a=personName(e.who)||"sem responsável";if(!m.has(a))m.set(a,[]);m.get(a).push(e)});
  return [...m.entries()].sort((a,b)=>b[1].length-a[1].length||a[0].localeCompare(b[0],"pt"));
}
function evText(e){
  if(e.kind==="status")return `status ${e.frm||"—"} → ${e.to||"—"}`;
  if(e.kind==="assignee")return `responsável ${e.frm||"—"} → ${e.to||"—"}`;
  if(e.kind==="sprint")return `sprint ${e.frm||"—"} → ${e.to||"—"}`;
  if(e.kind==="epico")return `épico ${e.frm||"—"} → ${e.to||"—"}`;
  if(e.kind==="comment")return e.detail||"comentário";
  if(e.kind==="criado")return e.approx?"card criado · responsável do retrato":"card criado";
  if(e.kind==="atualizado")return `no retrato de 06/11 estava em ${e.to||"—"}`;
  if(e.kind==="commit")return e.detail||e.sum||"commit";
  if(e.kind==="pr"||e.kind==="issue")return `${e.how||""} ${e.detail||e.sum||""}`.trim();
  if(e.kind==="deploy")return `publicou em ${ENVN[e.env]||e.env||"ambiente"}${e.detail?" · "+e.detail:""}`;
  if(e.kind==="release")return `release ${e.detail||e.sum||""}`;
  if(e.kind==="pagina")return `a página pública de ${ENVN[e.env]||e.env} mudou`;
  return e.detail||e.sum||"";
}
function evLine(e){
  const repo=e.repo?(e.repo.split("/")[1]||e.repo):"";
  const plat=e.plat&&PLAT[e.plat]?PLAT[e.plat].n:"";
  const ref=e.key&&BYK[e.key]
    ?`<button class="ek" data-k="${e.key}">${e.key}</button>${planBadge(e.key)}`
    :(e.url?`<a class="ek" href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.key||repo||"abrir")}</a>`:"");
  const where=[plat,repo].filter(Boolean).join(" · ");
  return `<li class="ev ${e.src}${e.approx?" approx":""}"><time>${hm(e.t)}</time><span class="knd ${e.kind}">${esc(e.kind==="pr"?"PR":e.kind==="pagina"?"página":e.kind)}</span>${ref}<span class="et">${esc(evText(e))}</span>${where?`<span class="ew">${esc(where)}</span>`:""}</li>`;
}
function renderHist(){
  const ev=histEvents();
  const groups=groupsOf(ev);
  const shown=groups.slice(0,S.hlim);
  const people=new Set(ev.map(e=>personName(e.who)));
  const warn=(M.warnings||[]).map(w=>`<p>${esc(w)}</p>`).join("");
  const kinds=[["jira","Jira"],["github","Código"],["deploy","Deploys"]];
  const body=shown.map(g=>{
    const folks=byPerson(g.events);
    return `<section class="hday"><header><h3>${esc(g.title)}</h3>${g.sub?`<p>${esc(g.sub)}</p>`:""}<span>${g.events.length}</span></header>${folks.map(([who,items])=>`<article class="hwho"><div class="hav"><b>${esc(who.slice(0,1).toUpperCase())}</b><div><strong>${esc(who)}</strong><em>${items.length} ${items.length>1?"mudanças":"mudança"}</em></div></div><ul>${items.map(evLine).join("")}</ul></article>`).join("")}</section>`;
  }).join("");
  $("#count").textContent=ev.length+" mudanças";
  $("#main").innerHTML=`<section class="hhead">
    <p class="hk">Histórico do time</p>
    <h2>O que cada pessoa mudou.</h2>
    <p class="hl">Agrupado por dia, por semana ou pela sprint em que o trabalho caiu. Jira, código e o que chegou em DEV, HOM ou produção.</p>
    ${warn?`<div class="banner">${warn}</div>`:""}
    <div class="htools">
      <div class="seg" id="hGrp">
        <button data-hg="dia" class="${S.hgrp==="dia"?"on":""}">Dia</button>
        <button data-hg="semana" class="${S.hgrp==="semana"?"on":""}">Semana</button>
        <button data-hg="sprint" class="${S.hgrp==="sprint"?"on":""}">Sprint</button>
      </div>
      <div class="hchips">${kinds.map(([k,n])=>`<button class="chip${S.hkinds.has(k)?"":" off"}" data-hk="${k}">${n}</button>`).join("")}</div>
      <span class="hmeta">${people.size} ${people.size===1?"pessoa":"pessoas"}</span>
    </div>
  </section>
  ${body||`${emptySprint()}<p class="hint">O que já está registrado — código desde janeiro e o retrato do Jira — aparece em <b>Todas as sprints</b>.</p>`}
  ${groups.length>shown.length?`<button class="btn ghost hmore" data-hmore>Mostrar mais ${groups.length-shown.length} grupos</button>`:""}`;
}
document.addEventListener("click",e=>{
  const t=e.target.closest("[data-hg],[data-hk],[data-hmore]");
  if(!t||S.view!=="hist")return;
  if(t.dataset.hg){S.hgrp=t.dataset.hg;S.hlim=12;render();return}
  if(t.dataset.hk){S.hkinds.has(t.dataset.hk)?S.hkinds.delete(t.dataset.hk):S.hkinds.add(t.dataset.hk);render();return}
  if(t.dataset.hmore!==undefined){S.hlim+=12;render()}
});
