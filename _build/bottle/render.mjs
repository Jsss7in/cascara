// Our bottles as pictures (render.html): each kind and size once on black and once on white, for matte.py.
//   node _build/bottle/render.mjs [port] [height]   (a static server on the repo's root; Playwright from ClaudeC/onyx-site)
//   then: ~/ClaudeC/cascara/_dev/venv/bin/python _build/bottle/matte.py
import { createRequire } from 'module';
import fs from 'fs';
const require = createRequire('/Users/justinmeissner/ClaudeC/onyx-site/package.json');
const { chromium } = require('playwright');
const out = new URL('./out/', import.meta.url).pathname; fs.mkdirSync(out, { recursive: true });
const port = +process.argv[2] || 5191, H = +process.argv[3] || 1600;
const b = await chromium.launch({ headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
for (const ml of [500, 200]) for (const kind of ['original', 'cozy']) for (const [bg, tag] of [['%23000000', 'k'], ['%23ffffff', 'w']]) {
  const p = await b.newPage({ viewport: { width: 1200, height: H }, deviceScaleFactor: 1 });
  p.on('pageerror', (e) => console.log('ERR', e.message));
  await p.goto(`http://localhost:${port}/_build/bottle/render.html?ml=${ml}&kind=${kind}&h=${H}&bg=${bg}`, { waitUntil: 'load' });
  await p.waitForFunction(() => window.__ready, null, { timeout: 30000 });
  await p.locator('canvas').screenshot({ path: `${out}${kind}-${ml}-${tag}.png` });
  await p.close();
}
await b.close();
console.log('rendered');
