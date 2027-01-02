(() => {
  const byId=id=>document.getElementById(id);
  const stand=byId('papers');
  const issues=Array.from(stand.children);
  const archive=Array.from(document.querySelectorAll('#archive .item'));
  const rows=issues.map(p=>archive.find(row=>row.querySelector('h3 a').href===p.href));
  const briefs=Array.from(document.querySelectorAll('.brief article'));
  const motion=matchMedia('(prefers-reduced-motion: reduce)');
  const n=issues.length;
  if(!n)return;
  let active=0;
  const indexFromURL=()=>{
    const slug=new URL(location.href).searchParams.get('issue');
    return Math.max(0,issues.findIndex(el=>el.dataset.id===slug));
  };
  function show(index,save=true) {
    const previous=active;
    active=(index+n)%n;
    const focus=document.activeElement.closest('.paper')?.dataset.slot;
    for(let slot=0;slot<n;slot++){
      const i=(active+slot)%n;
      const paper=issues[i];
      const front=slot===0;
      paper.hidden=slot>2;
      paper.dataset.slot=slot;
      stand.append(paper);
      briefs[i].hidden=!front;
      rows[i].classList.toggle('current',front);
      const choose=rows[i].querySelector('button');
      choose.setAttribute('aria-pressed',String(front));
      choose.querySelector('span').textContent=front?'On the front page':'Show on front page';
    }
    if(focus!==undefined)stand.children[Number(focus)].focus({preventScroll:true});
    byId('position').textContent=active+1;
    if(!save)return;
    byId('readout').textContent='Front page '+(active+1)+' of '+n+'. '+briefs[active].querySelector('h2').textContent;
    const url=new URL(location.href);
    url.searchParams.set('issue',issues[active].dataset.id);
    url.hash='';
    try { history.replaceState(null,'',url) } catch {}
    if(active!==previous)issues[active].dispatchEvent(new CustomEvent('sheetchange',{
      bubbles:true,detail:{previous:issues[previous],direction:Math.sign(index-previous)}
    }));
  }
  const pager=document.querySelector('.pager');
  if(n<2)pager.hidden=true;
  byId('prev').addEventListener('click',()=>show(active-1));
  byId('next').addEventListener('click',()=>show(active+1));
  for(const section of [pager,stand])section.addEventListener('keydown',e=>{
    if(e.altKey||e.metaKey||e.ctrlKey||!['ArrowLeft','ArrowRight'].includes(e.key))return;
    e.preventDefault();
    show(active+(e.key==='ArrowRight'?1:-1));
  });
  rows.forEach((row,i)=>row.querySelector('button').addEventListener('click',()=>{
    show(i);
    byId('heading').focus({preventScroll:true});
    byId('content').scrollIntoView({block:'start',behavior:motion.matches?'instant':'smooth'});
  }));
  show(indexFromURL(),false);
  window.addEventListener('popstate',()=>show(indexFromURL(),false));
})();
