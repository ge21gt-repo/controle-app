/* Página Performance: lê data/performance/<semana>.json e desenha tudo em SVG/HTML, sem biblioteca externa. */
(function(){
const $=s=>document.querySelector(s);
const esc=s=>String(s==null?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const COL=["#E03030","#F08020","#F0D010","#57B33E","#3E3D3D"];
const URLOK=u=>/^https:\/\/(github\.com|grupoge21\.atlassian\.net)\//.test(u);
const sum=a=>a.reduce((x,y)=>x+y,0);

function legend(names){return `<div class="legend">${names.map((n,i)=>`<span><i style="background:${COL[i%COL.length]}"></i>${esc(n)}</span>`).join("")}</div>`;}

/* colunas agrupadas */
function grouped(labels,series){
  const W=640,H=260,L=34,B=34,T=14,R=8,pw=W-L-R,ph=H-B-T;
  const max=Math.max(1,...series.flatMap(s=>s.valores));
  const ceil=Math.max(4,Math.ceil(max/4)*4);
  const gw=pw/labels.length,bw=Math.min(26,(gw-10)/series.length);
  let g="";
  for(let k=0;k<=4;k++){const v=ceil*k/4,y=T+ph-ph*k/4;g+=`<line x1="${L}" x2="${W-R}" y1="${y}" y2="${y}" stroke="#E7E7E7"/><text class="ax" x="${L-6}" y="${y+4}" text-anchor="end">${Math.round(v*10)/10}</text>`;}
  labels.forEach((lb,i)=>{
    const x0=L+gw*i+(gw-bw*series.length)/2;
    series.forEach((s,j)=>{const v=s.valores[i],h=ph*v/ceil,x=x0+bw*j,y=T+ph-h;
      g+=`<rect x="${x}" y="${y}" width="${bw-2}" height="${h}" fill="${COL[j%COL.length]}" rx="2"><title>${esc(lb)} · ${esc(s.nome)}: ${v}</title></rect>`;
      if(v>0)g+=`<text x="${x+(bw-2)/2}" y="${y-3}" font-size="10.5" text-anchor="middle">${v}</text>`;});
    g+=`<text class="ax" x="${L+gw*i+gw/2}" y="${H-12}" text-anchor="middle">${esc(lb)}</text>`;});
  return `${legend(series.map(s=>s.nome))}<svg viewBox="0 0 ${W} ${H}" width="100%" role="img">${g}</svg>`;
}
/* barras empilhadas horizontais */
function stacked(cats,barras){
  const rows=barras.map(b=>({p:b.pessoa,v:b.valores,t:sum(b.valores)})).sort((a,b)=>b.t-a.t);
  const max=Math.max(1,...rows.map(r=>r.t)),W=760,L=120,R=40,rh=30,H=rows.length*rh+12,pw=W-L-R;
  let g="";
  rows.forEach((r,i)=>{let x=L;const y=6+i*rh;
    g+=`<text x="${L-8}" y="${y+17}" text-anchor="end" font-size="12.5" font-weight="700">${esc(r.p)}</text>`;
    r.v.forEach((v,j)=>{const w=pw*v/max;if(v>0){g+=`<rect x="${x}" y="${y+3}" width="${w}" height="20" fill="${COL[j%COL.length]}"><title>${esc(r.p)} · ${esc(cats[j])}: ${v}</title></rect>`;x+=w;}});
    g+=`<text x="${x+6}" y="${y+17}" font-size="11.5" class="ax">${r.t}</text>`;});
  return `${legend(cats)}<svg viewBox="0 0 ${W} ${H}" width="100%" role="img">${g}</svg>`;
}
/* mapa de calor */
function heat(cols,linhas){
  const max=Math.max(1,...linhas.flatMap(l=>l.valores));
  const cell=v=>{if(!v)return `<div class="c" style="background:#F2F2F2;color:#999">0</div>`;const a=.15+.85*v/max;return `<div class="c" style="background:rgba(224,48,48,${a.toFixed(2)});color:${a>.55?"#fff":"#1C1C1C"}">${v}</div>`;};
  return `<div class="hm" style="grid-template-columns:130px repeat(${cols.length},minmax(48px,1fr))"><div></div>${cols.map(c=>`<div class="h">${esc(c)}</div>`).join("")}${linhas.map(l=>`<div class="r">${esc(l.pessoa)}</div>${l.valores.map(cell).join("")}`).join("")}</div>`;
}
function table(cols,rows,numFrom){
  return `<div class="tblw"><table class="lst"><thead><tr>${cols.map((c,i)=>`<th class="${i>=numFrom?"n":""}">${esc(c)}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((c,i)=>`<td class="${i>=numFrom?"n":""}">${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
const SEC=[["resumo","Resumo da semana"],["resolvidos","Cards resolvidos no Jira"],["codigo","Codificação no GitHub"],["diario","Atividade por dia"],["tipos","Tipo de trabalho por pessoa"],["numeros","Números por pessoa"],["entregas","Principais entregas"]];

function render(d){
  const nm=n=>esc(n);
  const jr=d.tabelaJira.map(r=>[nm(r.pessoa),r.done,r.status,r.criados,r.comentarios,r.responsavel,r.sprint]);
  const gr=d.tabelaGithub.map(r=>[nm(r.pessoa),r.commits,r.merges,r.prs,r.prsMerge,r.revisoes,r.comentarios,r.deploys]);
  $("#perf").innerHTML=`
  <h2>${esc(d.titulo)}</h2>
  <p class="lead">${esc(d.resumo)}</p>
  <nav class="toc">${SEC.map(([id,t])=>`<a href="#p-${id}">${t}</a>`).join("")}${(d.outros||[]).map((o,i)=>`<a href="#p-outros${i}">${esc(o.titulo)}</a>`).join("")}</nav>

  <h3 id="p-resumo">Resumo da semana</h3>
  <p class="txt">${esc(d.resumoTexto)}</p>
  <div class="kpis">${d.metricas.map(m=>`<div class="kpi"><b>${esc(m.valor)}</b><span>${esc(m.rotulo)}</span><small>${esc(m.detalhe)}</small></div>`).join("")}</div>
  <div class="note"><b>O que se destaca.</b> ${esc(d.destaque)}</div>

  <h3 id="p-resolvidos">Cards resolvidos no Jira</h3>
  <p class="cap">Quem moveu o card no Jira, em ${esc(d.rotulo)} (horário de Brasília)</p>
  <div class="two"><div class="card">${grouped(d.resolvidos.rotulos,d.resolvidos.series)}</div>
  <div class="card"><dl class="notes">${d.resolvidos.notas.map(n=>`<dt>${esc(n[0])}</dt><dd>${esc(n[1])}</dd>`).join("")}</dl></div></div>

  <h3 id="p-codigo">Codificação no GitHub</h3>
  <p class="cap">${esc(d.codigo.legenda)}</p>
  <div class="card">${grouped(d.codigo.rotulos,d.codigo.series)}</div>
  <p class="txt">${esc(d.codigo.texto)}</p>

  <h3 id="p-diario">Atividade por dia</h3>
  <p class="cap">${esc(d.diario.legenda)}</p>
  <div class="card">${heat(d.diario.colunas,d.diario.linhas)}</div>
  <p class="txt">${esc(d.diario.texto)}</p>

  <h3 id="p-tipos">Tipo de trabalho por pessoa</h3>
  <p class="cap">${esc(d.tipos.legenda)}</p>
  <div class="card">${stacked(d.tipos.categorias,d.tipos.barras)}</div>
  <p class="txt">${esc(d.tipos.texto)}</p>

  <h3 id="p-numeros">Números por pessoa</h3>
  <h4>Jira (PI2)</h4>
  ${table(["Pessoa","Para Done","Mudanças de status","Cards criados","Comentários","Trocas de responsável","Ajustes de sprint"],jr,1)}
  <h4>GitHub e deploys</h4>
  ${table(["Pessoa","Commits","Commits de merge","PRs abertos","PRs com merge","Revisões","Comentários","Deploys"],gr,1)}
  <p class="cap" style="margin-top:8px">${esc(d.notaGithub||"Os deploys contam execuções de workflow com sucesso, atribuídas a quem disparou.")}</p>

  <h3 id="p-entregas">Principais entregas</h3>
  ${table(["Pessoa","Entrega","Link"],d.entregas.map(e=>[esc(e[0]),esc(e[1]),URLOK(e[2])?`<a href="${esc(e[2])}" target="_blank" rel="noopener">${esc(e[2].replace("https://","").replace("grupoge21.atlassian.net/browse/","Jira ").replace("github.com/ge21gt-repo/",""))}</a>`:""]),9)}

  ${(d.outros||[]).map((o,i)=>`
  <h3 id="p-outros${i}">${esc(o.titulo)}</h3>
  <p class="cap">${esc(o.autor)}${o.data?", "+esc(o.data):""}</p>
  ${o.paragrafos.map(t=>`<p class="txt">${esc(t)}</p>`).join("")}
  ${o.grafico?`<div class="card" style="margin-top:12px"><p class="cap">${esc(o.grafico.legenda)}</p>${grouped(o.grafico.rotulos,o.grafico.series)}</div>`:""}
  ${o.link?`<p class="txt"><a href="${esc(o.link[1])}" target="_blank" rel="noopener">${esc(o.link[0])}: ${esc(o.link[1])}</a></p>`:""}`).join("")}

  <p class="cap" style="margin-top:14px">Fontes: ${d.fontes.map(esc).join(" · ")}</p>`;
  $("#pGerado").textContent="Gerado em "+d.geradoEm.split("-").reverse().join("/");
  document.title=d.titulo+" · Painel IDESP 2026";
}
async function load(id){
  try{const r=await fetch("data/performance/"+id+".json",{cache:"no-cache",credentials:"same-origin"});if(!r.ok)throw new Error(r.status);render(await r.json());}
  catch(e){$("#perf").innerHTML=`<p class="hint">Não foi possível carregar os dados da semana ${esc(id)} (${esc(e.message)}).</p>`;}
}
async function init(){
  try{
    const r=await fetch("data/performance/index.json",{cache:"no-cache",credentials:"same-origin"});if(!r.ok)throw new Error(r.status);
    const ix=await r.json(),sel=$("#pSemana");
    const ws=ix.semanas.slice().sort((a,b)=>b.id.localeCompare(a.id));
    sel.innerHTML=ws.map(w=>`<option value="${esc(w.id)}">${esc(w.rotulo)}</option>`).join("");
    const hash=location.hash.replace("#","");
    sel.value=ws.some(w=>w.id===hash)?hash:ws[0].id;
    sel.onchange=()=>{history.replaceState(null,"","#"+sel.value);load(sel.value);};
    load(sel.value);
  }catch(e){$("#perf").innerHTML=`<p class="hint">Não foi possível carregar a lista de semanas (${esc(e.message)}).</p>`;}
}
init();
})();
