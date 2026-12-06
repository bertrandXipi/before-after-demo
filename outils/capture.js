// Captures avant / après d'un projet, pilotées par projets/<nom>/projet.json. Lecture seule sur le site visité :
// aucune action qui modifie quoi que ce soit chez le client (pas d'ajout au panier, pas de formulaire), rythme doux.
// « avant » = la vraie page ; « après » = la vraie page + retouches injectées (css/js), ou une maquette HTML du projet.
// usage : node outils/capture.js projets/<nom> [id1,id2...] [avant|apres]
const { chromium, webkit } = require('playwright');
const fs = require('fs'), path = require('path'), http = require('http');

const [dir, seuls, version] = process.argv.slice(2);
const P = JSON.parse(fs.readFileSync(path.join(dir, 'projet.json'), 'utf8'));
const OUT = path.join(dir, 'img'); fs.mkdirSync(OUT, { recursive: true });
const DONNEES = fs.existsSync(path.join(dir, 'donnees/selection.json')) ? fs.readFileSync(path.join(dir, 'donnees/selection.json'), 'utf8') : '{}';
const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1';
const APPAREILS = {
  ordi: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 },
  mob: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: IPHONE },
};
const pause = ms => new Promise(r => setTimeout(r, ms));
const lire = f => fs.readFileSync(path.join(dir, f), 'utf8');
// sites protégés par un WAF (Cloudflare...) qui refuse le Chromium embarqué : DEMO_CHROME=1 = Chrome headless (nouveau mode),
// DEMO_HEADED=1 = Chrome visible (dernier recours, ouvre une fenêtre)
const LANCER = process.env.DEMO_HEADED === '1' ? { headless: false, channel: 'chrome' } : process.env.DEMO_CHROME === '1' ? { headless: true, channel: 'chrome' } : {};

// petit serveur local pour les maquettes (file:// limite les polices et images)
function serveur() {
  return new Promise(res => {
    const s = http.createServer((q, r) => {
      const f = path.join(path.resolve(dir), decodeURIComponent(q.url.split('?')[0]));
      if (!f.startsWith(path.resolve(dir)) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
      const t = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp' }[path.extname(f)] || 'application/octet-stream';
      r.writeHead(200, { 'Content-Type': t }); fs.createReadStream(f).pipe(r);
    }).listen(0, '127.0.0.1', () => res(s));
  });
}

// certains sites (Cloudflare) renvoient par intermittence une page « cannot be found » à la place de la vraie page :
// on réessaie au lieu de capturer une page de blocage
async function ouvrir(p, url, attente = 2500) {
  for (let i = 0; i < 4; i++) {
    await p.goto(url, { waitUntil: 'load', timeout: 60000 });
    await p.waitForTimeout(attente);
    const ko = await p.evaluate(() => /cannot be found|enable JavaScript and cookies to have access/i.test(document.body.innerText || '')).catch(() => false);
    if (!ko) return true;
    console.log(`   ↓ page de blocage sur ${url.split('?')[0]} : nouvel essai ${i + 1}`);
    await p.waitForTimeout(2500 + i * 2500);
  }
  return false;
}

async function actions(p, liste = []) {
  for (const a of liste) {
    if (a.attendre) await p.waitForTimeout(a.attendre);
    if (a.defiler !== undefined) {
      await p.addStyleTag({ content: 'html{scroll-behavior:auto!important}' }).catch(() => {});
      if (typeof a.defiler === 'number') await p.evaluate(y => scrollTo(0, y), a.defiler);
      else await p.evaluate(([s, d]) => { const e = document.querySelector(s); if (e) scrollTo(0, e.getBoundingClientRect().top + scrollY - (d || 0)); }, [a.defiler, a.decalage || 0]);
      await p.waitForTimeout(1200);
    }
    if (a.survoler) { await p.locator(a.survoler).first().hover().catch(() => {}); await p.waitForTimeout(700); }
    if (a.cliquer) { await p.locator(a.cliquer).first().click({ timeout: 5000, force: !!a.force }).catch(e => console.log('   cliquer', a.cliquer, e.message.split('\n')[0])); await p.waitForTimeout(900); }
    // clic par script, pour les boutons que Playwright ne peut pas viser (ex. burger mobile du thème, ouvert par un gestionnaire JS)
    if (a.evaluer) { await p.evaluate(a.evaluer).catch(e => console.log('   evaluer', e.message.split('\n')[0])); await p.waitForTimeout(1500); }
    if (a.taper) { if (a.dans) await p.locator(a.dans).first().click().catch(() => {}); await p.keyboard.type(a.taper, { delay: 70 }); await p.waitForTimeout(1800); }
    // panier réel (autorisé par Bertrand le 12/10/2026, crée un panier abandonné chez le client) : aller sur une fiche, choisir/remplir la quantité, cliquer « ajouter »
    if (a.aller) { await ouvrir(p, a.aller, 1500); await preparer(p, {}); }
    if (a.choisir !== undefined) await p.locator(a.dans).first().selectOption(String(a.choisir)).catch(e => console.log('   choisir', a.dans, e.message.split('\n')[0]));
    if (a.remplir !== undefined) await p.locator(a.dans).first().fill(String(a.remplir)).catch(e => console.log('   remplir', a.dans, e.message.split('\n')[0]));
  }
}

async function preparer(p, ecran) {
  // éléments parasites masqués des deux côtés (bandeaux cookies, widgets de chat...) pour une comparaison juste
  const masques = [...(P.masquer_toujours || []), ...(ecran.masquer || [])];
  if (masques.length) await p.addStyleTag({ content: masques.join(',') + '{display:none!important}' });
  if (P.css_toujours) await p.addStyleTag({ content: P.css_toujours }); // correctifs de capture appliqués aux deux versions (ex. logo en fondu)
  for (const s of P.consentement || []) { const b = p.locator(s); if (await b.count()) { await b.first().click({ timeout: 2000 }).catch(() => {}); await p.waitForTimeout(500); } }
}

async function cliche(p, ecran, fichier, v) {
  const cadre = (v === 'avant' && ecran.cadre_avant) || (v === 'apres' && ecran.cadre_apres) || ecran.cadre;
  const opts = { path: fichier, type: 'jpeg', quality: 84 };
  if (cadre) { // capture d'une zone : élément + marge, même cadrage avant et après
    const r = await p.evaluate(([s]) => { const e = s.startsWith('texte:') ? [...document.querySelectorAll('.elementor-top-section')].find(x => x.innerText.includes(s.slice(6))) : document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { x: b.left + scrollX, y: b.top + scrollY, w: b.width, h: b.height }; }, [cadre]);
    if (r) { const m = (v === 'avant' && ecran.marge_avant) || ecran.marge || 30; opts.fullPage = true; opts.clip = { x: 0, y: Math.max(0, r.y - m), width: p.viewportSize().width, height: ecran.hauteur || r.h + 2 * m }; }
  } else if (ecran.plein) { // page entière (maquettes)
    opts.fullPage = true;
  } else if (ecran.hauteur) { // haut de page sur une hauteur fixe
    await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(400);
    opts.fullPage = true; opts.clip = { x: 0, y: ecran.depuis || 0, width: p.viewportSize().width, height: ecran.hauteur };
  }
  await p.screenshot(opts);
}

(async () => {
  const filtre = seuls ? seuls.split(',') : null;
  const srv = await serveur(); const base = `http://127.0.0.1:${srv.address().port}/`;
  const b = await chromium.launch(LANCER);
  const ctxs = {};
  for (const ecran of P.ecrans) {
    if (filtre && !filtre.includes(ecran.id)) continue;
    for (const v of ['avant', 'apres']) {
      if (version && version !== v) continue;
      const def = ecran[v];
      if (!def) continue; // écran « après » seul (pas d'équivalent aujourd'hui)
      const fichier = path.join(OUT, `${ecran.id}-${v}.jpg`);
      try {
        ctxs[ecran.app] = ctxs[ecran.app] || await b.newContext({ ...APPAREILS[ecran.app], locale: 'fr-FR', bypassCSP: !!P.bypass_csp });
        // « prealable » (ex. remplir le panier avant de capturer la page panier) : contexte neuf, pour ne pas laisser le panier sur les autres écrans
        const ctx = def.prealable ? await b.newContext({ ...APPAREILS[ecran.app], locale: 'fr-FR', bypassCSP: !!P.bypass_csp }) : ctxs[ecran.app];
        const p = await ctx.newPage();
        if (def.prealable) await actions(p, def.prealable);
        const errs = []; p.on('pageerror', e => errs.push(e.message));
        if (def.maquette) {
          await p.goto(base + def.maquette, { waitUntil: 'load' }); await p.waitForTimeout(1200);
          if (def.largeur) await p.setViewportSize({ width: def.largeur, height: APPAREILS[ecran.app].viewport.height });
        } else {
          await ouvrir(p, ecran.url, 2500);
          await preparer(p, ecran);
          // chargement des images différées
          await p.evaluate(async () => { for (let y = 0; y < Math.min(document.body.scrollHeight, 6000); y += 500) { scrollTo(0, y); await new Promise(r => setTimeout(r, 90)); } scrollTo(0, 0); });
          await p.waitForTimeout(800);
          if (v === 'apres') {
            for (const f of def.css || []) await p.addStyleTag({ content: lire(f) });
            await p.evaluate(d => { window.DEMO = JSON.parse(d); }, DONNEES);
            for (const f of def.js || []) await p.addScriptTag({ content: lire(f) });
            await p.waitForTimeout(1500);
          }
        }
        await actions(p, def.actions || ecran.actions);
        // garde-fous « un écran » : la capture doit tenir dans la fenêtre (sinon il faut défiler, et les vh / éléments fixes se déforment)
        let E = ecran;
        if (E.hauteur && !E.cadre && !E.plein && !def.maquette) {
          const vh = APPAREILS[E.app].viewport.height, dh = await p.evaluate(() => document.documentElement.scrollHeight);
          if (P.un_ecran && E.hauteur > vh) { console.log(`   ↳ ${E.id} : hauteur ${E.hauteur} ramenée à ${vh} (un_ecran)`); E = { ...E, hauteur: vh }; }
          else if (E.hauteur > vh && P.un_ecran !== false) console.log(`   ⚠ ${E.id} : hauteur ${E.hauteur} > écran ${vh} : il faudra défiler (ajouter "un_ecran": true dans projet.json pour forcer un écran)`);
          if ((E.depuis || 0) + E.hauteur > dh) console.log(`   ⚠ ${E.id} ${v} : page de ${dh} px seulement : avant et après n'auront pas la même hauteur (build.py refusera)`);
        }
        await cliche(p, E, fichier, v);
        console.log(`  ok ${ecran.id} ${v}${errs.length ? '  (erreurs JS de la page : ' + errs.length + ')' : ''}`);
        await p.close(); if (def.prealable) await ctx.close();
      } catch (e) { console.log(`  ÉCHEC ${ecran.id} ${v} : ${e.message.split('\n')[0]}`); }
      await pause(P.pause_ms || 2500); // rythme doux
    }
  }
  await b.close(); srv.close();
})();
