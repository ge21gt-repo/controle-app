/* ---------- relatório de cards herdados ---------- */
function herDayCount(d){
  if(!d)return null;
  const n=days(String(d).slice(0,10));
  return Number.isFinite(n)?n:null;
}
function herPeople(rows){
  const names=new Set();
  rows.forEach(r=>{
    if(r.a)names.add(personName(r.a));
    (r.sprints||[]).forEach(s=>{
      if(s.who)names.add(personName(s.who));
      (s.durante||[]).forEach(n=>n&&names.add(personName(n)));
    });
  });
  return [...names].filter(Boolean).sort((a,b)=>a.localeCompare(b,"pt"));
}
function herMatch(r){
  if(S.herWho){
    const names=[personName(r.a)];
    (r.sprints||[]).forEach(s=>{
      if(s.who)names.push(personName(s.who));
      (s.durante||[]).forEach(n=>names.push(personName(n)));
    });
    if(!names.includes(S.herWho))return false;
  }
  if(S.herSt&&r.st!==S.herSt)return false;
  if(S.q){
    const blob=norm([r.k,r.s,r.st,r.a,r.epic,r.ep,(r.sprints||[]).map(s=>[s.name,s.who,(s.durante||[]).join(" "),s.texto].join(" ")).join(" ")].join(" "));
    if(!blob.includes(norm(S.q)))return false;
  }
  return true;
}
function herSorted(rows){
  const val=r=>{
    if(S.herSort==="k")return r.k||"";
    if(S.herSort==="st"){const i=ORDER.indexOf(r.st);return i<0?99:i}
    const n=herDayCount(r.c);
    return n==null?-1e9:n;
  };
  return rows.slice().sort((a,b)=>{
    const x=val(a),y=val(b);
    const c=x>y?1:x<y?-1:0;
    return c*S.herDir||String(a.k).localeCompare(b.k);
  });
}
function herName(name){return String(name||"").replace(/^quadro\s+/i,"")}
function herSprintHtml(s){
  const nome=esc(herName(s.name)||"Sprint");
  const quando=[fmt(s.start),fmt(s.end)].filter(Boolean).join("–");
  const outros=(s.durante||[]).map(personName).filter(n=>n&&n!==personName(s.who));
  const who=s.who?`${esc(personName(s.who))}${outros.length?` <span class="semjust">(também ${esc(outros.join(", "))})</span>`:""}`:`<span class="semjust">sem histórico de responsável</span>`;
  const texto=s.texto||"Sem justificativa registrada";
  const vazio=texto==="Sem justificativa registrada";
  return `<div class="spn"><div><b>${nome}</b>${quando?` · ${quando}`:""} · <span class="who">${who}</span></div><div class="${vazio?"semjust":""}">${esc(texto)}</div></div>`;
}
function herModel(){
  const all=HER.cards||[];
  const sp=HER.activeSprint||{};
  const label=herName(sp.name)||"sprint atual";
  const rows=herSorted(all.filter(herMatch));
  const people=herPeople(all);
  const statuses=[...new Set(all.map(r=>r.st).filter(Boolean))].sort((a,b)=>(ORDER.indexOf(a)<0?99:ORDER.indexOf(a))-(ORDER.indexOf(b)<0?99:ORDER.indexOf(b)));
  const counts=HER.counts||{};
  const quando=[fmt(sp.start),fmt(sp.end)].filter(Boolean).join("–");
  const filtro=`Responsável: ${S.herWho||"todos"} · Status: ${S.herSt||"todos"}${S.q?` · Busca: ${S.q}`:""}`;
  const dataTxt=(M.label||HER.today||TODAY||"").replace(/,.*/,"");
  const arrow=k=>S.herSort===k?(S.herDir>0?" ↑":" ↓"):"";
  const th=(k,t)=>`<th data-hsort="${k}">${t}${arrow(k)}</th>`;
  const body=rows.map(r=>{
    const cri=herDayCount(r.c);
    const ent=herDayCount(r.entered);
    const dias=`<div class="herdays"><b>${cri==null?"—":cri+" d"}</b><small>desde ${fmt(r.c)||"—"}</small>${ent==null?"":`<small>${ent} d desde a 1ª sprint</small>`}</div>`;
    const antes=(r.sprints||[]).map(herSprintHtml).join("")||`<span class="semjust">Sem sprint anterior datada.</span>`;
    return `<tr class="herrow"><td class="k"><a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.k)}</a></td><td>${esc(r.s||"—")}</td><td><span class="st">${dot(r.st)}${esc(r.st||"—")}</span></td><td>${esc(personName(r.a)||"—")}</td><td>${esc(r.epic||r.ep||"—")}</td><td>${dias}</td><td class="hercell">${antes}</td></tr>`;
  }).join("");
  const table=rows.length?`<table class="lst"><thead><tr>${th("k","Card")}<th>Resumo</th>${th("st","Status")}<th>Responsável</th><th>Épico</th>${th("days","Dias")}<th>Sprints anteriores</th></tr></thead><tbody>${body}</tbody></table>`:`<p class="hint">Nenhum card herdado com os filtros atuais.</p>`;
  const head=`<h1>Relatório de cards herdados - ${esc(label)} - IDESP 2026</h1><p>${esc(dataTxt)}</p><p>${esc(filtro)}</p>`;
  return {all,label,rows,people,statuses,counts,quando,table,head};
}
function renderHeranca(){
  const all=HER.cards||[];
  if(HER.missing||(!all.length&&!HER.activeSprint)){
    $("#count").textContent="";
    $("#main").innerHTML=`<section class="hhead"><p class="hk">Sprint atual</p><h2>Relatório de cards herdados.</h2><p class="hl">Ainda não há dados deste relatório. Ele entra na próxima coleta diária, quando o changelog e as datas das sprints estiverem no retrato.</p></section>`;
    return;
  }
  const vm=herModel();
  $("#count").textContent=vm.rows.length+(vm.rows.length===1?" card":" cards");
  const head=document.getElementById("herPrint");
  const slot=document.getElementById("herSlot");
  if(head&&slot&&document.getElementById("herWho")&&document.getElementById("herSt")){
    head.innerHTML=vm.head;
    slot.innerHTML=vm.table;
    return;
  }
  $("#main").innerHTML=`<header class="printhead" id="herPrint">${vm.head}</header>
  <section class="hhead noprint"><p class="hk">Sprint atual · ${esc(vm.label)}${vm.quando?` · ${vm.quando}`:""}</p><h2>Relatório de cards herdados.</h2>
  <p class="hl">${vm.counts.herdados||vm.all.length} cards já estavam em sprints anteriores, de ${vm.counts.naSprint||vm.all.length} na ${esc(vm.label)}. ${vm.counts.abertos??"—"} ainda em aberto.</p></section>
  <div class="hertools noprint">
    <label>Responsável <select id="herWho"><option value="">Todos</option>${vm.people.map(n=>`<option value="${esc(n)}"${n===S.herWho?" selected":""}>${esc(n)}</option>`).join("")}</select></label>
    <label>Status <select id="herSt"><option value="">Todos</option>${vm.statuses.map(n=>`<option value="${esc(n)}"${n===S.herSt?" selected":""}>${esc(n)}</option>`).join("")}</select></label>
    <button type="button" class="btn" data-pdf>Exportar PDF</button>
    <span class="hint">No diálogo de impressão, escolha Salvar como PDF.</span>
  </div>
  <div id="herSlot">${vm.table}</div>`;
}
function herSyncFromControls(){
  if(S.view!=="herda")return;
  const who=document.getElementById("herWho");
  const st=document.getElementById("herSt");
  const q=document.getElementById("q");
  if(who)S.herWho=who.value;
  if(st)S.herSt=st.value;
  if(q)S.q=q.value;
}
function herOnFilter(e){
  const t=e.target;
  if(!t||t.nodeType!==1||S.view!=="herda")return;
  if(t.id!=="herWho"&&t.id!=="herSt")return;
  const key=t.id==="herWho"?"herWho":"herSt";
  if(S[key]===t.value)return;
  S[key]=t.value;
  render();
}
document.addEventListener("input",herOnFilter);
document.addEventListener("change",herOnFilter);
window.addEventListener("beforeprint",()=>{
  if(S.view!=="herda"||!document.getElementById("herWho"))return;
  herSyncFromControls();
  render();
});
document.addEventListener("click",e=>{
  const n=e.target&&(e.target.nodeType===1?e.target:e.target.parentElement);
  if(!n||!n.closest)return;
  if(n.closest("[data-pdf]")){
    herSyncFromControls();
    render();
    window.print();
    return;
  }
  const th=n.closest("[data-hsort]");
  if(!th||S.view!=="herda")return;
  const k=th.dataset.hsort;
  S.herDir=S.herSort===k?-S.herDir:(k==="days"?-1:1);
  S.herSort=k;
  render();
});
