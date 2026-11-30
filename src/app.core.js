const ST=[["Tarefas pendentes","#C4C4C4"],["Em andamento","#E6B000"],["Em testes","#F08020"],["Impedido","#1C1C1C"],["Em aprovação","#7A9E6A"],["Em produção","#57B33E"],["Aprovado pelo cliente","#2F6B3A"],["Concluído","#8A8A8A"]];
const SC=Object.fromEntries(ST);
const ORDER=ST.map(s=>s[0]);
const M=window.META||{};
const TODAY=(M.today)||"2026-11-06";
const PLAT={
 treinamento:{n:"Treinamento",d:"Plataforma de cursos, trilhas, avaliações e certificados da IDE-SP.",env:[["HOM","https://treinamento-hom.ge21gt.cloud"],["DEV","https://treinamento-dev.ge21gt.cloud"]],repos:["ge21gt-repo/treinamento","ge21gt-repo/lms-treinamento-idesp-front"]},
 certidao:{n:"Certidões",d:"Portal do solicitante e backoffice de análise de certidões (épico Sistema de Certidão).",env:[],repos:["ge21gt-repo/certidoes"]},
 simm:{n:"SIMM",d:"Contextos, camadas, estilos e permissões por município/instituição.",env:[["HOM","https://homologa.idesp.sp.gov.br"],["DEV","https://development.idesp.sp.gov.br"]],repos:["ge21gt-repo/idesp-simm-front","ge21gt-repo/idesp-simm-api"]},
 idesp:{n:"Portal IDESP",d:"Portal público, aplicações, download de bases e visualizador 2D.",env:[["HOM","https://homologa.idesp.sp.gov.br"],["DEV","https://development.idesp.sp.gov.br"]],repos:["ge21gt-repo/idesp-portal","ge21gt-repo/idesp-download-api","ge21gt-repo/idesp-visualizador-ui","ge21gt-repo/idesp-visualizador-api"]},
 mapas3d:{n:"Visualizador 3D",d:"Ambiente 3D (Cesium): terreno MDT/MDS, 3D Tiles e paridade com o 2D.",env:[["HOM","https://homologa.idesp.sp.gov.br"]],repos:["ge21gt-repo/idesp-visualizador-3d","ge21gt-repo/visualizador3d","sandrolaudares/visualizador3d"]},
 atendimento:{n:"Atendimento e Suporte",d:"Painel de chamados, chat e usuários do suporte IDE-SP · SIMM.",env:[["HOM","https://atendimento-hom.ge21gt.cloud"]],repos:["ge21gt-repo/atendimento-idesp-ui","ge21gt-repo/atendimento-idesp-api","ge21gt-repo/atendimentoIDESP","sandrolaudares/atendimentoidesp"]},
 infra:{n:"Infraestrutura",d:"GeoServer, GeoNetwork, cluster, pipelines CI/CD e observabilidade.",env:[["HOM","https://homologa.idesp.sp.gov.br"]],repos:["ge21gt-repo/IDESP-devOps"]},
 outros:{n:"Outros",d:"",env:[],repos:[]}
};
const D=window.DATA, CM=window.COMMITS, BYK=Object.fromEntries(D.map(o=>[o.k,o]));
const SHEET={id:"1T87r0XXk4y1YopCfvu9XbN6LWh2o5uXpSu3G52pGc7M",gid:"1884460795"};
function sheetLineUrl(linha){return `https://docs.google.com/spreadsheets/d/${SHEET.id}/edit#gid=${SHEET.gid}&range=A${linha}`}
const H=(window.HISTORY&&window.HISTORY.events)||[];
const PLAN=window.PLANILHA||{rows:[]};
const PLANBY={};
(PLAN.rows||[]).forEach(r=>{const k=r.jira&&r.jira.key;if(k)PLANBY[k]=r});
function planRow(k){return PLANBY[k]||null}
function planDivergent(k){const r=planRow(k);return !!(r&&r.divergenceFlag==="divergente")}
function planBadge(k){
  const r=planRow(k);if(!r)return "";
  const div=r.divergenceFlag==="divergente";
  return `<button type="button" class="pbadge${div?" div":""}" data-plan="${esc(k)}">${div?"Divergente":"Planilha"}</button>`;
}
const S={view:"home",q:"",sprint:M.activeSprint||"Quadro Sprint 8",open:true,who:"",sys:"",off:new Set(),sel:null,tab:"plan",ghOnly:false,divOnly:false,hgrp:"dia",hkinds:new Set(["jira","github","deploy","pagina"]),hlim:12,herWho:"",herSt:"",herSort:"days",herDir:-1};
const HER=window.HERANCA||{cards:[],missing:true};
const STEPS=[["plan","Planilha"],["jira","Jira"],["gh","GitHub"]];
const ALIAS={"caua.dias":"Cauã Dias","caua-dias-ge":"Cauã Dias","ga0512":"Gabriel Cicotoste","gabs21":"Gabriel Cicotoste","gabriel cicotoste":"Gabriel Cicotoste","sandrolaudares":"Sandro Laudares","sandrolaudaresfapetec":"Sandro Laudares","sandro.laudares":"Sandro Laudares","sandro laudares":"Sandro Laudares","laudares26":"Sandro Laudares","laudares":"Sandro Laudares","andrefelipevsilva":"André Felipe Vale da Silva","andresilva":"André Felipe Vale da Silva","andre silva":"André Felipe Vale da Silva","andré silva":"André Felipe Vale da Silva","sandrofirminoge21":"Sandro Firmino","wagmiranda190-cell":"Wagner Miranda Alexandre","wagalexandre":"Wagner Miranda Alexandre","joaoarturlb":"João Artur de Ligorio Batista","joao batista":"João Artur de Ligorio Batista"};
function personName(n){if(!n)return "";return ALIAS[String(n).trim().toLowerCase()]||n}
const $=s=>document.querySelector(s);
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const norm=s=>String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const fmt=d=>d?d.slice(8,10)+"/"+d.slice(5,7):"";
const days=d=>Math.round((new Date(TODAY)-new Date(d))/864e5);
function sprintsOf(o){
  if(Array.isArray(o.sps)&&o.sps.length)return o.sps;
  if(o.s7)return ["Quadro Sprint 7"];
  return [];
}
function sprintLabel(name){return (name||S.sprint||"todas as sprints").replace(/^Quadro /,"");}
function sprintTag(s){
  if(s.name===M.activeSprint)return s.state==="active"?" · ativa":" · atual";
  if(s.state==="closed")return " · fechada";
  if(s.state==="future")return " · próxima";
  return "";
}
function vis(o){
  if(o.t==="Epic")return false;
  if(S.sprint&&!sprintsOf(o).includes(S.sprint))return false;
  if(S.open&&o.cat==="done")return false;
  if(S.who&&personName(o.a)!==S.who)return false;
  if(S.off.has(o.st))return false;
  if(S.ghOnly&&!hasGh(o))return false;
  if(S.divOnly&&!planDivergent(o.k))return false;
  if(S.q){const q=norm(S.q);if(!norm(o.k+" "+o.s+" "+o.a+" "+(o.orig||"")+" "+o.scr).includes(q))return false}
  return true;
}
function flow(list,cls){
  const c={};list.forEach(o=>c[o.st]=(c[o.st]||0)+1);const n=list.length||1;
  return `<div class="${cls}">`+ORDER.filter(s=>c[s]).map(s=>`<i style="width:${c[s]/n*100}%;background:${SC[s]}" title="${s}: ${c[s]}"></i>`).join("")+"</div>";
}
function dot(st){return `<span class="dot${st==="Impedido"?" imp":""}" style="background:${SC[st]||"#999"}"></span>`}
function ghRefs(o){
  const g=o&&o.gh; if(!g) return [];
  const direct=(g.prs||[]).filter(p=>p.repo);
  if(direct.length) return direct.map(p=>"#"+p.n);
  if(g.num!=null) return ["#"+g.num];
  return (g.commits||[]).map(c=>c.sha).filter(Boolean);
}
function hasGh(o){return ghRefs(o).length>0}
function ghNums(o){
  const refs=ghRefs(o); if(!refs.length) return "—";
  const shown=refs.slice(0,4).join(" · ");
  return refs.length>4?shown+" · +"+(refs.length-4):shown;
}
function rowHTML(o){
  const late=o.due&&o.due<TODAY&&o.cat!=="done";
  const hi=/High/.test(o.pr);
  return `<li class="row${S.sel===o.k?" sel":""}" data-k="${o.k}">${dot(o.st)}<div class="ti">${esc(o.s)}</div><span class="k">${o.k}${planBadge(o.k)}</span>
  <div class="mt"><span>${esc(o.st)}</span><span>${esc(o.a||"sem responsável")}</span>${o.t==="Subtarefa"?`<span class="tag sub">sub de ${o.par}</span>`:""}${o.subs.length?`<span class="tag sub">${o.subs.length} subtarefas</span>`:""}${hasGh(o)?`<span class="tag gh">GitHub ${ghNums(o)}</span>`:""}${hi?`<span class="tag hi">${o.pr}</span>`:""}${late?`<span class="tag late">venceu ${fmt(o.due)}</span>`:""}</div></li>`;
}
function renderChips(){
  const base=D.filter(o=>{const f=S.off;S.off=new Set();const r=vis(o);S.off=f;return r});
  const c={};base.forEach(o=>c[o.st]=(c[o.st]||0)+1);
  $("#stChips").innerHTML=ORDER.filter(s=>c[s]).map(s=>`<button class="chip${S.off.has(s)?" off":""}" data-st="${s}"><i style="background:${SC[s]}"></i>${s}<em>${c[s]}</em></button>`).join("");
  if(S.ghOnly)$("#stChips").insertAdjacentHTML("afterbegin",`<button class="chip ghon" data-ghoff>Só cards com GitHub ✕</button>`);
  $("#count").textContent=D.filter(vis).length+" itens";
}
function planRows(){
  const q=norm(S.q);
  return (PLAN.rows||[]).filter(r=>{
    const s=r.sheet||{}, j=r.jira||{}, live=j.key&&BYK[j.key];
    if(S.divOnly&&r.divergenceFlag!=="divergente")return false;
    if(S.who){const who=personName((live&&live.a)||j.assignee||"");if(who!==S.who)return false}
    if(S.open&&live&&live.cat==="done")return false;
    if(live&&S.off.has(live.st))return false;
    if(S.sprint&&live&&!sprintsOf(live).includes(S.sprint))return false;
    if(S.ghOnly&&!(live&&hasGh(live)))return false;
    if(q){
      const blob=norm([s.linha,s.modulo,s.titulo,s.prioridade,s.categoria,s.status,s.statusEfetivo,r.situacao,r.divergenceFlag,r.divergenceReason,j.key,j.summary,j.status,j.assignee,j.epic,live&&live.s,live&&live.a,live&&live.st].join(" "));
      if(!blob.includes(q))return false;
    }
    return true;
  }).sort((a,b)=>((a.sheet||{}).linha||0)-((b.sheet||{}).linha||0));
}
let sortK="st",sortD=1;
function renderLista(){
  const l=D.filter(vis);
  const key={k:o=>o.k,s:o=>o.s,st:o=>ORDER.indexOf(o.st),a:o=>o.a,p:o=>PLAT[o.p].n+o.scr,u:o=>o.u,gh:o=>o.gh?0:1}[sortK];
  l.sort((a,b)=>{const x=key(a),y=key(b);return (x>y?1:x<y?-1:0)*sortD});
  const th=(k,t)=>`<th data-s="${k}">${t}${sortK===k?(sortD>0?" ↑":" ↓"):""}</th>`;
  $("#main").innerHTML=`${emptySprint()}<table class="lst"><thead><tr>${th("k","Card")}${th("s","Título")}${th("st","Status")}${th("a","Responsável")}${th("p","Módulo")}${th("gh","GitHub")}${th("u","Atualizado")}</tr></thead><tbody>${l.map(o=>`<tr data-k="${o.k}"><td class="k">${o.k}${planBadge(o.k)}</td><td>${esc(o.s)}</td><td><span class="st">${dot(o.st)}${o.st}</span></td><td>${esc(o.a||"—")}</td><td>${PLAT[o.p].n}</td><td>${ghNums(o)}</td><td class="k">${fmt(o.u)}</td></tr>`).join("")}</tbody></table>`;
}
function emptySprint(){
  if(!S.sprint||D.some(vis))return "";
  const nome=esc(sprintLabel());
  if(!M.jira)return `<div class="banner"><b>${nome}</b> começa neste painel com a coleta diária. O retrato dos cards ainda é de 06/11/2026: escolha <b>Sprint 7</b> no seletor para ver aquele quadro. Assim que <code>JIRA_EMAIL</code> e <code>JIRA_TOKEN</code> estiverem nos segredos do GitHub Actions, a sprint ativa passa a vir do board 351.</div>`;
  return `<div class="banner">Nenhum card em <b>${nome}</b> com os filtros atuais.</div>`;
}
function renderPlan(){
  const rows=planRows();
  $("#count").textContent=rows.length+(rows.length===1?" linha":" linhas");
  const body=rows.map(r=>{
    const s=r.sheet||{}, j=r.jira||{}, live=j.key&&BYK[j.key];
    const div=r.divergenceFlag==="divergente";
    const st=(live&&live.st)||j.status||"";
    const who=personName((live&&live.a)||j.assignee||"")||"—";
    const epic=j.epic||(live&&live.ep&&BYK[live.ep]?BYK[live.ep].s:"")||"—";
    const card=j.key?`<button type="button" class="ek" data-k="${esc(j.key)}">${esc(j.key)}</button>${planBadge(j.key)}<div class="st">${dot(st)}${esc(st||"—")}</div><div>${esc(who)}</div><div>${esc(epic)}</div>`:`<span>sem card</span>`;
    const line=s.linha?`<a class="sheetlink" href="${sheetLineUrl(s.linha)}" target="_blank" rel="noopener">linha ${esc(s.linha)} ↗</a>`:"—";
    return `<tr><td class="k">${line}</td><td>${esc(s.modulo||"—")}</td><td>${esc(s.titulo||j.summary||"—")}</td><td>${esc(s.prioridade||"—")}</td><td>${esc(s.categoria||"—")}</td><td><span class="pbadge${div?" div":""}">${div?"Divergente":"Compatível"}</span> ${esc(s.statusEfetivo||s.status||r.situacao||"")}</td><td>${card}</td></tr>`;
  }).join("");
  $("#main").innerHTML=`<section class="hhead">
    <p class="hk">Planilha de Sprints SIMM 2026</p>
    <h2>${esc(PLAN.sprintSheet||"Planilha")}.</h2>
    <p class="hl">Cada linha liga ao card do Jira. A situação fica em destaque quando a planilha e o card não batem.</p>
  </section>
  ${rows.length?`<table class="lst plantab"><thead><tr><th>Linha</th><th>Módulo</th><th>Título</th><th>Prioridade</th><th>Categoria</th><th>Situação</th><th>Card no Jira</th></tr></thead><tbody>${body}</tbody></table>`:`<p class="hint">Nenhuma linha da planilha com os filtros atuais.</p>`}`;
}
function render(){
  renderChips();
  const planBtn=$("#fPlan");
  if(planBtn){
    const n=(PLAN.rows||[]).filter(r=>r.divergenceFlag==="divergente").length;
    planBtn.hidden=!(PLAN.rows||[]).length;
    const nEl=$("#fPlanN"); if(nEl)nEl.textContent=n;
    planBtn.classList.toggle("on",!!S.divOnly);
  }
  document.querySelectorAll("#viewSeg button").forEach(b=>b.classList.toggle("on",b.dataset.v===S.view));
  document.body.classList.toggle("home",S.view==="home");
  document.body.classList.toggle("hist",S.view==="hist");
  document.body.classList.toggle("plan",S.view==="plan");
  document.body.classList.toggle("herda",S.view==="herda");
  S.view==="home"?renderHome():S.view==="plan"?renderPlan():S.view==="hist"?renderHist():S.view==="herda"?renderHeranca():renderLista();
}
