(() => {
  const button=document.querySelector('.copy');
  const label=button.querySelector('.tip');
  const live=document.querySelector('[role="status"]');
  const address=document.querySelector('.email');
  let timer;
  button.hidden=false;
  button.addEventListener('click',async()=>{
    clearTimeout(timer);
    try {
      await navigator.clipboard.writeText(address.textContent);
      label.textContent='Copied';
      live.textContent='Email address copied.';
      button.classList.add('copied');
    } catch {
      const range=document.createRange();
      range.selectNodeContents(address);
      const selection=window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      label.textContent='Address selected';
      live.textContent='Email address selected. Use Copy to save it.';
    }
    button.classList.add('show');
    timer=setTimeout(()=>{
      button.classList.remove('show','copied');
      label.textContent='Copy email';
      live.textContent='';
    },2100);
  });
})();
