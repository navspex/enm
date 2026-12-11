// bake.js -- ENM picture tiles for AvioVista: the one ENM style drawn into 512 px WebP tiles, z/x/y.webp in OUTDIR
// (runbook ENM-RUNBOOK-WORLD S6). Headless Chrome draws a block of 4 x 4 tiles at a time with a 256 px margin, then cuts it out of the
// map's own picture, so labels inside a block are placed once and agree across its tile edges; 16 tiles per draw also makes it ~16x faster.
// Usage (from BUILD): node web/bake.js W,S,E,N ZMIN ZMAX OUTDIR [QUALITY=85] [STYLE=enm-style.json]   Prints tiles, seconds and
// seconds per tile. STYLE enm-style-bake.json = the base pictures, no text, no aviation (runbook ENM-RUNBOOK-ONE-FORMAT O1).
// Pack the folder with tools/pack_tiles.py. Reuses server.js (on a free port of its own, so several bakers can run at once)
// and map.html?bare=1.
// World edges: the map will not scroll past the top or bottom of the world, so near the poles it shifts the view; each block is
// therefore cut where the map itself places the block's corner (map.project), not at a fixed margin. At zoom 0-2 the whole world
// is smaller than one view, so it is drawn at its own size. A block whose tiles all exist is skipped, so a stopped run resumes.
const puppeteer = require('puppeteer-core'), path = require('path'), fs = require('fs');
const startServer = require('./server');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const T = 512, B = 4, M = 256, VIEW = B * T + 2 * M;

const [bboxArg, zminArg, zmaxArg, outArg, qArg, styleArg] = process.argv.slice(2);
const [W, S, E, N] = bboxArg.split(',').map(Number);
const OUT = path.resolve(outArg), QUALITY = +(qArg || 85);

/** Tile column / row holding lon / lat at zoom z (Web Mercator). */
const tx = (lon, z) => Math.floor((lon + 180) / 360 * 2 ** z);
const ty = (lat, z) => Math.floor((1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2 * 2 ** z);
/** World pixel (512 px tiles) -> [lon, lat] at zoom z. */
const lonlat = (px, py, z) => { const w = T * 2 ** z;
  return [px / w * 360 - 180, Math.atan(Math.sinh(Math.PI * (1 - 2 * py / w))) * 180 / Math.PI]; };

/** In the page: cut T x T squares at the given corners out of the map's own drawn picture and encode each as WebP (base64).
 *  Reads the map canvas itself (kept by preserveDrawingBuffer), not a screen grab: a screen grab of this large view came back
 *  blank white for 1 tile in ~350 in the 2026-12-08 test, the canvas cannot. */
function cut(corners, T, q) {
  const src = map.getCanvas();
  return Promise.all(corners.map(async ([x, y]) => {
    const c = new OffscreenCanvas(T, T); c.getContext('2d').drawImage(src, x, y, T, T, 0, 0, T, T);
    const b = new Uint8Array(await (await c.convertToBlob({ type: 'image/webp', quality: q })).arrayBuffer());
    let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode.apply(null, b.subarray(i, i + 32768));
    return btoa(s);
  }));
}

(async () => {
  const server = await startServer(0), port = server.address().port;
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: 'new',
    args: ['--use-angle=metal', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const t0 = Date.now(); let tiles = 0;
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: VIEW, height: VIEW, deviceScaleFactor: 1 });
    await page.goto(`http://127.0.0.1:${port}/web/map.html?bare=1&style=${styleArg || 'enm-style.json'}&lon=${(W + E) / 2}&lat=${(S + N) / 2}&z=${zminArg}`, { waitUntil: 'load' });
    await page.waitForFunction('window.mapReady === true', { timeout: 180000 });
    for (let z = +zminArg; z <= +zmaxArg; z++) {
      const x0 = tx(W, z), x1 = tx(E, z), y0 = ty(N, z), y1 = ty(S, z), n = 2 ** z, small = n <= B;
      if (small) { await page.setViewport({ width: n * T, height: n * T, deviceScaleFactor: 1 }); await page.evaluate('map.resize()'); }
      for (let bx = Math.floor(x0 / B); bx <= Math.floor(x1 / B); bx++) for (let by = Math.floor(y0 / B); by <= Math.floor(y1 / B); by++) {
        const want = [];
        for (let i = 0; i < B; i++) for (let j = 0; j < B; j++) {
          const x = bx * B + i, y = by * B + j, f = path.join(OUT, `${z}`, `${x}`, `${y}.webp`);
          if (x >= x0 && x <= x1 && y >= y0 && y <= y1 && !fs.existsSync(f)) want.push([i, j, x, y, f]);
        }
        if (!want.length) continue;
        const [lon, lat] = small ? [0, 0] : lonlat((bx * B + B / 2) * T, (by * B + B / 2) * T, z);
        const corner = lonlat(bx * B * T, by * B * T, z);
        const [ox, oy] = await page.evaluate((lon, lat, z, corner) => new Promise(ok => {
          map.once('idle', () => { const p = map.project(corner); ok([Math.round(p.x), Math.round(p.y)]); });
          map.jumpTo({ center: [lon, lat], zoom: z }); }), lon, lat, z, corner);
        const cuts = await page.evaluate(cut, want.map(([i, j]) => [ox + i * T, oy + j * T]), T, QUALITY / 100);
        want.forEach(([, , , , f], k) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, Buffer.from(cuts[k], 'base64')); });
        tiles += want.length;
      }
      if (small) { await page.setViewport({ width: VIEW, height: VIEW, deviceScaleFactor: 1 }); await page.evaluate('map.resize()'); }
      console.log(`z${z}: ${tiles} tiles so far, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
    }
    const errs = await page.evaluate('window.mapErrors || []');
    if (errs.length) console.log('MAP ERRORS:', errs.slice(0, 3).join(' | '));
  } finally {
    await browser.close(); server.close();
  }
  const s = (Date.now() - t0) / 1000;
  console.log(`${tiles} tiles in ${s.toFixed(0)} s = ${(s / tiles).toFixed(3)} s per tile`);
})().catch(e => { console.error('FAILED:', e.message); process.exit(1); });
