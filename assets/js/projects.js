(() => {
  const prints=Array.from(document.querySelectorAll('.print'));
  const sheets=Array.from(document.querySelectorAll('.brief article'));
  const catalog=Array.from(document.querySelectorAll('.item'));
  const position=document.getElementById('position');
  const readout=document.getElementById('readout');
  const prev=document.getElementById('prev'),next=document.getElementById('next');
  const board=document.getElementById('content');
  const n=prints.length;
  if(!n)return;
  let active=0;
  const motion=window.matchMedia('(prefers-reduced-motion: reduce)');
  const indexFromURL=()=>prints.findIndex(p=>p.dataset.id===new URL(location.href).searchParams.get('project'));
  function show(index,save,announce=true) {
    const previous=active;
    active=(index+n)%n;
    prints.forEach((node,i)=>{
      const here=active===i;
      node.hidden=!here;
      sheets[i].hidden=!here;
      catalog[i].classList.toggle('current',here);
      const choose=catalog[i].querySelector('.action');
      choose.setAttribute('aria-pressed',String(here));
      choose.querySelector('span').textContent=here?'On the easel':'Show on easel';
    });
    position.textContent=String(active+1);
    if(announce)readout.textContent='Project '+(active+1)+' of '+n+'. '+prints[active].getAttribute('aria-label');
    if(save){
      const url=new URL(location.href);
      url.searchParams.set('project',prints[active].dataset.id);
      url.hash='';
      try{history.replaceState(null,'',url)}catch{}
      if(active!==previous)prints[active].dispatchEvent(new Event('sheetchange',{bubbles:true}));
    }
  }
  const init=indexFromURL();
  show(init>=0?init:0,false,false);
  if(n<2)document.querySelector('.pager').hidden=true;
  prev.addEventListener('click',()=>show(active-1,true));
  next.addEventListener('click',()=>show(active+1,true));
  document.querySelector('.pager').addEventListener('keydown',e=>{
    if(e.altKey||e.metaKey||e.ctrlKey||!['ArrowLeft','ArrowRight'].includes(e.key))return;
    e.preventDefault();
    show(active+(e.key==='ArrowRight'?1:-1),true);
  });
  catalog.forEach((row,i)=>row.querySelector('.action').addEventListener('click',()=>{
    show(i,true);
    document.getElementById('heading').focus({preventScroll:true});
    board.scrollIntoView({behavior:motion.matches?'instant':'smooth',block:'start'});
  }));
  window.addEventListener('popstate',()=>show(Math.max(0,indexFromURL()),false));
})();
