/* Shared behaviour for every page: route of pages, notes, drawings, verse marks. */
{
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const rng=seed=>{let s=seed;return()=>(s=s*16807%2147483647)/2147483647};
const f=n=>n.toFixed(1);
const store={get(k){try{return localStorage.getItem('gs:'+k)}catch(e){return null}},set(k,v){try{localStorage.setItem('gs:'+k,v)}catch(e){}}};
const LIB=window.LIB||{questions:[],terms:[],threads:[]};
LIB.compositions=LIB.compositions||[];
/* a page belongs to a question (data-q) or to a composition study (data-c); both are read a page at a time */
const B=document.body, CID=B.dataset.c, QID=B.dataset.q||CID, PN=+B.dataset.p||0, ROOT=B.dataset.root||'';
const cById=id=>LIB.compositions.find(c=>c.id===id);
const Q=CID?cById(CID):LIB.questions.find(q=>q.id===QID);
const qById=id=>LIB.questions.find(q=>q.id===id);
/* a packed copy (tools/pack_artifact.py) keeps a question and its follow-ups in one file, the page named after # */
const PACK=B.dataset.pack==='1';
/* and gathers compositions several to a file: LIB.cfile says which file holds which */
const cFile=id=>(LIB.cfile&&LIB.cfile[id])||id;
const pageHref=(id,p)=>{if(cById(id))return PACK?`${ROOT}c/${cFile(id)}.html#${id}-p${p}`:`${ROOT}c/${id}/${p}.html`;
  if(!PACK)return `${ROOT}q/${id}/${p}.html`;
  const q=LIB.questions.find(x=>x.id===id);return `${ROOT}q/${(q&&q.parent)||id}.html#${id}-p${p}`};
const ord=q=>String(q.n).split('.').map(Number);
LIB.questions.sort((a,b)=>{const x=ord(a),y=ord(b);return (x[0]-y[0])||((x[1]||0)-(y[1]||0))});
const kidsOf=id=>LIB.questions.filter(q=>q.parent===id);
const qLabel=q=>q.kind==='c'?'Composition':(q.parent?'Follow-up ':'Question ')+q.n;
LIB.compositions.sort((a,b)=>a.order-b.order);

/* rubric dandas */
$$('.verse blockquote p').forEach(p=>{p.innerHTML=p.innerHTML.replace(/\s*(॥(?:[੦-੯]+॥)?)/g,(_,m)=>'&nbsp;<i class="d">'+m+'</i>')});

/* route of pages */
if(Q&&PN){
  store.set(`seen:${QID}:${PN}`,'1');
  const st=$('#steps');
  if(st)st.innerHTML=Q.pages.map((p,i)=>{const n=i+1,cur=n===PN,seen=store.get(`seen:${QID}:${n}`);
    return `<li class="${cur?'cur':''}${seen?' seen':''}"><a href="${pageHref(QID,n)}"${cur?' aria-current="page"':''} title="${esc(p.t)}"><b>${n}</b><span>${esc(p.s)}</span></a></li>`}).join('');
  /* a long route (a composition has a page for each section) shows numbers only, in one row that scrolls */
  if(st&&Q.pages.length>8){st.classList.add('many');const c=$('.cur',st);if(c)st.scrollLeft=c.offsetLeft-st.clientWidth/2+c.offsetWidth/2}
  const cr=$('#qnum');if(cr)cr.textContent=`${qLabel(Q)}, page ${PN} of ${Q.pages.length}`;
  /* a study of many parts has a contents page; every other page of it links there */
  if(cr&&Q.contents&&PN!==Q.contents){const a=document.createElement('a');a.href=pageHref(QID,Q.contents);a.textContent='Contents';cr.append(' · ',a)}
  const pg=Q.pages[PN-1], pz=$('#pause');
  if(pz&&pg&&(pg.prompt||pg.note)){
    const key=`note:${QID}:${PN}`;
    pz.innerHTML=`<h2>Pause before turning the page</h2>${pg.prompt?`<p class="prompt">${esc(pg.prompt)}</p>`:''}<label for="note">Your thoughts, kept in this browser only</label><textarea id="note" spellcheck="true"></textarea><p class="saved" id="saved"></p>`;
    const ta=$('#note'),sv=$('#saved');ta.value=store.get(key)||'';
    let t;ta.addEventListener('input',()=>{store.set(key,ta.value);clearTimeout(t);sv.textContent='Saved';t=setTimeout(()=>sv.textContent='',1600)});
  }else if(pz)pz.hidden=true;
  const pn=$('#pnav');
  if(pn&&CID){const prev=Q.pages[PN-2],next=Q.pages[PN],nc=LIB.compositions[LIB.compositions.indexOf(Q)+1],home=`${ROOT}index.html#compositions`;
    pn.innerHTML=(prev?`<a href="${pageHref(QID,PN-1)}"><small>Previous page</small>← ${esc(prev.t)}</a>`:`<a href="${home}"><small>Library</small>← All compositions</a>`)+
      (next?`<a class="next" href="${pageHref(QID,PN+1)}"><small>Next page</small>${esc(next.t)} →</a>`:nc?`<a class="next" href="${pageHref(nc.id,1)}"><small>Next composition</small><span lang="pa">${esc(nc.title)}</span> →</a>`:`<a class="next" href="${home}"><small>Finished this composition</small>Back to all compositions →</a>`);}
  else if(pn){const prev=Q.pages[PN-2],next=Q.pages[PN],fam=kidsOf(Q.parent||Q.id),nq=Q.parent?fam[fam.indexOf(Q)+1]:fam[0];
    pn.innerHTML=(prev?`<a href="${pageHref(QID,PN-1)}"><small>Previous page</small>← ${esc(prev.t)}</a>`:`<a href="${ROOT}index.html"><small>Library</small>← All questions</a>`)+
      (next?`<a class="next" href="${pageHref(QID,PN+1)}"><small>Next page</small>${esc(next.t)} →</a>`:nq?`<a class="next" href="${pageHref(nq.id,1)}"><small>Next: ${qLabel(nq).toLowerCase()}</small>${esc(nq.title)} →</a>`:`<a class="next" href="${ROOT}index.html"><small>Finished this question</small>Back to all questions →</a>`);}
  const mn=$('#mynotes');
  if(mn)mn.innerHTML=Q.pages.map((p,i)=>p.prompt||p.note?[p,i+1]:null).filter(Boolean).map(([p,n])=>{const v=store.get(`note:${QID}:${n}`);
    return `<div><b><a href="${pageHref(QID,n)}">Page ${n}</a>: ${esc(p.prompt||p.t)}</b>${v&&v.trim()?`<p>${esc(v)}</p>`:`<p class="empty">Nothing written yet.</p>`}</div>`}).join('');
}

/* a question or a composition that a composition study compares itself with links to that page;
   the few such links are a small list of their own (assets/lib-clinks.js), fetched only here */
if(Q&&PN&&(PN===1||PN===Q.pages.length)){
  const cHref=(id,p)=>PACK?`${ROOT}c/${cFile(id)}.html#${id}-p${p}`:`${ROOT}c/${id}/${p}.html`;
  const show=()=>{const hits=(LIB.clinks||[]).filter(l=>l.from!==QID&&(CID?l.c===QID:l.q===QID));
    const pn=$('#pnav');if(!hits.length||!pn||$('.also'))return;
    const box=document.createElement('p');box.className='note also';
    box.innerHTML=`<b>Taken up in a composition study</b>`+hits.map(l=>`<a href="${cHref(l.from,l.p)}"><span lang="pa">${esc(l.title)}</span>, page ${l.p}: ${esc(l.t)}</a>`).join('');
    pn.before(box)};
  if(LIB.clinks)show();
  else{const sc=document.createElement('script');sc.src=`${ROOT}assets/lib-clinks.js`;sc.charset='utf-8';sc.onload=show;document.head.appendChild(sc)}
}

/* verse ↔ table linking */
$$('[data-k]').forEach(el=>{
  const lit=v=>$$(`[data-k="${el.dataset.k}"]`).forEach(x=>x.classList.toggle('lit',v));
  el.addEventListener('mouseenter',()=>lit(true));el.addEventListener('mouseleave',()=>lit(false));
  el.addEventListener('focus',()=>lit(true));el.addEventListener('blur',()=>lit(false));
});

/* the field of Hukam: data-mode claim|know, data-claims, data-wall */
const CL=['my understanding is final','my achievement is mine alone','my wishes should decide','the whole has gone wrong'];
const person=(x,y,k,o)=>`<g class="pp" transform="translate(${f(x)} ${f(y)}) scale(${k.toFixed(2)})" opacity="${o.toFixed(2)}"><circle cy="-11" r="4.2"/><path d="M-6.5 3c0-8 2.6-11 6.5-11s6.5 3 6.5 11z"/></g>`;
$$('.hfig').forEach((hf,ix)=>{
  const hs=hf.querySelector('svg'), claims=hf.dataset.claims!=='no', wallOn=hf.dataset.wall!=='no';
  hs.classList.toggle('open',hf.dataset.mode==='know');
  const draw=()=>{
    const W=hf.clientWidth,H=hf.clientHeight;if(!W||!H)return;
    const r=rng(11),wide=W>=700;
    const cx=wide?W*.6:W*.5, cy=H*(wide?.54:.53), R=Math.max(50,Math.min(84,Math.min(W,H)*.17));
    const sx=W*1.08, sy=-H*.9, d0=Math.hypot(sx-W,sy), d1=Math.hypot(sx,H-sy);
    let arcs='';for(let d=d0;d<d1;d+=24)arcs+=`<circle class="arc" cx="${f(sx)}" cy="${f(sy)}" r="${f(d)}"/>`;
    let wall='',ego='';
    if(wallOn){const n=Math.round(R/3.6);
      for(let k=0;k<2;k++)for(let i=0;i<n;i++){
        const a=(i+k*.5)/n*2*Math.PI, rr=R+k*14, bx=cx+Math.cos(a)*rr, by=cy+Math.sin(a)*rr, bw=2*Math.PI*rr/n*.86, far=24+r()*44;
        wall+=`<g class="blk" style="--dx:${f(Math.cos(a)*far)}px;--dy:${f(Math.sin(a)*far)}px;transition-delay:${(r()*.3).toFixed(2)}s"><rect x="${f(-bw/2)}" y="-6.5" width="${f(bw)}" height="13" rx="2" transform="translate(${f(bx)} ${f(by)}) rotate(${f(a*180/Math.PI+90)})"/></g>`;}
      [.38,.56,.74].forEach(q=>ego+=`<circle class="ego" cx="${f(cx)}" cy="${f(cy)}" r="${f(R*q)}"/>`);}
    const ex=claims?(wide?R+225:Math.max(R+30,118)):R+30, ey=claims?(wide?R+34:R+54):R+30;
    let folk='',cnt=Math.max(22,Math.min(140,Math.round(W*H/6500))),tries=0;
    while(cnt>0&&tries<3000){tries++;
      const x=8+r()*(W-16), y=H*.1+r()*(H*.86);
      if(((x-cx)/ex)**2+((y-cy)/ey)**2<1)continue;
      folk+=person(x,y+6,.75+r()*.45,.45+r()*.45);cnt--;}
    const pos=wide?[[cx-R-30,cy-R*.5,'end',0],[cx+R+30,cy-R*.5,'start',1],[cx-R-30,cy+R*.68,'end',2],[cx+R+30,cy+R*.68,'start',3]]
                  :[[cx,cy-R-30,'middle',0],[cx,cy+R+42,'middle',3]];
    const cl=claims?pos.map(([x,y,a,i])=>`<text class="claim" x="${f(x)}" y="${f(y)}" text-anchor="${a}">${CL[i]}</text>`).join(''):'';
    hs.setAttribute('viewBox',`0 0 ${W} ${H}`);
    hs.innerHTML=`<defs><linearGradient id="hfg${ix}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset=".32" stop-color="#fff"/></linearGradient><mask id="hfm${ix}"><rect width="${W}" height="${H}" fill="url(#hfg${ix})"/></mask></defs>${wall}${ego}<g mask="url(#hfm${ix})">${arcs}</g>${folk}${person(cx,cy+12,2.2,1)}${cl}`;
  };
  const ro=new ResizeObserver(draw);ro.observe(hf);
  const seg=hf.parentElement.querySelector('.seg'), cap=hf.parentElement.querySelector('.fcap[aria-live]');
  if(seg)$$('button',seg).forEach(b=>b.addEventListener('click',()=>{
    $$('button',seg).forEach(x=>x.setAttribute('aria-pressed',x===b));
    hs.classList.toggle('open',b.dataset.m==='know');if(cap&&b.dataset.cap)cap.textContent=b.dataset.cap;
  }));
});

/* the scribe's page */
const mf=$('#msfig');
if(mf){
  const msv=mf.querySelector('svg');let mstate='conceal';
  const word=(x,y,w,r,cls)=>{
    let d=`M${f(x)} ${f(y)}h${f(w)}`, px=x+3;
    while(px<x+w-3){const h=8+r()*7,t=r();
      if(t<.45)d+=`M${f(px)} ${f(y)}v${f(h)}`;
      else if(t<.8)d+=`M${f(px)} ${f(y)}v${f(h*.55)}q0 ${f(h*.45)} 3.5 ${f(h*.45)}`;
      else d+=`M${f(px-1)} ${f(y+3)}q4 0 4 ${f(h*.5)}t-4 ${f(h*.5)}`;
      if(r()<.12)d+=`M${f(px-2)} ${f(y-2)}q3 -6 7 -3`;
      px+=6+r()*4;}
    return `<path class="${cls}" d="${d}"/>`;};
  const drawMs=()=>{
    const W=mf.clientWidth,H=mf.clientHeight;if(!W||!H)return;
    const r=rng(5),m=14,x0=m+26,x1=W-m-26,top=m+40,bot=H-m-64,L=4,step=(bot-top)/(L-1),gw=58;
    let s=`<rect class="pg" x="${m}" y="${m}" width="${W-2*m}" height="${H-2*m}" rx="3"/><rect class="fr" x="${m+7}" y="${m+7}" width="${W-2*m-14}" height="${H-2*m-14}"/><rect class="fr2" x="${m+11}" y="${m+11}" width="${W-2*m-22}" height="${H-2*m-22}"/>`;
    let gx=0,gy=0;
    for(let l=0;l<L;l++){const y=top+l*step;let x=x0;const end=l===L-1?x1-gw-12:x1;
      while(x<end-14){let w=26+r()*54;if(x+w>end)w=end-x;if(w<16)break;s+=word(x,y,w,r,'ink');x+=w+12;}
      if(l===L-1){gx=x;gy=y;}}
    const cxg=gx+gw/2, rr=rng(23);
    if(mstate==='conceal')s+=`<rect class="gap" x="${f(gx-4)}" y="${f(gy-7)}" width="${gw+8}" height="26" rx="3"/><ellipse class="smudge" cx="${f(cxg)}" cy="${f(gy+7)}" rx="${gw*.72}" ry="13"/>`;
    if(mstate==='resent')s+=`<rect class="gap" x="${f(gx-4)}" y="${f(gy-7)}" width="${gw+8}" height="26" rx="3"/><path class="pencil" d="M${f(cxg-7)} ${f(gy+30)}l7 -9l7 9"/><text class="pt" x="${f(Math.min(x1,cxg+40))}" y="${f(gy+52)}" text-anchor="end">who asked you?</text>`;
    if(mstate==='repair'||mstate==='after')s+=word(gx+4,gy-26,gw-8,rr,'rubw')+`<path class="rubw" d="M${f(cxg-7)} ${f(gy+26)}l7 -9l7 9"/><text class="rt" x="${f(x1)}" y="${f(gy+50)}" text-anchor="end">checked against the source ✓</text>`;
    if(mstate==='after'){const bw=Math.min(210,W*.5);s+=`<rect class="bub" x="${x0-6}" y="${f(gy+30)}" width="${f(bw)}" height="28" rx="14"/><text class="it" x="${f(x0+8)}" y="${f(gy+49)}">look how humble I am</text>`;}
    msv.setAttribute('viewBox',`0 0 ${W} ${H}`);msv.innerHTML=s;};
  const mro=new ResizeObserver(drawMs);mro.observe(mf);
  $$('.mside button').forEach(b=>b.addEventListener('click',()=>{
    mstate=b.dataset.s;$$('.mside button').forEach(x=>x.setAttribute('aria-pressed',x===b));
    $('#mcap').textContent=b.dataset.cap;drawMs();}));
}

/* library home */
const progress=q=>{const seen=q.pages.map((p,i)=>!!store.get(`seen:${q.id}:${i+1}`)),n=seen.filter(Boolean).length;return{seen,n,next:seen.indexOf(false)+1||1,done:n===q.pages.length}};
const ql=$('#qlist');
/* one row per question; a row opens to its pages and follow-ups. The question being read is open to begin with. */
const tops=LIB.questions.filter(q=>!q.parent), reading=q=>{const p=progress(q);return p.n>0&&!p.done};
const openQ=tops.find(q=>reading(q)||kidsOf(q.id).some(reading))||tops[0], many=(n,w)=>`${n} ${w}${n===1?'':'s'}`;
if(ql)ql.innerHTML=tops.map(q=>{
  const {seen,n,next,done}=progress(q), kids=kidsOf(q.id);
  const go=n===0?`Begin with page 1`:done?`Read again from page 1`:`Continue with page ${next}`;
  const hay=[q.title,...(q.lines||[]),...kids.map(k=>k.title)].join(' \n ').toLowerCase();
  return `<details class="qrow" data-hay="${esc(hay)}"${q===openQ?' open':''}><summary><b>Question ${esc(q.n)}</b><span>${esc(q.title)}</span><i>${kids.length?many(kids.length,'follow-up')+', ':''}${n?`${n} of ${q.pages.length} pages read`:many(q.pages.length,'page')}</i></summary><article class="qcard"><div>${q.lines.map((l,i)=>{const w=(q.where||[])[i];return `<p class="gl${w?' w':''}" lang="pa">${esc(l)}</p>${w?`<p class="glw">${esc(w)}</p>`:''}`}).join('')}<p class="src">${q.source?esc(q.source)+', in ':'In '}${q.pages.length} pages. ${n} read so far.${q.status?` <span class="tag">${esc(q.status)}.</span>`:''}</p><a class="go" href="${pageHref(q.id,done?1:next)}">${go} →</a></div>
  <ol>${q.pages.map((p,i)=>`<li class="${seen[i]?'seen':''}"><a href="${pageHref(q.id,i+1)}"><span>${i+1}</span><span>${esc(p.t)}</span><i>${seen[i]?'read':''}</i></a></li>`).join('')}</ol>${kids.length?`<div class="kids"><h4>Follow-up questions</h4>${kids.map(k=>{const p=progress(k);
    return `<a href="${pageHref(k.id,p.done?1:p.next)}" data-t="${esc(k.title.toLowerCase())}"><b>${esc(k.n)}</b><span>${esc(k.title)}</span><i>${p.n} of ${k.pages.length} pages read</i></a>`}).join('')}</div>`:''}</article></details>`}).join('');
/* compositions, in the order they stand in SGGS, gathered under the part of it they stand in. A part of many
   compositions writes its rows when it is first opened, and a row writes its card when it is first opened. */
const cl=$('#clist'), CS=LIB.compositions;
if(cl&&CS.length){
  const angs=c=>(c.ang.match(/\d+/g)||[]).map(Number);
  const crow=c=>{const n=progress(c).n, where=[c.part,c.ang].filter(Boolean).join(', ');
    return `<details class="qrow crow" data-c="${esc(c.id)}"><summary><b><span lang="pa">${esc(c.label)}</span> · ${esc(where)}</b><span class="g" lang="pa">${esc(c.title)}</span><i>${n?`${n} of ${c.pages.length} pages read`:many(c.pages.length,'page')}</i></summary></details>`};
  const ccard=c=>{const {seen,n,next,done}=progress(c), where=[c.part,c.ang].filter(Boolean).join(', ');
    const go=n===0?`Begin with page 1`:done?`Read again from page 1`:`Continue with page ${next}`;
    return `<article class="qcard"><div><p class="gl w" lang="pa">${esc(c.title)}</p><p class="glw"><span lang="pa">${esc(c.label)}</span>, ${esc(where)}</p>${c.asks?`<p class="asks">${esc(c.asks)}</p>`:''}<p class="src">In ${c.pages.length} pages, one for each section of the study. ${n} read so far.${c.status?` <span class="tag">${esc(c.status)}.</span>`:''}</p><a class="go" href="${pageHref(c.id,done?1:next)}">${go} →</a></div>
  <ol>${c.pages.map((p,i)=>`<li class="${seen[i]?'seen':''}"><a href="${pageHref(c.id,i+1)}"><span>${i+1}</span><span>${esc(p.t)}</span><i>${seen[i]?'read':''}</i></a></li>`).join('')}</ol></article>`};
  const groups=[];CS.forEach(c=>{let g=groups.find(x=>x.name===c.group);if(!g)groups.push(g={name:c.group,list:[]});g.list.push(c)});
  const going=CS.filter(c=>{const p=progress(c);return p.n>0&&!p.done}).slice(0,3);
  cl.innerHTML=(going.length?`<div class="cgoing"><h3>Where you left off</h3><div class="qrows">${going.map(crow).join('')}</div></div>`:'')+
    groups.map((g,i)=>{const a=g.list.flatMap(angs),lo=Math.min(...a),hi=Math.max(...a),few=g.list.length<=8||groups.length===1;
      return `<details class="cgroup" data-g="${i}"${few?' open data-done="1"':''}><summary><b>${esc(g.name)}</b><span>${many(g.list.length,'composition')} · SGGS Ang${lo===hi?' '+lo:'s '+lo+'-'+hi}</span></summary><div class="qrows crows">${few?g.list.map(crow).join(''):''}</div></details>`}).join('');
  document.addEventListener('toggle',e=>{const d=e.target;if(!d.open||!d.matches||!d.matches('.crow,.cgroup'))return;
    if(d.matches('.crow')){const c=cById(d.dataset.c);if(c&&!$('.qcard',d))d.insertAdjacentHTML('beforeend',ccard(c))}
    else if(!d.dataset.done){d.dataset.done='1';$('.crows',d).innerHTML=groups[+d.dataset.g].list.map(crow).join('')}},true);
  /* find a composition: by an Ang it stands on, by words of its opening line, or by a word of a page title */
  const cfind=$('#cfind'), cfound=$('#cfound'), cnone=$('#cnone');let hay=null;
  if(cfind&&cfound)cfind.addEventListener('input',()=>{
    const s=cfind.value.trim().toLowerCase();
    if(!s){cfound.innerHTML='';cl.hidden=false;if(cnone)cnone.hidden=true;return}
    if(!hay)hay=CS.map(c=>[c.title,c.label,c.group,c.part,c.asks,...c.pages.map(p=>p.t)].join(' \n ').toLowerCase());
    const num=/^\d{1,4}$/.test(s)?+s:null;
    const hits=CS.filter((c,i)=>{if(num===null)return hay[i].includes(s);const a=angs(c);return a.length>0&&num>=a[0]&&num<=a[a.length-1]});
    cl.hidden=true;if(cnone)cnone.hidden=hits.length>0;
    cfound.innerHTML=hits.length?`<p class="intro">${many(hits.length,'composition')}${num!==null?` on SGGS Ang ${num}`:''}${hits.length>40?'. The first 40 are shown':''}.</p><div class="qrows">${hits.slice(0,40).map(crow).join('')}</div>`:'';
  });
}
const cc=$('#ccount');
if(cc&&CS.length)cc.textContent=`${many(CS.length,'composition')} studied so far. Each study takes one composition whole and reads it a section at a time.`;
/* the lists above are written after the page loads, so a link to a part of this page is followed again now */
if((ql||cl)&&location.hash.length>1){const part=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(part)part.scrollIntoView()}
const qfind=$('#qfind'), qnone=$('#qnone');
if(ql&&qfind)qfind.addEventListener('input',()=>{
  const s=qfind.value.trim().toLowerCase();let shown=0;
  $$('.qrow',ql).forEach(r=>{const hit=!s||r.dataset.hay.includes(s);r.hidden=!hit;if(hit)shown++;
    $$('.kids a',r).forEach(a=>a.classList.toggle('hit',!!s&&a.dataset.t.includes(s)))});
  if(qnone)qnone.hidden=shown>0;
});
const qc=$('#qcount');
if(qc){const top=LIB.questions.filter(q=>!q.parent).length,kids=LIB.questions.length-top,m=LIB.meta,pl=(n,w)=>`${n.toLocaleString('en')} ${w}${n===1?'':'s'}`;
  qc.textContent=`${pl(top,'question')}${kids?` and ${pl(kids,'follow-up')}`:''} studied so far.`+(m?` The full list holds ${pl(m.central,'question')} and ${pl(m.followups,'follow-up')}.`:' More are added as they are studied.');}
const tl=$('#terms');
if(tl){const tm=new Map();
  LIB.terms.forEach(t=>{const o=tm.get(t.g);if(!o)tm.set(t.g,{g:t.g,e:t.e,refs:[...t.refs]});else t.refs.forEach(r=>{if(!o.refs.some(x=>x[0]===r[0]&&x[1]===r[1]))o.refs.push(r)})});
  tl.innerHTML=[...tm.values()].map(t=>`<div><b lang="pa">${esc(t.g)}</b><span>${esc(t.e)}</span><br>${t.refs.map(([id,p])=>{const q=qById(id);return q?`<a href="${pageHref(id,p)}">Q${esc(q.n)}, page ${p}</a>`:''}).join('')}</div>`).join('');}
const th=$('#threads');
if(th){const gs=new Map();   /* gathered under each question, with the threads of its follow-ups */
  LIB.threads.forEach(t=>{const s=qById(t.from[0]);if(!s)return;const top=s.parent||s.id;if(!gs.has(top))gs.set(top,[]);gs.get(top).push([s,t])});
  th.innerHTML=LIB.questions.filter(q=>gs.has(q.id)).map(q=>{const list=gs.get(q.id);
    return `<li><details><summary><b>${qLabel(q)}</b><span>${esc(q.title)}</span><i>${list.length} open</i></summary><ul>${list.map(([s,t])=>`<li><span>${esc(t.t)}</span><a href="${pageHref(s.id,t.from[1])}">${s.parent?esc(s.n)+', ':''}page ${t.from[1]}</a></li>`).join('')}</ul></details></li>`}).join('');}

/* moving pictures: marks sweep in, drawings build up, walks play once, small drawings move while on screen.
   Nothing here hides words: a figure below the screen only holds back its emphasis (.v-pre) until it arrives (.v-go). */
const calm=matchMedia('(prefers-reduced-motion: reduce)').matches, canWatch='IntersectionObserver' in window;
const arrive=canWatch&&!calm?new IntersectionObserver(es=>es.forEach(e=>{if(!e.isIntersecting)return;
  arrive.unobserve(e.target);e.target.classList.remove('v-pre');e.target.classList.add('v-go');e.target.dispatchEvent(new CustomEvent('gs:arrive'))}),{threshold:.2,rootMargin:'0px 0px -8% 0px'}):null;
const watch=el=>{if(!arrive)return;if(el.getBoundingClientRect().top>innerHeight*.92)el.classList.add('v-pre');arrive.observe(el)};
$$('.verse').forEach(v=>{const h=$$('.hl',v);if(!h.length)return;h.forEach((x,i)=>x.style.setProperty('--i',Math.min(i,14)));watch(v)});
$$('.sfig').forEach(fg=>{const bits=$$('svg *',fg).filter(x=>!/^(g|svg|title|desc|defs|tspan)$/.test(x.tagName));if(!bits.length)return;
  const step=Math.min(110,2400/bits.length);bits.forEach((x,i)=>{x.classList.add('bi');x.style.animationDelay=Math.round(i*step)+'ms'});watch(fg)});
$$('.jmap,.tally').forEach(watch);
if(canWatch&&!calm){const live=new IntersectionObserver(es=>es.forEach(e=>e.target.classList.toggle('v-run',e.isIntersecting)),{threshold:.5});$$('.pic').forEach(x=>live.observe(x))}

/* a map of a composition: a cell and its entries light each other */
$$('.jmap').forEach(m=>{
  const cells=$$('.jm .m',m),rows=$$('.jl li',m),of=el=>el.dataset.m.split(' ');
  const light=ids=>{cells.forEach(c=>c.classList.toggle('lit',of(c).some(i=>ids.includes(i))));rows.forEach(r=>r.classList.toggle('lit',ids.includes(r.dataset.m)))};
  [...cells,...rows].forEach(el=>{const on=()=>light(of(el)),off=()=>light([]);
    el.addEventListener('mouseenter',on);el.addEventListener('mouseleave',off);el.addEventListener('focus',on);el.addEventListener('blur',off);
    el.addEventListener('click',()=>{on();if(el.tagName==='BUTTON'){const r=rows.find(x=>of(el).includes(x.dataset.m));if(r&&r.getBoundingClientRect().bottom>innerHeight)r.scrollIntoView({block:'nearest',behavior:calm?'auto':'smooth'})}})});
});

/* a walk: one step at a time, with a caption; plays once when it comes on screen, then the reader steers */
$$('.walk').forEach(w=>{
  const list=$('.ws',w),steps=$$('li',list);if(!steps.length)return;
  const lit=$$('[data-s]',w).map(el=>[el,el.dataset.s.split(' ').map(Number)]),pick=w.dataset.mode==='pick';
  const bar=document.createElement('div');bar.className='wc';bar.setAttribute('role','group');bar.setAttribute('aria-label',pick?'Choose a reading':'Steps');
  const chips=steps.map((li,i)=>{const b=document.createElement('button');b.type='button';b.textContent=$('b',li).textContent.replace(/[.:]$/,'');b.setAttribute('aria-pressed','false');if(/^[\u0A00-\u0A7F\s,…]+$/.test(b.textContent))b.classList.add('g');bar.appendChild(b);return b});
  let pb=null;if(!pick&&!calm&&steps.length>1){pb=document.createElement('button');pb.type='button';pb.className='pl';pb.textContent='Play';bar.appendChild(pb)}
  const dock=document.createElement('div');dock.className='wk';list.before(dock);dock.append(bar,list);w.classList.add('js');
  let cur=0,timer=null;
  const fit=()=>{steps.forEach(li=>li.hidden=false);list.style.minHeight='';const h=Math.max(...steps.map(li=>li.offsetHeight));list.style.minHeight=h+'px';steps.forEach((li,j)=>li.hidden=j!==cur)};
  const show=i=>{cur=i;steps.forEach((li,j)=>li.hidden=j!==i);lit.forEach(([el,s])=>el.classList.toggle('on',s.includes(i)));chips.forEach((b,j)=>{b.setAttribute('aria-pressed',j===i);b.classList.remove('t')})};
  const see=()=>{const hit=lit.find(([,s])=>s.includes(cur));if(!hit)return;const sc=hit[0].closest('.scroll');
    if(sc){const a=hit[0].getBoundingClientRect(),b=sc.getBoundingClientRect();if(a.left<b.left||a.right>b.right)sc.scrollTo({left:Math.max(0,sc.scrollLeft+a.left-b.left-12),behavior:calm?'auto':'smooth'})}
    const r=hit[0].getBoundingClientRect(),d=dock.getBoundingClientRect();
    if(r.top<8||r.bottom>Math.min(innerHeight,d.top)-8)hit[0].scrollIntoView({block:'center',behavior:calm?'auto':'smooth'})};
  const onScreen=()=>{const r=w.getBoundingClientRect();return r.bottom>140&&r.top<innerHeight-140};
  const stop=()=>{clearTimeout(timer);timer=null;chips.forEach(b=>b.classList.remove('t'));if(pb)pb.textContent=cur>=steps.length-1?'Play again':'Play'};
  const tick=()=>{const d=Math.max(2800,steps[cur].textContent.length*52);chips[cur].style.setProperty('--d',d+'ms');chips[cur].classList.add('t');
    timer=setTimeout(()=>{if(cur>=steps.length-1||!onScreen()){stop();return}show(cur+1);see();tick()},d)};
  const play=()=>{stop();if(cur>=steps.length-1)show(0);if(pb)pb.textContent='Pause';tick()};
  chips.forEach((b,i)=>b.addEventListener('click',()=>{stop();list.setAttribute('aria-live','polite');show(i);see()}));
  if(pb)pb.addEventListener('click',()=>timer?stop():play());
  show(0);fit();w.classList.toggle('tall',w.offsetHeight>innerHeight*.72);
  if('ResizeObserver' in window){let wd=w.clientWidth;new ResizeObserver(()=>{if(w.clientWidth!==wd){wd=w.clientWidth;fit()}}).observe(w)}
  if(pb&&canWatch){const first=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting)){first.disconnect();if(!timer&&cur===0)play()}},{threshold:Math.min(.6,innerHeight*.7/Math.max(1,w.offsetHeight))});first.observe(w)}
});
}
