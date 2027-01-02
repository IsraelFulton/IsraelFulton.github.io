(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  if (!Element.prototype.animate || navigator.connection?.saveData) return;

  // Selection, links and announcements never depend on the optional animation module.
  let animate;
  const running = new Set();
  function clear() {
    for (const finish of running) finish();
  }
  function configure() {
    clear();
    if (!reduced.matches && !animate) {
      import('./motion-mini.js').then(module => { animate = module.animate; }).catch(() => {});
    }
  }
  configure();
  reduced.addEventListener('change', configure);
  window.addEventListener('pagehide', clear);
  window.addEventListener('popstate', clear);

  const playbackRate = 0.5;
  function play(node, property, frames, duration, delay = 0, temporary = false) {
    const controls = animate(node, { [property]: frames }, {
      duration: duration / playbackRate, delay: delay / playbackRate, ease: 'easeOut'
    });
    const finish = () => {
      if (!running.delete(finish)) return;
      controls.cancel();
      if (temporary) node.remove();
      else node.style[property] = '';
    };
    running.add(finish);
    controls.finished.then(finish);
  }

  function trace(sheet) {
    // Follow the printed diagram in reading order, leaving text and data in place.
    const diagram = sheet.querySelector(matchMedia('(max-width:760px)').matches ? '.mini' : '.detail');
    if (!diagram) return;
    for (const line of diagram.querySelectorAll('[data-trace]')) {
      play(line, 'strokeDashoffset', [1.08, 0], .21, Number(line.dataset.trace) * .055);
    }
    for (const tip of diagram.querySelectorAll('[data-tip]')) {
      play(tip, 'opacity', [0, 1], .07, Number(tip.dataset.tip) * .055);
    }
    const median = diagram.querySelector('.median');
    if (median) play(median, 'transform', ['scale(1.85)', 'scale(1)'], .34);
  }

  function turn(paper, {previous, direction}) {
    // Wipe away just the old woodcut within the new front page's fixed frame.
    const frame = paper.querySelector('.engraving');
    const artwork = previous.querySelector('.engraving')?.firstElementChild;
    if (!frame || !artwork || !CSS.supports('clip-path', 'inset(0) view-box')) return;
    const overlay = document.createElementNS(frame.namespaceURI, 'g');
    overlay.append(artwork.cloneNode(true));
    frame.append(overlay);
    const edge = direction > 0 ? '0 100% 0 0' : '0 0 0 100%';
    play(overlay, 'clipPath', ['inset(0) view-box', 'inset(' + edge + ') view-box'], .26, 0, true);
  }

  document.addEventListener('sheetchange', event => {
    clear();
    if (!animate || reduced.matches) return;
    if (event.target.matches('.print')) trace(event.target);
    if (event.target.matches('.paper')) turn(event.target, event.detail);
  });
})();
