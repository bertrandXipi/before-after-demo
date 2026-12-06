// Test headless du diaporama : erreurs, débordement, une capture par diapo choisie, ordi et téléphone.
// usage : node outils/test-diaporama.js <url> <dossier-captures> [ids séparés par des virgules]
const { chromium, webkit } = require('playwright');
const [url, out, ids = 'debut,accueil,m-accueil,p-pro-accueil,pro-panier,m-pro-fiche,entreprise,m-entreprise,fin'] = process.argv.slice(2);
(async () => {
  for (const [moteur, nom, vp] of [[chromium, 'ordi', { width: 1440, height: 900 }], [chromium, 'mob', { width: 390, height: 844 }], [webkit, 'webkit-mob', { width: 390, height: 844 }]]) {
    const b = await moteur.launch(); const p = await b.newPage({ viewport: vp, deviceScaleFactor: 1 });
    const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await p.goto(url, { waitUntil: 'load' }); await p.waitForTimeout(800);
    const deb = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    const tro = await p.evaluate(() => [...document.querySelectorAll('.ecran')].filter(s => s.scrollHeight > s.clientHeight + 2).map(s => s.id));
    const ko = await p.evaluate(() => [...document.querySelectorAll('.ecran')].filter(s => { const r = s.querySelector('.scene').getBoundingClientRect(); return r.width < 100 || r.height < 100; }).map(s => s.id));
    for (const id of ids.split(',')) {
      await p.evaluate(i => document.getElementById(i).scrollIntoView(), id); await p.waitForTimeout(2600);
      if (nom !== 'webkit-mob') await p.screenshot({ path: `${out}/dia-${nom}-${id}.jpg`, quality: 60 });
    }
    console.log(`${nom} : débord=${deb} diapos-trop-hautes=${JSON.stringify(tro)} scènes-minuscules=${JSON.stringify(ko)} erreurs=${errs.length} ${errs.slice(0, 2).join(' | ')}`);
    await b.close();
  }
})();
