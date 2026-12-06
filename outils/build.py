#!/usr/bin/env python3
"""Assemble la page de présentation d'un projet : modele/index.html + projets/<nom>/presentation.json + img/ -> projets/<nom>/site/
usage : python3 outils/build.py projets/<nom>"""
import json, os, re, shutil, subprocess, sys, html, urllib.parse

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
e_ = lambda t: html.escape(str(t), quote=True)
proj = os.path.abspath(sys.argv[1])
LANG = sys.argv[2] if len(sys.argv) > 2 else None   # page bilingue : un fichier par langue (fr.html / es.html) + index.html qui redirige
C = json.load(open(os.path.join(proj, 'presentation.json'), encoding='utf-8'))
T = open(os.path.join(racine, 'modele/index.html'), encoding='utf-8').read()
site = os.path.join(proj, 'site'); img_out = os.path.join(site, 'img')

def tr(o, l):  # {"fr": ..., "es": ...} -> la valeur de la langue, partout dans la config
    if isinstance(o, dict):
        if set(o) == {'fr', 'es'}: return o[l]
        return {k: tr(v, l) for k, v in o.items()}
    if isinstance(o, list): return [tr(v, l) for v in o]
    return o

if C.get('langues') and not LANG:
    shutil.rmtree(site, ignore_errors=True); os.makedirs(img_out)
    for l in C['langues']: subprocess.run([sys.executable, os.path.abspath(__file__), proj, l], check=True)
    ordre = json.dumps(C['langues'])
    open(os.path.join(site, 'index.html'), 'w', encoding='utf-8').write(
      '<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">'
      f'<title>{e_(C["titre_page"]["es"] if isinstance(C["titre_page"], dict) else C["titre_page"])}</title></head><body><p><a href="es.html">Español</a> · <a href="fr.html">Français</a></p>'
      '<script>(function(){var l="es";try{l=localStorage.getItem("am-lang")||(/^fr/i.test(navigator.language||"")?"fr":"es")}catch(_){}'
      'location.replace(l+".html"+location.hash)})()</script></body></html>')
    print('site/ : index.html + ' + ', '.join(l + '.html' for l in C['langues'])); sys.exit(0)
if LANG:
    C_FR = tr(C, 'fr')  # messages WhatsApp préremplis : toujours en français (c'est Bertrand qui les lit), quelle que soit la langue de la page
    C = tr(C, LANG); os.makedirs(img_out, exist_ok=True)
else:
    shutil.rmtree(site, ignore_errors=True); os.makedirs(img_out)

ICONES = {
  'medaille': '<circle cx="12" cy="9" r="6"/><path d="m8.5 14 -2 7 5.5-3 5.5 3-2-7"/>',
  'camion': '<path d="M3 7h11v9H3zM14 10h4l3 3v3h-7"/><circle cx="7" cy="17" r="1.8"/><circle cx="17" cy="17" r="1.8"/>',
  'cadeau': '<rect x="3" y="8" width="18" height="13" rx="1"/><path d="M12 8v13M3 12h18M12 8c-2-4-6-4-6-1s6 1 6 1zm0 0c2-4 6-4 6-1s-6 1-6 1z"/>',
  'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
  'loupe': '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
  'bouclier': '<path d="M12 3 4 6v6c0 4.5 3.4 8.3 8 9 4.6-.7 8-4.5 8-9V6z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
  'pinceau': '<path d="M18 3 9 12l3 3 9-9-3-3z"/><path d="M9 12c-3 0-5 2-5 5 0 1-1 2-2 2 2 2 7 2 9-1 1-2 0-4-2-6z"/>',
  'graphe': '<path d="M3 20h18M6 16v-4M11 16V8M16 16v-6M21 16V5"/>',
}
ico = lambda n: f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONES[n]}</svg>'

def taille(f):
    o = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', f], capture_output=True, text=True).stdout
    return int(re.search(r'pixelWidth: (\d+)', o).group(1)), int(re.search(r'pixelHeight: (\d+)', o).group(1))

# écrans : textes de la config + dimensions réelles des images
ecrans = []
for e in C['ecrans']:
    apres = os.path.join(proj, 'img', e['id'] + '-apres.jpg'); avant = os.path.join(proj, 'img', e['id'] + '-avant.jpg')
    assert os.path.exists(apres), 'image manquante : ' + apres
    w, h = taille(apres)
    seul = not os.path.exists(avant)
    if not seul:
        wa, ha = taille(avant)
        assert (wa, ha) == (w, h), f"{e['id']} : avant {wa}x{ha} ≠ après {w}x{h}"
        shutil.copy(avant, img_out)
    shutil.copy(apres, img_out)
    d = {k: e[k] for k in ('id', 'app', 'titre', 'chapo', 'points') }
    d.update(w=w, h=h, seul=seul)
    if e.get('note'): d['note'] = e['note']
    if e.get('partie'): d['partie'] = e['partie']
    if e.get('video'): d['video'] = 'img/' + os.path.basename(e['video']); shutil.copy(os.path.join(proj, e['video']), img_out)
    ecrans.append(d)
shutil.copy(os.path.join(proj, C['logo']), img_out)
for s_ in C.get('sections', []):
    for c_ in s_.get('cartes', []) if s_.get('type') == 'benchmark' else []: shutil.copy(os.path.join(proj, 'img', c_['image']), img_out)
if C.get('rassurance'): shutil.copy(os.path.join(proj, C['rassurance']['photo']), img_out)

c = C['couleurs']; P = C['polices']
css = (':root{' + f"--rouge:{c['accent']};--rouge-fonce:{c['accent_fonce']};--rouge-clair:{c['accent_clair']};--encre:{c['encre']};--texte:{c['texte']};"
       f"--gris:{c['gris']};--bord:{c['bord']};--bord-fort:{c['bord_fort']};--creme:{c['creme']};--creme-2:{c['creme2']};--or:{c['or']};"
       f"--f-titre:{P['titre']};--f-texte:{P['texte']};--f-script:{P['script']};--f-ui:{P['ui']}" + '}\n' + C.get('css_en_plus', ''))

H = C['hero']; L = C['libelles']
UI_FR = {'ecrans': 'écrans présentés', 'ordi': 'sur ordinateur', 'mob': 'sur téléphone'}
UI_ES = {'ecrans': 'pantallas presentadas', 'ordi': 'en ordenador', 'mob': 'en móvil'}
UI = UI_ES if LANG == 'es' else UI_FR
# chaînes fixes du gabarit (français) -> espagnol ; l'ordre compte (les plus longues d'abord)
GAB_ES = [
  ('lang="fr"', 'lang="es"'), (', voir en plein écran', ', ver a pantalla completa'), ('Voir en plein écran', 'Ver a pantalla completa'),
  ("Touche ← → pour passer d'avant à après · Échap pour fermer", 'Teclas ← → para pasar de antes a después · Esc para cerrar'),
  ('Faites glisser le curseur, ou utilisez les flèches du clavier. ', 'Arrastre el control, o use las flechas del teclado. '),
  ('Curseur avant / après : ', 'Control deslizante antes / después: '), ('moitié avant, moitié après', 'mitad antes, mitad después'),
  ("'après seulement'", "'solo después'"), ("'avant seulement'", "'solo antes'"), ("' % avant'", "' % antes'"),
  ('>Tout</button>', '>Todo</button>'), ('Ordinateur', 'Ordenador'), ('Téléphone', 'Teléfono'), ('aria-label="Afficher"', 'aria-label="Mostrar"'),
  ('Version affichée', 'Versión mostrada'), ('aria-label="Fermer"', 'aria-label="Cerrar"'), ('Ce qui change', 'Qué cambia'),
  ('aria-label="Mode de comparaison"', 'aria-label="Modo de comparación"'), ('>Curseur</button>', '>Deslizador</button>'), ('>Côte à côte</button>', '>Lado a lado</button>'),
  ('etiq--avant">Avant', 'etiq--avant">Antes'), ('etiq--apres">Après', 'etiq--apres">Después'), ("'Avant' : 'Après'", "'Antes' : 'Después'"),
  ('data-v="avant" aria-pressed="false">Avant<', 'data-v="avant" aria-pressed="false">Antes<'), ('data-v="apres" aria-pressed="true">Après<', 'data-v="apres" aria-pressed="true">Después<'),
  (', retour en haut', ', volver arriba'),
]
GAB_EN = [
  ('lang="fr"', 'lang="en"'), (', voir en plein écran', ', view full screen'), ('Voir en plein écran', 'View full screen'),
  ("Touche ← → pour passer d'avant à après · Échap pour fermer", '← → keys to switch before / after · Esc to close'),
  ('Faites glisser le curseur, ou utilisez les flèches du clavier. ', 'Drag the slider, or use the arrow keys. '),
  ('Curseur avant / après : ', 'Before / after slider: '), ('moitié avant, moitié après', 'half before, half after'),
  ("'après seulement'", "'after only'"), ("'avant seulement'", "'before only'"), ("' % avant'", "' % before'"),
  ('>Tout</button>', '>All</button>'), ('Ordinateur', 'Desktop'), ('Téléphone', 'Mobile'), ('aria-label="Afficher"', 'aria-label="Show"'),
  ('Version affichée', 'Version shown'), ('aria-label="Fermer"', 'aria-label="Close"'), ('Ce qui change', 'What changes'),
  ('aria-label="Mode de comparaison"', 'aria-label="Comparison mode"'), ('>Curseur</button>', '>Slider</button>'), ('>Côte à côte</button>', '>Side by side</button>'),
  ('etiq--avant">Avant', 'etiq--avant">Before'), ('etiq--apres">Après', 'etiq--apres">After'), ("'Avant' : 'Après'", "'Before' : 'After'"),
  ('data-v="avant" aria-pressed="false">Avant<', 'data-v="avant" aria-pressed="false">Before<'), ('data-v="apres" aria-pressed="true">Après<', 'data-v="apres" aria-pressed="true">After<'),
  (', retour en haut', ', back to top'),
]
if LANG == 'es':
    for a, b in GAB_ES: T = T.replace(a, b)
if C.get('langue_page') == 'en':  # page unilingue anglaise (22/10/2026) : messages WhatsApp toujours écrits en français dans presentation.json
    for a, b in GAB_EN: T = T.replace(a, b)
    UI = {'ecrans': 'screens shown', 'ordi': 'on desktop', 'mob': 'on mobile'}
GAB_BG = [  # page unilingue bulgare (22/10/2026)
  ('lang="fr"', 'lang="bg"'), (', voir en plein écran', ', на цял екран'), ('Voir en plein écran', 'На цял екран'),
  ("Touche ← → pour passer d'avant à après · Échap pour fermer", 'Клавиши ← → за преди / след · Esc за затваряне'),
  ('Faites glisser le curseur, ou utilisez les flèches du clavier. ', 'Плъзнете плъзгача или използвайте стрелките. '),
  ('Curseur avant / après : ', 'Плъзгач преди / след: '), ('moitié avant, moitié après', 'половин преди, половин след'),
  ("'après seulement'", "'само след'"), ("'avant seulement'", "'само преди'"), ("' % avant'", "' % преди'"),
  ('>Tout</button>', '>Всички</button>'), ('Ordinateur', 'Компютър'), ('Téléphone', 'Телефон'), ('aria-label="Afficher"', 'aria-label="Покажи"'),
  ('Version affichée', 'Показана версия'), ('aria-label="Fermer"', 'aria-label="Затвори"'), ('Ce qui change', 'Какво се променя'),
  ('aria-label="Mode de comparaison"', 'aria-label="Режим на сравнение"'), ('>Curseur</button>', '>Плъзгач</button>'), ('>Côte à côte</button>', '>Едно до друго</button>'),
  ('etiq--avant">Avant', 'etiq--avant">Преди'), ('etiq--apres">Après', 'etiq--apres">След'), ("'Avant' : 'Après'", "'Преди' : 'След'"),
  ('data-v="avant" aria-pressed="false">Avant<', 'data-v="avant" aria-pressed="false">Преди<'), ('data-v="apres" aria-pressed="true">Après<', 'data-v="apres" aria-pressed="true">След<'),
  (', retour en haut', ', към началото'),
]
if C.get('langue_page') == 'bg':
    for a, b in GAB_BG: T = T.replace(a, b)
    UI = {'ecrans': 'показани екрана', 'ordi': 'на компютър', 'mob': 'на телефон'}
if C.get('tutoiement'):  # client tutoyé (23/10/2026) : chaînes fixes du gabarit à la 2e personne du singulier
    for a, b in [('Faites glisser le curseur, ou utilisez les flèches du clavier. ', 'Fais glisser le curseur, ou utilise les flèches du clavier. ')]: T = T.replace(a, b)
legende = (f'<div class="legende" aria-hidden="true"><span class="pastille"><i style="background:var(--encre)"></i>{e_(L["avant"])}</span>'
           f'<span class="pastille"><i style="background:var(--rouge)"></i>{e_(L["apres"])}</span></div>')
if C.get('essai'):
    a = C['essai']
    aside = (f'<aside class="essai" aria-labelledby="essai-titre"><h2 id="essai-titre">{e_(a["titre"])}</h2><p>Scannez avec l\'appareil photo :</p>'
             f'<div class="qr" id="qr" role="img" aria-label="QR code"></div><a class="lien-essai" href="{e_(a["url"])}" target="_blank" rel="noopener">{e_(a["lien"])}</a><small>{e_(a["note"])}</small></aside>')
else:
    m = C['methode']
    aside = (f'<aside class="essai methode" aria-labelledby="essai-titre"><h2 id="essai-titre">{e_(m["titre"])}</h2><ul>' +
             ''.join(f'<li>{ico(i)}<span>{e_(t)}</span></li>' for i, t in m['points']) + f'</ul><small>{e_(m["note"])}</small></aside>')
hero = ('<section class="hero"><div class="wrap hero__in"><div>' + f'<p class="surtitre">{e_(H["surtitre"])}</p><h1>{e_(H["titre"])}</h1><p class="script">{e_(H["script"])}</p>' +
        ''.join(f'<p class="chapo">{e_(p)}</p>' for p in H['chapo']) +
        (('<ul class="kpis">' + ''.join(f'<li><b>{e_(k["valeur"])}</b><span>{e_(k["libelle"])}</span>' + (f'<em>{e_(k["note"])}</em>' if k.get('note') else '') + '</li>' for k in H['kpis']) + '</ul>') if H.get('kpis') else '') +
        '<ul class="hero__chiffres"><li><b id="nb-ecrans"></b><span>' + UI['ecrans'] + '</span></li><li><b id="nb-ordi"></b><span>' + UI['ordi'] + '</span></li><li><b id="nb-mob"></b><span>' + UI['mob'] + '</span></li></ul>' +
        legende + '</div>' + aside + '</div></section>')

SIM_TXT = {
    'fr': {'titre': 'Avec ce gain de conversion', 'point': 'point',
           'js': 'q("sim-cmd").textContent="+ "+f(a)+" commande"+(Math.round(a)>1?"s":"")+" par mois";q("sim-eur").textContent="≈ + "+f(e)+" € de ventes par mois";q("sim-an").textContent="soit environ "+f(e*12)+" € par an, à trafic et panier constants. Aujourd’hui : environ "+f(v*t)+" commandes par mois."'},
    'es': {'titre': 'Con esta mejora de conversión', 'point': 'punto',
           'js': 'q("sim-cmd").textContent="+ "+f(a)+" pedido"+(Math.round(a)>1?"s":"")+" al mes";q("sim-eur").textContent="≈ + "+f(e)+" € de ventas al mes";q("sim-an").textContent="es decir, unos "+f(e*12)+" € al año, con el mismo tráfico y pedido medio. Hoy: unos "+f(v*t)+" pedidos al mes."'},
}
def section(s):
    SIM = SIM_TXT.get(LANG or 'fr', SIM_TXT['fr'])
    t = s['type']
    ap = f' data-apres="{e_(s["apres_ecran"])}"' if s.get('apres_ecran') else ''  # section placée juste après un écran (déplacée en JS : les écrans sont rendus côté client)
    if t == 'benchmark':  # « vu chez les autres » : capture de l'acteur, ce qu'il fait (sourcé), transposition chez le client
        cartes = ''.join(f'<li class="bm__c"><figure><img src="img/{e_(c["image"])}" alt="{e_(c["acteur"])} : page professionnelle" loading="lazy"></figure><div class="bm__t">'
                         f'<p class="bm__tag">{e_(c["tag"])}</p><h3>{e_(c["acteur"])} <span>· {e_(c["titre"])}</span></h3><p>{e_(c["fait"])}</p>'
                         f'<p class="bm__chez"><b>{e_(s.get("chez_libelle", "Chez vous"))}</b>{e_(c["chez"])}</p>'
                         f'<a class="bm__src" href="{e_(c["source"])}" target="_blank" rel="noopener nofollow">Source : {e_(c["source_libelle"])}</a></div></li>' for c in s['cartes'])
        return (f'<section class="chap bm" id="{s["id"]}"{ap} aria-labelledby="t-{s["id"]}"><div class="wrap"><p class="num">{e_(s["num"])}</p><h2 id="t-{s["id"]}">{e_(s["titre"])}</h2>' +
                (f'<p class="chap__chapo">{e_(s["chapo"])}</p>' if s.get('chapo') else '') + f'<ul class="bm__g">{cartes}</ul>' +
                (f'<p class="ana__note">{e_(s["note"])}</p>' if s.get('note') else '') + '</div></section>')
    if t == 'liste':
        return (f'<section class="chap" id="{s["id"]}"{ap} aria-labelledby="t-{s["id"]}"><div class="wrap"><p class="num">{e_(s["num"])}</p><h2 id="t-{s["id"]}">{e_(s["titre"])}</h2>' +
                (f'<p class="chap__chapo">{e_(s["chapo"])}</p>' if s.get('chapo') else '') + '<ul class="mvt">' +
                ''.join(f'<li><span class="ico">{ico(i["icone"])}</span><b>{e_(i["titre"])}</b><p>{e_(i["texte"])}</p></li>' for i in s['items']) + '</ul></div></section>')
    if t == 'suite':
        return (f'<section class="chap suite" id="{s["id"]}" aria-labelledby="t-{s["id"]}"><div class="wrap suite__in"><div><p class="num">{e_(s["num"])}</p><h2 id="t-{s["id"]}">{e_(s["titre"])}</h2>' +
                ''.join(f'<p class="chap__chapo">{e_(p)}</p>' for p in s['paragraphes']) + f'</div><p class="suite__script">{e_(s.get("signature", ""))}</p></div></section>')
    if t == 'analyse':
        k = ''.join(f'<li><b>{e_(x["valeur"])}</b><span>{e_(x["libelle"])}</span>' + (f'<em>{e_(x["note"])}</em>' if x.get('note') else '') + '</li>' for x in s['kpis'])
        c_ = ''.join(f'<li><span class="ico">{ico(i["icone"])}</span><b>{e_(i["titre"])}</b><p>{e_(i["texte"])}</p></li>' for i in s['constats'])
        sc = s['scenario']
        l_ = ''.join(f'<tr><th scope="row">{e_(r[0])}</th><td>{e_(r[1])}</td><td>{e_(r[2])}</td><td>{e_(r[3])}</td></tr>' for r in sc['lignes'])
        return (f'<section class="chap ana" id="{s["id"]}" aria-labelledby="t-{s["id"]}"><div class="wrap"><p class="num">{e_(s["num"])}</p><h2 id="t-{s["id"]}">{e_(s["titre"])}</h2>'
                f'<p class="chap__chapo">{e_(s["chapo"])}</p><ul class="ana__kpis">{k}</ul><h3 class="ana__h3">{e_(s["constats_titre"])}</h3><ul class="mvt">{c_}</ul>'
                f'<div class="ana__sc"><h3 class="ana__h3">{e_(sc["titre"])}</h3><p class="ana__intro">{e_(sc["intro"])}</p>'
                f'<div class="ana__tab"><table><thead><tr>' + ''.join(f'<th scope="col">{e_(h)}</th>' for h in sc['entetes']) + f'</tr></thead><tbody>{l_}</tbody></table></div>'
                f'<p class="ana__note">{e_(sc["note"])}</p></div><p class="ana__src">{e_(s["source"])}</p></div></section>')
    if t == 'audit':
        k = ''.join(f'<li><b>{e_(x["valeur"])}</b><span>{e_(x["libelle"])}</span>' + (f'<em>{e_(x["note"])}</em>' if x.get('note') else '') + '</li>' for x in s['kpis'])
        cl = lambda v: 'ok' if v >= 90 else ('mid' if v >= 50 else 'ko')
        T = s['tableau']
        rows = ''.join('<tr><th scope="row">' + e_(r[0]) + '</th>' + ''.join(f'<td><span class="sc {cl(r[i])}">{r[i]}</span></td><td>{e_(r[i+1])}</td>' for i in (1, 3)) + f'<td>{e_(r[5])}</td></tr>' for r in T['lignes'])
        c_ = ''.join(f'<li><span class="ico">{ico(i["icone"])}</span><b>{e_(i["titre"])}</b><p>{e_(i["texte"])}</p></li>' for i in s['constats'])
        sm = s['simulateur']
        sim = (f'<div class="ana__sc sim"><h3 class="ana__h3">{e_(sm["titre"])}</h3><p class="ana__intro">{e_(sm["intro"])}</p><div class="sim__g"><div class="sim__f">' +
               ''.join(f'<label>{e_(f[0])}<input id="sim-{f[1]}" type="number" inputmode="decimal" min="0" step="{f[3]}" value="{f[2]}"></label>' for f in sm['champs']) +
               f'<label>{e_(sm["gain_label"])}<select id="sim-gain">' + ''.join(f'<option value="{g}"' + (' selected' if g == sm['gain_defaut'] else '') + f'>+ {str(g).replace(".", ",")} {SIM["point"]}</option>' for g in sm['gains']) + '</select></label></div>'
               '<div class="sim__r" aria-live="polite"><span>' + SIM['titre'] + '</span><b id="sim-cmd">–</b><em id="sim-eur">–</em><small id="sim-an">–</small></div></div>' +
               f'<p class="ana__note">{e_(sm["note"])}</p></div>'
               '<script>(function(){var q=function(i){return document.getElementById(i)},f=function(n){return Math.round(n).toLocaleString("fr-FR")};function c(){var v=+q("sim-visites").value||0,t=(+q("sim-conv").value||0)/100,p=+q("sim-panier").value||0,g=(+q("sim-gain").value||0)/100;var a=v*g,e=a*p;' + SIM['js'] + '}["visites","conv","panier","gain"].forEach(function(i){q("sim-"+i).addEventListener("input",c);q("sim-"+i).addEventListener("change",c)});c()})()</script>')
        return (f'<section class="chap ana" id="{s["id"]}" aria-labelledby="t-{s["id"]}"><div class="wrap"><p class="num">{e_(s["num"])}</p><h2 id="t-{s["id"]}">{e_(s["titre"])}</h2>'
                f'<p class="chap__chapo">{e_(s["chapo"])}</p><ul class="ana__kpis">{k}</ul>'
                f'<h3 class="ana__h3">{e_(T["titre"])}</h3><div class="ana__tab"><table class="lh"><thead><tr>' + ''.join(f'<th scope="col">{e_(h)}</th>' for h in T['entetes']) + f'</tr></thead><tbody>{rows}</tbody></table></div><p class="ana__note">{e_(T["note"])}</p>'
                f'<h3 class="ana__h3">{e_(s["constats_titre"])}</h3><ul class="mvt">{c_}</ul>{sim}<p class="ana__src">{e_(s["source"])}</p></div></section>')
    raise ValueError(t)

langue = ''
if LANG:
    langue = ('<nav class="lang" aria-label="Langue / Idioma">' + ''.join(f'<a href="{l}.html" lang="{l}" hreflang="{l}"' + (' aria-current="true"' if l == LANG else '') + f'>{l.upper()}</a>' for l in ('es', 'fr')) + '</nav>'
              '<script>document.querySelectorAll(".lang a").forEach(function(a){a.addEventListener("click",function(e){e.preventDefault();try{localStorage.setItem("am-lang",a.lang)}catch(_){}location.href=a.getAttribute("href")+location.hash})})</script>')
bouton = langue + f'<a class="btn btn--rouge" href="{e_(C["bouton_haut"]["lien"])}">{e_(C["bouton_haut"]["texte"])}</a>' if C.get('bouton_haut') else ''
methode_css = """.essai.methode{text-align:left}.essai.methode h2{text-align:left}.methode ul{list-style:none;margin:14px 0 16px;padding:0;display:grid;gap:12px}
.methode li{display:flex;gap:12px;align-items:flex-start;font-size:14.5px;line-height:1.45;color:var(--texte)}
.methode li svg{flex:0 0 22px;width:22px;height:22px;color:var(--rouge);margin-top:1px}"""
ana_css = """.ana{background:var(--creme)}.ana__kpis{list-style:none;margin:26px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}
.ana__kpis li{background:#fff;border:1px solid var(--bord);border-radius:var(--r);padding:18px}.ana__kpis b{display:block;font:900 clamp(26px,3.4vw,34px)/1.05 var(--f-titre);color:var(--rouge)}
.ana__kpis span{display:block;margin-top:6px;font-size:14.5px;color:var(--encre);font-weight:600}.ana__kpis em{display:block;margin-top:4px;font:normal 13px/1.4 var(--f-texte);color:var(--gris)}
.ana__h3{font:700 clamp(18px,2.2vw,22px)/1.2 var(--f-titre);color:var(--encre);margin:34px 0 0}.ana__intro{margin:8px 0 0}
.ana__tab{overflow-x:auto;margin-top:14px;background:#fff;border:1px solid var(--bord);border-radius:var(--r)}.ana table{border-collapse:collapse;width:100%;font-size:14.5px}@media(min-width:900px){.ana__kpis{grid-template-columns:repeat(3,1fr)}}@media(max-width:600px){.ana table{font-size:13px}.ana th,.ana td{padding:10px 8px}.ana thead th{font-size:10.5px;letter-spacing:.04em}}
.ana th,.ana td{padding:12px 14px;text-align:left;border-bottom:1px solid var(--bord)}.ana tbody tr:last-child th,.ana tbody tr:last-child td{border-bottom:0}.ana thead th{font:700 12px/1.2 var(--f-ui);text-transform:uppercase;letter-spacing:.08em;color:var(--gris)}
.ana tbody th{font-weight:700;color:var(--encre)}.ana td{white-space:nowrap}.ana td:last-child{font-weight:800;color:var(--rouge)}.ana__note,.ana__src{font-size:13px;color:var(--gris);margin:12px 0 0}.ana__src{margin-top:26px}"""
audit_css = """.sc{display:inline-block;min-width:44px;text-align:center;padding:5px 9px;border-radius:999px;font-weight:800;color:#fff}.sc.ok{background:#2e7d3c}.sc.mid{background:#c77a14}.sc.ko{background:#b3261e}.lh td,.lh th{white-space:nowrap}
.sim__g{display:grid;grid-template-columns:1.2fr 1fr;gap:22px;margin-top:16px}.sim__f{display:grid;grid-template-columns:1fr 1fr;gap:14px}.sim__f label{display:grid;gap:6px;font-size:14px;font-weight:700;color:var(--encre)}
.sim__f input,.sim__f select{height:48px;border:1px solid var(--bord-fort);border-radius:10px;padding:0 12px;font:600 17px var(--f-ui);background:#fff;color:var(--encre);width:100%}
.sim__r{background:var(--encre);color:#fff;border-radius:16px;padding:24px;display:flex;flex-direction:column;justify-content:center;gap:6px}.sim__r span{font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--or)}
.sim__r b{font:800 clamp(24px,3vw,34px)/1.1 var(--f-titre)}.sim__r em{font-style:normal;font:700 20px var(--f-ui);color:var(--or)}.sim__r small{font-size:13.5px;line-height:1.5;color:rgba(255,255,255,.8)}
@media(max-width:700px){.sim__g{grid-template-columns:1fr}.sim__f{grid-template-columns:1fr}}"""
BM_CSS = """.bm{background:#fff}.bm__g{list-style:none;margin:26px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:18px}
.bm__c{display:flex;flex-direction:column;border:1px solid var(--bord);border-radius:var(--r);overflow:hidden;background:#fff}.bm__c figure{margin:0;aspect-ratio:16/9;overflow:hidden;background:var(--creme);border-bottom:1px solid var(--bord)}
.bm__c img{width:100%;height:100%;object-fit:cover;object-position:top center;display:block}.bm__t{padding:16px 18px 18px;display:flex;flex-direction:column;gap:8px;flex:1}
.bm__tag{margin:0;font:800 11.5px/1 var(--f-ui);letter-spacing:.14em;text-transform:uppercase;color:var(--rouge)}.bm__t h3{margin:0;font:800 18px/1.25 var(--f-titre);color:var(--encre)}.bm__t h3 span{font-weight:600}
.bm__t p{margin:0;font-size:14.5px;line-height:1.5}.bm__chez{background:var(--creme);border-left:3px solid var(--rouge);padding:10px 12px;border-radius:0 8px 8px 0}.bm__chez b{display:block;font:800 12px/1.2 var(--f-ui);letter-spacing:.08em;text-transform:uppercase;color:var(--encre);margin-bottom:4px}
.bm__src{margin-top:auto;font-size:12.5px;color:var(--gris);word-break:break-word}"""
PLACE_JS = '<script>document.querySelectorAll("[data-apres]").forEach(function(s){var c=document.getElementById(s.dataset.apres);if(c)c.after(s)})</script>'
LANG_CSS = """.lang{display:inline-flex;border:1.5px solid var(--bord-fort);border-radius:99px;overflow:hidden;font:800 12.5px/1 var(--f-ui);letter-spacing:.06em}.lang a{padding:9px 12px;color:var(--gris);text-decoration:none}.lang a[aria-current]{background:var(--rouge);color:#fff}"""
R = {
  'TITLE': e_(C['titre_page']), 'DESCRIPTION': e_(C['description']), 'LOGO': os.path.basename(C['logo']), 'LOGO_H': str(C.get('logo_h', 38)),
  'POLICES': P['link'], 'CSS_MARQUE': css + methode_css + ana_css + audit_css + LANG_CSS + BM_CSS, 'ACCENT_URL': urllib.parse.quote(c['accent']),
  'MARQUE': e_(C['marque']), 'TITRE_COURT': e_(C['titre_court']), 'BOUTON_HAUT': bouton, 'HERO': hero,
  'SOMMAIRE_SOUS': e_(C['sommaire_sous']), 'ANALYSE': '\n'.join(section(s) for s in C['sections'] if s['type'] in ('analyse', 'audit')),
  'SECTIONS': '\n'.join(section(s) for s in C['sections'] if s['type'] not in ('analyse', 'audit')), 'PIED': e_(C['pied']),
  'ECRANS': json.dumps(ecrans, ensure_ascii=False), 'LIBELLES': json.dumps(L, ensure_ascii=False), 'ESSAI_URL': (C.get('essai') or {}).get('url', ''),
}
for k, v in R.items():
    T = T.replace('{{' + k + '}}', v)
reste = re.findall(r'\{\{[A-Z_]+\}\}', T)
assert not reste, f'repères non remplis : {reste}'


# --- Bloc de réassurance (qui, quoi ne change pas, maquette, méthode sans risque, données) -------------------------------------------------------
if C.get('rassurance'):
    Ra = C['rassurance']
    cartes = ''.join(f'<li><span class="ico">{ico(c["icone"])}</span><b>{e_(c["titre"])}</b>' + ('<ul class="ras__l">' + ''.join(f'<li>{e_(x)}</li>' for x in c['liste']) + '</ul>' if c.get('liste') else '') + (f'<p>{e_(c["texte"])}</p>' if c.get('texte') else '') + '</li>' for c in Ra['cartes'])
    bloc = (f'<section class="chap ras" id="reassurance" aria-labelledby="ras-t"><div class="wrap"><div class="ras__qui"><img src="img/{e_(os.path.basename(Ra["photo"]))}" alt="{e_(Ra["nom"])}" width="84" height="84"><div><p class="num">{e_(Ra["num"])}</p>'
            f'<h2 id="ras-t">{e_(Ra["titre"])}</h2><p class="chap__chapo">{e_(Ra["qui"])}</p></div></div><ul class="mvt ras__c">{cartes}</ul></div></section>')
    T = T.replace('<section class="sommaire"', bloc + '\n  <section class="sommaire"', 1)
    T = T.replace('</body>', '<style>.ras{background:#fff;border-bottom:1px solid var(--bord)}.ras__qui{display:flex;gap:20px;align-items:center;margin-bottom:26px}.ras__qui img{width:84px;height:84px;border-radius:50%;object-fit:cover;flex:none;border:3px solid var(--bord)}.ras__qui .chap__chapo{margin-top:8px}.ras__c{margin-top:0}.ras__l{margin:8px 0 0;padding:0;list-style:none}.ras__l li{padding:6px 0 6px 22px;position:relative;border-top:1px solid var(--bord);font-size:14.5px;line-height:1.4;color:var(--texte)}.ras__l li::before{content:"\\2713";position:absolute;left:0;color:#1f9d55;font-weight:900}@media(max-width:700px){.ras__qui{align-items:flex-start}.ras__qui img{width:64px;height:64px}}</style></body>', 1)

# --- Retour client par WhatsApp : bouton flottant animé + bulle (plus de section finale ni de question sous chaque écran : jugé trop lourd par Bertrand, 12/10/2026) -------------------------------------------------
if C.get('retour'):
    Rt = C['retour']; num = re.sub(r'\D', '', Rt['numero'])
    RF = globals().get('C_FR', C)['retour']  # textes des messages en français, libellés des boutons dans la langue de la page
    Rt = dict(Rt, msg_libre=RF['msg_libre'], pref_msg=RF['pref_msg'], chap_yes_msg=RF['chap_yes_msg'], chap_no_msg=RF['chap_no_msg'],
              rapides=[dict(q, msg=qf['msg']) for q, qf in zip(Rt['rapides'], RF['rapides'])])
    TF = {e['id']: e.get('titre', '') for e in globals().get('C_FR', C)['ecrans']}  # titres d'écran cités dans les messages : en français
    wa = lambda msg: f'https://wa.me/{num}?text=' + urllib.parse.quote(msg)
    WA_ICO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.2 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.5-4-4.7-4.2-.1-.2-1.1-1.5-1.1-2.8s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 1.9c.1.2.1.4 0 .5l-.4.6c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1.1c.2-.3.4-.2.6-.1l1.9.9c.3.1.5.2.5.3.1.2.1.8-.1 1.3z"/></svg>'
    q0 = Rt['rapides'][0]
    rapides = (f'<a class="wa-big" href="{e_(wa(q0["msg"]))}" target="_blank" rel="noopener">{WA_ICO}<span>{e_(q0["emoji"])} {e_(q0["label"])}</span></a><div class="wa-sec"><span>{e_(Rt["ou"])}</span>' +
               ''.join(f'<a class="wa-q" href="{e_(wa(q["msg"]))}" target="_blank" rel="noopener">{e_(q["emoji"])} {e_(q["label"])}</a>' for q in Rt['rapides'][1:]) +
               f'<a class="wa-q" href="{e_(wa(Rt["msg_libre"]))}" target="_blank" rel="noopener">✍️ {e_(Rt["principal"])}</a></div>')
    sect = (f'<section class="wa-fin" id="opinion" aria-labelledby="wa-t"><div class="wrap"><p class="num">{e_(Rt["num"])}</p><h2 id="wa-t">{e_(Rt["titre"])}</h2><p class="wa-fin__p">{e_(Rt["texte"])}</p>'
            f'<div id="wa-pref" class="wa-pref" data-q="{e_(Rt['pref'])}"></div><div class="wa-rap">{rapides}</div><p class="wa-note">{e_(Rt["note"])}</p></div></section>')
    fab = (f'<a class="wa-fab" id="wa-fab" href="{e_(wa(Rt["msg_libre"]))}" target="_blank" rel="noopener" aria-label="{e_(Rt["fab"])}"><span class="wa-bulle" id="wa-bulle">{e_(Rt["bulle"])}</span>{WA_ICO}<b>{e_(Rt["fab"])}</b></a>')
    css_wa = """
.wa-fab{position:fixed;right:18px;bottom:calc(18px + env(safe-area-inset-bottom));z-index:40;display:flex;align-items:center;gap:10px;background:#25d366;color:#fff;text-decoration:none;border-radius:999px;padding:14px 20px 14px 16px;font:800 15px/1 var(--f-ui);box-shadow:0 10px 28px rgba(0,60,20,.35)}
.wa-fab svg{width:28px;height:28px;flex:none}.wa-fab:hover{background:#1ebe5b}
.wa-fab::before{content:"";position:absolute;inset:0;border-radius:inherit;border:3px solid #25d366;animation:waRing 2.2s ease-out infinite;pointer-events:none}
@keyframes waRing{0%{transform:scale(1);opacity:.9}100%{transform:scale(1.35,1.9);opacity:0}}
.wa-fab.wa-secoue{animation:waShake .9s ease}
@keyframes waShake{0%,100%{transform:none}15%{transform:rotate(-6deg) scale(1.06)}30%{transform:rotate(5deg) scale(1.06)}45%{transform:rotate(-4deg)}60%{transform:rotate(3deg)}}
.wa-bulle{position:absolute;right:6px;bottom:calc(100% + 12px);width:max-content;max-width:min(300px,72vw);background:#fff;color:var(--encre);border-radius:14px;padding:11px 15px;font:700 14px/1.3 var(--f-ui);white-space:nowrap;box-shadow:0 8px 26px rgba(0,0,0,.2);opacity:0;transform:translateY(8px) scale(.96);transition:.35s;pointer-events:none}
.wa-bulle::after{content:"";position:absolute;right:26px;top:100%;border:8px solid transparent;border-top-color:#fff}
.wa-bulle.on{opacity:1;transform:none}
.wa-chap{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:20px 0 16px;padding:14px 16px;background:#e8f8ee;border:1.5px solid #25d366;border-radius:16px}.wa-chap>b{font:800 15px/1.2 var(--f-ui);color:#0b6b33;margin-right:6px}
.wa-chap a{display:inline-flex;align-items:center;gap:8px;border-radius:999px;padding:11px 16px;font:800 14px/1 var(--f-ui);text-decoration:none;background:#fff;color:#0b6b33;border:1.5px solid #25d366}.wa-chap a:first-of-type{background:#25d366;color:#fff}.wa-chap a:hover{filter:brightness(.95)}
.wa-fin{background:linear-gradient(160deg,var(--rouge-fonce),var(--rouge));color:#fff;padding:clamp(48px,7vw,84px) 0}
.wa-fin .num{color:var(--or)}.wa-fin h2{font:800 clamp(28px,4vw,44px)/1.1 var(--f-titre);margin:6px 0 0;color:#fff}
.wa-fin__p{font-size:clamp(16px,1.8vw,19px);max-width:56ch;margin:14px 0 0;color:rgba(255,255,255,.88)}
.wa-rap{margin-top:22px}.wa-sec{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-top:18px;color:rgba(255,255,255,.75);font-size:14px}.wa-pref{margin-top:24px;font:700 15px/1.3 var(--f-ui);color:rgba(255,255,255,.9)}.wa-pref b{display:block;margin-bottom:10px}.wa-pref a{display:inline-flex;align-items:center;justify-content:center;min-width:44px;height:44px;margin:0 8px 8px 0;border-radius:12px;background:rgba(255,255,255,.14);border:1.5px solid rgba(255,255,255,.4);color:#fff;text-decoration:none;font:800 16px var(--f-ui)}.wa-pref a:hover{background:#25d366;border-color:#25d366}
.wa-q{display:inline-flex;align-items:center;gap:8px;background:rgba(255,255,255,.12);border:1.5px solid rgba(255,255,255,.45);color:#fff;border-radius:999px;padding:11px 16px;font:700 14.5px/1.2 var(--f-ui);text-decoration:none}.wa-q:hover{background:#fff;color:var(--rouge)}
.wa-big{position:relative;display:inline-flex;align-items:center;gap:14px;margin-top:22px;background:#25d366;color:#fff;border-radius:18px;padding:20px 30px;font:800 clamp(17px,2vw,21px)/1.1 var(--f-ui);text-decoration:none;box-shadow:0 12px 34px rgba(0,0,0,.28);animation:waPulse 2.4s ease-in-out infinite}
.wa-big svg{width:34px;height:34px}.wa-big:hover{background:#1ebe5b}
@keyframes waPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.045)}}
.wa-note{margin:16px 0 0;font-size:14px;color:rgba(255,255,255,.7)}
@media(max-width:700px){.wa-fab b{display:none}.wa-fab{padding:15px}.wa-bulle{right:0;white-space:normal}.wa-rap{grid-template-columns:1fr}.wa-big{display:flex;justify-content:center;width:100%}}
@media(prefers-reduced-motion:reduce){.wa-fab::before,.wa-big,.wa-fab.wa-secoue{animation:none}}
.kpis{list-style:none;margin:26px 0 0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:10px;max-width:640px}.kpis li{background:#fff;border:1px solid var(--bord);border-radius:14px;padding:14px 16px}
.kpis b{display:block;font:800 20px/1.1 var(--f-titre);color:var(--rouge)}.kpis span{display:block;margin-top:6px;font-size:13.5px;line-height:1.35;color:var(--texte)}
@media(max-width:700px){.kpis{grid-template-columns:1fr}}
"""
    js_wa = ('<script>(function(){var N=%s,Y=%s,NO=%s,Q=%s,LY=%s,LN=%s,PQ=%s,TF=%s;var tf=function(c){return TF[c.id]||c.querySelector("h2").textContent};'
      'var wa=function(m){return "https://wa.me/"+N+"?text="+encodeURIComponent(m)};'
      'var f=document.getElementById("wa-fab"),b=document.getElementById("wa-bulle"),fin=document.getElementById("opinion"),vus={},n=0,montre=false;'
      'if("IntersectionObserver"in window){var o=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting&&!vus[e.target.id]){vus[e.target.id]=1;n++;if(n==3&&!montre){montre=true;b.classList.add("on");f.classList.add("wa-secoue");setTimeout(function(){b.classList.remove("on")},7000)}}})},{threshold:.4});'
      'document.querySelectorAll(".chap[data-app]").forEach(function(c){o.observe(c)});'
      'if(fin)new IntersectionObserver(function(e){f.style.display=e[0].isIntersecting?"none":"flex"}).observe(fin)}'
      'setInterval(function(){if(document.hidden)return;f.classList.remove("wa-secoue");void f.offsetWidth;f.classList.add("wa-secoue")},22000);'
      '})()</script>') % (json.dumps(num), json.dumps(Rt['chap_yes_msg']), json.dumps(Rt['chap_no_msg']), json.dumps(Rt['chap_q']), json.dumps(Rt['chap_yes']), json.dumps(Rt['chap_no']), json.dumps(Rt['pref_msg']), json.dumps(TF, ensure_ascii=False))
    T = T.replace('</body>', f'<style>{css_wa}</style>{fab}{js_wa}</body>', 1)
T = T.replace('</body>', PLACE_JS + '</body>', 1)
open(os.path.join(site, (LANG + '.html') if LANG else 'index.html'), 'w', encoding='utf-8').write(T)
print(f'site/ : {len(ecrans)} écrans ({sum(1 for e in ecrans if e["seul"])} « après » seuls), {len(os.listdir(img_out))} fichiers')
