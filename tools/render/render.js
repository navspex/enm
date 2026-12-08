// render.js -- ENM Austria trial: draw the three views in headless Chrome, then one approval sheet.
// Out: ../shots/1-country.png, 2-region.png, 3-closeup.png, ENM-Austria-trial-sheet.png. Prints seconds per view.
const puppeteer = require('puppeteer-core'), path = require('path'), fs = require('fs');
const startServer = require('./server');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const OUT = path.resolve(__dirname, '..', 'shots');
const VIEWS = [
  { file: '1-country.png', title: 'Austria - whole country (zoom 7)', lat: 47.55, lon: 13.35, z: 7.0 },
  { file: '2-region.png', title: 'Tyrol - Innsbruck region (zoom 9.3)', lat: 47.25, lon: 11.40, z: 9.3 },
  { file: '3-closeup.png', title: 'Innsbruck LOWI - close-up (zoom 11.3)', lat: 47.262, lon: 11.36, z: 11.3 }
];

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
      const url = `http://127.0.0.1:8765/web/map.html?lat=${v.lat}&lon=${v.lon}&z=${v.z}&title=${encodeURIComponent(v.title)}`;
      await page.goto(url, { waitUntil: 'load' });
      await page.waitForFunction('window.mapReady === true', { timeout: 120000 });
      const errs = await page.evaluate('window.mapErrors || []');
      await page.screenshot({ path: path.join(OUT, v.file) });
      console.log(`${v.file}: ${((Date.now() - t0) / 1000).toFixed(1)} s${errs.length ? '  ERRORS: ' + errs.slice(0, 3).join(' | ') : ''}`);
    }
    // the approval sheet: the three views side by side as one picture
    const img = f => 'data:image/png;base64,' + fs.readFileSync(path.join(OUT, f)).toString('base64');
    const html = `<html><body style="margin:0;background:#1d232b;font-family:Helvetica,Arial;color:#fff">
      <div style="padding:18px 24px 6px;font-size:26px;font-weight:700">ENM - EARTH NAV MAP &middot; AUSTRIA LOOK TRIAL
      <span style="font-size:15px;font-weight:400;color:#c9d2dc">&nbsp; relief + ground + aviation, three zooms &middot; for Dale's approval &middot; 2026-12-07</span></div>
      <div style="display:flex;gap:14px;padding:10px 24px 24px">
      ${VIEWS.map(v => `<img src="${img(v.file)}" style="width:700px;border:1px solid #556">`).join('')}</div></body></html>`;
    await page.setViewport({ width: 2176, height: 560, deviceScaleFactor: 1 });
    await page.setContent(html, { waitUntil: 'load' });
    await page.screenshot({ path: path.join(OUT, 'ENM-Austria-trial-sheet.png'), fullPage: true });
    console.log('sheet written');
  } finally {
    await browser.close();
    server.close();
  }
})().catch(e => { console.error('FAILED:', e.message); process.exit(1); });
