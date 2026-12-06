// Vidéo de l'« après » : rejoue les retouches sur la vraie page et exécute une scène (projets/<nom>/scenes/<id>.js).
// usage : node outils/video.js projets/<nom> <id>  -> projets/<nom>/img/<id>-apres.mp4 (lecture seule sur le site visité)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const [dir, id] = process.argv.slice(2);
const P = JSON.parse(fs.readFileSync(path.join(dir, 'projet.json'), 'utf8'));
const e = P.ecrans.find(x => x.id === id); if (!e) throw new Error('écran inconnu ' + id);
const lire = f => fs.readFileSync(path.join(dir, f), 'utf8');
const DONNEES = fs.existsSync(path.join(dir, 'donnees/selection.json')) ? lire('donnees/selection.json') : '{}';
const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mobile/15E148 Safari/604.1';
const mob = e.app === 'mob';
const opts = mob ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1' } : { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 };
const tmp = path.join(dir, '.video-tmp'); fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp, { recursive: true });
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ ...opts, locale: 'fr-FR', recordVideo: { dir: tmp, size: mob ? { width: 780, height: 1688 } : { width: 1440, height: 900 } } });
  const t0 = Date.now();
  const p = await ctx.newPage();
  const sc = e.video_scene || {};
  await p.addInitScript(() => { const st = () => { const s = document.createElement('style'); s.textContent = '[id^=axeptio],[class*=axeptio],#axeptio_overlay,#axeptio_btn,.axeptio_mount{display:none!important}'; (document.head || document.documentElement).appendChild(s); }; if (document.head) st(); else document.addEventListener('DOMContentLoaded', st); new MutationObserver(() => { document.querySelectorAll('[id^=axeptio],[class*=axeptio]').forEach(e => e.style.setProperty('display', 'none', 'important')); }).observe(document.documentElement, { childList: true, subtree: true }); });
  await p.addInitScript(([d, extra]) => { window.DEMO = JSON.parse(d); window.DX_ANIM = true; window.DX_HOLD = true; window.DX_FAST = true; Object.assign(window, extra); }, [DONNEES, sc.globals || {}]);
  await p.goto(e.url, { waitUntil: 'load', timeout: 60000 }); await p.waitForTimeout(2500);
  await p.addStyleTag({ content: '[id^=axeptio]{display:none!important}html{visibility:hidden!important}' });
  for (const f of e.apres.css || []) await p.addStyleTag({ content: lire(f) });
  for (const f of sc.js || e.apres.js || []) await p.addScriptTag({ content: lire(f) });
  await p.waitForTimeout(1200);
  await p.evaluate(() => { document.documentElement.style.setProperty('visibility', 'visible', 'important'); const s = [...document.querySelectorAll('style')].find(x => x.textContent.includes('html{visibility:hidden')); if (s) s.remove(); if (window.dxGo) window.dxGo(); });
  const trim = (Date.now() - t0) / 1000;
  const scene = require(path.resolve(dir, 'scenes', id + '.js'));
  await scene(p);
  await ctx.close(); await b.close();
  const webm = fs.readdirSync(tmp).find(f => f.endsWith('.webm'));
  const out = path.join(dir, 'img', id + '-apres.mp4');
  const vf = mob ? 'scale=468:-2' : 'scale=1280:-2';
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-ss', trim.toFixed(2), '-i', path.join(tmp, webm), '-vf', vf + ',fps=30', '-c:v', 'libx264', '-crf', '26', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', out]);
  fs.rmSync(tmp, { recursive: true, force: true });
  console.log('ok', out, 'coupé', trim.toFixed(1), 's');
})();
