// Contrôle « l'après est-il vraiment différent de l'avant ? » : écart de pixels par écran, sans dépendance (Playwright seulement).
// usage : node outils/diff.js projets/<nom> [seuil-%]     (seuil par défaut 15 % de pixels très différents ; sortie 1 si un écran est trop discret)
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const [dir, seuil = '15'] = process.argv.slice(2);
const img = path.join(dir, 'img');
const PJ = fs.existsSync(path.join(dir, 'projet.json')) ? JSON.parse(fs.readFileSync(path.join(dir, 'projet.json'), 'utf8')) : { ecrans: [] };
const seuilDe = id => { const e = (PJ.ecrans || []).find(x => x.id === id); return e && e.seuil_diff !== undefined ? +e.seuil_diff : +seuil; }; // fiche produit : la photo est identique avant/après, un seuil plus bas se justifie ("seuil_diff" dans projet.json)
const ids = fs.readdirSync(img).filter(f => f.endsWith('-avant.jpg')).map(f => f.replace('-avant.jpg', '')).filter(id => fs.existsSync(path.join(img, id + '-apres.jpg')));
(async () => {
  const b = await chromium.launch(); const p = await b.newPage(); let ko = 0;
  for (const id of ids) {
    const d = f => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(img, f)).toString('base64');
    const r = await p.evaluate(async ([a, c]) => {
      const L = s => new Promise(res => { const i = new Image(); i.onload = () => res(i); i.src = s; });
      const [A, B] = await Promise.all([L(a), L(c)]);
      if (A.width !== B.width || A.height !== B.height) return { taille: `${A.width}x${A.height} ≠ ${B.width}x${B.height}` };
      const w = 300, h = Math.round(A.height * w / A.width), cv = document.createElement('canvas'); cv.width = w; cv.height = h; const x = cv.getContext('2d');
      x.drawImage(A, 0, 0, w, h); const U = x.getImageData(0, 0, w, h).data; x.drawImage(B, 0, 0, w, h); const V = x.getImageData(0, 0, w, h).data;
      let n = 0; for (let i = 0; i < U.length; i += 4) if ((Math.abs(U[i] - V[i]) + Math.abs(U[i + 1] - V[i + 1]) + Math.abs(U[i + 2] - V[i + 2])) / 3 > 25) n++;
      return { pct: Math.round(100 * n / (U.length / 4)) };
    }, [d(id + '-avant.jpg'), d(id + '-apres.jpg')]);
    const sd = seuilDe(id), bad = r.taille || r.pct < sd; if (bad) ko++;
    console.log(`${bad ? '⚠' : 'ok'} ${id.padEnd(16)} ${r.taille ? 'tailles différentes : ' + r.taille : r.pct + ' % de pixels très différents' + (r.pct < sd ? '  → après trop discret (< ' + sd + ' %)' : '')}`);
  }
  await b.close(); console.log(ko ? `${ko} écran(s) à reprendre` : 'tous les écrans sont nettement différents'); process.exit(ko ? 1 : 0);
})();
