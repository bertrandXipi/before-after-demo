// Relevé de structure (lecture seule) : sections d'une page et sélecteurs utiles. usage : node outils/dom.js <url> [mob]
const { chromium } = require('playwright');
(async () => {
  const [url, mob] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage(mob ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } : { viewport: { width: 1440, height: 900 } });
  await p.goto(url, { waitUntil: 'load' }); await p.waitForTimeout(2000);
  console.log(await p.evaluate(() => {
    const out = [];
    document.querySelectorAll('main > *, main .shopify-section, #MainContent > *').forEach(s => { const r = s.getBoundingClientRect(); if (r.height > 5) out.push(`SECTION ${s.tagName}#${s.id} .${String(s.className).slice(0, 80)} y=${Math.round(r.top + scrollY)} h=${Math.round(r.height)} :: ${(s.innerText || '').replace(/\s+/g, ' ').slice(0, 90)}`); });
    const q = s => { const e = document.querySelector(s); if (!e) return `${s} : ABSENT`; const r = e.getBoundingClientRect(); return `${s} : y=${Math.round(r.top + scrollY)} h=${Math.round(r.height)} x=${Math.round(r.left)} w=${Math.round(r.width)}`; };
    ['.announcement-bar', 'header', '.banner__box', '.banner__content', 'product-info', '.product__info-container', '.product__title', '.price', '.product-form', 'product-form', '.product-form__quantity', '.product__description', '.product__media-wrapper', 'cart-drawer', '#cart-icon-bubble', '.collection-hero', '#product-grid', '.product-grid', '.card-wrapper', '.footer'].forEach(s => out.push(q(s)));
    out.push('cart_type=' + (window.theme && theme.settings ? theme.settings.cartType : (document.querySelector('cart-drawer') ? 'drawer' : 'page')));
    return out.join('\n');
  }));
  await b.close();
})();
