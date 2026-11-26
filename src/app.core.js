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
const NOEMBED=["/geonetwork"];
const D=window.DATA, CM=window.COMMITS, BYK=Object.fromEntries(D.map(o=>[o.k,o]));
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
const S={view:"home",plat:"treinamento",q:"",sprint:M.activeSprint||"Quadro Sprint 8",open:true,who:"",sys:"",off:new Set(),sel:null,tab:"jira",env:{},ghOnly:false,planList:false,hgrp:"dia",hkinds:new Set(["jira","github","deploy","pagina"]),hlim:12};
const STEPS=[["jira","Jira"],["gh","GitHub"],["plat","Plataforma"]];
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
  if(S.ghOnly&&!o.gh)return false;
  if(S.q){const q=norm(S.q);if(!norm(o.k+" "+o.s+" "+o.a+" "+(o.orig||"")+" "+o.scr).includes(q))return false}
  return true;
}
function flow(list,cls){
  const c={};list.forEach(o=>c[o.st]=(c[o.st]||0)+1);const n=list.length||1;
  return `<div class="${cls}">`+ORDER.filter(s=>c[s]).map(s=>`<i style="width:${c[s]/n*100}%;background:${SC[s]}" title="${s}: ${c[s]}"></i>`).join("")+"</div>";
}
function dot(st){return `<span class="dot${st==="Impedido"?" imp":""}" style="background:${SC[st]||"#999"}"></span>`}
function ghNums(o){
  const g=o.gh; if(!g) return "—";
  const direct=(g.prs||[]).filter(p=>p.repo);
  const nums=direct.length?direct.map(p=>p.n):(g.num!=null?[g.num]:[]);
  if(!nums.length) return "—";
  const shown=nums.slice(0,4).map(n=>"#"+n).join(" · ");
  return nums.length>4?shown+" · +"+(nums.length-4):shown;
}
function rowHTML(o){
  const late=o.due&&o.due<TODAY&&o.cat!=="done";
  const hi=/High/.test(o.pr);
  return `<li class="row${S.sel===o.k?" sel":""}" data-k="${o.k}">${dot(o.st)}<div class="ti">${esc(o.s)}</div><span class="k">${o.k}${planBadge(o.k)}</span>
  <div class="mt"><span>${esc(o.st)}</span><span>${esc(o.a||"sem responsável")}</span>${o.t==="Subtarefa"?`<span class="tag sub">sub de ${o.par}</span>`:""}${o.subs.length?`<span class="tag sub">${o.subs.length} subtarefas</span>`:""}${o.gh?`<span class="tag gh">GitHub ${ghNums(o)}</span>`:""}${hi?`<span class="tag hi">${o.pr}</span>`:""}${late?`<span class="tag late">venceu ${fmt(o.due)}</span>`:""}</div></li>`;
}
function renderPlats(){
  const all=D.filter(vis);
  const keys=Object.keys(PLAT).filter(p=>p!=="outros"||all.some(o=>o.p==="outros"));
  $("#plats").innerHTML=`<h3>Plataformas</h3>`+keys.map(p=>{const l=all.filter(o=>o.p===p);
    return `<button class="pl${S.plat===p&&S.view==="mapa"?" on":""}" data-p="${p}"><b>${PLAT[p].n}</b><span class="pn">${l.length}</span><small>${PLAT[p].env.map(e=>e[0]).join(" · ")||"sem endereço"}${PLAT[p].repos.length?" · "+PLAT[p].repos.length+" repo":""}</small>${flow(l,"mini")}</button>`}).join("");
}
function renderChips(){
  const base=D.filter(o=>{const f=S.off;S.off=new Set();const r=vis(o);S.off=f;return r});
  const c={};base.forEach(o=>c[o.st]=(c[o.st]||0)+1);
  $("#stChips").innerHTML=ORDER.filter(s=>c[s]).map(s=>`<button class="chip${S.off.has(s)?" off":""}" data-st="${s}"><i style="background:${SC[s]}"></i>${s}<em>${c[s]}</em></button>`).join("");
  if(S.ghOnly)$("#stChips").insertAdjacentHTML("afterbegin",`<button class="chip ghon" data-ghoff>Só cards com GitHub ✕</button>`);
  $("#count").textContent=D.filter(vis).length+" itens";
}
function renderMapa(){
  const P=PLAT[S.plat], l=D.filter(o=>vis(o)&&o.p===S.plat);
  const groups={};l.forEach(o=>{(groups[o.scr]=groups[o.scr]||{path:o.path,items:[]}).items.push(o)});
  const names=Object.keys(groups).sort((a,b)=>(a==="Geral")-(b==="Geral")||groups[b].items.length-groups[a].items.length);
  const base=(P.env[0]||[])[1];
  const scr=names.map(nm=>{const g=groups[nm];g.items.sort((a,b)=>ORDER.indexOf(a.st)-ORDER.indexOf(b.st)||a.k.localeCompare(b.k));
    const url=base&&g.path!==undefined?base+(g.path||"/"):"";
    return `<section class="scr"><div class="sh"><span class="dots"><i></i><i></i><i></i></span><b>${esc(nm)}</b>${url?`<a class="route" href="${url}" target="_blank" rel="noopener">${esc(g.path||"/")} ↗</a>`:""}</div>${flow(g.items,"flow")}<ul>${g.items.map(rowHTML).join("")}</ul></section>`}).join("");
  $("#main").innerHTML=`${emptySprint()}<div class="phead"><div><h2>${P.n}</h2><p class="desc">${esc(P.d)}</p></div><div class="envs">${P.env.map(e=>`<a class="env" href="${e[1]}" target="_blank" rel="noopener"><span>${e[0]}</span> ${e[1].replace("https://","")}</a>`).join("")||`<span class="hint">Nenhum ambiente de homologação conhecido para esta plataforma.</span>`}</div></div>
  ${P.repos.length?`<div class="repos">${P.repos.map(r=>`<a class="repo" href="https://github.com/${r}" target="_blank" rel="noopener">github.com/${r}</a>`).join("")}</div>`:""}
  ${l.length?`<div class="screens">${scr}</div>`:`<p class="hint">Nenhum item desta plataforma com os filtros atuais.</p>`}`;
}
let sortK="st",sortD=1;
function renderLista(){
  const l=D.filter(vis);
  const key={k:o=>o.k,s:o=>o.s,st:o=>ORDER.indexOf(o.st),a:o=>o.a,p:o=>PLAT[o.p].n+o.scr,u:o=>o.u,gh:o=>o.gh?0:1}[sortK];
  l.sort((a,b)=>{const x=key(a),y=key(b);return (x>y?1:x<y?-1:0)*sortD});
  const th=(k,t)=>`<th data-s="${k}">${t}${sortK===k?(sortD>0?" ↑":" ↓"):""}</th>`;
  $("#main").innerHTML=`${emptySprint()}<table class="lst"><thead><tr>${th("k","Card")}${th("s","Título")}${th("st","Status")}${th("a","Responsável")}${th("p","Plataforma › tela")}${th("gh","GitHub")}${th("u","Atualizado")}</tr></thead><tbody>${l.map(o=>`<tr data-k="${o.k}"><td class="k">${o.k}${planBadge(o.k)}</td><td>${esc(o.s)}</td><td><span class="st">${dot(o.st)}${o.st}</span></td><td>${esc(o.a||"—")}</td><td>${PLAT[o.p].n} › ${esc(o.scr)}</td><td>${ghNums(o)}</td><td class="k">${fmt(o.u)}</td></tr>`).join("")}</tbody></table>`;
}
function emptySprint(){
  if(!S.sprint||D.some(vis))return "";
  const nome=esc(sprintLabel());
  if(!M.jira)return `<div class="banner"><b>${nome}</b> começa neste painel com a coleta diária. O retrato dos cards ainda é de 06/11/2026: escolha <b>Sprint 7</b> no seletor para ver aquele quadro. Assim que <code>JIRA_EMAIL</code> e <code>JIRA_TOKEN</code> estiverem nos segredos do GitHub Actions, a sprint ativa passa a vir do board 351.</div>`;
  return `<div class="banner">Nenhum card em <b>${nome}</b> com os filtros atuais.</div>`;
}
function renderPlanList(){
  const q=norm(S.q);
  const rows=(PLAN.rows||[]).filter(r=>r.divergenceFlag==="divergente"&&r.jira&&r.jira.key).filter(r=>{
    if(!q)return true;
    const s=r.sheet||{}, j=r.jira;
    return norm([j.key,s.titulo,j.summary,j.status,j.assignee,s.modulo,s.status,r.divergenceReason].join(" ")).includes(q);
  });
  $("#count").textContent=rows.length+" divergentes";
  const body=rows.map(r=>{
    const s=r.sheet||{}, j=r.jira, live=BYK[j.key];
    const st=live?live.st:(j.status||"");
    const key=live?`<button type="button" class="ek" data-k="${j.key}">${j.key}</button>`:`<span class="k">${j.key}</span>`;
    return `<tr><td class="k">${key}${planBadge(j.key)}</td><td>${esc(s.titulo||j.summary||"")}</td><td>${esc(s.statusEfetivo||s.status||"—")}</td><td class="hotcell">${esc(st||"—")}</td><td>${esc(r.divergenceReason||"")}</td></tr>`;
  }).join("");
  $("#main").innerHTML=`<section class="hhead">
    <p class="hk">Planilha de Sprints SIMM 2026</p>
    <h2>Divergentes Planilha × Jira.</h2>
    <p class="hl">Linhas em que a situação da planilha não bate com o card. A lista não segue o filtro de sprint. O botão ao lado da chave abre o comparativo.</p>
  </section>
  ${rows.length?`<table class="lst plantab"><thead><tr><th>Card</th><th>Título na planilha</th><th>Status planilha</th><th>Status Jira</th><th>Motivo</th></tr></thead><tbody>${body}</tbody></table>`:`<p class="hint">Nenhuma divergência com o filtro atual.</p>`}`;
}
function render(){
  renderPlats();renderChips();
  const planBtn=$("#fPlan");
  if(planBtn){
    const n=(PLAN.rows||[]).filter(r=>r.divergenceFlag==="divergente").length;
    planBtn.hidden=!(PLAN.rows||[]).length;
    const nEl=$("#fPlanN"); if(nEl)nEl.textContent=n;
    planBtn.classList.toggle("on",!!S.planList);
  }
  document.querySelectorAll("#viewSeg button").forEach(b=>b.classList.toggle("on",!S.planList&&b.dataset.v===S.view));
  document.body.classList.toggle("home",!S.planList&&S.view==="home");
  document.body.classList.toggle("hist",!S.planList&&S.view==="hist");
  document.body.classList.toggle("planlist",!!S.planList);
  if(S.planList)return renderPlanList();
  S.view==="home"?renderHome():S.view==="mapa"?renderMapa():S.view==="hist"?renderHist():renderLista();
}
