// Servidor estático com requisições por intervalo, sob um subdiretório: node tools/servir.mjs [porta] [prefixo]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';
const MIME = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json', '.mp4': 'video/mp4', '.vtt': 'text/vtt; charset=utf-8', '.webp': 'image/webp', '.ico': 'image/x-icon' };
export function servir(port = 8099, prefix = '/ajuda/central') {
  const base = path.join(ROOT, 'dist');
  return http.createServer((req, res) => {
    let url = decodeURIComponent(req.url.split('?')[0]);
    if (!url.startsWith(prefix + '/') && url !== prefix) { res.writeHead(404); return res.end('fora do prefixo'); }
    url = url.slice(prefix.length) || '/';
    let file = path.join(base, url);
    if (!file.startsWith(base)) { res.writeHead(403); return res.end(); }
    if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
    if (!fs.existsSync(file)) { res.writeHead(404); return res.end('não encontrado'); }
    const size = fs.statSync(file).size, type = MIME[path.extname(file)] ?? 'application/octet-stream';
    const range = req.headers.range?.match(/bytes=(\d*)-(\d*)/);
    if (range) {
      const start = range[1] ? +range[1] : 0, end = range[2] ? +range[2] : size - 1;
      res.writeHead(206, { 'Content-Type': type, 'Accept-Ranges': 'bytes', 'Content-Range': `bytes ${start}-${end}/${size}`, 'Content-Length': end - start + 1 });
      return fs.createReadStream(file, { start, end }).pipe(res);
    }
    res.writeHead(200, { 'Content-Type': type, 'Accept-Ranges': 'bytes', 'Content-Length': size });
    fs.createReadStream(file).pipe(res);
  }).listen(port, '127.0.0.1');
}
if (process.argv[1] && import.meta.url === `file:///${process.argv[1].replace(/\\/g, '/')}`) { servir(+process.argv[2] || 8099); console.log('http://127.0.0.1:' + (process.argv[2] || 8099) + '/ajuda/central/'); }
