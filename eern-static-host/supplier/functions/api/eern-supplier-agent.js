const INVOICE_ID = "INV-2027-0042";
const MAX_BODY_BYTES = 4096;

const STATEMENT =
  "Supplier statement (synthetic): Pioneer Components' invoice INV-2027-0042 includes an INR 8,000 expedited freight surcharge. The available supplier packet includes a carrier surcharge invoice but does not include signed buyer pre-approval, so it cannot establish buyer approval from this packet. A shipment record is marked delivered. This is a published demo statement, not independent verification.";

function allowedOrigins(request, env) {
  const selfOrigin = new URL(request.url).origin;
  const origins = new Set([selfOrigin]);
  if (env.EERN_BUYER_ORIGIN) {
    try {
      const buyer = new URL(env.EERN_BUYER_ORIGIN);
      if (buyer.protocol === "https:" && buyer.origin === env.EERN_BUYER_ORIGIN.replace(/\/$/, "")) {
        origins.add(buyer.origin);
      }
    } catch {
      // A malformed configured origin is not trusted.
    }
  }
  return origins;
}

function responseHeaders(origin) {
  const headers = new Headers({
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Resource-Policy": "cross-origin",
    "Vary": "Origin"
  });
  if (origin) headers.set("Access-Control-Allow-Origin", origin);
  return headers;
}

function jsonResponse(data, status, origin, extraHeaders = {}) {
  const headers = responseHeaders(origin);
  for (const [key, value] of Object.entries(extraHeaders)) headers.set(key, value);
  return new Response(JSON.stringify(data), { status, headers });
}

async function readBoundedJson(request) {
  if (!request.body) throw new Error("A JSON request body is required.");
  const reader = request.body.getReader();
  const chunks = [];
  let total = 0;

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > MAX_BODY_BYTES) {
      await reader.cancel();
      throw new Error("Request body exceeds the 4 KB limit.");
    }
    chunks.push(value);
  }

  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return JSON.parse(new TextDecoder().decode(bytes));
}

export async function onRequest({ request, env }) {
  const requestOrigin = request.headers.get("Origin");
  const origins = allowedOrigins(request, env);

  if (requestOrigin && !origins.has(requestOrigin)) {
    return jsonResponse({ error: "Origin is not allowed." }, 403, null);
  }

  const corsOrigin = requestOrigin && origins.has(requestOrigin) ? requestOrigin : null;

  if (request.method === "OPTIONS") {
    return new Response(null, {
      status: 204,
      headers: {
        ...(corsOrigin ? { "Access-Control-Allow-Origin": corsOrigin } : {}),
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Max-Age": "86400",
        "Vary": "Origin",
        "X-Content-Type-Options": "nosniff"
      }
    });
  }

  if (request.method !== "POST") {
    return jsonResponse({ error: "Method not allowed." }, 405, corsOrigin, { "Allow": "POST, OPTIONS" });
  }

  if (!/^application\/json(?:\s*;|$)/i.test(request.headers.get("Content-Type") || "")) {
    return jsonResponse({ error: "Content-Type must be application/json." }, 415, corsOrigin);
  }

  let body;
  try {
    body = await readBoundedJson(request);
  } catch (error) {
    const message = error instanceof SyntaxError ? "Request body must be valid JSON." : error.message;
    return jsonResponse({ error: message }, 400, corsOrigin);
  }

  if (!body || typeof body !== "object" || Array.isArray(body)) {
    return jsonResponse({ error: "Request body must be a JSON object." }, 400, corsOrigin);
  }

  const keys = Object.keys(body);
  if (keys.some((key) => key !== "invoice_id" && key !== "question")) {
    return jsonResponse({ error: "Only invoice_id and question are accepted." }, 400, corsOrigin);
  }

  const question = typeof body.question === "string" ? body.question.trim() : "";
  if (body.invoice_id !== INVOICE_ID || !question || question.length > 300) {
    return jsonResponse({
      error: "Only the fixed synthetic invoice ID and one question of 1–300 characters are accepted."
    }, 400, corsOrigin);
  }

  return jsonResponse({
    agent: "eern_supplier_assistant",
    mode: "read_only",
    invoice_id: INVOICE_ID,
    question,
    statement: STATEMENT,
    evidence: {
      carrier_surcharge_invoice: "present_in_synthetic_supplier_packet",
      signed_buyer_preapproval: "not_present_in_available_packet",
      shipment_record: "marked_delivered"
    },
    recommended_next_step: "Provide signed buyer approval if it exists, otherwise request a corrected invoice without the expedited freight surcharge.",
    independent_verification: false,
    action_performed: false,
    credentials_received: false,
    data_received: ["invoice_id", "question"]
  }, 200, corsOrigin);
}
