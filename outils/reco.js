// Reconnaissance d'un site (lecture seule, rythme doux) : captures pleine page ordinateur + mobile, charte (polices, couleurs, logo).
// usage : node outils/reco.js <dossier-projet> <url1> [url2...]   -> <dossier>/captures-reco/*.jpg + charte.json
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [dir, ...urls] = process.argv.slice(2);
const out = path.join(dir, 'captures-reco'); fs.mkdirSync(out, { recursive: true });
const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1';
const slug = u => (new URL(u).pathname.replace(/\/$/, '').split('/').pop() || 'accueil').slice(0, 40);
// sites protégés par un WAF (Cloudflare...) qui refuse le Chromium embarqué : DEMO_CHROME=1 = Chrome headless, DEMO_HEADED=1 = Chrome visible
const LANCER = process.env.DEMO_HEADED === '1' ? { headless: false, channel: 'chrome' } : process.env.DEMO_CHROME === '1' ? { headless: true, channel: 'chrome' } : {};
(async () => {
  const b = await chromium.launch(LANCER);
  const charte = {};
  for (const [nom, opts] of [['ordi', { viewport: { width: 1440, height: 900 } }], ['mob', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: IPHONE }]]) {
    const ctx = await b.newContext({ ...opts, locale: 'fr-FR' }); const p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(e.message));
    for (const u of urls) {
      await p.goto(u, { waitUntil: 'load', timeout: 60000 }); await p.waitForTimeout(2500);
      await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } scrollTo(0, 0); });
      await p.waitForTimeout(1200);
      const h = await p.evaluate(() => document.body.scrollHeight);
      await p.screenshot({ path: path.join(out, `${slug(u)}-${nom}.jpg`), type: 'jpeg', quality: 70, fullPage: h < 16000 });
      await p.screenshot({ path: path.join(out, `${slug(u)}-${nom}-ecran1.jpg`), type: 'jpeg', quality: 80 });
      if (nom === 'ordi' && !charte.polices) Object.assign(charte, await p.evaluate(() => {
        const cs = s => { const e = document.querySelector(s); return e ? getComputedStyle(e) : null; };
        const pick = (s, k) => { const c = cs(s); return c ? k.map(x => c[x]).join(' | ') : null; };
        const logo = document.querySelector('header img, .header__heading-logo, [class*=logo] img, header svg');
        return { polices: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight).filter((v, i, a) => a.indexOf(v) === i),
          body: pick('body', ['fontFamily', 'color', 'backgroundColor']), h1: pick('h1, h2', ['fontFamily', 'fontWeight', 'color', 'textTransform', 'letterSpacing']),
          bouton: pick('button[type=submit], .button, .btn, [name=add]', ['backgroundColor', 'color', 'borderRadius', 'fontFamily', 'textTransform']),
          liens: pick('a', ['color']), logo: logo ? (logo.currentSrc || logo.src || 'svg') : null,
          theme: (window.Shopify && Shopify.theme) ? Shopify.theme.name + ' ' + (Shopify.theme.schema_name || '') + ' ' + (Shopify.theme.schema_version || '') : null };
      }));
      console.log(nom, slug(u), 'hauteur', h, errs.length ? 'erreurs JS ' + errs.length : '');
      await p.waitForTimeout(2500);
    }
    await ctx.close();
  }
  fs.writeFileSync(path.join(dir, 'charte.json'), JSON.stringify(charte, null, 1));
  console.log(JSON.stringify(charte, null, 1));
  await b.close();
})();
