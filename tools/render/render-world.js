// render-world.js -- ENM world build: draw a set of views from the three world stores in headless Chrome, then one sheet.
// Views span every continent plus one across the date line (no-edge proof). Out: ../shots/*.png + ENM-World-sheet.png.
// Prints seconds per view and any map errors. Reuses server.js (Range-capable static server on :8765).
// Usage (from BUILD): node web/render-world.js [EXTRA_QUERY] [OUTDIR] [airports]   e.g. "&base=enm-base-20261210.pmtiles" one-format/views-base
// `airports` draws the six airports the 12-07 views left unnamed instead (ENM-HOMOGENIZE LEFT 2; the O5 overlay check).
// (runbook ENM-RUNBOOK-ONE-FORMAT O4-O5: the same views drawn from the shipped files; map.html draws a missing base tile red).
const puppeteer = require('puppeteer-core'), path = require('path'), fs = require('fs');
const startServer = require('./server');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const [EXTRA = '', OUTARG, SET] = process.argv.slice(2);
const OUT = path.resolve(__dirname, '..', OUTARG || 'shots');
const VIEWS = [
  { file: '01-world.png', title: 'The whole Earth (zoom 2)', lat: 25, lon: 10, z: 1.6 },
  { file: '02-dateline.png', title: 'Across the date line - Fiji to Samoa, no edge (zoom 5)', lat: -16, lon: 180, z: 5 },
  { file: '03-chicago.png', title: 'USA - Chicago Class B (zoom 8.5)', lat: 41.9, lon: -87.9, z: 8.5 },
  { file: '04-denver.png', title: 'USA - Denver and the Front Range (zoom 8.5)', lat: 39.75, lon: -105.0, z: 8.5 },
  { file: '05-innsbruck.png', title: 'Austria - Innsbruck (zoom 9.3)', lat: 47.25, lon: 11.40, z: 9.3 },
  { file: '06-sydney.png', title: 'Australia - Sydney (zoom 8.5)', lat: -33.9, lon: 151.1, z: 8.5 },
  { file: '07-rio.png', title: 'Brazil - Rio de Janeiro (zoom 8.5)', lat: -22.9, lon: -43.3, z: 8.5 },
  { file: '08-capetown.png', title: 'South Africa - Cape Town (zoom 8.5)', lat: -33.95, lon: 18.6, z: 8.5 },
  { file: '09-tokyo.png', title: 'Japan - Tokyo (zoom 8.5)', lat: 35.6, lon: 139.8, z: 8.5 },
  { file: '10-anchorage.png', title: 'Alaska - Anchorage (zoom 8)', lat: 61.2, lon: -149.9, z: 8 }
];
const AIRPORTS = [
  { file: 'a1-haneda.png', title: 'Japan - Tokyo Haneda (zoom 8.5)', lat: 35.55, lon: 139.78, z: 8.5 },
  { file: 'a2-narita.png', title: 'Japan - Narita (zoom 8.5)', lat: 35.77, lon: 140.39, z: 8.5 },
  { file: 'a3-galeao.png', title: 'Brazil - Rio Galeao (zoom 8.5)', lat: -22.81, lon: -43.25, z: 8.5 },
  { file: 'a4-ohare.png', title: "USA - Chicago O'Hare (zoom 8.5)", lat: 41.98, lon: -87.90, z: 8.5 },
  { file: 'a5-anchorage.png', title: 'Alaska - Anchorage (zoom 8)', lat: 61.17, lon: -150.0, z: 8 },
  { file: 'a6-capetown.png', title: 'South Africa - Cape Town (zoom 8.5)', lat: -33.97, lon: 18.60, z: 8.5 }
];
if (SET === 'airports') VIEWS.splice(0, VIEWS.length, ...AIRPORTS);

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const server = await startServer();
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: 'new',
    args: ['--use-angle=metal', '--enable-webgl', '--ignore-gpu-blocklist'] });
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1400, height: 950, deviceScaleFactor: 1 });
    for (const v of VIEWS) {
      const t0 = Date.now();
      const url = `http://127.0.0.1:8765/web/map.html?lat=${v.lat}&lon=${v.lon}&z=${v.z}&title=${encodeURIComponent(v.title)}${EXTRA}`;
      await page.goto(url, { waitUntil: 'load' });
      await page.waitForFunction('window.mapReady === true', { timeout: 180000 });
      const errs = await page.evaluate('window.mapErrors || []');
      await page.screenshot({ path: path.join(OUT, v.file) });
      console.log(`${v.file}: ${((Date.now() - t0) / 1000).toFixed(1)} s${errs.length ? '  ERRORS: ' + errs.slice(0, 3).join(' | ') : ''}`);
    }
    const img = f => 'data:image/png;base64,' + fs.readFileSync(path.join(OUT, f)).toString('base64');
    const html = `<html><body style="margin:0;background:#1d232b;font-family:Helvetica,Arial;color:#fff">
      <div style="padding:18px 24px 6px;font-size:26px;font-weight:700">ENM - EARTH NAV MAP &middot; ${EXTRA ? 'ONE FORMAT' : 'WORLD BUILD'}
      <span style="font-size:15px;font-weight:400;color:#c9d2dc">&nbsp; ${EXTRA ? EXTRA.replace(/&(\w+)=/g, ' $1: ') : 'relief z0-10 + ground z0-12 + world aviation'} &middot; Austria style &middot; ${new Date().toLocaleDateString('sv')}</span></div>
      <div style="display:grid;grid-template-columns:repeat(5,420px);gap:12px;padding:10px 24px 24px">
      ${VIEWS.map(v => `<img src="${img(v.file)}" style="width:420px;border:1px solid #556">`).join('')}</div></body></html>`;
    await page.setViewport({ width: 2220, height: 700, deviceScaleFactor: 1 });
    await page.setContent(html, { waitUntil: 'load' });
    await page.screenshot({ path: path.join(OUT, 'ENM-World-sheet.png'), fullPage: true });
    console.log('sheet written');
  } finally {
    await browser.close();
    server.close();
  }
})().catch(e => { console.error('FAILED:', e.message); process.exit(1); });
