/* Renders the type layer (transparent PNG) for one or more jobs: node typeset.js jobs.json */
const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const jobs = JSON.parse(fs.readFileSync(process.argv[2])); const b = await chromium.launch();
  for (const j of jobs) { const p = await b.newPage({ viewport: { width: j.w, height: j.h }, deviceScaleFactor: j.scale });
    await p.goto('file://' + j.html); await p.evaluate(async () => { await document.fonts.ready;
      for (const e of document.querySelectorAll('[data-fit]')) { const W = +e.dataset.fit; let s = parseFloat(getComputedStyle(e).fontSize); while (W && e.scrollWidth > W && s > 20) { s -= 1; e.style.fontSize = s + 'px'; } } });
    const over = await p.evaluate(() => { const R = [...document.querySelectorAll('.b')].map(e => [e.className, e.getBoundingClientRect()]); const o = [];
      for (const [n, r] of R) if (r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight) o.push('OUT ' + n);
      for (let i = 0; i < R.length; i++) for (let k = i + 1; k < R.length; k++) { const a = R[i][1], c = R[k][1]; if (a.left < c.right - 2 && c.left < a.right - 2 && a.top < c.bottom - 14 && c.top < a.bottom - 14) o.push('HIT ' + R[i][0] + ' / ' + R[k][0]); } return o; });
    if (over.length) console.log(j.out.split('/').pop(), over.join('; '));
    await p.screenshot({ path: j.out, omitBackground: true });
    for (const k of (j.split || [])) { await p.evaluate(k => { for (const e of document.querySelectorAll('.b')) e.style.visibility = (k === 'x' ? !['h', 'nm', 'p', 'row'].some(c => e.classList.contains(c)) : e.classList.contains(k)) ? 'visible' : 'hidden'; }, k); await p.screenshot({ path: j.out.replace('.png', '_' + k + '.png'), omitBackground: true }); }
    await p.close(); }
  await b.close(); })();
