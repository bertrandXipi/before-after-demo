# Before / after demos for e-commerce redesign proposals

**Demo:** https://bertrandxipi.github.io/before-after-demo/ (on a fictional shop)

![Presentation page: the same mobile home page, before and after](docs/preview.png)

A small toolkit to show a shop owner what their own site could look like, without touching it. The "before" is a
capture of the live page. The "after" is the same live page, opened in a headless browser with CSS and JavaScript
injected: same products, same prices, same photos, new layout. Everything is assembled into a single presentation
page with an interactive before/after slider, desktop and phone views, and a short explanation per screen.

It is used to pitch redesigns to small e-commerce businesses (Shopify, PrestaShop, WooCommerce) and to existing
clients. Captures of real prospects and clients are not published here: the demo above runs on **Atelier Brume**,
a fictional ceramics shop included in `exemple/site-fictif/`.

## How it works

```
exemple/site-fictif/        the "live" site (any URL in a real case)
exemple/projet/projet.json  screens: id, desktop or phone, URL, height, and the "after" = css + js to inject
exemple/projet/injections/  the retouches
outils/capture.js           Playwright: before = page as served; after = same page + injections; one screen per view
outils/diff.js              share of strongly changed pixels per screen (an "after" that is too timid is flagged)
outils/build.py             presentation.json + captures + modele/index.html -> a static page (slider, filters, fullscreen)
outils/test-page.js         checks the built page: no overflow, no JS error, slider and fullscreen work
```

Other tools: `reco.js` (full-page captures and a quick brand-chart reading), `charte.js` (colours, fonts, logo),
`dom.js` (sections and useful selectors), `diaporama.py` (fullscreen slideshow version for non-technical clients),
`editeur.py` (click-to-edit the page texts, which rewrites `presentation.json` and rebuilds), `images-whatsapp.js`
(before/after images to paste in a chat), `video.js` (record an "after" interaction), `batch/` (before captures and
a ready `projet.json` for a list of URLs).

## Rules built into the tool

- **Read-only on the visited site**: no forms, no account, no order. The cart screen is the only exception, and
  only to fill an anonymous cart so that before and after show the same cart.
- **Nothing invented**: products, prices, photos and thresholds come from the site; without access the screen is
  labelled "proposal", never "live".
- **Same frame both sides**: before and after must have the same height (`build.py` refuses otherwise);
  `"un_ecran": true` forces one desktop (1440 x 900) or phone (390 x 844) screen per view.
- Cookie banners and chat widgets are hidden on both sides for a fair comparison.
- Optional: bilingual page (`"langues": ["es","fr"]`), English or Bulgarian page, informal address.

## Run the demo

```bash
npm install && npx playwright install chromium
python3 -m http.server 8613 --bind 127.0.0.1 -d exemple/site-fictif &   # the fictional "live" site
node outils/capture.js exemple/projet        # before/after captures into exemple/projet/img/
node outils/diff.js exemple/projet
python3 outils/build.py exemple/projet       # Python 3.12+, writes exemple/projet/site/
```

`DEMO_CHROME=1` uses the installed Chrome instead of the bundled Chromium. Comments, field names and the page
template are in French.

## Stack

Node.js + Playwright, Python 3 (standard library), plain HTML/CSS/JS for the presentation page, Swift (macOS
Vision) for an optional subject cut-out helper.

## Human × AI

Bertrand defined the method and its rules (read-only on client sites, nothing invented, same cart before and after,
one screen per view, plain wording for non-technical clients) from real pitches, and rewrites the texts clients
read. Claude Code agents wrote the tools, the injections and the captures, and recorded each lesson as a rule in
the project notes. The fictional shop and its retouches for this public demo were made the same way.

## License

MIT. Atelier Brume, its products and illustrations are fictional.
