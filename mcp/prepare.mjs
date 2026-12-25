// Lleva al Worker los datos y la pagina del ultimo informe.
// Si no hay informe propio (carpeta informe/), usa los datos incluidos y docs/index.html.
import { copyFileSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const aqui = dirname(fileURLToPath(import.meta.url));
const raiz = join(aqui, "..");
mkdirSync(join(aqui, "data"), { recursive: true });
mkdirSync(join(aqui, "public"), { recursive: true });

const json = join(raiz, "informe", "mercado.json");
const html = join(raiz, "informe", "mercado.html");
const propio = existsSync(json) && existsSync(html);
if (propio) copyFileSync(json, join(aqui, "data", "market.json"));
copyFileSync(propio ? html : join(raiz, "docs", "index.html"), join(aqui, "public", "index.html"));

const d = JSON.parse(readFileSync(join(aqui, "data", "market.json"), "utf8"));
if (!(d.puestos?.length && d.skills?.length && Object.keys(d.datos || {}).length > 100)) throw new Error("market.json parece incompleto: no despliego");
console.log(`Datos del ${d.generado}: ${d.unicas} ofertas, ${d.puestos.length} empleos, ${d.skills.length} skills`);
