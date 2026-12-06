#!/usr/bin/env python3
"""Test de la piste « batch avant/après » (écrit AVANT le pipeline : il doit pouvoir échouer).

  python3 outils/batch/test_batch.py production <lot>   → ≥ 10 démos exploitables en < 45 min ?
  python3 outils/batch/test_batch.py reponses   <lot>   → ≥ 2 réponses sur 10 envois en 7 jours ?

Sortie : 0 = RÉUSSI, 1 = ÉCHEC, 2 = EN COURS (délai de 7 jours pas écoulé).
<lot>/rapport.json est écrit par batch.js ; <lot>/envois.json est tenu à la main par Bertrand :
  [{"slug": "...", "envoye_le": "2026-11-10", "reponse_le": null | "2026-11-12"}]

Démo « exploitable » = tout ceci vrai pour le site :
  - page servie sans erreur (HTTP < 400, pas de page « 504 Gateway Time-out ») ;
  - captures avant ordi (1440×900) ET mobile (390×844 ×2) présentes, non vides (pas une page blanche ou de blocage) ;
  - aucun bandeau cookies / widget d'avis resté visible (contrôle de batch.js, champ residus) ;
  - captures après présentes, mêmes tailles, nettement différentes de l'avant (≥ 15 % de pixels, comme diff.js) ;
  - diaporama local site/index.html présent, chaque image qu'il cite existe.
"""
import json, sys, datetime as dt
from pathlib import Path
from PIL import Image, ImageStat, ImageChops

MIN_DEMOS, MAX_MIN, MIN_REP, JOURS, SEUIL = 10, 45, 2, 7, 15
TAILLES = {'ordi': (1440, 900), 'mob': (780, 1688)}


def vide(f):  # page blanche / unie : quasi aucune variation de couleur
    with Image.open(f) as i:
        return max(ImageStat.Stat(i.convert('L').resize((200, 200))).stddev) < 8


def ecart(a, b):  # % de pixels très différents (même règle que outils/diff.js)
    with Image.open(a) as A, Image.open(b) as B:
        if A.size != B.size:
            return None
        w = 300; h = round(A.height * w / A.width)
        d = ImageChops.difference(A.convert('RGB').resize((w, h)), B.convert('RGB').resize((w, h)))
        px = list(d.getdata())
        return round(100 * sum(1 for p in px if sum(p) / 3 > 25) / len(px))


def production(lot):
    r = lot / 'rapport.json'
    if not r.exists():
        print(f'ÉCHEC : {r} absent (batch.js pas lancé)'); return 1
    R = json.loads(r.read_text())
    ok, defauts = [], {}
    for s in R['sites']:
        d, img, pb = lot / s['slug'], lot / s['slug'] / 'img', []
        for app, nom in (('ordi', 'accueil'), ('mob', 'm-accueil')):
            av, ap = img / f'{nom}-avant.jpg', img / f'{nom}-apres.jpg'
            if not av.exists(): pb.append(f'{nom} avant absent'); continue
            with Image.open(av) as i:
                if i.size != TAILLES[app]: pb.append(f'{nom} avant {i.size[0]}×{i.size[1]} ≠ {TAILLES[app][0]}×{TAILLES[app][1]}')
            if vide(av): pb.append(f'{nom} avant vide')
            if not ap.exists(): pb.append(f'{nom} après absent'); continue
            e = ecart(av, ap)
            if e is None: pb.append(f'{nom} après de taille différente')
            elif e < SEUIL: pb.append(f'{nom} après trop discret ({e} %)')
        if s.get('residus'): pb.append('reste visible : ' + ', '.join(s['residus']))
        if s.get('erreurs'): pb.append('erreurs : ' + ' | '.join(s['erreurs']))
        if not s.get('http') or s['http'] >= 400: pb.append(f"HTTP {s.get('http')}")
        idx = d / 'site' / 'index.html'
        if not idx.exists(): pb.append('diaporama absent')
        else:
            import re
            for src in re.findall(r'src="([^"]+)"', idx.read_text()):
                if not src.startswith(('http', 'data:')) and not (idx.parent / src).exists(): pb.append(f'image cassée {src}')
        (defauts.__setitem__(s['slug'], pb) if pb else ok.append(s['slug']))
    duree = R.get('duree_s', 1e9) / 60
    for slug, pb in defauts.items(): print(f'  ✗ {slug} : ' + ' ; '.join(pb))
    for slug in ok: print(f'  ✓ {slug}')
    print(f'{len(ok)}/{len(R["sites"])} démos exploitables (il en faut {MIN_DEMOS}) ; durée {duree:.1f} min (max {MAX_MIN})')
    reussi = len(ok) >= MIN_DEMOS and duree < MAX_MIN
    print('RÉUSSI' if reussi else 'ÉCHEC'); return 0 if reussi else 1


def reponses(lot):
    f = lot / 'envois.json'
    if not f.exists():
        print(f'ÉCHEC : {f} absent (aucun envoi noté)'); return 1
    E = [e for e in json.loads(f.read_text()) if e.get('envoye_le')]
    if len(E) < 10:
        print(f'ÉCHEC : {len(E)} envois notés, il en faut 10'); return 1
    j = lambda s: dt.date.fromisoformat(s)
    rep = [e for e in E if e.get('reponse_le') and (j(e['reponse_le']) - j(e['envoye_le'])).days <= JOURS]
    fin = max(j(e['envoye_le']) for e in E) + dt.timedelta(days=JOURS)
    print(f'{len(rep)}/{len(E)} réponses en ≤ {JOURS} jours (il en faut {MIN_REP}) ; fenêtre close le {fin}')
    if len(rep) >= MIN_REP: print('RÉUSSI'); return 0
    if dt.date.today() < fin: print('EN COURS'); return 2
    print('ÉCHEC'); return 1


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('production', 'reponses'):
        sys.exit(__doc__)
    sys.exit({'production': production, 'reponses': reponses}[sys.argv[1]](Path(sys.argv[2])))
