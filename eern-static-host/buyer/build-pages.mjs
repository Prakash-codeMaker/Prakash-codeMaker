import { mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { join } from "node:path";

function requiredHttpsOrigin(name) {
  const raw = process.env[name];
  if (!raw) throw new Error(`Missing required build variable ${name}. Set it to the deployed peer's https://*.pages.dev origin.`);
  const url = new URL(raw);
  if (url.protocol !== "https:" || url.username || url.password || url.pathname !== "/" || url.search || url.hash) {
    throw new Error(`${name} must be a plain HTTPS origin, for example https://eern-supplier-node.pages.dev`);
  }
  return url.origin;
}

const supplierOrigin = requiredHttpsOrigin("EERN_SUPPLIER_ORIGIN");
const root = process.cwd();
const output = join(root, "public");
const staticFiles = [
  "index.html",
  "agent-manifest.json",
  "links.json",
  "eern_buyer.network.json",
  "_headers"
];

await rm(output, { recursive: true, force: true });
await mkdir(output, { recursive: true });

for (const name of staticFiles) {
  const source = await readFile(join(root, name), "utf8");
  const rendered = source.replaceAll("https://eern-supplier-public-node.onrender.com", supplierOrigin);
  await writeFile(join(output, name), rendered, "utf8");
}

console.log(`Built EERN Buyer Pages assets. Supplier peer: ${supplierOrigin}`);
