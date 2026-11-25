/* ---------- página inicial: Jira → GitHub → Plataforma ---------- */
function renderHome(){
  const l=D.filter(vis);
  const gh=l.filter(o=>o.gh), div=gh.filter(o=>o.gh.state==="closed"&&o.cat!=="done");
  const plats=Object.keys(PLAT).filter(p=>l.some(o=>o.p===p));
  const withEnv=l.filter(o=>PLAT[o.p].env.length);
  const repos=new Set(Object.values(PLAT).flatMap(p=>p.repos));
  const imp=l.filter(o=>o.st==="Impedido").length, tst=l.filter(o=>o.st==="Em testes").length;
  const ic={
    jira:`<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="3" y="5" width="7" height="22" rx="1.5"/><rect x="12.5" y="5" width="7" height="15" rx="1.5"/><rect x="22" y="5" width="7" height="9" rx="1.5"/></svg>`,
    gh:`<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="9" cy="7" r="3"/><circle cx="9" cy="25" r="3"/><circle cx="23" cy="13" r="3"/><path d="M9 10v12M23 16c0 4-4 5-8 5h-3" fill="none" stroke-width="2.4"/></svg>`,
    plat:`<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="3" y="5" width="26" height="18" rx="2" fill="none" stroke-width="2.4"/><path d="M11 28h10M16 23v5" fill="none" stroke-width="2.4"/><circle cx="16" cy="14" r="3.2"/></svg>`
  };
  $("#main").innerHTML=`${emptySprint()}<section class="hero2">
    <p class="hk">Como ler este painel</p>
    <h2>Siga cada tarefa do <em>card</em> até a <em>tela</em>.</h2>
    <p class="hl">Cada item de ${esc(sprintLabel())} passa por três lugares. Escolha por onde começar — ao abrir um card, as três visões ficam lado a lado, na mesma ordem.</p>
  </section>
  <div class="steps">
    <button class="step s1" data-v="lista" data-gh="0">
      <span class="sn">1</span><span class="si">${ic.jira}</span>
      <span class="st2">Jira</span><span class="sd">O que precisa ser feito</span>
      <span class="sbig">${l.length}</span><span class="slab">cards no board 351</span>
      <span class="sfoot">${tst} em testes · ${imp} impedidos</span>
      <span class="sgo">Ver todos os cards →</span>
    </button>
    <span class="arrow" aria-hidden="true"><svg viewBox="0 0 60 24"><path d="M2 12h50M42 3l10 9-10 9" fill="none" stroke-width="2.5"/></svg></span>
    <button class="step s2" data-v="lista" data-gh="1">
      <span class="sn">2</span><span class="si">${ic.gh}</span>
      <span class="st2">GitHub</span><span class="sd">Onde o código está sendo escrito</span>
      <span class="sbig">${gh.length}</span><span class="slab">cards ligados a issues · ${repos.size} repositórios</span>
      <span class="sfoot">${div.length?`<b>${div.length}</b> fechados no GitHub e abertos no Jira`:"sem divergências"}</span>
      <span class="sgo">Ver cards com código →</span>
    </button>
    <span class="arrow" aria-hidden="true"><svg viewBox="0 0 60 24"><path d="M2 12h50M42 3l10 9-10 9" fill="none" stroke-width="2.5"/></svg></span>
    <button class="step s3" data-v="mapa">
      <span class="sn">3</span><span class="si">${ic.plat}</span>
      <span class="st2">Plataforma</span><span class="sd">Onde a tarefa aparece no IDE SP</span>
      <span class="sbig">${plats.length}</span><span class="slab">sistemas · ${withEnv.length} cards com tela em HOM/DEV</span>
      <span class="sfoot">Treinamento, SIMM, Portal IDESP, 3D, Atendimento…</span>
      <span class="sgo">Abrir o mapa da plataforma →</span>
    </button>
  </div>
  <section class="quick">
    <h3>Ou vá direto a um sistema</h3>
    <div class="qgrid">${plats.map(p=>{const n=l.filter(o=>o.p===p);return `<button class="qp" data-p="${p}"><b>${PLAT[p].n}</b><span>${n.length} cards</span>${flow(n,"mini")}</button>`}).join("")}</div>
  </section>`;
}
