#!/usr/bin/env python3
"""Diaporama plein écran d'une démo : un écran par diapo, avant/après en grand, on fait défiler.
Usage : python3 outils/diaporama.py projets/<nom>   (APRÈS build.py : lit presentation.json + site/img)
Résultat : site/index.html = diaporama ; l'ancienne page détaillée devient site/detail.html (lien en dernière diapo)."""
import json, os, sys, html
from PIL import Image

proj = sys.argv[1].rstrip('/'); site = os.path.join(proj, 'site'); img = os.path.join(site, 'img')
C = json.load(open(os.path.join(proj, 'presentation.json')))
# page bilingue (langues dans presentation.json) : `diaporama.py <projet> es` -> site/diapo-es.html, version détaillée = es.html ;
# sans langue sur un projet bilingue : les deux diapos + index.html qui redirige vers diapo-<langue>.html (28/10/2026)
LANG = sys.argv[2] if len(sys.argv) > 2 else None
if C.get('langues') and not LANG:
    import subprocess
    for l in C['langues']: subprocess.run([sys.executable, os.path.abspath(__file__), proj, l], check=True)
    open(os.path.join(site, 'index.html'), 'w').write(
      '<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"></head><body>'
      + ' · '.join(f'<a href="diapo-{l}.html">{l.upper()}</a>' for l in C['langues'])
      + f'<script>(function(){{var l="{C["langues"][0]}";try{{l=localStorage.getItem("am-lang")||(/^fr/i.test(navigator.language||"")?"fr":"es")}}catch(_){{}}location.replace("diapo-"+l+".html"+location.hash)}})()</script></body></html>')
    print('site/index.html -> ' + ', '.join(f'diapo-{l}.html' for l in C['langues'])); sys.exit(0)
if LANG:
    def tr(o, l):
        if isinstance(o, dict):
            if set(o) == {'fr', 'es'}: return o[l]
            return {k: tr(v, l) for k, v in o.items()}
        if isinstance(o, list): return [tr(v, l) for v in o]
        return o
    C = tr(C, LANG)
# vouvoiement par défaut ; "tutoiement": true dans presentation.json pour un client tutoyé (23/10/2026)
TU = {'cover': "Pour chaque écran : ton site aujourd'hui, puis notre proposition.<br>Fais glisser le curseur, ou touche « Avant » et « Après ».", 'alt': "Avant : ton site aujourd&#39;hui",
      'seul': "Proposition : n&#39;existe pas encore sur ton site", 'astuce': "Touche l'image pour l'agrandir"} if C.get('tutoiement') else \
     {'cover': "Pour chaque écran : votre site aujourd'hui, puis notre proposition.<br>Faites glisser le curseur, ou touchez « Avant » et « Après ».", 'alt': "Avant : votre site aujourd&#39;hui",
      'seul': "Proposition : n&#39;existe pas encore sur votre site", 'astuce': "Touchez l'image pour l'agrandir"}
e_ = lambda s: html.escape(str(s or ''), quote=True)
if not LANG and os.path.exists(os.path.join(site, 'index.html')):
    os.replace(os.path.join(site, 'index.html'), os.path.join(site, 'detail.html'))
col = C['couleurs']; pol = C['polices']

def taille(f):
    with Image.open(os.path.join(img, f)) as i: return i.size

slides, menu = [], []
# couverture
slides.append(f'''<section class="sl cover" id="debut"><div class="cover__in">
<img class="cover__logo" src="img/{e_(os.path.basename(C['logo']))}" alt="{e_(C['marque'])}">
<p class="sur">{e_(C.get('titre_court'))}</p><h1>{e_(C['marque'])}</h1>
<p class="cover__txt">{TU['cover']}</p>
<button class="go" data-next>Commencer <span aria-hidden="true">↓</span></button></div></section>''')
def extra(eid):  # sections placées après un écran (« apres_ecran ») : benchmark = une diapo par carte, liste = une diapo
    for s in C.get('sections', []):
        if s.get('apres_ecran') != eid: continue
        if s['type'] == 'benchmark':
            slides.append(f'<section class="sl partie" id="{e_(s["id"])}"><div class="partie__in"><p class="sur">{e_(s["num"])}</p><h2>{e_(s["titre"])}</h2><p>{e_(s.get("chapo"))}</p>'
                          f'<button class="go" data-next>Voir les idées <span aria-hidden="true">↓</span></button></div></section>')
            menu.append(f'<li class="m-partie"><a href="#{e_(s["id"])}">{e_(s["num"])} · {e_(s["titre"])}</a></li>')
            for k, c in enumerate(s['cartes'], 1):
                cid = f'{s["id"]}-{k}'
                slides.append(f'''<section class="sl bmk" id="{cid}"><header class="ecran__t"><span class="ecran__n">Idée {k}</span><h2>{e_(c['acteur'])} <span class="bmk__s">· {e_(c['titre'])}</span></h2></header>
<div class="ecran__c"><div class="zone"><img class="bmk__img" src="img/{e_(c['image'])}" alt="{e_(c['acteur'])} : page professionnelle" loading="lazy"></div>
<aside class="ecran__p bmk__p"><p class="bmk__tag">{e_(c['tag'])}</p><p class="bmk__fait">{e_(c['fait'])}</p><div class="bmk__chez"><b>{e_(s.get('chez_libelle', 'Chez vous'))}</b>{e_(c['chez'])}</div>
<a class="bmk__src" href="{e_(c['source'])}" target="_blank" rel="noopener nofollow">Source : {e_(c['source_libelle'])}</a></aside></div></section>''')
                menu.append(f'<li><a href="#{cid}"><b>{k:02d}</b> {e_(c["acteur"])} · {e_(c["titre"])}</a></li>')
        elif s['type'] == 'liste':
            its = ''.join(f'<li><b>{e_(i["titre"])}</b><p>{e_(i["texte"])}</p></li>' for i in s['items'])
            slides.append(f'<section class="sl lst" id="{e_(s["id"])}"><header class="ecran__t"><span class="ecran__n">{e_(s["num"])}</span><h2>{e_(s["titre"])}</h2></header>'
                          f'<div class="lst__in">{"<p class=lst__ch>" + e_(s["chapo"]) + "</p>" if s.get("chapo") else ""}<ul class="lst__g">{its}</ul></div></section>')
            menu.append(f'<li class="m-partie"><a href="#{e_(s["id"])}">{e_(s["num"])} · {e_(s["titre"])}</a></li>')

n = 0
for e in C['ecrans']:
    if e.get('partie'):
        P = e['partie']; pid = 'p-' + e['id']
        slides.append(f'<section class="sl partie" id="{pid}"><div class="partie__in"><p class="sur">{e_(P["num"])}</p><h2>{e_(P["titre"])}</h2><p>{e_(P.get("texte"))}</p>'
                      f'<button class="go" data-next>Voir les écrans <span aria-hidden="true">↓</span></button></div></section>')
        menu.append(f'<li class="m-partie"><a href="#{pid}">{e_(P["num"])} · {e_(P["titre"])}</a></li>')
    av = f'{e["id"]}-avant.jpg'; ap = f'{e["id"]}-apres.jpg'
    if not os.path.exists(os.path.join(img, ap)): continue
    n += 1
    a_avant = os.path.exists(os.path.join(img, av))
    mob = e.get('app') == 'mob'
    w, h = taille(ap); haut = h / w > (2.3 if mob else 0.7)
    hv = round(min(h, w * (2.164 if mob else 0.625))) if haut else h  # page plus haute qu'un écran : on montre le haut, « Voir toute la page » pour le reste
    pts = ''.join(f'<li>{e_(p)}</li>' for p in e.get('points', []))
    calques = (f'<img class="av" src="img/{av}" alt="{TU["alt"]}" loading="lazy">' if a_avant else '') + \
              f'<img class="ap" src="img/{ap}" alt="Après : notre proposition" loading="lazy">'
    ctrl = ('<div class="bascule" role="group" aria-label="Avant ou après"><button data-v="avant">Avant</button><button data-v="apres" class="on">Après</button></div>'
            if a_avant else f'<div class="bascule seul"><span>{TU["seul"]}</span></div>')
    slides.append(f'''<section class="sl ecran{' mob' if mob else ''}{' duo' if a_avant else ''}" id="{e_(e['id'])}" data-n="{n}">
<header class="ecran__t"><span class="ecran__n">{n:02d}</span><h2>{e_(e['titre'])}</h2></header>
<div class="ecran__c"><div class="zone"><div class="scene{' haut' if haut else ''}" style="--r:{w}/{hv};--rn:{w/hv:.4f}">{calques}
{'<span class="eti eti--av">Avant</span><span class="eti eti--ap">Après</span><span class="poignee" aria-hidden="true"><i></i></span>' if a_avant else '<span class="eti eti--ap">Proposition</span>'}</div></div>
<aside class="ecran__p"><p class="astuce">{TU['astuce']}</p>{ctrl}<ul>{pts}</ul>{'<button class="tout" data-tout>Voir toute la page</button>' if haut else ''}</aside></div></section>''')
    menu.append(f'<li><a href="#{e_(e["id"])}"><b>{n:02d}</b> {e_(e["titre"])}</a></li>')
    extra(e['id'])
S = next((s for s in C.get('sections', []) if s.get('type') == 'suite'), None)
fin_t = S['titre'] if S else 'Et ensuite'
fin_p = ''.join(f'<p>{e_(p)}</p>' for p in (S or {}).get('paragraphes', []))
slides.append(f'''<section class="sl partie fin" id="fin"><div class="partie__in"><p class="sur">{e_((S or {}).get('num', 'Et ensuite'))}</p><h2>{e_(fin_t)}</h2>{fin_p}
<p class="sig">{e_((S or {}).get('signature'))}</p><a class="go" href="detail.html">Voir la version détaillée</a><p class="pied">{e_(C.get('pied'))}</p></div></section>''')

css = f''':root{{--accent:{col['accent']};--accent-f:{col['accent_fonce']};--encre:{col['encre']};--texte:{col['texte']};--gris:{col['gris']};--bord:{col['bord']};--creme:{col['creme']};--creme2:{col['creme2']};--ft:{pol['titre']};--fx:{pol['texte']}}}
*{{box-sizing:border-box}}html,body{{margin:0;height:100%;background:var(--creme);color:var(--texte);font-family:var(--fx)}}
button{{font:inherit;cursor:pointer}}
.barre{{position:fixed;inset:0 0 auto 0;height:56px;z-index:20;display:flex;align-items:center;gap:14px;padding:0 20px;background:rgba(255,255,255,.92);backdrop-filter:blur(8px);border-bottom:1px solid var(--bord)}}
.barre img{{height:34px}}.barre__t{{font-weight:700;color:var(--encre);font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.barre__d{{margin-left:auto;display:flex;align-items:center;gap:8px}}.compte{{font-weight:700;color:var(--gris);font-size:14px;min-width:64px;text-align:right}}
.rond{{width:40px;height:40px;border-radius:50%;border:1px solid var(--bord);background:#fff;display:flex;align-items:center;justify-content:center;font-size:18px;color:var(--encre)}}
.somm{{height:40px;padding:0 16px;border-radius:20px;border:0;background:var(--encre);color:#fff;font-weight:700;font-size:14px}}
.prog{{position:fixed;left:0;top:56px;height:3px;background:var(--accent);z-index:21;width:0;transition:width .3s}}
main{{height:100svh;overflow-y:auto;scroll-snap-type:y mandatory;overscroll-behavior:contain}}
.sl{{height:100svh;scroll-snap-align:start;scroll-snap-stop:always;padding:72px 24px 18px;display:flex;flex-direction:column;position:relative}}
.sur{{font-weight:800;letter-spacing:.18em;text-transform:uppercase;color:var(--accent);font-size:13px;margin:0 0 12px}}
.cover,.partie{{align-items:center;justify-content:center;text-align:center}}
.cover{{background:var(--creme2)}}.cover__in,.partie__in{{max-width:760px}}
.cover__logo{{height:90px;max-width:86vw;object-fit:contain;margin-bottom:22px}}.cover h1,.partie h2{{font-family:var(--ft);color:var(--encre);font-size:clamp(34px,6vw,64px);line-height:1.05;margin:0 0 18px;font-weight:800}}
.cover__txt,.partie p{{font-size:clamp(16px,2vw,20px);line-height:1.55;margin:0 0 26px}}
.partie{{background:var(--encre);color:rgba(255,255,255,.85)}}.partie h2{{color:#fff}}.partie .sur{{color:{col.get('or', col['accent'])}}}
.go{{display:inline-flex;align-items:center;gap:10px;height:54px;padding:0 28px;border-radius:28px;border:0;background:var(--accent);color:#fff;font-weight:800;font-size:16px;text-decoration:none}}
.fin .sig{{font-style:italic;color:#fff}}.fin .pied{{font-size:13px;opacity:.6;margin-top:22px}}
.ecran__t{{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 14px;max-width:1500px;width:100%;margin:0 auto 12px}}
.ecran__n{{font-family:var(--ft);font-weight:800;color:var(--accent);font-size:22px}}
.ecran__t h2{{font-family:var(--ft);color:var(--encre);font-weight:800;font-size:clamp(20px,2.4vw,32px);line-height:1.15;margin:0}}
.ecran__c{{flex:1;min-height:0;display:flex;gap:30px;max-width:1500px;width:100%;margin:0 auto;align-items:center;justify-content:center}}
.zone{{flex:1;min-width:0;min-height:0;align-self:stretch;container-type:size;display:flex;align-items:center;justify-content:center}}
.scene{{position:relative;aspect-ratio:var(--r);width:min(100cqw,calc(100cqh * var(--rn)));border-radius:10px;overflow:hidden;box-shadow:0 18px 50px rgba(9,25,43,.18);background:#fff;--p:0%;touch-action:pan-y;user-select:none}}
.mob .scene{{border-radius:28px;border:8px solid var(--encre)}}
.scene img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:top;display:block;pointer-events:none}}
.scene .ap{{clip-path:inset(0 0 0 var(--p))}}.duo.anime .scene .ap{{transition:clip-path 1.3s cubic-bezier(.65,0,.35,1)}}
.poignee{{position:absolute;top:0;bottom:0;left:var(--p);width:44px;margin-left:-22px;cursor:ew-resize;touch-action:none;z-index:3}}
.duo.anime .poignee{{transition:left 1.3s cubic-bezier(.65,0,.35,1)}}
.poignee::before{{content:"";position:absolute;left:21px;top:0;bottom:0;width:3px;background:#fff;box-shadow:0 0 8px rgba(0,0,0,.35)}}
.poignee i{{position:absolute;left:2px;top:50%;width:40px;height:40px;margin-top:-20px;border-radius:50%;background:#fff;box-shadow:0 3px 12px rgba(0,0,0,.3)}}
.poignee i::before{{content:"‹ ›";position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-weight:800;color:var(--encre);font-size:16px}}
.eti{{position:absolute;top:12px;z-index:2;font-weight:800;font-size:12px;letter-spacing:.12em;text-transform:uppercase;padding:7px 11px;border-radius:6px;color:#fff;transition:opacity .3s}}
.eti--av{{left:12px;background:rgba(9,25,43,.85)}}.eti--ap{{right:12px;background:var(--accent)}}
.ecran__p{{width:300px;flex:0 0 300px;align-self:center}}
.bascule{{display:flex;background:#fff;border:1px solid var(--bord);border-radius:30px;padding:4px;margin-bottom:18px}}
.bascule button{{flex:1;height:46px;border:0;border-radius:24px;background:none;font-weight:800;font-size:15px;color:var(--gris)}}
.bascule button.on{{background:var(--encre);color:#fff}}.bascule.seul span{{padding:10px 14px;font-weight:700;font-size:14px;color:var(--accent-f)}}
.ecran__p ul{{list-style:none;margin:0;padding:0;display:grid;gap:12px}}
.ecran__p li{{position:relative;padding-left:26px;font-size:15.5px;line-height:1.45}}
.ecran__p li::before{{content:"";position:absolute;left:0;top:5px;width:14px;height:14px;border-radius:50%;background:var(--accent)}}
.astuce{{display:none;font-size:12.5px;color:var(--gris);text-align:center;margin:0 0 8px}}
.tout{{margin-top:16px;border:1px solid var(--encre);background:#fff;border-radius:22px;height:42px;padding:0 18px;font-weight:700;font-size:14px;color:var(--encre)}}
.suiv{{position:fixed;right:20px;bottom:20px;z-index:20;display:flex;flex-direction:column;gap:8px}}
.suiv .rond{{width:50px;height:50px;font-size:20px;box-shadow:0 6px 18px rgba(9,25,43,.15)}}
.menu{{position:fixed;inset:0;z-index:30;background:rgba(9,25,43,.55);display:none}}.menu.on{{display:block}}
.menu__in{{position:absolute;right:0;top:0;bottom:0;width:min(440px,100%);background:#fff;overflow:auto;padding:20px 22px 40px}}
.menu ol{{list-style:none;margin:10px 0 0;padding:0}}.menu li a{{display:block;padding:11px 4px;border-bottom:1px solid var(--bord);color:var(--encre);text-decoration:none;font-size:15px}}
.menu li a b{{color:var(--accent);margin-right:8px}}.menu .m-partie a{{background:var(--creme);font-weight:800;padding-left:10px;margin-top:10px;border-radius:6px}}
.menu__f{{display:flex;justify-content:space-between;align-items:center}}
.grand{{position:fixed;inset:0;z-index:40;background:rgba(9,25,43,.92);display:none;overflow:auto}}.grand.on{{display:block}}
.grand__b{{position:sticky;top:0;display:flex;gap:10px;justify-content:center;padding:12px;background:rgba(9,25,43,.95);z-index:2}}
.grand__b button{{height:42px;padding:0 18px;border-radius:21px;border:1px solid rgba(255,255,255,.4);background:none;color:#fff;font-weight:700}}.grand__b button.on{{background:#fff;color:var(--encre)}}
.grand img{{display:block;margin:0 auto 40px;max-width:min(1200px,100%)}}.grand.mob img{{max-width:420px;width:100%}}
.bmk__s{{font-weight:600;color:var(--gris)}}
.bmk__img{{max-width:100%;max-height:100%;object-fit:contain;border-radius:10px;box-shadow:0 18px 50px rgba(9,25,43,.18);background:#fff}}
.bmk__p{{width:380px;flex:0 0 380px;display:flex;flex-direction:column;gap:14px}}.bmk__tag{{margin:0;font-weight:800;font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--accent)}}
.bmk__fait{{margin:0;font-size:16px;line-height:1.5}}.bmk__chez{{background:#fff;border-left:4px solid var(--accent);border-radius:0 10px 10px 0;padding:14px 16px;font-size:15.5px;line-height:1.45;color:var(--encre)}}
.bmk__chez b{{display:block;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--accent-f);margin-bottom:6px}}.bmk__src{{font-size:12.5px;color:var(--gris);word-break:break-word}}
.lst__in{{flex:1;min-height:0;max-width:1100px;width:100%;margin:0 auto;display:flex;flex-direction:column;justify-content:safe center;overflow-y:auto}}.lst__ch{{font-size:17px;line-height:1.5;margin:0 0 18px}}
.lst__g{{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:14px}}.lst__g li{{background:#fff;border:1px solid var(--bord);border-radius:12px;padding:18px 20px}}
.lst__g b{{display:block;font-family:var(--ft);font-size:18px;color:var(--encre);margin-bottom:6px}}.lst__g p{{margin:0;font-size:15px;line-height:1.5}}
@media (max-width:900px){{
 .bmk .ecran__c{{gap:12px}}.bmk .zone{{flex:0 0 26svh}}.bmk__p{{width:100%;flex:1 1 auto;gap:8px}}.bmk__fait{{font-size:14px;line-height:1.42}}.bmk__chez{{font-size:14px;padding:10px 12px}}.bmk__s{{display:block;font-size:.8em}}
 .lst__ch{{font-size:14px;margin-bottom:10px}}.lst__g{{grid-template-columns:1fr;gap:8px}}.lst__g li{{padding:10px 12px}}.lst__g b{{font-size:15px;margin-bottom:3px}}.lst__g p{{font-size:13px;line-height:1.4}}
 .barre{{padding:0 12px;gap:10px}}.barre__t{{display:none}}.somm{{padding:0 12px}}
 .sl{{padding:66px 14px 12px}}
 .ecran__t{{margin-bottom:8px}}.ecran__n{{font-size:17px}}
 .ecran__c{{flex-direction:column;gap:10px;justify-content:flex-start}}
 .zone{{width:100%}}.mob .scene{{border-width:6px;border-radius:22px}}
 .ecran__p{{width:100%;flex:0 0 auto}}.bascule{{margin-bottom:10px}}.bascule button{{height:42px}}
 .ecran__p ul{{gap:6px}}.ecran__p li{{font-size:14px}}.ecran__p li:nth-child(n+2){{display:none}}
 .tout{{display:none}}.astuce{{display:block}}
 .sl{{padding-bottom:68px}}.suiv{{right:50%;transform:translateX(50%);bottom:max(12px,env(safe-area-inset-bottom))}}.suiv .haut-b{{display:none}}
 .suiv .bas-b{{width:auto;height:44px;border-radius:22px;padding:0 20px;gap:8px;font-size:15px;font-weight:800;background:var(--encre);color:#fff;border:0;animation:pousse 2.4s ease-in-out infinite}}
 .suiv .bas-b::before{{content:"Écran suivant"}}.suiv.fin-on{{display:none}}
}}
@keyframes pousse{{0%,70%,100%{{transform:translateY(0)}}80%{{transform:translateY(4px)}}90%{{transform:translateY(-2px)}}}}'''

js = '''(function(){
var M=document.querySelector('main'),S=[].slice.call(document.querySelectorAll('.sl')),N=document.querySelectorAll('.ecran').length,cpt=document.querySelector('.compte'),pg=document.querySelector('.prog');
function cur(){var y=M.scrollTop+M.clientHeight/2;for(var i=0;i<S.length;i++){if(S[i].offsetTop+S[i].offsetHeight>y)return i}return S.length-1}
function aller(i){i=Math.max(0,Math.min(S.length-1,i));S[i].scrollIntoView({behavior:'smooth'})}
document.querySelectorAll('[data-next]').forEach(function(b){b.onclick=function(){aller(cur()+1)}});
document.querySelector('.haut-b').onclick=function(){aller(cur()-1)};document.querySelector('.bas-b').onclick=function(){aller(cur()+1)};
document.addEventListener('keydown',function(e){if(document.querySelector('.grand.on,.menu.on'))return;if(['ArrowDown','PageDown',' ','ArrowRight'].indexOf(e.key)>-1){e.preventDefault();aller(cur()+1)}if(['ArrowUp','PageUp','ArrowLeft'].indexOf(e.key)>-1){e.preventDefault();aller(cur()-1)}});
function maj(){var s=S[cur()];var n=s.dataset.n;cpt.textContent=n?(n+' / '+N):'';pg.style.width=(100*cur()/(S.length-1))+'%';document.querySelector('.suiv').classList.toggle('fin-on',cur()===S.length-1)}
M.addEventListener('scroll',function(){clearTimeout(M._t);M._t=setTimeout(maj,60)});maj();
// avant / après
function pose(s,p,anim){s.classList.toggle('anime',!!anim);s.querySelector('.scene').style.setProperty('--p',p+'%');
 s.querySelectorAll('.bascule button').forEach(function(b){b.classList.toggle('on',(b.dataset.v==='avant')===(p>=50))});
 s.querySelector('.eti--av').style.opacity=p>8?1:0;s.querySelector('.eti--ap').style.opacity=p<92?1:0}
document.querySelectorAll('.duo').forEach(function(s){
 pose(s,100,false);
 s.querySelectorAll('.bascule button').forEach(function(b){b.onclick=function(){pose(s,b.dataset.v==='avant'?100:0,true)}});
 var sc=s.querySelector('.scene'),h=s.querySelector('.poignee');
 function bouge(e){var r=sc.getBoundingClientRect();pose(s,Math.max(0,Math.min(100,(e.clientX-r.left)/r.width*100)),false)}
 h.addEventListener('pointerdown',function(e){h.setPointerCapture(e.pointerId);h.onpointermove=bouge});
 h.addEventListener('pointerup',function(){h.onpointermove=null});
 sc.addEventListener('click',function(e){if(e.target!==h&&!h.contains(e.target))bouge(e)});
});
var vu=new IntersectionObserver(function(es){es.forEach(function(x){if(x.isIntersecting&&!x.target._vu){x.target._vu=1;setTimeout(function(){pose(x.target,0,true)},700)}})},{root:M,threshold:.6});
document.querySelectorAll('.duo').forEach(function(s){vu.observe(s)});
// sommaire
var mn=document.querySelector('.menu');document.querySelector('.somm').onclick=function(){mn.classList.add('on')};
mn.onclick=function(e){if(e.target===mn||e.target.closest('[data-ferme]'))mn.classList.remove('on');var a=e.target.closest('a');if(a){e.preventDefault();mn.classList.remove('on');document.querySelector(a.getAttribute('href')).scrollIntoView()}};
// page entière
var G=document.querySelector('.grand'),GI=G.querySelector('img');
function ouvre(s){var av=s.querySelector('.av'),ap=s.querySelector('.ap');
 G.classList.toggle('mob',s.classList.contains('mob'));var bb=G.querySelectorAll('.grand__b [data-g]');bb[0].style.display=av?'':'none';
 function m(v){GI.src=(v==='avant'?av:ap).src;bb.forEach(function(x){x.classList.toggle('on',x.dataset.g===v)})}
 bb.forEach(function(x){x.onclick=function(){m(x.dataset.g)}});m(s.querySelector('.bascule button.on[data-v=avant]')?'avant':'apres');G.classList.add('on');G.scrollTop=0}
document.querySelectorAll('[data-tout]').forEach(function(b){b.onclick=function(){ouvre(b.closest('.sl'))}});
document.querySelectorAll('.ecran .scene').forEach(function(sc){sc.addEventListener('click',function(e){if(innerWidth<900&&!e.target.closest('.poignee')){e.stopImmediatePropagation();ouvre(sc.closest('.sl'))}},true)});
G.querySelector('[data-ferme]').onclick=function(){G.classList.remove('on')};
document.addEventListener('keydown',function(e){if(e.key==='Escape'){G.classList.remove('on');mn.classList.remove('on')}});
})();'''

page = f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow"><title>{e_(C.get('titre_page'))}</title><meta name="description" content="{e_(C.get('description'))}">
<meta property="og:title" content="{e_(C.get('titre_page'))}"><meta property="og:description" content="{e_(C.get('description'))}">
<link rel="icon" href="img/{e_(os.path.basename(C['logo']))}">{pol.get('link', '')}<style>{css}</style></head><body>
<div class="barre"><img src="img/{e_(os.path.basename(C['logo']))}" alt="{e_(C['marque'])}"><span class="barre__t">{e_(C.get('titre_court'))}</span>
<div class="barre__d"><span class="compte"></span><button class="somm">Sommaire</button></div></div><div class="prog"></div>
<main>{''.join(slides)}</main>
<div class="suiv"><button class="rond haut-b" aria-label="Écran précédent">↑</button><button class="rond bas-b" aria-label="Écran suivant">↓</button></div>
<div class="menu"><div class="menu__in"><div class="menu__f"><b>Sommaire</b><button class="rond" data-ferme aria-label="Fermer">✕</button></div><ol>
<li class="m-partie"><a href="#debut">Début</a></li>{''.join(menu)}<li class="m-partie"><a href="#fin">Et ensuite</a></li></ol></div></div>
<div class="grand"><div class="grand__b"><button data-g="avant">Avant</button><button data-g="apres">Après</button><button data-ferme>Fermer ✕</button></div><img alt=""></div>
<script>{js}</script></body></html>'''
DETAIL = f'{LANG}.html' if LANG else 'detail.html'
page = page.replace('href="detail.html"', f'href="{DETAIL}"')
if LANG == 'es':  # libellés fixes du diaporama (vouvoiement espagnol : usted)
    for a, b in [('lang="fr"', 'lang="es"'), (TU['cover'], "Para cada pantalla: su web hoy y, después, nuestra propuesta.<br>Deslice el cursor, o toque «Antes» y «Después»."),
                 (TU['alt'], 'Antes: su web hoy'), (TU['seul'], 'Propuesta: todavía no existe en su web'), (TU['astuce'], 'Toque la imagen para ampliarla'),
                 ('Après : notre proposition', 'Después: nuestra propuesta'), ('aria-label="Avant ou après"', 'aria-label="Antes o después"'),
                 ('>Avant<', '>Antes<'), ('>Après<', '>Después<'), ('>Proposition<', '>Propuesta<'), ('Commencer <', 'Empezar <'), ('Voir les écrans <', 'Ver las pantallas <'),
                 ('Voir les idées <', 'Ver las ideas <'), ('Voir toute la page', 'Ver la página entera'), ('Voir la version détaillée', 'Ver la versión detallada'),
                 ('>Sommaire<', '>Índice<'), ('Écran précédent', 'Pantalla anterior'), ('Écran suivant', 'Pantalla siguiente'), ('content:"Écran suivant"', 'content:"Pantalla siguiente"'), ('aria-label="Fermer"', 'aria-label="Cerrar"'),
                 ('Fermer ✕', 'Cerrar ✕'), ('>Début<', '>Inicio<'), ('>Et ensuite<', '>Y después<'), ('>Idée ', '>Idea '), (' : page professionnelle', ': página profesional'),
                 ('Source : ', 'Fuente: '), ('<b>Chez vous</b>', '<b>En su caso</b>')]:
        page = page.replace(a, b)
open(os.path.join(site, f'diapo-{LANG}.html' if LANG else 'index.html'), 'w').write(page)
print(f'diaporama : {n} écrans, {len(slides)} diapos -> {site}/{"diapo-" + LANG if LANG else "index"}.html (page détaillée : {DETAIL})')
