// Uso del MCP: node uso.mjs [dias=7]. Lee el contador anonimo con la sesion de wrangler.
import { execSync } from "node:child_process";
const dias = Math.max(1, Math.min(90, Number((process.argv[2] || "7").replace("dias=", "")) || 7));
const token = JSON.parse(execSync("npx --yes wrangler@4.172.1 auth token --json", { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).replace(/^[^{]*/, "")).token;
const h = { Authorization: `Bearer ${token}` }, api = "https://api.cloudflare.com/client/v4/accounts";
const cuenta = (await (await fetch(api, { headers: h })).json()).result[0].id;
const r = await fetch(`${api}/${cuenta}/analytics_engine/sql`, { method: "POST", headers: h, body: `SELECT toDate(timestamp) AS dia, blob1 AS metodo, blob2 AS herramienta, blob3 AS cliente, blob4 AS programa, SUM(_sample_interval) AS veces FROM job_market_radar_uso WHERE timestamp > NOW() - INTERVAL '${dias}' DAY GROUP BY dia, metodo, herramienta, cliente, programa ORDER BY dia DESC, veces DESC LIMIT 200` });
if (!r.ok) throw new Error(await r.text());
const filas = (await r.json()).data;
console.log(`Consultas reales (tools/call): ${filas.filter((f) => f.metodo === "tools/call").reduce((s, f) => s + Number(f.veces), 0)} en ${dias} dias`);
console.table(filas);
