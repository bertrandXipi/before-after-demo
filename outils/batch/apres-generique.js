// « Après » générique d'un lot : un premier écran refait avec UNIQUEMENT le contenu réel de la page
// (titre h1 ou og:title, meta description, plus grande photo ou og:image, vrais liens du menu, vrai téléphone, vrai lien d'itinéraire).
// Rien d'inventé : un élément introuvable n'est pas affiché. Injecté dans le navigateur headless, rien n'est écrit chez le client.
(() => {
  const C = window.CHARTE || {}, mob = innerWidth < 700, T = s => (s || '').replace(/\s+/g, ' ').trim();
  const meta = n => (document.querySelector(`meta[property="${n}"],meta[name="${n}"]`) || {}).content || '';
  const vu = e => { const b = e.getBoundingClientRect(), c = getComputedStyle(e); return b.width > 0 && b.height > 0 && c.visibility !== 'hidden' && c.display !== 'none'; };
  // titre : h1 visible, sinon og:title / title (premier segment)
  const h1 = [...document.querySelectorAll('h1')].find(e => vu(e) && T(e.innerText).length > 3);
  let titre = T(h1 ? h1.innerText : (meta('og:title') || document.title).split(/\s[|–—-]\s/)[0]);
  if (titre.length > 60) titre = titre.split(/[,:;.]/)[0].slice(0, 70);
  // accroche : meta description, coupée à la phrase
  let desc = T(meta('description') || meta('og:description'));
  if (desc.length > 160) desc = (desc.slice(0, 160).match(/^.*[.!?]/) || [desc.slice(0, 150) + '…'])[0];
  // photo : le plus grand visuel affiché dans le premier écran (img ou image de fond), hors logos, icônes, réseaux, transporteurs ;
  // sinon la plus grande image de la page, sinon og:image
  const PARASITE = /logo|icon|picto|facebook|instagram|twitter|linkedin|youtube|tiktok|whatsapp|colissimo|chronopost|paiement|payment|visa|mastercard|paypal|badge|avis|\.svg/i;
  const cands = [];
  for (const i of document.images) { const src = i.currentSrc || i.src; if (i.naturalWidth >= 400 && !PARASITE.test(src + i.alt + i.className)) cands.push([i.getBoundingClientRect(), src]); }
  // image de fond : seulement une vraie photo étalée (cover/contain/100 %, sans répétition), pas une texture ni un motif
  for (const e of document.querySelectorAll('body *')) { const c = getComputedStyle(e), m = c.backgroundImage.match(/url\(["']?([^"')]+)/);
    if (m && !PARASITE.test(m[1] + e.className) && /no-repeat/.test(c.backgroundRepeat) && /cover|contain|100%/.test(c.backgroundSize)) cands.push([e.getBoundingClientRect(), m[1]]); }
  const dansEcran = b => Math.max(0, Math.min(b.bottom, innerHeight) - Math.max(b.top, 0)) * Math.max(0, Math.min(b.right, innerWidth) - Math.max(b.left, 0));
  const tri = cands.filter(([b]) => b.width >= Math.min(400, innerWidth * .8) && b.height >= 200).sort((a, b) => dansEcran(b[0]) - dansEcran(a[0]) || b[0].width * b[0].height - a[0].width * a[0].height);
  const photo = (tri[0] && tri[0][1]) || meta('og:image');
  // liens réels
  const SOCIAL = /facebook|instagram|twitter|linkedin|youtube|tiktok|pinterest|wa\.me|whatsapp/i, BRUIT = /skip|aller au contenu|create your account|compte|account|login|connexion|panier|cart|wishlist|souhaits|^(fr|en|es|eu|de)$|français|english|español|euskara|eur|€|recherch|search/i;
  const liens = [...document.querySelectorAll('a[href]')].filter(a => !SOCIAL.test(a.href) && !BRUIT.test(T(a.innerText)) && T(a.innerText).length > 1 && T(a.innerText).length < 28);
  const trouve = rx => liens.find(a => rx.test(T(a.innerText)) || rx.test(a.getAttribute('href')));
  const principal = trouve(/r[ée]serv|book|boutique|shop|commander|nos produits|la carte|menu|collection|biens|acheter|d[ée]couvr/i);
  const contact = trouve(/contact|devis|rendez|rdv/i);
  const tel = document.querySelector('a[href^="tel:"]');
  const carte = document.querySelector('a[href*="maps.google"],a[href*="goo.gl/maps"],a[href*="google.com/maps"],a[href*="maps.app"]');
  const header = [...document.querySelectorAll('header,#header,.header,[class*="site-header"],[id*="header"]')].filter(vu).map(e => e.getBoundingClientRect()).filter(b => b.top <= 60 && b.height < innerHeight * .4).sort((a, b) => b.bottom - a.bottom)[0];
  const haut = header ? Math.round(header.bottom) : 0;
  const nav = [...new Map([...document.querySelectorAll('header nav a, nav a, [class*="menu"] a')]
    .map(a => [T(a.innerText).toLowerCase(), a]).filter(([t, a]) => t.length > 2 && t.length < 26 && !/^accueil$|^home$|^inicio$/i.test(t) && !BRUIT.test(t) && !SOCIAL.test(a.href))).entries()].slice(0, mob ? 4 : 5);
  const acc = C.accent && !/rgba\(0, 0, 0, 0\)|rgb\(255, 255, 255\)/.test(C.accent) ? C.accent : '#1d1d1b';
  const ft = C.police_titres || C.police_texte || 'Georgia, serif', fb = C.police_texte || 'system-ui, sans-serif';

  const css = document.createElement('style');
  css.textContent = `#ba-h{position:fixed;left:0;right:0;top:${haut}px;bottom:${mob ? 76 : 0}px;z-index:2147483000;display:flex;flex-direction:column;justify-content:flex-end;
    background:#222 center/cover no-repeat;color:#fff;font-family:${fb};overflow:hidden}
  #ba-h::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.05) 25%,rgba(0,0,0,.72))}
  #ba-h .in{position:relative;padding:${mob ? '0 20px 22px' : '0 72px 48px'};max-width:${mob ? '100%' : '980px'}}
  #ba-h .t{font-family:${ft};font-size:${mob ? 32 : 60}px;line-height:1.05;font-weight:700;margin:0 0 ${mob ? 10 : 16}px;letter-spacing:-.01em;color:#fff!important;text-transform:none}
  #ba-h .d{font-size:${mob ? 15 : 19}px;line-height:1.45;margin:0 0 ${mob ? 18 : 26}px;opacity:.92;max-width:640px}
  #ba-h .b{display:flex;gap:12px;flex-wrap:wrap}
  #ba-h a.p,#ba-h a.s{display:inline-flex;align-items:center;gap:8px;padding:${mob ? '13px 20px' : '16px 28px'};border-radius:999px;font-weight:600;font-size:${mob ? 15 : 16}px;text-decoration:none!important}
  #ba-h a.p{background:${acc};color:#fff!important;box-shadow:0 6px 20px rgba(0,0,0,.25)}#ba-h a.s{background:rgba(255,255,255,.14);color:#fff!important;border:1px solid rgba(255,255,255,.5);backdrop-filter:blur(6px)}
  #ba-h .n{display:flex;gap:8px;flex-wrap:wrap;margin-top:${mob ? 18 : 28}px}#ba-h .n a{font-size:13px;color:#fff!important;text-decoration:none!important;padding:7px 14px;border-radius:999px;background:rgba(0,0,0,.35);border:1px solid rgba(255,255,255,.25)}
  #ba-m{position:fixed;left:0;right:0;bottom:0;height:76px;z-index:2147483001;background:#fff;border-top:1px solid #e3e1dc;display:flex;gap:8px;padding:12px;font-family:${fb}}
  #ba-m a{flex:1;display:flex;align-items:center;justify-content:center;gap:6px;border-radius:12px;font-weight:600;font-size:14px;text-decoration:none!important;color:#1d1d1b!important;border:1px solid #d9d6cf}
  #ba-m a.p{background:${acc};color:#fff!important;border-color:transparent}`;
  document.head.appendChild(css);

  const el = (tag, cls, txt, href) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt) e.textContent = txt; if (href) e.href = href; return e; };
  const h = el('section'); h.id = 'ba-h'; if (photo) h.style.backgroundImage = `url("${photo}")`;
  const ins = el('div', 'in'); h.appendChild(ins);
  if (titre) ins.appendChild(el('div', 't', titre));
  if (desc) ins.appendChild(el('p', 'd', desc));
  const bt = el('div', 'b');
  if (principal) bt.appendChild(el('a', 'p', T(principal.innerText), principal.href));
  if (!mob && tel) bt.appendChild(el('a', 's', '☎ ' + T(tel.innerText || tel.getAttribute('href').slice(4)), tel.href));
  else if (contact && contact !== principal) bt.appendChild(el('a', principal ? 's' : 'p', T(contact.innerText), contact.href));
  if (bt.children.length) ins.appendChild(bt);
  if (nav.length) { const n = el('div', 'n'); nav.forEach(([t, a]) => n.appendChild(el('a', '', T(a.innerText), a.href))); ins.appendChild(n); }
  document.body.appendChild(h);
  if (mob) { // barre d'actions collée en bas : seulement les actions qui existent sur le site
    const m = el('nav'); m.id = 'ba-m';
    if (tel) m.appendChild(el('a', '', 'Appeler', tel.href));
    if (carte) m.appendChild(el('a', '', 'Itinéraire', carte.href));
    else if (contact) m.appendChild(el('a', '', T(contact.innerText), contact.href));
    if (principal) m.appendChild(el('a', 'p', T(principal.innerText), principal.href));
    if (m.children.length) document.body.appendChild(m); else h.style.bottom = '0';
  }
  window.__BA = { titre, desc: !!desc, photo: !!photo, principal: principal && T(principal.innerText), tel: !!tel, carte: !!carte, nav: nav.length, haut };
})();
