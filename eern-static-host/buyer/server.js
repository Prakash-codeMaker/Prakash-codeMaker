const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const root = __dirname;
const mime = {".html":"text/html; charset=utf-8",".json":"application/json; charset=utf-8",".css":"text/css; charset=utf-8",".js":"application/javascript; charset=utf-8",".svg":"image/svg+xml",".png":"image/png"};
const server = http.createServer((req,res) => {
  res.setHeader("Access-Control-Allow-Origin","*");
  res.setHeader("Access-Control-Allow-Methods","GET, HEAD, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers","Accept, Content-Type");
  res.setHeader("Cross-Origin-Resource-Policy","cross-origin");
  res.setHeader("X-Content-Type-Options","nosniff");
  res.setHeader("Referrer-Policy","strict-origin-when-cross-origin");
  if (req.method === "OPTIONS") { res.writeHead(204); return res.end(); }
  if (!["GET","HEAD"].includes(req.method)) { res.writeHead(405,{"Content-Type":"text/plain"}); return res.end("Method not allowed"); }
  let pathname;
  try { pathname = decodeURIComponent(new URL(req.url,"http://localhost").pathname); } catch { res.writeHead(400); return res.end("Bad request"); }
  if (pathname === "/") pathname = "/index.html";
  const file = path.resolve(root, "." + pathname);
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) { res.writeHead(404,{"Content-Type":"text/plain"}); return res.end("Not found"); }
  const headers = {"Content-Type":mime[path.extname(file)] || "application/octet-stream","Cache-Control":path.extname(file)===".json"?"public, max-age=60":"public, max-age=300"};
  res.writeHead(200,headers);
  if (req.method === "HEAD") return res.end();
  fs.createReadStream(file).pipe(res);
});
const port = Number(process.env.PORT || 10000);
server.listen(port,"0.0.0.0",()=>process.stdout.write("EERN buyer node listening on "+port+"\n"));