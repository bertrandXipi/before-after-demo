// Charte d'un site (lecture seule) : logo SVG avec couleurs calculées, couleurs clés, polices et @font-face.
// usage : node outils/charte.js <dossier-projet> <url> [sélecteur-logo]
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const [dir, url, selLogo] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  await p.goto(url, { waitUntil: 'load' }); await p.waitForTimeout(2000);
  const r = await p.evaluate(sel => {
    const col = (s, k = 'color') => { const e = document.querySelector(s); return e ? getComputedStyle(e)[k] : null; };
    const svg = document.querySelector(sel || 'header .header__heading-logo-wrapper svg, header svg, .header__heading-link svg');
    let logo = null;
    if (svg) { const c = svg.cloneNode(true); const src = svg.querySelectorAll('*');
      c.querySelectorAll('*').forEach((e, i) => { const s = getComputedStyle(src[i]); if (['path', 'polygon', 'rect', 'circle', 'ellipse', 'g', 'text', 'polyline'].includes(e.tagName)) { if (s.fill && s.fill !== 'none') e.setAttribute('fill', s.fill); if (s.stroke && s.stroke !== 'none') e.setAttribute('stroke', s.stroke); } e.removeAttribute('class'); e.removeAttribute('style'); });
      c.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); c.removeAttribute('class'); c.removeAttribute('width'); c.removeAttribute('height'); logo = c.outerHTML; }
    const img = !svg && document.querySelector('header img'); 
    const ff = []; for (const sh of document.styleSheets) { try { for (const ru of sh.cssRules) if (ru.constructor.name === 'CSSFontFaceRule') ff.push(ru.cssText.slice(0, 300)); } catch (e) {} }
    return { logo, logo_img: img ? img.currentSrc : null,
      bandeau: col('.announcement-bar, .utility-bar', 'backgroundColor'), bandeau_texte: col('.announcement-bar__message, .announcement-bar'),
      prix: col('.price-item--regular, .price, .price__regular'), pied: col('footer, .footer', 'backgroundColor'), pied_texte: col('.footer a, footer a'),
      bouton: col('.button--primary, .button, button[name=add]', 'backgroundColor'), titres: col('h1, h2, .h1', 'fontFamily'), texte: col('body', 'fontFamily'), fontface: ff };
  }, selLogo);
  if (r.logo) fs.writeFileSync(path.join(dir, 'logo.svg'), r.logo);
  const { logo, ...reste } = r; fs.writeFileSync(path.join(dir, 'charte.json'), JSON.stringify(reste, null, 1));
  console.log(JSON.stringify({ ...reste, logo: logo ? logo.length + ' car.' : null, fontface: reste.fontface.length }, null, 1)); console.log(reste.fontface.join('\n').slice(0, 1500));
  await b.close();
})();
