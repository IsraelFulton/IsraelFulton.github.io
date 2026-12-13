(() => {
  // Place the destination name inside the visible part of each illustration.
  const links=[...document.querySelectorAll('.landmark')];
  function place(link){
    const frame=(link.closest('.picture')||link.parentElement).getBoundingClientRect();
    const rect=link.getBoundingClientRect();
    const tip=link.querySelector('span');
    const center=rect.x+rect.width/2;
    const inset=5;
    const start=Math.max(frame.x+inset,Math.min(center-tip.offsetWidth/2,frame.right-tip.offsetWidth-inset));
    link.style.setProperty('--label-x',(start-rect.x)+'px');
    link.style.setProperty('--pointer',(center-start)+'px');
    link.classList.toggle('below',rect.y-frame.y<tip.offsetHeight+11);
  }
  for(const link of links){
    link.addEventListener('pointerenter',()=>place(link));
    link.addEventListener('focus',()=>place(link));
  }
  window.addEventListener('resize',()=>links.filter(l=>l.matches(':hover,:focus-visible')).forEach(place));
})();
