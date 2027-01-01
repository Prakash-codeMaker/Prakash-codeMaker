# EERN Cloudflare Pages migration

This is a separate deployment branch: `eern-cloudflare-pages`. The existing Render deployment branch, `eern-static-host`, is intentionally unchanged and remains the fallback.

## Architecture

- Buyer: static Cloudflare Pages project. The BYOK model key remains in browser memory and is sent only to the configured model router.
- Supplier: separate Cloudflare Pages project with a Pages Function at `POST /api/eern-supplier-agent`.
- The supplier Function is read-only and accepts only `invoice_id` and a single 1–300 character `question` for the fixed fictional invoice `INV-2027-0042`.
- The supplier Function limits request bodies to 4 KB, rejects extra fields, enforces the configured buyer origin plus its own origin, handles CORS preflight, and returns `Cache-Control: no-store`.
- No credentials, visitor identity, conversation history, payment, ERP write, or real supplier communication is involved.

## Create the two Pages projects

In Cloudflare Dashboard → Workers & Pages → Create application → Pages → Connect to Git:

Repository: `Prakash-codeMaker/Prakash-codeMaker`  
Production branch: `eern-cloudflare-pages`

Create two projects from the same repository. Cloudflare supports a project-specific root directory, which is important for this monorepo.

### Project A — EERN Buyer

Suggested project name: `eern-buyer-node`

| Setting | Value |
|---|---|
| Root directory (advanced) | `eern-static-host/buyer` |
| Framework preset | None |
| Build command | `node build-pages.mjs` |
| Build output directory | `public` |
| Environment variable | `EERN_SUPPLIER_ORIGIN=https://eern-supplier-node.pages.dev` |

### Project B — EERN Supplier

Suggested project name: `eern-supplier-node`

| Setting | Value |
|---|---|
| Root directory (advanced) | `eern-static-host/supplier` |
| Framework preset | None |
| Build command | `node build-pages.mjs` |
| Build output directory | `public` |
| Environment variable | `EERN_BUYER_ORIGIN=https://eern-buyer-node.pages.dev` |

Set these variables under each Pages project's **Settings → Variables and Secrets** for both Production and Preview environments. Cloudflare documents that these variables are available at build time and to Pages Functions at runtime. The build scripts fail clearly if the peer-origin variable is missing.

If Cloudflare reports either suggested project name as unavailable, choose an available name and update the corresponding peer-origin variable to that project's actual `https://<project>.pages.dev` origin before deploying. Do not use a URL with a path, query, or credentials.

## Deploy order

1. Create/deploy the Supplier project first.
2. Create/deploy the Buyer project with its supplier origin set to the actual supplier Pages hostname.
3. Confirm the Supplier project's `EERN_BUYER_ORIGIN` is the actual buyer Pages hostname; save the variable and redeploy the Supplier project if it was set after its first deployment.
4. Keep both Render services available until all checks below pass.

## Validation checklist

Use these exact checks against the deployed Pages hostnames:

- Buyer `/` returns HTTP 200 and title `EERN · Buyer Exception Network`.
- Buyer `/agent-manifest.json` has `allowed_peers` pointing only to the supplier Pages origin and imports `/eern_supplier` from that origin.
- Supplier `/`, `/agent-manifest.json`, and `/eern_supplier.network.json` return HTTP 200.
- Supplier `OPTIONS /api/eern-supplier-agent` from the buyer origin returns HTTP 204 with `Access-Control-Allow-Origin` equal to the buyer origin and `Access-Control-Allow-Methods: POST, OPTIONS`.
- Valid JSON `POST /api/eern-supplier-agent` from the buyer origin with the fixed invoice ID and a short question returns HTTP 200.
- Wrong invoice ID, an extra body field, an empty question, or a question longer than 300 characters returns HTTP 400.
- An unapproved Origin returns HTTP 403.
- `GET /api/eern-supplier-agent` returns HTTP 405.

Only after the live Pages build and all checks pass should the buyer's Cloudflare URL be treated as primary. Render stays as the fallback until then.

## Why the build scripts exist

The final Pages project hostnames are assigned by Cloudflare and may differ if a suggested project name is already taken. The build scripts inject the confirmed peer origin into the published HTML and JSON manifests at build time. The source files continue to preserve the known-good Render deployment configuration.

## Official Cloudflare references

- [Git integration and monorepo root directories](https://developers.cloudflare.com/pages/get-started/git-integration/)
- [Build configuration](https://developers.cloudflare.com/pages/configuration/build-configuration/)
- [Pages Functions routing](https://developers.cloudflare.com/pages/functions/routing/)
- [Pages Functions environment variables](https://developers.cloudflare.com/pages/functions/bindings/)
- [Static response headers and CORS](https://developers.cloudflare.com/pages/configuration/headers/)
- [Pages Functions CORS responses](https://developers.cloudflare.com/pages/functions/examples/cors-headers/)
