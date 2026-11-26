/* ---------- drawer ---------- */
function visibleOrder(){return [...document.querySelectorAll("#main [data-k]")].map(e=>e.dataset.k)}
function open(k,tab){
  const o=BYK[k];if(!o)return;S.sel=k;if(tab)S.tab=tab;
  document.querySelectorAll("#main [data-k]").forEach(e=>e.classList.toggle("sel",e.dataset.k===k));
  const ep=o.ep&&BYK[o.ep], par=o.par&&BYK[o.par]&&o.par!==o.ep?BYK[o.par]:null;
  const late=o.due&&o.due<TODAY&&o.cat!=="done";
  $("#dhead").innerHTML=`<button class="x" data-close title="Fechar (Esc)">×</button><div class="nav2"><button data-step="-1" title="Anterior (k)">↑</button><button data-step="1" title="Próximo (j)">↓</button></div>
  <div class="crumbs"><span>${PLAT[o.p].n}</span>›<span>${esc(o.scr)}</span>${ep?`›<a data-go="${ep.k}">${esc(ep.s)}</a>`:""}${par?`›<a data-go="${par.k}">${par.k}</a>`:""}</div>
  <h2>${esc(o.s)}</h2>
  <div class="facts"><span><b>${o.k}</b>${planBadge(o.k)} · ${o.t}</span><span>${dot(o.st)} <b>${o.st}</b></span><span>Responsável <b>${esc(o.a||"—")}</b></span><span>Prioridade <b>${o.pr||"—"}</b></span><span>Atualizado <b>${fmt(o.u)}</b> (${days(o.u)} d)</span>${o.due?`<span>Prazo <b style="${late?"color:var(--rust)":""}">${fmt(o.due)}${late?" · vencido":""}</b></span>`:""}</div>`;
  // family: parent + siblings / subtasks
  const fam=[];let head=o.t==="Subtarefa"&&par?par:(o.t==="Subtarefa"&&BYK[o.par]?BYK[o.par]:o);
  if(head.subs.length){fam.push(head);head.subs.forEach(s=>BYK[s]&&fam.push(BYK[s]))}
  const ds=$("#dsubs");
  if(fam.length){ds.classList.add("on");ds.innerHTML=`<h4>Tarefa e subtarefas</h4><div class="subl">${fam.map((x,i)=>`<button class="subb${x.k===o.k?" cur":""}" data-go="${x.k}">${dot(x.st)}<span>${i?"":"◆ "}${x.k} · ${esc(x.s)}</span></button>`).join("")}</div>`}
  else{ds.classList.remove("on");ds.innerHTML=""}
  $("#tabs").innerHTML=STEPS.map(([t,n],i)=>`${i?'<span class="tarr">→</span>':""}<button data-t="${t}" class="${S.tab===t?"on":""}"><span class="tn">${i+1}</span>${n}${t==="gh"&&o.gh?`<span class="n">#${o.gh.num}</span>`:""}</button>`).join("");
  renderTab();
  $("#drawer").classList.add("on");$("#scrim").classList.add("on");$("#drawer").setAttribute("aria-hidden","false");
}
function close(){S.sel=null;$("#drawer").classList.remove("on");$("#scrim").classList.remove("on");$("#tbody").innerHTML="";document.querySelectorAll("#main .sel").forEach(e=>e.classList.remove("sel"))}
/* Extensão do card do Jira. Devolve HTML (botão, popup) sem reescrever a ficha. */
function cardExtras(o){return planBadge(o.k)}
function closePlan(){const m=$("#planModal");if(!m)return;m.hidden=true;m.setAttribute("aria-hidden","true")}
function openPlan(key){
  const r=planRow(key);if(!r)return;
  const s=r.sheet||{}, j=r.jira||{}, live=BYK[key];
  const jSum=(live&&live.s)||j.summary||"";
  const jSt=(live&&live.st)||j.status||"";
  const jWho=personName((live&&live.a)||j.assignee||"");
  const jSprint=(j.sprint||"").replace(/\s*\([^)]*\)\s*$/,"");
  const div=r.divergenceFlag==="divergente";
  const cell=(label,a,b,hot)=>`<div class="pc${hot?" hot":""}">${label}</div><div class="pv${hot?" hot":""}">${esc(a)||"—"}</div><div class="pv${hot?" hot":""}">${esc(b)||"—"}</div>`;
  const url=j.url||`https://grupoge21.atlassian.net/browse/${key}`;
  $("#planBody").innerHTML=`<p class="hk">Planilha × Jira</p><h2 id="planTitle">${esc(key)}</h2>
    ${div?`<p class="preason">${esc(r.divergenceReason||"Situação divergente")}</p>`:`<p class="pok">Situação compatível entre a planilha e o Jira.</p>`}
    <div class="pgrid">
      <div class="ph">Campo</div><div class="ph">Planilha</div><div class="ph">Jira</div>
      ${cell("Título",s.titulo,jSum,norm(s.titulo)!==norm(jSum))}
      ${cell("Status",s.statusEfetivo||s.status,jSt,div)}
      ${cell("Módulo",s.modulo,j.epic||"")}
      ${cell("Prioridade",s.prioridade,(live&&live.pr)||"")}
      ${cell("Responsável","",jWho)}
      ${cell("Sprint solicitada",s.solicitada,"")}
      ${cell("Sprint lançada",s.lancado,"")}
      ${cell("Sprint concluída",s.concluido,"")}
      ${cell("Sprint no Jira","",jSprint)}
    </div>
    <h3>Observações</h3>
    <p class="pobs">${esc(s.observacoes)||"Sem observações na planilha."}</p>
    <div class="cardacts"><a class="btn" href="${esc(url)}" target="_blank" rel="noopener">Abrir no Jira ↗</a></div>
    <p class="hint">Planilha ${esc(PLAN.sprintSheet||"")} · gerada em ${esc((r.generatedAt||PLAN.generatedAt||"").replace("T"," ").slice(0,16))}</p>`;
  const m=$("#planModal");m.hidden=false;m.setAttribute("aria-hidden","false");
}
function flowLine(o){
  const seq=["Tarefas pendentes","Em andamento","Em testes","Em aprovação","Em produção","Aprovado pelo cliente"];
  const i=seq.indexOf(o.st);
  return `<div class="flowline">${seq.map((s,j)=>`<span class="${o.st==="Impedido"&&j===1?"blk":o.cat==="done"||j<i?"done":j===i?"now":""}">${o.st==="Impedido"&&j===1?"Impedido":s}</span>`).join("")}</div>`;
}
function renderTab(){
  const o=BYK[S.sel], P=PLAT[o.p], tb=$("#tbody");
  if(S.tab==="plat"){
    const envs=P.env;
    const ek=S.env[o.p]||(envs[0]||[])[0];
    const base=(envs.find(e=>e[0]===ek)||envs[0]||[])[1];
    const url=base&&(o.path!==""||o.p==="mapas3d")?base+(o.path||"/"):base?base+"/":"";
    const blocked=NOEMBED.some(x=>(o.path||"").startsWith(x));
    tb.innerHTML=`${flowLine(o)}
    <dl class="locate"><dt>Sistema</dt><dd><b>${P.n}</b></dd><dt>Onde na tela</dt><dd><b>${esc(o.scr)}</b>${o.path?` · <code>${esc(o.path)}</code>`:""}</dd>
    <dt>Ambiente</dt><dd class="envpick">${envs.length?envs.map(e=>`<button data-env="${e[0]}" class="${e[0]===ek?"on":""}">${e[0]}</button>`).join(""):`<span class="hint">sem endereço conhecido</span>`}<span class="hint">${o.st==="Em produção"||o.st==="Aprovado pelo cliente"?"Item já publicado: confira em HOM.":o.st==="Em testes"?"Em testes: normalmente validado em HOM.":"Em desenvolvimento: confira em DEV quando houver."}</span></dd></dl>
    ${url&&!blocked?`<div class="frame"><div class="fb"><span class="u">${esc(url)}</span><a href="${url}" target="_blank" rel="noopener">Abrir em nova aba ↗</a></div><iframe src="${url}" loading="lazy" referrerpolicy="no-referrer"></iframe></div>
      <p class="hint">A tela abre ao vivo dentro da janela. Telas que pedem login mostram a página de entrada: faça login nesta janela ou abra em nova aba.</p>`
    :`<div class="frame"><div class="noembed"><b>${blocked?"Este sistema bloqueia exibição embutida.":"Sem endereço de homologação cadastrado para esta plataforma."}</b>${url?`<a class="btn" href="${url}" target="_blank" rel="noopener">Abrir ${esc(url.replace("https://",""))} ↗</a>`:""}<span class="hint">${o.p==="certidao"?"Os endereços de DEV/HOM das Certidões não estavam na lista que você passou. Me mande que eu incluo.":""}</span></div></div>`}`;
  }
  if(S.tab==="gh"){
    let h="";
    const direct=(o.gh&&o.gh.prs||[]).filter(p=>p.repo);
    const linked=(o.gh&&o.gh.commits)||[];
    if(direct.length||linked.length){
      h+=`<div class="card"><h4>Pull requests e commits deste card</h4>
      ${direct.length?`<ul class="cm">${direct.map(p=>`<li><code>${esc((p.repo||"").split("/").pop())} #${p.n}</code><a href="${p.url}" target="_blank" rel="noopener">${esc(p.t)}</a><span class="w">${p.merged?"merge "+fmt(p.merged):""}</span></li>`).join("")}</ul>`:`<p class="hint">Nenhum pull request com a chave. Os commits abaixo citam o card.</p>`}
      ${linked.length?`<h4 style="margin-top:12px">Commits</h4><ul class="cm">${linked.map(c=>`<li><code><a href="${c.url}" target="_blank" rel="noopener">${esc(c.sha)}</a></code><span>${esc(c.m)}</span><span class="w">${esc((c.repo||"").split("/").pop())}</span></li>`).join("")}</ul>`:""}
      </div>`;
    }
    if(o.gh && (o.gh.url||"").includes("/issues/")){const g=o.gh;
      const repo=g.repo||"ge21gt-repo/treinamento";
      const cites=(g.prs||[]).filter(p=>!p.repo);
      h+=`<div class="card"><h4><span class="pill ${g.state}">${g.state==="open"?"aberta":"fechada"}</span> <a href="${g.url}" target="_blank" rel="noopener">${repo} #${g.num}</a></h4><p style="color:var(--ink);margin-bottom:10px">${esc(g.title)}</p>
      <dl class="ghis"><dt>Aberta por</dt><dd>${esc(g.user)}</dd><dt>Comentários</dt><dd>${g.comments}</dd><dt>Última atualização</dt><dd>${fmt(g.updated)}</dd>${g.closed?`<dt>Fechada em</dt><dd>${fmt(g.closed)}</dd>`:""}</dl>
      ${cites.length?`<h4 style="margin-top:12px">Pull requests que citam esta issue</h4><ul class="cm">${cites.map(p=>`<li><code>#${p.n}</code><a href="${p.url}" target="_blank" rel="noopener">${esc(p.t)}</a><span class="w">${p.merged?"merge "+fmt(p.merged):""}</span></li>`).join("")}</ul>`:""}
      <div style="margin-top:12px;display:flex;gap:8px"><a class="btn" href="${g.url}" target="_blank" rel="noopener">Abrir issue ↗</a></div></div>`;
      if(o.cat!=="done"&&g.state==="closed")h+=`<div class="card warn"><p><b style="color:var(--ink)">Divergência:</b> a issue já está fechada no GitHub, mas o card segue em "${o.st}" no Jira.</p></div>`;
    } else if(!direct.length && !linked.length){
      h+=`<div class="card warn"><h4>Sem vínculo direto no GitHub</h4><p>Este card não tem branch, commit ou PR ligado no Jira, e não achei issue correspondente no GitHub. Abaixo, os repositórios e commits recentes da plataforma <b>${P.n}</b>, para localizar o trabalho.</p></div>`;
    }
    P.repos.forEach(r=>{const c=CM[r]||[];
      h+=`<div class="card"><h4><a href="https://github.com/${r}" target="_blank" rel="noopener">github.com/${r}</a><a class="btn ghost" style="margin-left:auto;padding:3px 9px;font-size:12px" href="https://github.com/${r}/pulls" target="_blank" rel="noopener">PRs ↗</a><a class="btn ghost" style="padding:3px 9px;font-size:12px" href="https://github.com/${r}/search?q=${encodeURIComponent(o.orig||o.k)}&type=commits" target="_blank" rel="noopener">Buscar ${esc(o.orig||o.k)} ↗</a></h4>
      ${c.length?`<ul class="cm">${c.map(x=>`<li><code><a href="${x.url}" target="_blank" rel="noopener">${x.sha}</a></code><span>${esc(x.m)}</span><span class="w">${esc(x.who)} · ${fmt(x.d)}</span></li>`).join("")}</ul>`:`<p>Sem commits legíveis.</p>`}</div>`});
    if(!P.repos.length)h+=`<div class="card"><p>Não encontrei repositório desta plataforma entre os que sua conta do GitHub enxerga. Os do SIMM e do Portal IDESP devem estar em outra organização ou em outro servidor Git.</p></div>`;
    tb.innerHTML=h;
  }
  if(S.tab==="jira"){
    tb.innerHTML=`${flowLine(o)}<div class="card" data-card="${o.k}"><h4>${o.k} · ${o.t}${o.orig?` · espelho de <a href="https://grupoge21.atlassian.net/browse/${o.orig}" target="_blank" rel="noopener">${o.orig}</a>`:""}</h4><p>${esc(o.d)||"Sem descrição."}</p>
    <div class="cardacts">${cardExtras(o)}<a class="btn" href="https://grupoge21.atlassian.net/browse/${o.k}" target="_blank" rel="noopener">Abrir no Jira ↗</a><a class="btn ghost" href="https://grupoge21.atlassian.net/jira/software/c/projects/PI2/boards/351?selectedIssue=${o.k}" target="_blank" rel="noopener">Ver no board 351 ↗</a></div></div>
    <dl class="locate"><dt>Épico</dt><dd>${o.ep&&BYK[o.ep]?`<a href="#" data-go="${o.ep}">${esc(BYK[o.ep].s)}</a>`:"—"}</dd><dt>Criado</dt><dd>${fmt(o.c)}/${o.c.slice(0,4)}</dd><dt>Sprints</dt><dd>${sprintsOf(o).map(sprintLabel).join(", ")||"—"}</dd></dl>`;
  }
}
/* ---------- events ---------- */
document.addEventListener("click",e=>{
  const planBtn=e.target.closest("[data-plan]");
  if(planBtn){e.preventDefault();e.stopPropagation();openPlan(planBtn.dataset.plan);return}
  if(e.target.closest("[data-plan-close]")){closePlan();return}
  if(e.target.id==="planModal"){closePlan();return}
  if(e.target.closest("#fPlan")){S.planList=!S.planList;return render()}
  if(e.target.closest("[data-ghoff]")){S.ghOnly=false;return render()}
  const t=e.target.closest("[data-k],[data-p],[data-st],[data-v],[data-t],[data-go],[data-close],[data-step],[data-env],[data-s]");
  if(!t)return;
  if(t.dataset.close!==undefined)return close();
  if(t.dataset.step){const l=visibleOrder(),i=l.indexOf(S.sel),n=l[i+ +t.dataset.step];if(n)open(n);return}
  if(t.dataset.go){e.preventDefault();return open(t.dataset.go)}
  if(t.dataset.env){S.env[BYK[S.sel].p]=t.dataset.env;return renderTab()}
  if(t.dataset.t){S.tab=t.dataset.t;document.querySelectorAll("#tabs button").forEach(b=>b.classList.toggle("on",b.dataset.t===S.tab));return renderTab()}
  if(t.dataset.k)return open(t.dataset.k);
  if(t.dataset.p){S.plat=t.dataset.p;S.view="mapa";S.ghOnly=false;return render()}
  if(t.dataset.st){S.off.has(t.dataset.st)?S.off.delete(t.dataset.st):S.off.add(t.dataset.st);return render()}
  if(t.dataset.v){S.planList=false;S.view=t.dataset.v;if(t.dataset.gh!==undefined)S.ghOnly=t.dataset.gh==="1";history.replaceState(null,"","#"+S.view);return render()}
  if(t.dataset.s){sortD=sortK===t.dataset.s?-sortD:1;sortK=t.dataset.s;return renderLista()}
});
$("#scrim").onclick=close;
$("#q").oninput=e=>{S.q=e.target.value;if(S.q&&S.view==="home")S.view="lista";
  if(S.q&&S.view==="mapa"){const l=D.filter(vis);if(l.length&&!l.some(o=>o.p===S.plat))S.plat=l[0].p}
  render()};
$("#fSprint").onchange=e=>{S.sprint=e.target.value;render()};
$("#fOpen").onchange=e=>{S.open=e.target.checked;render()};
$("#fSys").onchange=e=>{S.sys=e.target.value;render()};
$("#fWho").onchange=e=>{S.who=e.target.value;render()};
document.addEventListener("keydown",e=>{
  if(e.key==="Escape"&&$("#planModal")&&!$("#planModal").hidden){closePlan();return}
  if(e.target.matches("input,select")){if(e.key==="Escape")e.target.blur();return}
  if(e.key==="/"){e.preventDefault();$("#q").focus();return}
  if(!S.sel)return;
  if(e.key==="Escape"){close();return}
  if(e.key==="j"||e.key==="ArrowDown"){e.preventDefault();const l=visibleOrder(),n=l[l.indexOf(S.sel)+1];n&&open(n)}
  if(e.key==="k"||e.key==="ArrowUp"){e.preventDefault();const l=visibleOrder(),n=l[l.indexOf(S.sel)-1];n&&open(n)}
  if(["1","2","3"].includes(e.key)){S.tab=STEPS[+e.key-1][0];open(S.sel)}
});
/* ---------- init ---------- */
const people=[...new Set([...D.filter(o=>o.a).map(o=>personName(o.a)),...H.map(e=>personName(e.who)).filter(Boolean)])].sort((a,b)=>a.localeCompare(b,"pt"));
people.forEach(a=>{const op=document.createElement("option");op.value=a;op.textContent=a;$("#fWho").appendChild(op)});
const sprintSel=$("#fSprint");
sprintSel.innerHTML=`<option value="">Todas as sprints</option>`+((M.sprints&&M.sprints.length?M.sprints:[{name:"Quadro Sprint 7",state:"closed"},{name:"Quadro Sprint 8",state:"active"}]).map(s=>`<option value="${esc(s.name)}">${esc(sprintLabel(s.name))}${sprintTag(s)}</option>`).join(""));
if([...sprintSel.options].some(o=>o.value===S.sprint))sprintSel.value=S.sprint;
const sysSel=$("#fSys");
Object.keys(PLAT).filter(p=>p!=="outros").forEach(p=>{const op=document.createElement("option");op.value=p;op.textContent=PLAT[p].n;sysSel.appendChild(op)});
const when=M.label?`<span class="snapsub">Atualizado em ${esc(M.label)}</span>`:"";
$("#snap").innerHTML=`<span class="snapmain">Retrato dinâmico JIRA - Github e interfaces: muda diariamente as 8h</span>${when}`;
const boot=(location.hash||"").replace("#","");
if(["home","mapa","lista","hist"].includes(boot))S.view=boot;
render();
