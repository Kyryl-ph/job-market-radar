// Prueba el servidor de verdad por HTTP: node test.mjs [direccion]. Por defecto, el local de "npm run dev".
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const BASE = (process.argv[2] || "http://127.0.0.1:8791").replace(/\/$/, "");
const D = JSON.parse(readFileSync(new URL("./data/market.json", import.meta.url), "utf8"));
const M = "io.modelcontextprotocol/";
let id = 0, hechas = 0;
const raw = (body, headers = {}, method = "POST") => fetch(BASE + "/mcp", { method, headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream", ...headers }, body: method === "POST" ? (typeof body === "string" ? body : JSON.stringify(body)) : undefined });
const old = async (method, params) => (await raw({ jsonrpc: "2.0", id: ++id, method, params }, { "MCP-Protocol-Version": "2025-11-25" })).json();
const modernReq = (method, params = {}, v = "2026-07-28", h = {}) => raw({ jsonrpc: "2.0", id: ++id, method, params: { ...params, _meta: { [M + "protocolVersion"]: v, [M + "clientCapabilities"]: {} } } }, { "MCP-Protocol-Version": v, "Mcp-Method": method, ...(params.name ? { "Mcp-Name": params.name } : {}), ...h });
const call = async (name, args) => { const r = (await old("tools/call", { name, arguments: args })).result; return r.isError ? { error: r.content[0].text } : JSON.parse(r.content[0].text); };
const t = async (n, f) => { await f(); hechas++; console.log("ok ", n); };

await t("initialize negocia version", async () => {
  assert.equal((await old("initialize", { protocolVersion: "2025-06-18" })).result.protocolVersion, "2025-06-18");
  assert.equal((await old("initialize", { protocolVersion: "1999-01-01" })).result.protocolVersion, "2025-11-25");
});
await t("version nueva: discover, lista y llamada", async () => {
  const d = (await (await modernReq("server/discover")).json()).result;
  assert.equal(d.resultType, "complete"); assert.ok(d.supportedVersions.includes("2026-07-28"));
  const l = (await (await modernReq("tools/list")).json()).result;
  assert.equal(l.tools.length, 5); assert.ok(l.ttlMs > 0);
  assert.ok((await (await modernReq("tools/call", { name: "list_jobs", arguments: {} })).json()).result.content[0].text.length > 100);
});
await t("version nueva: errores", async () => {
  let r = await modernReq("tools/list", {}, "1900-01-01"); assert.equal(r.status, 400); assert.equal((await r.json()).error.code, -32022);
  r = await modernReq("tools/list", {}, undefined, { "Mcp-Method": "otro" }); assert.equal(r.status, 400); assert.equal((await r.json()).error.code, -32020);
  r = await modernReq("nada"); assert.equal(r.status, 404); assert.equal((await r.json()).error.code, -32601);
});
await t("HTTP: notificacion, GET, basura, lista, tamano, CORS", async () => {
  assert.equal((await raw({ jsonrpc: "2.0", method: "notifications/initialized" })).status, 202);
  assert.equal((await raw(null, {}, "GET")).status, 405);
  assert.equal((await raw("{mal")).status, 400);
  assert.equal((await raw([])).status, 400);
  assert.equal((await raw("x".repeat(30000))).status, 413);
  const o = await raw(null, {}, "OPTIONS"); assert.equal(o.status, 204); assert.equal(o.headers.get("access-control-allow-origin"), "*");
});
await t("herramienta desconocida y argumentos malos", async () => {
  assert.equal((await old("tools/call", { name: "constructor", arguments: {} })).error.code, -32602);
  assert.match((await call("job_requirements", {})).error, /Missing/);
  assert.match((await call("job_requirements", { job: "csm", region: "mars" })).error, /must be one of/);
  assert.match((await call("job_requirements", { job: "csm", limit: 999 })).error, /whole number/);
  assert.match((await call("job_requirements", { job: "astronauta" })).error, /not one of/);
  assert.match((await call("compare_jobs", { jobs: ["csm", "customer success"] })).error, /2 different/);
  assert.match((await call("match_jobs", { skills: ["zzz"] })).error, /None/);
});
await t("job_requirements coincide con el informe", async () => {
  const r = await call("job_requirements", { job: "AI implementation and automation", region: "europe" }), c = D.datos["ia_implantacion|eu|todos"];
  assert.equal(r.ads, c.n); assert.equal(r.salary_eur_year.median, c.eur[1]);
  const py = c.s.find(([i]) => D.skills[i] === "Python"); assert.equal(r.top_skills.find((s) => s.skill === "Python").pct, py[1]);
});
await t("avisa cuando faltan datos", async () => {
  const k = Object.keys(D.datos).find((x) => !D.datos[x].s && x.split("|")[1] === "es"), [job, , lv] = k.split("|");
  const r = await call("job_requirements", { job, region: "spain", level: { todos: "all", ini: "junior_mid", alto: "senior" }[lv] });
  assert.match(r.warning, /Only/); assert.equal(r.top_skills, undefined);
});
await t("todos los empleos responden por id y por nombre", async () => {
  const l = await call("list_jobs", {}); assert.equal(l.jobs.length, 39);
  for (const n of [l.jobs[3], l.jobs[20]]) for (const j of [n.id, n.name, n.name_es]) assert.equal((await call("job_requirements", { job: j, limit: 1 })).job.id, n.id);
});
await t("comparar, encajar y demanda", async () => {
  const c = await call("compare_jobs", { jobs: ["Soporte técnico", "customer success"], region: "europe" });
  assert.equal(c.jobs.length, 2); assert.ok(c.shared_skills.length && c.jobs[0].asks_more_for.length);
  const m = await call("match_jobs", { skills: ["React", "TypeScript", "css", "Next.js", "comunicación", "cosa rara"] });
  assert.equal(m.jobs[0].id, "frontend"); assert.equal(m.not_recognised[0].skill, "cosa rara"); assert.deepEqual(m.soft_skills_not_used, ["Communication"]);
  const v = await call("match_jobs", { skills: ["Excel avanzado", "automatización", "R", "advanced SQL"] });
  assert.deepEqual(v.recognised, ["Excel", "Process automation", "R", "SQL"]); assert.equal(v.not_recognised, undefined);
  const s = await call("skill_demand", { skill: "n8n" }); assert.equal(s.jobs[0].id, "ia_implantacion");
});
await t("la pagina del informe carga", async () => { const r = await fetch(BASE + "/"); assert.equal(r.status, 200); assert.match(await r.text(), /<title>/); });
console.log(`\n${hechas} pruebas bien en ${BASE}`);
