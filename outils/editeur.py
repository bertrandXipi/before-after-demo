#!/usr/bin/env python3
"""Éditeur visuel des textes d'une démo : la vraie page, textes modifiables au clic, « Enregistrer » réécrit presentation.json puis relance build.py.
usage : python3 outils/editeur.py projets/<nom> [port]      puis ouvrir l'adresse affichée.
Rien n'est publié : après relecture, republier comme d'habitude (README, étape « Publier »)."""
import http.server, json, os, re, shutil, socket, subprocess, sys, time

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
proj = os.path.abspath(sys.argv[1])
pres = os.path.join(proj, 'presentation.json'); site = os.path.join(proj, 'site'); sauv = os.path.join(proj, 'sauvegardes-textes')
build = lambda: subprocess.run([sys.executable, os.path.join(racine, 'outils/build.py'), proj], capture_output=True, text=True)
# clés techniques : jamais proposées à l'édition
TECH = {'couleurs', 'polices', 'css_en_plus', 'css_toujours', 'logo', 'logo_h', 'id', 'app', 'lien', 'url', 'numero', 'icone', 'photo', 'video', 'type', 'langues', 'w', 'h'}
ICONES = set(re.findall(r"^\s*'(\w+)': '<", open(os.path.join(racine, 'outils/build.py'), encoding='utf-8').read(), re.M))

def textes(o, chemin=()):
    """[(chemin, texte)] de toutes les chaînes éditables de la config."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in TECH: yield from textes(v, chemin + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from textes(v, chemin + (i,))
    elif isinstance(o, str) and o.strip() and o not in ICONES:
        yield list(chemin), o

# textes de « retour » que build.py n'affiche plus (section finale retirée le 12/10/2026) : pas proposés, pour ne pas faire écrire dans le vide
RETOUR_INUTILISE = {'num', 'titre', 'texte', 'rapides', 'principal', 'note', 'pref', 'pref_msg', 'ou', 'chap_q', 'chap_yes', 'chap_no', 'chap_yes_msg', 'chap_no_msg'}

def lire(c, ch):
    for k in ch: c = c[k]
    return c

NOMS = {'marque': 'Nom de la marque', 'titre_page': "Titre de l'onglet du navigateur", 'description': 'Description (aperçu du lien dans WhatsApp, Google)',
        'titre_court': 'Titre court (barre du haut)', 'avantAlt': 'Description des images « avant » (lecteurs d\'écran)', 'apresAlt': 'Description des images « après » (lecteurs d\'écran)',
        'seul': 'Étiquette des écrans sans « avant »', 'bulle': 'Bulle qui apparaît au-dessus du bouton WhatsApp', 'fab': 'Bouton WhatsApp flottant',
        'msg_libre': 'Message WhatsApp prérempli (bouton flottant)', 'msg': 'Message WhatsApp prérempli', 'label': 'Libellé du bouton', 'emoji': 'Émoji du bouton', 'nom': 'Votre nom'}

def nom(C, ch):
    """Nom lisible d'un texte pour le panneau « Autres textes »."""
    k = ch[-1] if not (ch and ch[-1] in ('fr', 'es')) else ch[-2]
    n = NOMS.get(k, ' › '.join(map(str, ch)))
    if 'rapides' in ch: n += f" n° {ch[ch.index('rapides') + 1] + 1}"
    if ch and ch[0] == 'retour' and k not in NOMS: n = 'WhatsApp › ' + n
    return n + (f' ({ch[-1].upper()})' if ch[-1] in ('fr', 'es') else '')

EDIT_JS = r"""<style>
body.ed-on{padding-top:58px}
.ed-bar{position:fixed;top:0;left:0;right:0;z-index:9999;display:flex;gap:10px;align-items:center;padding:10px 16px;background:#1d2330;color:#fff;font:600 14px/1.2 system-ui,sans-serif;box-shadow:0 4px 18px rgba(0,0,0,.3)}
.ed-bar b{font-weight:800}.ed-bar .ed-n{opacity:.8;margin-right:auto}.ed-bar button{font:700 14px system-ui,sans-serif;border:0;border-radius:8px;padding:9px 14px;cursor:pointer;background:#3a4357;color:#fff}
.ed-bar button.ed-ok{background:#25a65a}.ed-bar button:disabled{opacity:.45;cursor:default}
[data-ed]{outline:1.5px dashed rgba(230,120,0,.55);outline-offset:3px;border-radius:3px;cursor:text}
[data-ed]:hover{outline-color:#e67800;background:rgba(255,200,0,.10)}[data-ed]:focus{outline:2px solid #e67800;background:rgba(255,200,0,.16)}
[data-ed].ed-mod{outline:2px solid #25a65a;background:rgba(37,166,90,.10)}
.ed-pan{position:fixed;top:58px;right:0;bottom:0;width:min(460px,100vw);z-index:9998;background:#fff;color:#222;overflow:auto;padding:16px;box-shadow:-6px 0 24px rgba(0,0,0,.25);font:14px/1.4 system-ui,sans-serif;display:none}
.ed-pan.on{display:block}.ed-pan h3{margin:0 0 4px;font-size:16px}.ed-pan p.ed-i{margin:0 0 14px;color:#666}
.ed-pan label{display:block;margin:0 0 14px;font-size:12px;color:#777;word-break:break-all}.ed-pan textarea{display:block;width:100%;box-sizing:border-box;margin-top:4px;font:14px/1.4 system-ui,sans-serif;padding:8px;border:1px solid #ccc;border-radius:6px;min-height:58px;color:#222}
.ed-pan textarea.ed-mod{border-color:#25a65a;background:#effaf3}
.ed-msg{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);z-index:10000;background:#1d2330;color:#fff;padding:12px 18px;border-radius:10px;font:600 14px system-ui,sans-serif;display:none;max-width:90vw;white-space:pre-wrap}
</style>
<script>(function () {
  var LANGUE = document.documentElement.lang || 'fr', mods = {}, parChemin = {};
  var cle = function (ch) { return JSON.stringify(ch); };
  var norm = function (s) { return String(s).replace(/\s+/g, ' ').trim(); };
  var msg = function (t, ms) { var m = document.querySelector('.ed-msg'); m.textContent = t; m.style.display = 'block'; clearTimeout(m._t); if (ms) m._t = setTimeout(function () { m.style.display = 'none'; }, ms); };
  fetch('/__textes').then(function (r) { return r.json(); }).then(function (T) {
    // page bilingue : ne garder que les textes de la langue affichée
    T = T.filter(function (t) { var d = t.chemin[t.chemin.length - 1]; return !((d === 'fr' || d === 'es') && t.paire && d !== LANGUE); });
    var parTexte = {};
    T.forEach(function (t) { (parTexte[norm(t.texte)] = parTexte[norm(t.texte)] || []).push(t); parChemin[cle(t.chemin)] = t; });
    // éléments dont le texte (sans enfants éléments) correspond exactement à un texte de la config
    var vus = {};
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), noeuds = [];
    while (w.nextNode()) noeuds.push(w.currentNode);
    noeuds.forEach(function (n) {
      var el = n.parentElement, t = parTexte[norm(n.nodeValue)]; if (!t || !el) return;
      if (el.closest('.ed-bar,.ed-pan,.ed-msg,script,style,svg,.wa-bulle,.lb,title')) return;
      if (el.childNodes.length > 1) { var s = document.createElement('span'); el.insertBefore(s, n); s.appendChild(n); el = s; }  // texte à côté d'une icône : on l'isole
      el.setAttribute('data-ed', JSON.stringify(t.map(function (x) { return x.chemin; })));
      try { el.contentEditable = 'plaintext-only'; } catch (_) { el.contentEditable = 'true'; }
      if (el.contentEditable !== 'plaintext-only') el.contentEditable = 'true';
      el.spellcheck = true; el.title = 'Cliquer pour modifier';
      t.forEach(function (x) { vus[cle(x.chemin)] = 1; });
    });
    var bar = document.createElement('div'); bar.className = 'ed-bar';
    bar.innerHTML = '<b>Mode édition</b><span class="ed-n">cliquez sur un texte encadré pour le modifier</span><button class="ed-autres">Autres textes</button><button class="ed-annul" disabled>Annuler</button><button class="ed-ok" disabled>Enregistrer</button>';
    document.body.appendChild(bar); document.body.classList.add('ed-on');
    var m = document.createElement('div'); m.className = 'ed-msg'; document.body.appendChild(m);
    // textes absents de la page visible : titre d'onglet, description, messages WhatsApp préremplis…
    var pan = document.createElement('div'); pan.className = 'ed-pan';
    pan.innerHTML = '<h3>Autres textes</h3><p class="ed-i">Textes qui ne s’affichent pas tels quels dans la page : titre de l’onglet, description, messages WhatsApp préremplis, libellés de boutons…</p>';
    T.filter(function (t) { return !vus[cle(t.chemin)]; }).forEach(function (t) {
      var l = document.createElement('label'); l.textContent = t.nom || t.chemin.join(' › ');
      var a = document.createElement('textarea'); a.value = t.texte; a.setAttribute('data-ch', cle(t.chemin));
      a.addEventListener('input', function () { noter([t.chemin], a.value); a.classList.toggle('ed-mod', a.value !== t.texte); });
      l.appendChild(a); pan.appendChild(l);
    });
    document.body.appendChild(pan);
    var nb = bar.querySelector('.ed-n'), ok = bar.querySelector('.ed-ok'), an = bar.querySelector('.ed-annul');
    function maj() { var n = Object.keys(mods).length; nb.textContent = n ? n + ' texte' + (n > 1 ? 's' : '') + ' modifié' + (n > 1 ? 's' : '') + ', pas encore enregistré' + (n > 1 ? 's' : '') : 'cliquez sur un texte encadré pour le modifier'; ok.disabled = an.disabled = !n; }
    function noter(chemins, val) {
      chemins.forEach(function (ch) { var t = parChemin[cle(ch)]; if (val === t.texte) delete mods[cle(ch)]; else mods[cle(ch)] = { chemin: ch, ancien: t.texte, nouveau: val }; });
      maj();
    }
    // saisie : même texte ailleurs dans la page (titre d'écran dans le sommaire et dans le chapitre…) mis à jour en même temps
    document.addEventListener('input', function (e) {
      var el = e.target.closest && e.target.closest('[data-ed]'); if (!el) return;
      var v = el.textContent, k = el.getAttribute('data-ed');
      document.querySelectorAll('[data-ed]').forEach(function (o) { if (o !== el && o.getAttribute('data-ed') === k) o.textContent = v; });
      var chemins = JSON.parse(k), mod = norm(v) !== norm(parChemin[cle(chemins[0])].texte);
      document.querySelectorAll('[data-ed]').forEach(function (o) { if (o.getAttribute('data-ed') === k) o.classList.toggle('ed-mod', mod); });
      noter(chemins, mod ? v.replace(/\s+/g, ' ').trim() : parChemin[cle(chemins[0])].texte);
    }, true);
    // pas de navigation, de visionneuse ni de lien WhatsApp quand on clique dans un texte
    ['click', 'mousedown', 'pointerdown'].forEach(function (ev) { document.addEventListener(ev, function (e) {
      var el = e.target.closest && e.target.closest('[data-ed]'); if (!el) return;
      if (ev === 'click') e.preventDefault(); e.stopPropagation(); if (ev === 'click') el.focus();
    }, true); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.closest && e.target.closest('[data-ed]')) { e.preventDefault(); e.target.blur(); } }, true);
    bar.querySelector('.ed-autres').onclick = function () { pan.classList.toggle('on'); };
    an.onclick = function () { mods = {}; location.reload(); };
    ok.onclick = function () {
      ok.disabled = true; msg('Enregistrement et reconstruction de la page…');
      fetch('/__enregistrer', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(Object.keys(mods).map(function (k) { return mods[k]; })) })
        .then(function (r) { return r.json(); }).then(function (r) {
          if (!r.ok) { msg('Échec : ' + r.erreur, 0); ok.disabled = false; return; }
          mods = {}; msg('Enregistré (' + r.n + ' texte' + (r.n > 1 ? 's' : '') + '). Copie de l’ancienne version : ' + r.sauvegarde, 2500);
          sessionStorage.setItem('ed-y', String(scrollY)); setTimeout(function () { location.reload(); }, 900);
        }).catch(function (e) { msg('Échec : ' + e, 0); ok.disabled = false; });
    };
    window.addEventListener('beforeunload', function (e) { if (Object.keys(mods).length) { e.preventDefault(); e.returnValue = ''; } });
    try { var y = sessionStorage.getItem('ed-y'); if (y) { sessionStorage.removeItem('ed-y'); setTimeout(function () { scrollTo(0, +y); }, 300); } } catch (_) {}
  });
})();</script>"""


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=site, **k)
    def log_message(self, *a): pass
    def envoyer(self, code, corps, type_='application/json; charset=utf-8'):
        b = corps.encode('utf-8'); self.send_response(code); self.send_header('Content-Type', type_)
        self.send_header('Content-Length', str(len(b))); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        p = self.path.split('?')[0].split('#')[0]
        if p == '/__textes':
            C = json.load(open(pres, encoding='utf-8'))
            out = []
            for ch, t in textes(C):
                if ch[0] == 'retour' and ch[1] in RETOUR_INUTILISE: continue
                parent = lire(C, ch[:-1]) if ch else None
                out.append({'chemin': ch, 'texte': t, 'nom': nom(C, ch), 'paire': isinstance(parent, dict) and set(parent) == {'fr', 'es'}})
            return self.envoyer(200, json.dumps(out, ensure_ascii=False))
        if p.endswith('/') or p.endswith('.html'):
            f = os.path.join(site, p.lstrip('/'), 'index.html') if p.endswith('/') else os.path.join(site, p.lstrip('/'))
            if os.path.isfile(f):
                h = open(f, encoding='utf-8').read()
                if 'location.replace' not in h: h = h.replace('</body>', EDIT_JS + '</body>', 1)  # page de choix de langue : pas d'éditeur
                h = h.replace('<title>', '<title>✏️ ', 1)
                return self.envoyer(200, h, 'text/html; charset=utf-8')
        return super().do_GET()

    def do_POST(self):
        if self.path != '/__enregistrer': return self.envoyer(404, '{}')
        try:
            mods = json.loads(self.rfile.read(int(self.headers['Content-Length'])).decode('utf-8'))
            brut = open(pres, encoding='utf-8').read(); C = json.loads(brut)
            ok_ch = {json.dumps(ch) for ch, _ in textes(C)}
            for m in mods:
                ch = m['chemin']
                assert json.dumps(ch) in ok_ch, f'texte non modifiable : {ch}'
                assert lire(C, ch) == m['ancien'], f'{" › ".join(map(str, ch))} a changé entre-temps sur le disque : recharger la page'
                assert isinstance(m['nouveau'], str) and m['nouveau'].strip(), f'{" › ".join(map(str, ch))} : texte vide refusé'
                lire(C, ch[:-1])[ch[-1]] = m['nouveau']
            os.makedirs(sauv, exist_ok=True)
            copie = os.path.join(sauv, 'presentation-' + time.strftime('%Y%m%d-%H%M%S') + '.json')
            shutil.copy(pres, copie)
            open(pres, 'w', encoding='utf-8').write(json.dumps(C, ensure_ascii=False, indent=1) + '\n')
            r = build()
            if r.returncode:
                shutil.copy(copie, pres); build()  # build en échec : on remet l'ancienne version
                raise RuntimeError('build.py a échoué, ancienne version remise : ' + (r.stderr or r.stdout)[-400:])
            print(f'{len(mods)} texte(s) enregistré(s) ; copie : {os.path.relpath(copie, proj)}', flush=True)
            self.envoyer(200, json.dumps({'ok': True, 'n': len(mods), 'sauvegarde': os.path.relpath(copie, proj)}, ensure_ascii=False))
        except Exception as e:
            self.envoyer(200, json.dumps({'ok': False, 'erreur': str(e)}, ensure_ascii=False))


if __name__ == '__main__':
    if not os.path.isdir(site):
        r = build(); assert not r.returncode, r.stderr
    port = int(sys.argv[2]) if len(sys.argv) > 2 else (lambda s: (s.bind(('', 0)), s.getsockname()[1], s.close())[1])(socket.socket())
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), H)
    print(f'Éditeur des textes : http://127.0.0.1:{port}/   (Ctrl+C pour arrêter)', flush=True)
    srv.serve_forever()
