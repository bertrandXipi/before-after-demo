// Images avant/après prêtes à coller dans WhatsApp (un lien se clique moins qu'une image qui s'ouvre toute seule).
// usage : node outils/images-whatsapp.js projets/<nom> <dossier-sortie> [id:Titre,id:Titre...]   (images lues dans <projet>/img/<id>-avant|apres.jpg)
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const [proj, out, liste] = process.argv.slice(2);
const I = path.resolve(proj, 'img') + '/', O = path.resolve(out) + '/'; fs.mkdirSync(O, { recursive: true });
const ES = process.env.WA_LANG === 'es'; // français par défaut ; WA_LANG=es pour un prospect hispanophone
const L = ES ? { a: 'ANTES · su web hoy', d: 'DESPUÉS · propuesta', f: 'propuesta' } : { a: 'AVANT · votre site aujourd\'hui', d: 'APRÈS · proposition', f: 'proposition' };
const css=`*{box-sizing:border-box;margin:0}body{font-family:Montserrat,Helvetica,Arial,sans-serif;background:#f4f6f9;width:1080px;padding:28px}
.t{font-weight:800;font-size:34px;color:#002f6c;margin:0 0 18px}.lab{display:inline-block;font-weight:800;font-size:22px;letter-spacing:.08em;padding:9px 18px;border-radius:99px;margin-bottom:10px}
.a{background:#14213a;color:#fff}.d{background:#1f9d55;color:#fff}img{width:100%;display:block;border-radius:14px;border:1px solid #cdd5e1}
.row{display:flex;gap:24px}.row>div{flex:1}.v>div{margin-bottom:22px}.foot{margin-top:14px;font-size:20px;color:#5b6675}`;
const page=(titre,body)=>`<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@700;800&display=swap" rel="stylesheet"><style>${css}</style><p class="t">${titre}</p>${body}<p class="foot">${path.basename(path.resolve(proj))} · ${L.f}</p>`;
const cell=(id,k)=>`<div><span class="lab ${k=='avant'?'a':'d'}">${k=='avant'?L.a:L.d}</span><img src="file://${I}${id}-${k}.jpg"></div>`;
const jobs = (liste || '').split(',').filter(Boolean).map((x, i) => { const [id, ...t] = x.split(':'); const mob = id.startsWith('m-');
  return [`${i + 1}-${id}`, t.join(':') || id, mob ? `<div class="row">${cell(id, 'avant')}${cell(id, 'apres')}</div>` : `<div class="v">${cell(id, 'avant')}${cell(id, 'apres')}</div>`]; });
if (!proj || !out || !jobs.length) { console.log('usage : node outils/images-whatsapp.js projets/<nom> <sortie> id:Titre,id:Titre'); process.exit(1); }
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:800}});
for(const [n,t,body] of jobs){fs.writeFileSync(O + '.' + n + '.html', page(t, body));await p.goto('file://' + O + '.' + n + '.html',{waitUntil:'networkidle'});await p.waitForTimeout(500);await p.screenshot({path:O+n+'.jpg',type:'jpeg',quality:82,fullPage:true});}
await b.close(); jobs.forEach(([n]) => fs.rmSync(O + '.' + n + '.html', { force: true }));})();
