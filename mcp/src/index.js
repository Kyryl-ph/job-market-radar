// Servidor MCP publico, sin estado y de solo lectura.
// Atiende la version 2026-07-28 (sin saludo inicial) y las anteriores (con initialize) en la misma direccion.
import { TOOLS, callTool } from "./tools.js";

const MODERN = "2026-07-28";
const LEGACY = ["2025-11-25", "2025-06-18"];
const SERVER = { name: "job-market-radar", title: "Job market radar", version: "1.0.0" };
const INSTRUCTIONS = "Aggregated data from real job ads: skills, salaries, languages, experience and remote share for 39 job types. Start with list_jobs if unsure of the job name. Always mention the region and number of ads behind a figure, and say so when a result carries a warning about too few ads.";
const MAX_BODY = 20000;
const CORS = {
  "Access-Control-Allow-Origin": "*", // publico, sin cuentas ni cookies
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Accept, Authorization, MCP-Protocol-Version, Mcp-Method, Mcp-Name, Mcp-Session-Id, Last-Event-ID",
  "Access-Control-Max-Age": "86400"
};
const META = "io.modelcontextprotocol/";
const METHODS = new Set(["initialize", "server/discover", "tools/list", "tools/call", "ping"]);

const json = (body, status = 200, extra = {}) => Response.json(body, { status, headers: { ...CORS, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", ...extra } });
const fail = (id, code, message, status, data) => json({ jsonrpc: "2.0", id: id ?? null, error: { code, message, ...(data ? { data } : {}) } }, status);
const isObj = (x) => typeof x === "object" && x !== null && !Array.isArray(x);

// Apunta solo el metodo, la herramienta (si existe) y el programa que llama. Nunca los argumentos ni la IP.
function count(env, req, rpc, params) {
  try {
    const tool = rpc.method === "tools/call" ? (TOOLS.some((t) => t.name === params.name) ? params.name : "desconocida") : "";
    const ci = params.clientInfo || params._meta?.[META + "clientInfo"];
    const client = typeof ci?.name === "string" ? ci.name : "";
    const agent = (req.headers.get("User-Agent") || "").split(/[\s/(]/)[0];
    env.USO?.writeDataPoint({ indexes: [tool || "otros"], blobs: [METHODS.has(rpc.method) ? rpc.method : "otro", tool, client.slice(0, 60), agent.slice(0, 60)], doubles: [1] });
  } catch (e) { console.error(e); }
}

function decodeName(v) {
  const m = /^=\?base64\?(.*)\?=$/.exec(v || "");
  if (!m) return v;
  try { return new TextDecoder().decode(Uint8Array.from(atob(m[1]), (c) => c.charCodeAt(0))); } catch { return null; }
}

// Devuelve una respuesta de error si la peticion moderna no cumple, o null si es correcta.
function checkModern(req, rpc, params) {
  const meta = params._meta, v = isObj(meta) ? meta[META + "protocolVersion"] : undefined;
  if (typeof v !== "string" || !isObj(meta[META + "clientCapabilities"])) return fail(rpc.id, -32602, "Missing protocolVersion or clientCapabilities in params._meta", 400);
  const bad = (h) => fail(rpc.id, -32020, `Header ${h} is missing or does not match the body`, 400);
  if (req.headers.get("MCP-Protocol-Version") !== v) return bad("MCP-Protocol-Version");
  if (v !== MODERN) return fail(rpc.id, -32022, "Unsupported protocol version", 400, { supported: [MODERN, ...LEGACY], requested: v });
  if (req.headers.get("Mcp-Method") !== rpc.method) return bad("Mcp-Method");
  if (rpc.method === "tools/call" && decodeName(req.headers.get("Mcp-Name")) !== params.name) return bad("Mcp-Name");
  return null;
}

async function handle(req, env) {
  if (!/^application\/json\b/i.test(req.headers.get("Content-Type") || "")) return fail(null, -32600, "Content-Type must be application/json", 415);
  if (Number(req.headers.get("Content-Length")) > MAX_BODY) return fail(null, -32600, "Request too large", 413);
  const text = await req.text();
  if (text.length > MAX_BODY) return fail(null, -32600, "Request too large", 413);
  let rpc;
  try { rpc = JSON.parse(text); } catch { return fail(null, -32700, "Parse error", 400); }
  if (!isObj(rpc) || rpc.jsonrpc !== "2.0") return fail(null, -32600, "Send a single JSON-RPC 2.0 message", 400);
  if (typeof rpc.method !== "string") return "result" in rpc || "error" in rpc ? new Response(null, { status: 202, headers: CORS }) : fail(rpc.id, -32600, "Missing method", 400);
  if (rpc.id === undefined) return new Response(null, { status: 202, headers: CORS });
  if (typeof rpc.id !== "string" && typeof rpc.id !== "number") return fail(null, -32600, "Invalid id", 400);
  if (rpc.params !== undefined && !isObj(rpc.params)) return fail(rpc.id, -32602, "params must be an object", 400);

  const params = rpc.params || {}, header = req.headers.get("MCP-Protocol-Version");
  count(env, req, rpc, params);
  const modern = rpc.method !== "initialize" && (header === MODERN || rpc.method === "server/discover" || (isObj(params._meta) && META + "protocolVersion" in params._meta));
  if (modern) { const e = checkModern(req, rpc, params); if (e) return e; }
  else if (rpc.method !== "initialize" && header && !LEGACY.includes(header)) return fail(rpc.id, -32022, "Unsupported protocol version", 400, { supported: [MODERN, ...LEGACY], requested: header.slice(0, 40) });

  const ok = (r, cache) => json({ jsonrpc: "2.0", id: rpc.id, result: modern ? { resultType: "complete", ...r, ...(cache ? { ttlMs: 3600000, cacheScope: "public" } : {}), _meta: { [META + "serverInfo"]: SERVER } } : r });

  if (rpc.method === "tools/list") return ok({ tools: TOOLS }, true);
  if (rpc.method === "tools/call") {
    const tool = TOOLS.find((t) => t.name === params.name);
    if (!tool) return fail(rpc.id, -32602, `Unknown tool: ${String(params.name).slice(0, 60)}`, 200);
    if (params.arguments !== undefined && !isObj(params.arguments)) return fail(rpc.id, -32602, "arguments must be an object", 200);
    return ok(callTool(tool, params.arguments || {}));
  }
  if (modern && rpc.method === "server/discover") return ok({ supportedVersions: [MODERN, ...LEGACY], capabilities: { tools: {} }, instructions: INSTRUCTIONS }, true);
  if (!modern && rpc.method === "initialize") return ok({ protocolVersion: LEGACY.includes(params.protocolVersion) ? params.protocolVersion : LEGACY[0], capabilities: { tools: {} }, serverInfo: SERVER, instructions: INSTRUCTIONS });
  if (!modern && rpc.method === "ping") return ok({});
  return fail(rpc.id, -32601, "Method not found", modern ? 404 : 200);
}

export default {
  async fetch(req, env) {
    const { pathname } = new URL(req.url);
    if (pathname !== "/mcp" && pathname !== "/mcp/") return new Response("Not found", { status: 404 });
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (req.method !== "POST") return new Response("This is an MCP server: add this address to an MCP client such as Claude.\nGuide: https://github.com/Kyryl-ph/job-market-radar\n", { status: 405, headers: { ...CORS, Allow: "POST, OPTIONS", "Content-Type": "text/plain; charset=utf-8" } });
    const { success } = await env.LIMITE.limit({ key: req.headers.get("CF-Connecting-IP") || "local" });
    if (!success) return json({ jsonrpc: "2.0", id: null, error: { code: -32000, message: "Too many requests, wait a minute" } }, 429, { "Retry-After": "60" });
    try { return await handle(req, env); }
    catch (e) { console.error(e); return fail(null, -32603, "Internal error", 500); }
  }
};
