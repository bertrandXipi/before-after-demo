// Pipeline « batch avant/après » : une liste d'URL → pour chaque site, captures « avant » ordi + mobile (un écran,
// sans bandeau cookies ni widget d'avis/chat), charte rapide, projet.json prêt pour capture.js, squelette de diaporama local.
// Lecture seule : aucun clic hors bouton de consentement, aucun formulaire, aucun envoi. Rien n'est publié.
// usage : node outils/batch/batch.js <liste.txt> <dossier-lot>      (puis python3 outils/batch/test_batch.py production <dossier-lot>)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [liste, LOT] = process.argv.slice(2);
if (!liste || !LOT) { console.log('usage : node outils/batch/batch.js <liste.txt> <dossier-lot>'); process.exit(1); }

const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1';
const APP = {
  // user-agent d'un Chrome normal : certains sites (constaté sur une boutique) servent une page sans CSS à « HeadlessChrome »
  ordi: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1, userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' },
  mob: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: IPHONE },
};
// boutons « tout accepter » des CMP courantes (clic = cookie local au navigateur headless, rien chez le client)
const CONSENT = ['#onetrust-accept-btn-handler', '#axeptio_btn_acceptAll', '.cky-btn-accept', '#cookie_action_close_header', '.cmplz-accept',
  '#tarteaucitronPersonalize2', '#didomi-notice-agree-button', '.cc-allow', '.cc-accept', '#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll',
  '#CybotCookiebotDialogBodyButtonAccept', '.iubenda-cs-accept-btn', '#hs-eu-confirmation-button', '.moove-gdpr-infobar-allow-all',
  '[data-cookiefirst-action="accept"]', '.wpl-cookie-btn-accept', '#wt-cli-accept-all-btn', '.sp-accept', 'button.shopify-pc__banner__btn-accept'];
// bandeaux cookies, widgets d'avis, chats : masqués des deux côtés
const MASQUES = ['#onetrust-consent-sdk', '#axeptio_overlay', '.cky-consent-container', '.cky-overlay', '#cookie-law-info-bar', '.cmplz-cookiebanner',
  '#tarteaucitronRoot', '#didomi-host', '.cc-window', '#CybotCookiebotDialog', '#iubenda-cs-banner', '#hs-eu-cookie-confirmation', '#moove_gdpr_cookie_info_bar',
  '.cookiefirst-root', '#shopify-pc__banner', '#cookie-notice', '.cookie-notice', '#cookies-eu-banner', '#gdpr-cookie-message', '.gdpr-banner',
  // avis / réassurance tierce
  '.agJsWidget', '[class*="trustpilot"]', '.trustpilot-widget', '[id*="elfsight"]', '[class*="elfsight"]', '.eapps-widget', '#trustbadge-container',
  '[class*="judgeme"][class*="badge"]', '.netreviews_badge', '#netreviews_badge', '.ti-widget', '[class*="trustindex"]', '.wp-google-badge', '.grw-badge',
  // chats
  '#crisp-chatbox', '.crisp-client', '#tidio-chat', '#tidio-chat-iframe', '.intercom-lightweight-app', '#hubspot-messages-iframe-container',
  '#moosedesk-widget-host', '.tawk-min-container', 'iframe[title*="chat" i]', '#shopify-chat', 'inbox-online-store-chat', '#gorgias-chat-container',
  '.wa__btn_popup', '.joinchat', '#ht-ctc-chat', '.zsiq_floatmain'];
const RX_COOKIE = /cookie|consentement|rgpd|gdpr|vie privée|privacy|traceurs/i;

const slugDe = u => new URL(u).hostname.replace(/^www\./, '').split('.')[0];
const sites = fs.readFileSync(liste, 'utf8').split('\n').map(l => l.trim()).filter(l => l && !l.startsWith('#'))
  .map(l => { const p = l.split(/\s+/); return p.length > 1 ? { slug: p[0], url: p[1] } : { slug: slugDe(p[0]), url: p[0] }; });

async function nettoyer(p) {
  await p.addStyleTag({ content: MASQUES.join(',') + '{display:none!important}html,body{overflow:auto!important}' }).catch(() => {});
  for (const s of CONSENT) { const b = p.locator(s); if (await b.count().catch(() => 0)) { await b.first().click({ timeout: 1500 }).catch(() => {}); await p.waitForTimeout(400); } }
  // filet : tout bloc fixe/collant qui parle de cookies, ou voile plein écran, est masqué ; on note ce qu'on a dû masquer
  return p.evaluate(rx => {
    const R = new RegExp(rx, 'i'), vus = [];
    for (const e of document.querySelectorAll('body *')) {
      const c = getComputedStyle(e); if (!['fixed', 'sticky'].includes(c.position) || c.display === 'none' || c.visibility === 'hidden') continue;
      const b = e.getBoundingClientRect(); if (b.width < 50 || b.height < 30) continue;
      const voile = b.width >= innerWidth * .95 && b.height >= innerHeight * .95 && parseFloat(c.opacity) > 0 && /rgba\(0, 0, 0, 0\.[1-9]/.test(c.backgroundColor);
      // popup promo / newsletter : bloc fixe détaché des bords haut et bas, au milieu de l'écran (pas l'en-tête ni une barre collée en bas)
      const modale = c.position === 'fixed' && b.top > 40 && b.bottom < innerHeight - 20 && b.width < innerWidth * .9 && b.height > innerHeight * .25 && +c.zIndex > 10;
      const txt = (e.innerText || '').slice(0, 600);
      if ((R.test(txt) && txt.length < 1500) || voile || modale) { e.style.setProperty('display', 'none', 'important'); vus.push((e.id ? '#' + e.id : e.tagName.toLowerCase() + '.' + [...e.classList].slice(0, 2).join('.'))); }
    }
    document.documentElement.style.setProperty('overflow', 'auto', 'important'); document.body.style.setProperty('overflow', 'auto', 'important');
    return vus;
  }, RX_COOKIE.source).catch(() => []);
}

// contrôle après coup : reste-t-il un bandeau cookies visible dans la fenêtre ?
const residus = p => p.evaluate(rx => {
  const R = new RegExp(rx, 'i'), out = [];
  for (const e of document.querySelectorAll('body *')) {
    const c = getComputedStyle(e); if (!['fixed', 'sticky'].includes(c.position) || c.display === 'none' || c.visibility === 'hidden' || +c.opacity === 0) continue;
    const b = e.getBoundingClientRect(); if (b.width < 50 || b.height < 30 || b.bottom < 0 || b.top > innerHeight) continue;
    if (R.test((e.innerText || '').slice(0, 600))) out.push('bandeau cookies');
    if (c.position === 'fixed' && b.top > 40 && b.bottom < innerHeight - 20 && b.width < innerWidth * .9 && b.height > innerHeight * .25 && +c.zIndex > 10) out.push('popup');
  }
  return [...new Set(out)];
}, RX_COOKIE.source).catch(() => []);

const charte = p => p.evaluate(() => {
  const cs = e => e && getComputedStyle(e), h = document.querySelector('h1,h2'), btn = document.querySelector('a.button,.btn,button[type=submit],.wp-block-button__link,a[class*="btn"]');
  const logo = [...document.querySelectorAll('header img, [class*="logo"] img, img[alt*="logo" i]')].find(i => i.naturalWidth > 20);
  return { titre: document.title, police_texte: cs(document.body).fontFamily, police_titres: h ? cs(h).fontFamily : '', fond: cs(document.body).backgroundColor,
    texte: cs(document.body).color, accent: btn ? cs(btn).backgroundColor : '', logo: logo ? logo.src : '', description: (document.querySelector('meta[name=description]') || {}).content || '' };
}).catch(() => ({}));

function projet(s) {
  return { nom: s.slug, pause_ms: 2500, un_ecran: true, masquer_toujours: MASQUES, consentement: CONSENT,
    ecrans: [
      { id: 'accueil', app: 'ordi', url: s.url, hauteur: 900, avant: {}, apres: { css: ['injections/commun.css'], js: ['injections/commun.js'] } },
      { id: 'm-accueil', app: 'mob', url: s.url, hauteur: 844, avant: {}, apres: { css: ['injections/commun.css'], js: ['injections/commun.js'] } }] };
}

const esc = t => String(t || '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
function diaporama(s, ch, ecrans) {
  const nom = esc((ch.titre || s.slug).split(/[|–—-]/)[0].trim());
  const diapo = (e, i) => {
    const av = `../img/${e.id}-avant.jpg`, ap = `../img/${e.id}-apres.jpg`, aPres = fs.existsSync(path.join(LOT, s.slug, 'img', e.id + '-apres.jpg'));
    return `<section class="d"><p class="n">${i + 1} / ${ecrans.length} · ${e.app === 'mob' ? 'Téléphone' : 'Ordinateur'}</p>
<div class="paire ${e.app}"><figure><figcaption>Avant : votre site aujourd'hui</figcaption><img src="${av}" alt="Avant"></figure>
<figure>${aPres ? `<figcaption>Après : proposition</figcaption><img src="${ap}" alt="Après">` : `<figcaption>Après : à faire</figcaption><div class="vide">injections/commun.css + commun.js<br>puis <code>node outils/capture.js ${esc(path.join(LOT, s.slug))} ${e.id} apres</code></div>`}</figure></div></section>`;
  };
  return `<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>${nom} : avant / après</title><style>
:root{--fond:#f6f5f2;--texte:#1d1d1b;--doux:#6b6a66;--trait:#dcdad4;--accent:${esc(ch.accent && !/rgba\(0, 0, 0, 0\)/.test(ch.accent) ? ch.accent : '#1d1d1b')}}
@media (prefers-color-scheme:dark){:root{--fond:#161615;--texte:#eeede9;--doux:#a19f99;--trait:#34332f}}
*{box-sizing:border-box}body{margin:0;background:var(--fond);color:var(--texte);font:16px/1.5 ${esc(ch.police_texte || 'system-ui')},system-ui,sans-serif}
header{padding:28px 16px 8px;max-width:1200px;margin:auto}header img{max-height:48px;max-width:200px}h1{font-size:28px;margin:8px 0 4px}
header p{color:var(--doux);margin:0}.d{max-width:1200px;margin:24px auto;padding:0 16px}.n{color:var(--doux);font-size:14px;margin:0 0 8px}
.paire{display:grid;grid-template-columns:1fr 1fr;gap:16px}.paire.mob{grid-template-columns:repeat(2,minmax(0,300px));justify-content:center}
figure{margin:0;min-width:0}figcaption{font-size:14px;font-weight:600;margin-bottom:6px}figcaption::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--accent);margin-right:6px}
img{display:block;width:100%;height:auto;border:1px solid var(--trait);border-radius:8px}
.vide{aspect-ratio:var(--r,16/10);border:1px dashed var(--trait);border-radius:8px;display:grid;place-items:center;text-align:center;color:var(--doux);font-size:13px;padding:16px}
.mob .vide{--r:390/844}code{font-size:12px;word-break:break-all}@media (max-width:700px){.paire,.paire.mob{grid-template-columns:1fr}}
</style></head><body><header>${ch.logo ? `<img src="${esc(ch.logo)}" alt="">` : ''}<h1>${nom}</h1><p>Avant : le site aujourd'hui. Après : proposition automatique, à affiner. Rien n'est publié.</p></header>
${ecrans.map(diapo).join('\n')}</body></html>`;
}

(async () => {
  const t0 = Date.now(); fs.mkdirSync(LOT, { recursive: true });
  const b = await chromium.launch(process.env.DEMO_CHROME === '1' ? { channel: 'chrome' } : {});
  const R = { lot: path.basename(LOT), liste, debut: new Date().toISOString(), sites: [] };
  for (const s of sites) {
    const t1 = Date.now(), dir = path.join(LOT, s.slug), img = path.join(dir, 'img');
    for (const d of ['img', 'injections', 'site']) fs.mkdirSync(path.join(dir, d), { recursive: true });
    const r = { slug: s.slug, url: s.url, captures: [], masques: [], residus: [], erreurs: [] }; let ch = {};
    for (const [id, app] of [['accueil', 'ordi'], ['m-accueil', 'mob']]) {
      const ctx = await b.newContext({ ...APP[app], locale: 'fr-FR', bypassCSP: true }); const p = await ctx.newPage();
      try {
        // page d'erreur du serveur (504, 502, 503…) : jusqu'à 3 essais espacés, sinon le site est noté en erreur
        const ERR = /gateway time-?out|bad gateway|service unavailable|503 service|internal server error|^\s*(404|500|502|503|504)\b/i;
        for (let k = 0; k < 3; k++) {
          const rep = await p.goto(s.url, { waitUntil: 'load', timeout: 45000 }).catch(e => null); r.http = rep && rep.status();
          await p.waitForTimeout(2500);
          const corps = await p.evaluate(() => (document.body && document.body.innerText || '').slice(0, 300)).catch(() => '');
          if (r.http && r.http < 400 && !ERR.test(corps)) break;
          if (k === 2) throw new Error(`page d'erreur (HTTP ${r.http}) : ${corps.replace(/\s+/g, ' ').slice(0, 60)}`);
          await p.waitForTimeout(8000);
        }
        if (await p.evaluate(() => /times/i.test(getComputedStyle(document.body).fontFamily) && ![...document.styleSheets].some(x => { try { return x.cssRules.length > 50 } catch (_) { return true } }))) {
          r.erreurs_rattrapees = (r.erreurs_rattrapees || 0) + 1; await p.waitForTimeout(4000); await p.goto(s.url + (s.url.includes('?') ? '&' : '?') + 'ba=1', { waitUntil: 'networkidle', timeout: 45000 }).catch(() => {}); await p.waitForTimeout(2500); }
        r.masques.push(...(await nettoyer(p)).map(m => `${app}:${m}`));
        await p.evaluate(async () => { for (let y = 0; y < 3000; y += 500) { scrollTo(0, y); await new Promise(z => setTimeout(z, 80)); } scrollTo(0, 0); });
        await p.waitForTimeout(1200); r.masques.push(...(await nettoyer(p)).map(m => `${app}:${m}`)); // bandeaux arrivés en différé
        if (app === 'ordi') ch = await charte(p);
        if (await p.evaluate(() => /times/i.test(getComputedStyle(document.body).fontFamily))) r.residus.push(app + ':page sans CSS ?');
        const res = await residus(p); r.residus.push(...res.map(x => `${app}:${x}`));
        await p.screenshot({ path: path.join(img, `${id}-avant.jpg`), type: 'jpeg', quality: 84 }); // fenêtre seule = un écran
        r.captures.push(id);
        // « après » : retouches propres au site si écrites (injections/commun.*), sinon l'après générique du lot (contenu réel de la page)
        const propre = ['commun.css', 'commun.js'].map(f => path.join(dir, 'injections', f)).filter(f => fs.existsSync(f) && fs.readFileSync(f, 'utf8').replace(/\/\*[^]*?\*\//g, '').trim());
        await p.evaluate(c => { window.CHARTE = c; }, ch);
        if (propre.length) for (const f of propre) f.endsWith('.css') ? await p.addStyleTag({ content: fs.readFileSync(f, 'utf8') }) : await p.evaluate(fs.readFileSync(f, 'utf8'));
        else await p.evaluate(fs.readFileSync(path.join(__dirname, 'apres-generique.js'), 'utf8')).catch(e => r.erreurs.push(`${id} après : ${e.message.split('\n')[0]}`));
        await p.waitForTimeout(1500);
        r.apres = r.apres || {}; r.apres[id] = propre.length ? 'propre' : await p.evaluate(() => window.__BA).catch(() => null);
        await p.screenshot({ path: path.join(img, `${id}-apres.jpg`), type: 'jpeg', quality: 84 });
      } catch (e) { r.erreurs.push(`${id} : ${e.message.split('\n')[0]}`); }
      await ctx.close(); await new Promise(z => setTimeout(z, 1500)); // rythme doux
    }
    fs.writeFileSync(path.join(dir, 'charte.json'), JSON.stringify(ch, null, 2));
    const pj = path.join(dir, 'projet.json'); if (!fs.existsSync(pj)) fs.writeFileSync(pj, JSON.stringify(projet(s), null, 2));
    for (const f of ['commun.css', 'commun.js']) { const g = path.join(dir, 'injections', f); if (!fs.existsSync(g)) fs.writeFileSync(g, `/* retouches « après » de ${s.slug} : à écrire */\n`); }
    fs.writeFileSync(path.join(dir, 'site', 'index.html'), diaporama(s, ch, projet(s).ecrans));
    r.duree_s = Math.round((Date.now() - t1) / 1000); R.sites.push(r);
    console.log(`${r.erreurs.length ? '✗' : '✓'} ${s.slug.padEnd(18)} ${r.duree_s}s  captures ${r.captures.length}/2  masqués ${r.masques.length}${r.residus.length ? '  RESTE ' + r.residus.join(',') : ''}${r.erreurs.length ? '  ' + r.erreurs.join(' | ') : ''}`);
  }
  await b.close();
  R.duree_s = Math.round((Date.now() - t0) / 1000); R.fin = new Date().toISOString();
  fs.writeFileSync(path.join(LOT, 'rapport.json'), JSON.stringify(R, null, 2));
  fs.writeFileSync(path.join(LOT, 'index.html'), `<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Lot ${esc(R.lot)}</title><style>body{font:16px system-ui;margin:24px 16px;background:#f6f5f2}a{display:block;margin:6px 0}</style><h1>Lot ${esc(R.lot)} · ${R.sites.length} sites · ${(R.duree_s / 60).toFixed(1)} min</h1>` + R.sites.map(x => `<a href="${x.slug}/site/index.html">${esc(x.slug)}</a>`).join(''));
  console.log(`\nlot ${LOT} : ${R.sites.length} sites en ${(R.duree_s / 60).toFixed(1)} min → ${path.join(LOT, 'index.html')}`);
})();
