import D from "../data/market.json";
import { ALIAS, JOBS_EN, SKILLS_EN } from "./names.js";

const REGION = { world: "todo", spain: "es", open_to_spain: "eleg", europe: "eu", us: "us" };
const LEVEL = { all: "todos", junior_mid: "ini", senior: "alto" };
const SOFT = D.grupos.indexOf("Personales");
const REPORT = "https://job-market-radar.kyryldubilyer.workers.dev/";

const REGION_ARG = { type: "string", enum: Object.keys(REGION), default: "world", description: "world, spain (job located in Spain), open_to_spain (can be applied for from Spain, including remote), europe, us" };
const LEVEL_ARG = { type: "string", enum: Object.keys(LEVEL), default: "all", description: "Seniority" };
const JOB_ARG = "Job type: id or name in English or Spanish, e.g. 'customer success', 'data analysis', 'Soporte técnico'. list_jobs gives them all.";
const RO = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };

export const TOOLS = [
  {
    name: "list_jobs", title: "List job types",
    description: "Lists the 39 job types available, with how many distinct open ads each has, plus the date and coverage of the data. Español: lista los 39 tipos de empleo con su número de ofertas.",
    annotations: RO, inputSchema: { type: "object", properties: {}, additionalProperties: false }
  },
  {
    name: "job_requirements", title: "What companies ask for in a job",
    description: "What companies ask for in one job type, measured on real job ads: most requested skills, skills that set the job apart, languages, years of experience, remote share and published salary (EUR per year). Español: qué piden las empresas para un tipo de empleo: skills, idiomas, experiencia, remoto y sueldo.",
    annotations: RO,
    inputSchema: {
      type: "object", additionalProperties: false, required: ["job"],
      properties: { job: { type: "string", description: JOB_ARG }, region: REGION_ARG, level: LEVEL_ARG, limit: { type: "integer", minimum: 1, maximum: 40, default: 15, description: "Skills per list" } }
    }
  },
  {
    name: "compare_jobs", title: "Compare job types",
    description: "Compares 2 to 4 job types: volume, salary, remote share, skills they share and skills each one asks for more. Español: compara de 2 a 4 tipos de empleo.",
    annotations: RO,
    inputSchema: {
      type: "object", additionalProperties: false, required: ["jobs"],
      properties: { jobs: { type: "array", items: { type: "string" }, minItems: 2, maxItems: 4, description: JOB_ARG }, region: REGION_ARG, level: LEVEL_ARG }
    }
  },
  {
    name: "match_jobs", title: "Jobs that fit a set of skills",
    description: "Given the skills someone has, ranks the job types they fit best and lists the most requested skills they are missing for each. Español: con las skills que tienes, qué empleos encajan mejor y qué te falta.",
    annotations: RO,
    inputSchema: {
      type: "object", additionalProperties: false, required: ["skills"],
      properties: { skills: { type: "array", items: { type: "string" }, minItems: 1, maxItems: 50, description: "Tools and technical or business skills, e.g. ['Python','SQL','HubSpot']. Soft skills are not used for ranking." }, region: REGION_ARG, level: LEVEL_ARG, limit: { type: "integer", minimum: 1, maximum: 15, default: 6 } }
    }
  },
  {
    name: "skill_demand", title: "Which jobs ask for a skill",
    description: "For one skill or tool, which job types mention it most and how often. Español: en qué empleos piden más una skill o herramienta.",
    annotations: RO,
    inputSchema: {
      type: "object", additionalProperties: false, required: ["skill"],
      properties: { skill: { type: "string", description: "e.g. 'n8n', 'SQL', 'Negociación'" }, region: REGION_ARG, level: LEVEL_ARG, limit: { type: "integer", minimum: 1, maximum: 39, default: 10 } }
    }
  }
];

const norm = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/\s+/g, " ").trim();
const words = (s) => norm(s).split(/[^a-z0-9+#.]+/).filter(Boolean);
const has = (hay, needle) => ` ${words(hay).join(" ")} `.includes(` ${words(needle).join(" ")} `);
class ArgError extends Error {}

const jobName = (id) => ({ id, name: JOBS_EN[id] || D.puestos.find((p) => p[0] === id)[1], name_es: D.puestos.find((p) => p[0] === id)[1] });
const skillName = (i) => SKILLS_EN[D.skills[i]] || D.skills[i];

function findJob(raw) {
  const q = norm(raw);
  if (!q) throw new ArgError("Empty job name. Use list_jobs to see the options.");
  const all = D.puestos.map((p) => ({ id: p[0], names: [p[0], p[1], JOBS_EN[p[0]] || p[1]] }));
  const exact = all.find((j) => j.names.some((n) => norm(n) === q));
  if (exact) return exact.id;
  const part = all.filter((j) => j.names.some((n) => has(n, q)));
  if (part.length === 1) return part[0].id;
  // Sin coincidencia unica no se adivina: se devuelven los candidatos.
  const ws = words(q).filter((w) => w.length > 2);
  const near = part.length ? part : all.filter((j) => ws.some((w) => j.names.some((n) => words(n).includes(w))));
  throw new ArgError(`'${raw.slice(0, 80)}' ${part.length ? "matches several job types" : "is not one of the 39 job types"}. ${near.length ? "Try one of: " + near.slice(0, 8).map((j) => `${j.id} (${j.names[2]})`).join(", ") : "Use list_jobs to see them"}.`);
}

const SKILL_IX = new Map();
D.skills.forEach((s, i) => { SKILL_IX.set(norm(s), i); if (SKILLS_EN[s]) SKILL_IX.set(norm(SKILLS_EN[s]), i); });
for (const [a, s] of Object.entries(ALIAS)) if (!SKILL_IX.has(norm(a))) SKILL_IX.set(norm(a), D.skills.indexOf(s));

const LEVEL_WORDS = /\b(avanzad[oa]|basic[oa]|intermedi[oa]|expert[oa]?|nivel|experiencia|con|en|advanced|basic|intermediate|experience|skills?|with|in)\b/g;

function findSkill(raw) {
  let q = norm(raw);
  if (!SKILL_IX.has(q)) q = norm(q.replace(LEVEL_WORDS, " ")) || q; // "Excel avanzado" es Excel
  if (SKILL_IX.has(q)) return { i: SKILL_IX.get(q) };
  if (!words(q).length) return { near: [] };
  const near = q.length < 3 ? [] : D.skills.map((s, i) => i).filter((i) => has(D.skills[i], q) || has(skillName(i), q));
  return near.length === 1 ? { i: near[0] } : { near: near.slice(0, 6).map(skillName) };
}

const cell = (job, a) => D.datos[`${job}|${REGION[a.region]}|${LEVEL[a.level]}`] || { n: 0, t: 0, e: 0, m: [0, 0, 0, 0] };
const enough = (c) => Array.isArray(c.s) && c.s.length > 0;
const skillRow = ([i, pct, lift]) => ({ skill: skillName(i), pct, vs_other_jobs: lift });
const hard = (c) => c.s.filter(([i]) => D.grupo[i] !== SOFT);
const distinctive = (c) => hard(c).filter(([, p, l]) => p >= 3 && l >= 1.5).sort((a, b) => b[2] - a[2]);

function salary(c) {
  if (c.eur) return { p25: c.eur[0], median: c.eur[1], p75: c.eur[2], ads_with_salary: c.eur[3] };
  return { median: null, note: `Not enough published salaries (${c.eurn || 0}; at least ${D.minsal} needed).` };
}
function workplace(c) {
  const known = c.m[0] + c.m[1] + c.m[2];
  if (known < D.min) return { note: `Not enough ads that state it (${known}).` };
  const p = (x) => Math.round((1000 * x) / known) / 10;
  return { onsite_pct: p(c.m[0]), hybrid_pct: p(c.m[1]), remote_pct: p(c.m[2]), ads_not_stating_it: c.m[3] };
}
const source = () => ({ data_date: D.generado, report: REPORT, note: "Percentages are shares of ads whose text mentions the skill, not strict requirements. Source: public company job boards, mostly tech and international companies." });
const thin = (c) => `Only ${c.t} ads with full text here (at least ${D.min} needed for percentages). Try region 'europe' or 'world', or level 'all'.`;

const RUN = {
  list_jobs: () => ({
    jobs: D.puestos.map((p) => ({ ...jobName(p[0]), ads: cell(p[0], { region: "world", level: "all" }).n })),
    regions: Object.keys(REGION), levels: Object.keys(LEVEL),
    coverage: { ads_read: D.leidas, distinct_open_ads: D.unicas, ads_with_text: D.texto, companies: D.empresas }, ...source()
  }),

  job_requirements: (a) => {
    const id = findJob(a.job), c = cell(id, a);
    const out = { job: jobName(id), region: a.region, level: a.level, ads: c.n, ads_with_text: c.t, companies: c.e };
    if (!enough(c)) return { ...out, warning: thin(c), workplace: workplace(c), salary_eur_year: salary(c), ...source() };
    return {
      ...out,
      top_skills: hard(c).slice(0, a.limit).map(skillRow),
      distinctive_skills: distinctive(c).slice(0, a.limit).map(skillRow),
      soft_skills: c.s.filter(([i]) => D.grupo[i] === SOFT).slice(0, 6).map(skillRow),
      languages: (c.l || []).map(([l, p]) => ({ language: LANG[l] || l, pct: p })),
      years_of_experience: c.a ? { "0-1": c.a[0], "2-3": c.a[1], "4-5": c.a[2], "6-9": c.a[3], "10+": c.a[4], unit: "% of ads that state it", ads: c.a[5] } : null,
      workplace: workplace(c), salary_eur_year: salary(c), ...source()
    };
  },

  compare_jobs: (a) => {
    const ids = [...new Set(a.jobs.map(findJob))];
    if (ids.length < 2) throw new ArgError("Give at least 2 different job types.");
    const cs = ids.map((id) => cell(id, a)), ok = cs.every(enough);
    const pct = cs.map((c) => new Map((c.s || []).map(([i, p]) => [i, p])));
    const shared = !ok ? [] : hard(cs[0]).map(([i]) => ({ i, v: pct.map((m) => m.get(i) || 0) })).filter((x) => Math.min(...x.v) >= 8)
      .sort((x, y) => Math.min(...y.v) - Math.min(...x.v)).slice(0, 12).map((x) => ({ skill: skillName(x.i), pct: Object.fromEntries(ids.map((id, k) => [id, x.v[k]])) }));
    return {
      region: a.region, level: a.level,
      jobs: ids.map((id, k) => {
        const c = cs[k];
        const more = !ok ? [] : hard(c).map(([i, p]) => [i, p, Math.max(...pct.filter((_, j) => j !== k).map((m) => m.get(i) || 0))])
          .filter(([, p, o]) => p - o >= 5).sort((x, y) => y[1] - y[2] - (x[1] - x[2])).slice(0, 10).map(([i, p, o]) => ({ skill: skillName(i), pct: p, highest_in_the_others: o }));
        return { ...jobName(id), ads: c.n, ...(enough(c) ? {} : { warning: thin(c) }), asks_more_for: more, workplace: workplace(c), salary_eur_year: salary(c) };
      }),
      shared_skills: shared, zero_means: "0 = too rare to be listed for that job, not necessarily never.", ...(ok ? {} : { warning: "Skills are not compared because at least one job lacks enough ads here." }), ...source()
    };
  },

  match_jobs: (a) => {
    const mine = new Set(), soft = [], unknown = [];
    for (const s of a.skills) {
      const r = findSkill(s);
      if (r.i === undefined) unknown.push({ skill: s.slice(0, 80), ...(r.near.length ? { did_you_mean: r.near } : {}) });
      else if (D.grupo[r.i] === SOFT) soft.push(skillName(r.i));
      else mine.add(r.i);
    }
    if (!mine.size) throw new ArgError(`None of those is a tool or technical skill in the list of ${D.skills.length}. ${unknown.length ? "Not recognised: " + unknown.map((u) => u.skill + (u.did_you_mean ? ` (did you mean ${u.did_you_mean.join(", ")}?)` : "")).join("; ") : ""}`.trim());
    const rows = [], skipped = [];
    for (const [id] of D.puestos) {
      const c = cell(id, a);
      if (!enough(c)) { skipped.push(id); continue; }
      // Peso: lo que se pide, contando mas lo propio de ese empleo (tope 5 veces).
      const top = hard(c).map(([i, p, l]) => ({ i, p, w: p * Math.min(l, 5) })).sort((x, y) => y.w - x.w).slice(0, 25);
      const total = top.reduce((s, x) => s + x.w, 0), got = top.filter((x) => mine.has(x.i));
      if (!got.length) continue;
      const row = (x) => ({ skill: skillName(x.i), pct: x.p });
      rows.push({ ...jobName(id), fit: Math.round((100 * got.reduce((s, x) => s + x.w, 0)) / total), ads: c.n, you_have: got.map(row), missing: top.filter((x) => !mine.has(x.i)).slice(0, 8).map(row), median_salary_eur_year: c.eur ? c.eur[1] : null });
    }
    rows.sort((x, y) => y.fit - x.fit);
    return {
      region: a.region, level: a.level, recognised: [...mine].map(skillName), ...(soft.length ? { soft_skills_not_used: soft } : {}), ...(unknown.length ? { not_recognised: unknown } : {}),
      jobs: rows.slice(0, a.limit), ...(skipped.length ? { jobs_without_enough_ads: skipped } : {}),
      how_fit_works: "0 to 100: share of the job's 25 heaviest skills that you have, weighted by how often they are requested and how specific they are to the job. It orders job types; it is not a hiring probability.", ...source()
    };
  },

  skill_demand: (a) => {
    const r = findSkill(a.skill);
    if (r.i === undefined) throw new ArgError(`'${a.skill.slice(0, 80)}' is not one of the ${D.skills.length} skills tracked.${r.near.length ? " Did you mean: " + r.near.join(", ") + "?" : ""}`);
    const rows = [], skipped = [];
    for (const [id] of D.puestos) {
      const c = cell(id, a);
      if (!enough(c)) { skipped.push(id); continue; }
      const s = c.s.find(([i]) => i === r.i);
      if (s) rows.push({ ...jobName(id), pct: s[1], vs_other_jobs: s[2], ads_with_text: c.t });
    }
    rows.sort((x, y) => y.pct - x.pct);
    return { skill: skillName(r.i), region: a.region, level: a.level, jobs: rows.slice(0, a.limit), ...(rows.length ? {} : { warning: "No job type reaches the minimum share of ads for this skill here." }), ...(skipped.length ? { jobs_without_enough_ads: skipped } : {}), ...source() };
  }
};

const LANG = { "Inglés": "English", "Español": "Spanish", "Alemán": "German", "Francés": "French", "Italiano": "Italian", "Portugués": "Portuguese", "Neerlandés": "Dutch", "Chino": "Chinese", "Japonés": "Japanese", "Ruso": "Russian", "Polaco": "Polish", "Coreano": "Korean", "Árabe": "Arabic", "Sueco": "Swedish", "Danés": "Danish", "Noruego": "Norwegian", "Finés": "Finnish", "Finlandés": "Finnish", "Turco": "Turkish", "Catalán": "Catalan", "Checo": "Czech", "Ucraniano": "Ukrainian", "Hebreo": "Hebrew", "Griego": "Greek", "Rumano": "Romanian", "Húngaro": "Hungarian" };

// Comprueba los argumentos contra el inputSchema de la herramienta y pone los valores por defecto.
function check(tool, args) {
  const { properties, required = [] } = tool.inputSchema, out = {};
  for (const k of Object.keys(args)) if (!Object.hasOwn(properties, k)) throw new ArgError(`Unknown argument '${k.slice(0, 40)}'. Allowed: ${Object.keys(properties).join(", ") || "none"}.`);
  for (const [k, p] of Object.entries(properties)) {
    const v = args[k] ?? p.default;
    if (v === undefined) { if (required.includes(k)) throw new ArgError(`Missing argument '${k}'.`); continue; }
    if (p.enum && !p.enum.includes(v)) throw new ArgError(`'${k}' must be one of: ${p.enum.join(", ")}.`);
    if (p.type === "string" && typeof v !== "string") throw new ArgError(`'${k}' must be text.`);
    if (p.type === "integer" && !(Number.isInteger(v) && v >= p.minimum && v <= p.maximum)) throw new ArgError(`'${k}' must be a whole number from ${p.minimum} to ${p.maximum}.`);
    if (p.type === "array" && !(Array.isArray(v) && v.length >= p.minItems && v.length <= p.maxItems && v.every((x) => typeof x === "string"))) throw new ArgError(`'${k}' must be a list of ${p.minItems} to ${p.maxItems} texts.`);
    out[k] = v;
  }
  return out;
}

export function callTool(tool, args) {
  try {
    return { content: [{ type: "text", text: JSON.stringify(RUN[tool.name](check(tool, args))) }] };
  } catch (e) {
    if (!(e instanceof ArgError)) throw e;
    return { content: [{ type: "text", text: e.message }], isError: true };
  }
}
