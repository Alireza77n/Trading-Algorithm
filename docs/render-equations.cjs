// Optional documentation build. Run from a checkout with Node.js, Playwright
// and mathjax@3.2.2 available. Reading the checked-in Markdown needs none of them.
// npm install --prefix <tools> playwright mathjax@3.2.2
// Set NODE_PATH to <tools>/node_modules and install Playwright's Chromium,
// or set CHROME_PATH to an installed Chrome executable.
// node docs/render-equations.cjs [--check]
//
// Edit the TeX in the "equation" comment above each Markdown image.
// The label is the SVG basename. The TeX also stays available in its description.
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..');
const out = path.join(root, 'figures', 'equations');
const check = process.argv.includes('--check');
const docs = ['MATHEMATICS.md', 'docs/algorithms/FILL_PROBABILITY.md',
              'docs/algorithms/PNL_ATTRIBUTION.md'];

async function render() {
  const formulas = [];
  const labels = new Set();
  for (const doc of docs) {
    const file = path.join(root, doc);
    const text = fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
    const pattern = /<!-- equation ([\w-]+)\n([\s\S]*?)\n-->\n!\[([^\]]+)\]\(([^)]+)\)/g;
    const matches = [...text.matchAll(pattern)];
    if (matches.length !== text.split('<!-- equation ').length - 1)
      throw Error('Malformed equation block in ' + doc);
    for (const [, id, tex, title, src] of matches) {
      if (labels.has(id) || path.resolve(path.dirname(file), src) !== path.join(out, id + '.svg'))
        throw Error('Duplicate or mismatched equation ' + id);
      labels.add(id);
      formulas.push({ id, tex, title });
    }
  }

  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined });
  try {
    const page = await browser.newPage({ offline: true });
    await page.evaluate(() => {
      window.MathJax = { startup: { typeset: false }, svg: { fontCache: 'local' } };
    });
    await page.addScriptTag({ path: require.resolve('mathjax/es5/tex-svg.js') });
    const files = await page.evaluate(async list => {
      await MathJax.startup.promise;
      return list.map(({ id, tex, title }) => {
        const node = MathJax.tex2svg(tex, { display: true });
        if (node.querySelector('[data-mjx-error],[data-mml-node="merror"],[fill="red"]'))
          throw Error('MathJax failed on ' + id + ' ' + node.textContent);
        const svg = node.querySelector('svg');
        const [x,y,w,h] = svg.getAttribute('viewBox').split(/\s+/).map(Number);
        if (!(w > 0 && h > 0)) throw Error('Invalid size for ' + id);
        // Path glyphs are independent of the reader's fonts and browser math renderer.
        const margin = 650;
        const width = w + 2 * margin, height = h + 2 * margin;
        const scale = Math.min(0.019, 800 / width);
        const box = [x - margin, y - margin, width, height];
        svg.setAttribute('viewBox', box.join(' '));
        svg.setAttribute('width', Math.ceil(width * scale));
        svg.setAttribute('height', Math.ceil(height * scale));
        svg.removeAttribute('style');
        svg.removeAttribute('focusable');
        svg.removeAttribute('aria-hidden');
        svg.setAttribute('color', '#183345');
        const add = (tag, attrs, value) => {
          const el = document.createElementNS(svg.namespaceURI, tag);
          for (const [k,v] of Object.entries(attrs)) el.setAttribute(k, v);
          if (value) el.textContent = value;
          svg.prepend(el);
        };
        add('rect', { x: box[0], y: box[1], width, height, rx: 320, fill: '#f4f7fa' });
        add('desc', {}, tex);
        add('title', {}, title);
        const xml = new XMLSerializer().serializeToString(svg)
          .replace(/MJX-\d+-/g, 'eq-');
        return [id, xml + '\n'];
      });
    }, formulas);
    if (!check) fs.mkdirSync(out, { recursive: true });
    for (const [id, xml] of files) {
      const file = path.join(out, id + '.svg');
      if (check) {
        if (fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n') !== xml)
          throw Error('Stale equation ' + id);
      } else fs.writeFileSync(file, xml);
    }
    console.log((check ? 'Verified ' : 'Rendered ') + files.length + ' equations.');
  } finally {
    await browser.close();
  }
}
render().catch(error => { console.error(error); process.exitCode = 1; });
