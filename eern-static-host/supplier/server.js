const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const root = __dirname;
const statement = "Supplier statement (synthetic): Pioneer Components' invoice INV-2027-0042 includes an INR 8,000 expedited freight surcharge. The available supplier packet includes a carrier surcharge invoice but does not include signed buyer pre-approval, so it cannot establish buyer approval from this packet. A shipment record is marked delivered. This is a published demo statement, not independent verification.";
const headers = (res) => {
  res.setHeader("Access-Control-Allow-Origin","*");
  res.setHeader("Access-Control-Allow-Methods","GET, HEAD, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers","Accept, Content-Type");
  res.setHeader("Cross-Origin-Resource-Policy","cross-origin");
  res.setHeader("X-Content-Type-Options","nosniff");
};
const json = (res,status,data) => { headers(res); res.setHeader("Content-Type","application/json; charset=utf-8"); res.setHeader("Cache-Control","no-store"); res.writeHead(status); res.end(JSON.stringify(data)); };
const server = http.createServer((req,res) => {
  headers(res);
  if (req.method === "OPTIONS") { res.writeHead(204); return res.end(); }
  const pathname = new URL(req.url,"http://localhost").pathname;
  if (pathname === "/api/eern-supplier-agent") {
    if (req.method !== "POST") return json(res,405,{error:"Method not allowed"});
    let raw = "";
    req.on("data",chunk=>{ raw += chunk; if (raw.length > 4096) req.destroy(); });
    req.on("end",()=>{
      let body;
      try { body = JSON.parse(raw || "{}"); } catch { return json(res,400,{error:"Request body must be valid JSON."}); }
      const question = typeof body.question === "string" ? body.question.trim() : "";
      if (body.invoice_id !== "INV-2027-0042" || !question || question.length > 300) return json(res,400,{error:"Only the fixed synthetic invoice ID and one question of at most 300 characters are accepted."});
      return json(res,200,{
        agent:"eern_supplier_assistant",mode:"read_only",invoice_id:"INV-2027-0042",question,statement,
        evidence:{carrier_surcharge_invoice:"present_in_synthetic_supplier_packet",signed_buyer_preapproval:"not_present_in_available_packet",shipment_record:"marked_delivered"},
        recommended_next_step:"Provide signed buyer approval if it exists, otherwise request a corrected invoice without the expedited freight surcharge.",
        independent_verification:false,action_performed:false,credentials_received:false,data_received:["invoice_id","question"]
      });
    });
    return;
  }
  if (!["GET","HEAD"].includes(req.method)) { res.writeHead(405); return res.end("Method not allowed"); }
  let filePath = pathname === "/" || pathname === "/eern_supplier" || pathname === "/eern_supplier/" ? "/index.html" : pathname;
  let file;
  try { file = path.resolve(root, "." + decodeURIComponent(filePath)); } catch { res.writeHead(400); return res.end("Bad request"); }
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) { res.writeHead(404); return res.end("Not found"); }
  const ext = path.extname(file);
  const contentType = ext === ".html" ? "text/html; charset=utf-8" : ext === ".json" ? "application/json; charset=utf-8" : ext === ".css" ? "text/css; charset=utf-8" : "application/octet-stream";
  res.setHeader("Content-Type",contentType);
  res.setHeader("Cache-Control",ext===".json"?"public, max-age=60":"public, max-age=300");
  res.writeHead(200);
  if (req.method === "HEAD") return res.end();
  fs.createReadStream(file).pipe(res);
});
const port = Number(process.env.PORT || 10000);
server.listen(port,"0.0.0.0",()=>process.stdout.write("EERN supplier node listening on "+port+"\n"));