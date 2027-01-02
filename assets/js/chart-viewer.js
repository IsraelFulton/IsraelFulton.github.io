(() => {
  const viewer = document.querySelector('.chart-viewer');
  if (!viewer?.showModal) return;

  const stage = viewer.querySelector('.chart-window');
  const pan = viewer.querySelector('.chart-pan');
  const steps = [1, 1.5, 2, 3, 4];
  const minus = viewer.querySelector('[data-step="-1"]');
  const plus = viewer.querySelector('[data-step="1"]');
  let origin, image, ratio, index, drag;
  const fitWidth = () => Math.min(stage.clientWidth, stage.clientHeight * ratio);

  function showPosition() {
    if (pan.offsetWidth) pan.style.setProperty('--offset', 100 * stage.scrollLeft / stage.clientWidth + '%');
  }
  stage.addEventListener('scroll', showPosition);

  // Keep the same point in the middle of the viewport as the scale changes.
  function center() {
    return [(stage.scrollLeft + stage.clientWidth / 2) / stage.scrollWidth,
            (stage.scrollTop + stage.clientHeight / 2) / stage.scrollHeight];
  }
  function draw(point) {
    const scale = steps[index];
    stage.classList.toggle('zoomed', index > 0);
    image.style.width = Math.floor(fitWidth() * scale) + 'px';
    stage.scrollLeft = stage.scrollWidth * point[0] - stage.clientWidth / 2;
    stage.scrollTop = stage.scrollHeight * point[1] - stage.clientHeight / 2;
    pan.style.setProperty('--visible', 100 * stage.clientWidth / stage.scrollWidth + '%');
    showPosition();
    minus.disabled = index === 0;
    plus.disabled = index === steps.length - 1;
    viewer.querySelector('output').textContent = scale + '×';
  }
  function layout(point, opening = false) {
    // A whole chart can be smaller than the original, especially in landscape.
    const minWidth = origin.querySelector('img').clientWidth * 1.15;
    const width = stage.clientWidth;
    const scale = width < 560 ? 2 : width < minWidth ? 1.5 : 1;
    stage.style.flexBasis = Math.ceil(width * scale / ratio) + 2 + 'px';
    if (opening) {
      index = steps.indexOf(scale);
      const fit = fitWidth();
      while (index < steps.length - 1 && steps[index] * fit < minWidth) index++;
    }
    draw(point);
  }
  function zoom(step) {
    const point = center();
    index = step ? Math.max(0, Math.min(steps.length - 1, index + step)) : 0;
    draw(point);
  }

  document.querySelectorAll('.prose figure > a').forEach((link, i) => {
    const source = link.querySelector('img');
    const caption = link.parentElement.querySelector('figcaption');
    if (!source || !caption) return;
    const title = 'Figure ' + (i + 1);
    link.setAttribute('aria-haspopup', 'dialog');
    link.setAttribute('aria-label', 'Enlarge ' + title + '. ' + source.alt);
    link.addEventListener('click', event => {
      if (event.button || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      origin = link;
      ratio = Number(source.getAttribute('width')) / Number(source.getAttribute('height'));
      image = source.cloneNode();
      image.loading = 'eager';
      image.draggable = false;
      image.src = link.href;
      stage.replaceChildren(image);
      viewer.querySelector('#chart-title').textContent = title;
      viewer.querySelector('#chart-caption').textContent = caption.textContent.replace(/^Figure \d+\.\s*/, '');
      viewer.showModal();
      const box = source.getBoundingClientRect();
      const x = event.detail ? (event.clientX - box.left) / box.width : .5;
      const y = event.detail ? (event.clientY - box.top) / box.height : .5;
      layout([x, y], true);
    });
  });

  for (const button of viewer.querySelectorAll('[data-step]')) {
    button.addEventListener('click', () => zoom(Number(button.dataset.step)));
  }
  viewer.addEventListener('keydown', event => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const stepsByKey = {'+':1, '=':1, '-':-1, '0':0};
    if (Object.hasOwn(stepsByKey, event.key)) {
      event.preventDefault();
      zoom(stepsByKey[event.key]);
    }
  });
  // Touch and keyboard use native scrolling. A mouse can also drag the chart.
  stage.addEventListener('pointerdown', event => {
    if (!index || event.pointerType !== 'mouse' || event.button || event.target !== image) return;
    stage.setPointerCapture(event.pointerId);
    drag = {x: event.clientX + stage.scrollLeft, y: event.clientY + stage.scrollTop};
  });
  stage.addEventListener('pointermove', event => {
    if (!drag || !stage.hasPointerCapture(event.pointerId)) return;
    stage.scrollLeft = drag.x - event.clientX;
    stage.scrollTop = drag.y - event.clientY;
  });
  stage.addEventListener('lostpointercapture', () => { drag = null; });
  window.addEventListener('resize', () => {
    if (viewer.open) layout(center());
  });

  viewer.querySelector('.chart-close').addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', event => {
    if (event.target !== viewer) return;
    const box = viewer.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) viewer.close();
  });
  viewer.addEventListener('close', () => {
    if (viewer.open) return;
    stage.replaceChildren();
    origin.focus({preventScroll:true});
  });
})();
