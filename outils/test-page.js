// Contrôle de la page de présentation : débordement, erreurs JS, images, curseur, plein écran, filtre.
const { chromium, webkit } = require('playwright');
const URL = process.argv[2];
(async () => {
  let ko = 0;
  for (const [eng, vp] of [[chromium, { width: 1440, height: 900 }], [chromium, { width: 820, height: 1180 }], [chromium, { width: 390, height: 844, m: 1 }], [webkit, { width: 390, height: 844, m: 1 }]]) {
    const b = await eng.launch(); const ctx = await b.newContext({ viewport: { width: vp.width, height: vp.height }, isMobile: !!vp.m && eng === chromium, hasTouch: !!vp.m, deviceScaleFactor: 2 });
    const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
    const bad = []; p.on('response', r => { if (r.status() >= 400) bad.push(r.status() + ' ' + r.url()); });
    await p.goto(URL, { waitUntil: 'load' }); await p.waitForTimeout(800);
    await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 700) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); } scrollTo(0, 0); });
    await p.waitForTimeout(800);
    const r = await p.evaluate(() => ({ over: document.documentElement.scrollWidth - innerWidth, imgs: [...document.images].filter(i => i.getAttribute('src') && i.complete && i.naturalWidth === 0).map(i => i.src),
      qr: !!document.querySelector('#qr img, #qr canvas'), sections: document.querySelectorAll('.chap').length, attenduSections: document.querySelectorAll('.chap').length, attenduMob: document.querySelectorAll('.chap[data-app="mob"]').length }));
    // curseur : glisser
    const c = p.locator(".vue--comp:not(.cache) .comp").first(); await c.scrollIntoViewIfNeeded(); const bb = await c.boundingBox();
    if (vp.m) { await p.touchscreen.tap(bb.x + bb.width * 0.2, bb.y + bb.height / 2); } else { await p.mouse.move(bb.x + bb.width / 2, bb.y + bb.height / 2); await p.mouse.down(); await p.mouse.move(bb.x + bb.width * 0.2, bb.y + bb.height / 2, { steps: 8 }); await p.mouse.up(); }
    const pos = await c.evaluate(e => e.style.getPropertyValue('--pos'));
    // clavier
    await c.locator('input').focus(); await p.keyboard.press('ArrowRight'); const pos2 = await c.evaluate(e => e.style.getPropertyValue('--pos'));
    // plein écran
    const cad = p.locator('.chap.mob .cac .cadre').first(); await cad.scrollIntoViewIfNeeded(); await cad.click(); await p.waitForTimeout(300);
    const lbOn = await p.evaluate(() => document.getElementById('lb').classList.contains('on') && document.getElementById('lb-img').naturalWidth >= 0);
    await p.keyboard.press('ArrowLeft'); const lbSrc = await p.evaluate(() => document.getElementById('lb-img').getAttribute('src'));
    await p.keyboard.press('Escape'); const lbOff = await p.evaluate(() => !document.getElementById('lb').classList.contains('on') && !document.body.classList.contains('fige'));
    // filtre
    await p.evaluate(() => scrollTo(0, 0)); await p.locator('.top [data-filtre="mob"]').click(); const vis = await p.evaluate(() => [...document.querySelectorAll('.chap[data-app]')].filter(s => !s.classList.contains('cache')).length);
    await p.locator('.top [data-filtre="tout"]').click();
    const ok = r.over <= 0 && !r.imgs.length && !errs.length && !bad.length && pos && pos !== '50%' && pos2 && lbOn && /-avant\.jpg$/.test(lbSrc) && lbOff && vis === r.attenduMob && r.sections === r.attenduSections;
    if (!ok) ko++;
    console.log(`${eng.name()} ${vp.width} : ${ok ? 'OK' : 'KO'} débord=${r.over} imgKO=${r.imgs.length} ${r.imgs.join(",").slice(0,300)} err=${errs.length} http=${bad.length} qr=${r.qr} curseur=${pos}→${pos2} plein-écran=${lbOn}/${lbSrc}/${lbOff} filtre-mob=${vis} sections=${r.sections}`, errs.concat(bad).slice(0, 3).join(' | '));
    await p.screenshot({ path: `${process.env.CTRL || '/tmp'}/controle-${eng.name()}-${vp.width}.jpg`, type: 'jpeg', quality: 70 });
    await b.close();
  }
  process.exit(ko ? 1 : 0);
})();
