// server.js -- ENM trial: tiny static file server with HTTP Range support (PMTiles reads byte ranges).
// Serves the trial folder (one level up) on 127.0.0.1:8765, or on the port given (0 = any free port: bakers running side by
// side each take their own; read it from server.address().port). Local only; stopped by render.js when done.
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };

function serve(req, res) {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  const size = fs.statSync(p).size, type = TYPES[path.extname(p)] || 'application/octet-stream';
  const m = /bytes=(\d+)-(\d*)/.exec(req.headers.range || '');
  if (m) {
    const start = +m[1], end = m[2] ? +m[2] : size - 1;
    res.writeHead(206, { 'Content-Type': type, 'Content-Range': `bytes ${start}-${end}/${size}`,
      'Content-Length': end - start + 1, 'Accept-Ranges': 'bytes' });
    return fs.createReadStream(p, { start, end }).pipe(res);
  }
  res.writeHead(200, { 'Content-Type': type, 'Content-Length': size, 'Accept-Ranges': 'bytes' });
  fs.createReadStream(p).pipe(res);
}

module.exports = (port = 8765) => new Promise(ok => { const s = http.createServer(serve).listen(port, '127.0.0.1', () => ok(s)); });
if (require.main === module) module.exports().then(() => console.log('serving', ROOT, 'on :8765'));
