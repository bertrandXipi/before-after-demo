#!/usr/bin/env python3
"""Aspire le texte de pages institutionnelles (histoire, savoir-faire…) d'un site,
pour nourrir NotebookLM. Écrit projets/<p>/reassurance/page-N.txt et sources.json.
Usage : python3 outils/pages_institutionnelles.py <projet> <url> [<url>…]"""
import json, re, sys, html, subprocess

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36'


def texte(u):
    h = subprocess.run(['curl', '-sL', '--max-time', '30', '-A', UA, u], capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    m = re.search(r'<main[^>]*>(.*?)</main>', h, re.S) or re.search(r'<body[^>]*>(.*)</body>', h, re.S)
    b = re.sub(r'<(script|style|nav|header|footer|noscript)[^>]*>.*?</\1>', ' ', m.group(1), flags=re.S)
    b = re.sub(r'<(br|/p|/h\d|/li|/div)[^>]*>', '\n', b)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', b))
    return '\n'.join(l for l in (re.sub(r'[ \t]+', ' ', x).strip() for x in t.split('\n')) if len(l) > 2)


proj, urls = sys.argv[1], sys.argv[2:]
out = []
for i, u in enumerate(urls, 1):
    t = texte(u)
    f = f'projets/{proj}/reassurance/page-{i}.txt'
    open(f, 'w').write(f'Source : {u}\n\n{t}\n')
    out.append({'id': f'p{i}', 'type': 'page', 'url': u, 'fichier': f, 'mots': len(t.split())})
    print(proj, u, len(t.split()), 'mots', flush=True)
json.dump(out, open(f'projets/{proj}/reassurance/sources.json', 'w'), ensure_ascii=False, indent=1)
