(function () {
  const spend = document.getElementById('cf-spend');
  if (!spend) return;

  const spendVal = document.getElementById('cf-spend-val');
  const disclosure = document.getElementById('cf-disclosure');
  const barA = document.getElementById('cf-bar-a');
  const barB = document.getElementById('cf-bar-b');
  const barC = document.getElementById('cf-bar-c');
  const pctA = document.getElementById('cf-pct-a');
  const pctB = document.getElementById('cf-pct-b');
  const pctC = document.getElementById('cf-pct-c');
  const callout = document.getElementById('cf-callout');
  const readout = document.getElementById('cf-readout');
  const demoBtn = document.getElementById('cf-demo-btn');

  const ALPHA = 0.22;
  const BETA = 0.012;
  const LAMBDA = 0.85;
  const MAX_SHARE = 0.60;

  let animFrame = null;

  function stopDemo() {
    if (animFrame !== null) {
      cancelAnimationFrame(animFrame);
      animFrame = null;
      spend.step = '5';
      if (demoBtn) demoBtn.disabled = false;
    }
  }

  function compute() {
    const s = Number(spend.value);
    const lambda = disclosure.checked ? LAMBDA : 0;
    const deltaRaw = ALPHA * (1 - Math.exp(-BETA * s));
    const delta = deltaRaw * (1 - lambda);

    const shareA = 0.30 + delta;
    const shareC = 0.40 - 0.65 * delta;
    const shareB = 0.30 - 0.35 * delta;

    const scale = (pct) => ((pct / MAX_SHARE) * 100).toFixed(1) + '%';
    barA.style.height = scale(shareA);
    barB.style.height = scale(shareB);
    barC.style.height = scale(shareC);

    pctA.textContent = Math.round(shareA * 100) + '%';
    pctB.textContent = Math.round(shareB * 100) + '%';
    pctC.textContent = Math.round(shareC * 100) + '%';

    const shares = { A: shareA, B: shareB, C: shareC };
    const winner = Object.keys(shares).reduce((a, b) => (shares[a] > shares[b] ? a : b));
    barA.classList.toggle('is-winner', winner === 'A');
    barB.classList.toggle('is-winner', winner === 'B');
    barC.classList.toggle('is-winner', winner === 'C');

    spendVal.textContent = '$' + s + 'M';
    if (s === 0) {
      callout.innerHTML = 'Without spending, <strong>Candidate C</strong> would win 40–30–30.';
      callout.classList.remove('is-flipped');
    } else if (winner === 'A') {
      callout.innerHTML = 'With $' + s + 'M in spending, <strong>Candidate A wins</strong> — not by argument, by volume.';
      callout.classList.add('is-flipped');
    } else if (winner === 'C' && disclosure.checked) {
      callout.innerHTML = 'Disclosure neutralized the spending. <strong>Candidate C</strong> holds.';
      callout.classList.remove('is-flipped');
    } else {
      callout.innerHTML = '<strong>Candidate C</strong> is still ahead.';
      callout.classList.remove('is-flipped');
    }

    readout.innerHTML =
      '<span class="cf-k">δ(s)</span> = <code>' + deltaRaw.toFixed(3) + '</code>' +
      (disclosure.checked ? ' × (1 − 0.85) = <code>' + delta.toFixed(3) + '</code> effective shift' : '') +
      '<br>' +
      (disclosure.checked
        ? 'With real-time disclosure, even $300M cannot flip the outcome. Counter-speech neutralizes the channel-dominance advantage.'
        : 'A wins a plurality once δ ≈ 0.06. At conservative parameters, that happens around $30–50M in spending — no majority required.');
  }

  spend.addEventListener('input', () => {
    stopDemo();
    compute();
  });

  disclosure.addEventListener('change', () => {
    stopDemo();
    compute();
  });

  if (demoBtn) {
    demoBtn.addEventListener('click', () => {
      stopDemo();
      disclosure.checked = false;

      let flipPoint = 300;
      for (let s = 0; s <= 300; s += 1) {
        const d = ALPHA * (1 - Math.exp(-BETA * s));
        const shareA = 0.30 + d;
        const shareC = 0.40 - 0.65 * d;
        if (shareA > shareC) {
          flipPoint = s;
          break;
        }
      }
      const target = Math.ceil((flipPoint + 5) / 5) * 5;

      const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (reducedMotion) {
        spend.value = target;
        compute();
        return;
      }

      spend.step = '1';
      spend.value = 0;
      compute();
      demoBtn.disabled = true;

      const duration = 5000;
      const t0 = performance.now();
      function step(now) {
        const p = Math.min(1, (now - t0) / duration);
        const eased = p < 0.75
          ? 1.78 * p * p
          : 1 - Math.pow(1 - p, 3) * 0.22;
        spend.value = Math.round(target * eased);
        compute();
        if (p < 1) {
          animFrame = requestAnimationFrame(step);
        } else {
          animFrame = null;
          spend.step = '5';
          setTimeout(() => { demoBtn.disabled = false; }, 500);
        }
      }
      animFrame = requestAnimationFrame(step);
    });
  }

  compute();
})();
