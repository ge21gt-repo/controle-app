/* ---------- página inicial: Planilha → Jira → GitHub ---------- */
function renderHome(){
  const l=D.filter(vis);
  const rows=planRows();
  const divs=rows.filter(r=>r.divergenceFlag==="divergente").length;
  const gh=l.filter(hasGh), clash=gh.filter(o=>/\/issues\//.test(o.gh.url||"")&&o.gh.state==="closed"&&o.cat!=="done");
  const repos=new Set(Object.values(PLAT).flatMap(p=>p.repos));
  const imp=l.filter(o=>o.st==="Impedido").length, tst=l.filter(o=>o.st==="Em testes").length;
  const scope=S.sprint?`na ${sprintLabel(S.sprint)}`:"em todas as sprints";
  const who=S.who?` · ${esc(S.who)}`:"";
  const ic={
    plan:`<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="5" y="4" width="22" height="24" rx="2" fill="none" stroke-width="2.4"/><path d="M5 11h22M12 11v17M5 18h7M5 24h7" fill="none" stroke-width="2.2"/></svg>`,
    jira:`<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="3" y="5" width="7" height="22" rx="1.5"/><rect x="12.5" y="5" width="7" height="15" rx="1.5"/><rect x="22" y="5" width="7" height="9" rx="1.5"/></svg>`,
    gh:`<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="9" cy="7" r="3"/><circle cx="9" cy="25" r="3"/><circle cx="23" cy="13" r="3"/><path d="M9 10v12M23 16c0 4-4 5-8 5h-3" fill="none" stroke-width="2.4"/></svg>`
  };
  $("#main").innerHTML=`${emptySprint()}<section class="hero2">
    <p class="hk">Como ler este painel</p>
    <h2>Siga cada tarefa da <em>planilha</em> até o <em>código</em>.</h2>
    <p class="hl">Cada item passa pela linha da planilha, pelo card no Jira e pelo que foi escrito no GitHub. Ao abrir um card, as três visões ficam nessa ordem.</p>
  </section>
  <div class="steps">
    <button class="step s1" data-v="plan">
      <span class="sn">1</span><span class="si">${ic.plan}</span>
      <span class="st2">Planilha</span><span class="sd">A linha pedida na sprint</span>
      <span class="sbig">${rows.length}</span><span class="slab">linhas ${scope}${who}</span>
      <span class="sfoot">${divs} divergentes em relação ao Jira</span>
      <span class="sgo">Ver a planilha →</span>
    </button>
    <span class="arrow" aria-hidden="true"><svg viewBox="0 0 60 24"><path d="M2 12h50M42 3l10 9-10 9" fill="none" stroke-width="2.5"/></svg></span>
    <button class="step s2" data-v="lista" data-gh="0">
      <span class="sn">2</span><span class="si">${ic.jira}</span>
      <span class="st2">Jira</span><span class="sd">O que precisa ser feito</span>
      <span class="sbig">${l.length}</span><span class="slab">cards ${scope}${who}</span>
      <span class="sfoot">${tst} em testes · ${imp} impedidos</span>
      <span class="sgo">Ver os cards →</span>
    </button>
    <span class="arrow" aria-hidden="true"><svg viewBox="0 0 60 24"><path d="M2 12h50M42 3l10 9-10 9" fill="none" stroke-width="2.5"/></svg></span>
    <button class="step s3" data-v="lista" data-gh="1">
      <span class="sn">3</span><span class="si">${ic.gh}</span>
      <span class="st2">GitHub</span><span class="sd">Onde o código está sendo escrito</span>
      <span class="sbig">${gh.length}</span><span class="slab">cards ${scope} ligados a código · ${repos.size} repositórios${who}</span>
      <span class="sfoot">${clash.length?`<b>${clash.length}</b> fechados no GitHub e abertos no Jira`:"sem divergências"}</span>
      <span class="sgo">Ver cards com código →</span>
    </button>
  </div>`;
}
