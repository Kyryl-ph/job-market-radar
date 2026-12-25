"""Descarga asincrona de ofertas. Max 5 peticiones simultaneas por proveedor, pausa, reintentos."""
import asyncio, json, re, time, datetime, sys, httpx
from db import conectar
import proveedores as P

UA = "Mozilla/5.0 (compatible; barredor-empleo/1.0)"
MAX_CONC = 5
PAUSA = 0.15
URLS = {
 "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true",
 "lever": "https://api.lever.co/v0/postings/{slug}?mode=json",
 "ashby": "https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true",
 "workable": "https://apply.workable.com/api/v1/widget/accounts/{slug}?details=true",
 "recruitee": "https://{slug}.recruitee.com/api/offers/",
 "personio": "https://{slug}.jobs.personio.de/xml",
 "teamtailor": "https://{slug}.teamtailor.com/jobs.rss",
}
SR_LISTA = "https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100&offset={off}"
SR_DET = "https://api.smartrecruiters.com/v1/companies/{slug}/postings/{id}"

# Ajustes por proveedor: (simultaneas, pausa en s, abortar si las primeras N dan 403)
AJUSTES = {"teamtailor": (1, 2.0, 20)}

PAISES_PAGO = ["Suiza", "Luxemburgo", "Dinamarca", "Países Bajos", "Irlanda", "Noruega", "Alemania", "Austria", "Bélgica", "Suecia",
               "Finlandia", "Reino Unido", "Francia"]
RX_IA = re.compile(r"\b(ai|a\.i\.|gen ?ai|llm|agentic|artificial intelligence|inteligencia artificial|automations?|automatizaci[oó]n|workflow|forward[- ]deployed)\b", re.I)

class Invalida(Exception): pass

async def get(cli, url, intentos=6):
    espera = 2
    for i in range(intentos):
        try:
            r = await cli.get(url)
        except (httpx.HTTPError, OSError) as e:
            if i == intentos - 1: raise
            await asyncio.sleep(espera); espera *= 2; continue
        if r.status_code == 200: return r
        if r.status_code in (404, 400, 403, 410, 401): raise Invalida(str(r.status_code))
        if r.status_code in (429, 500, 502, 503, 504):
            try: ra = float(r.headers.get("Retry-After", ""))
            except ValueError: ra = 0
            if i == intentos - 1: raise httpx.HTTPError(f"estado {r.status_code}")
            await asyncio.sleep(max(ra, espera)); espera = min(espera * 2, 60); continue
        raise Invalida(str(r.status_code))
    raise httpx.HTTPError("agotado")

async def bajar(cli, prov, slug):
    """Devuelve (nombre, ofertas). Lanza Invalida si el slug no existe."""
    if prov == "smartrecruiters":
        items, off = [], 0
        for _ in range(20):
            r = await get(cli, SR_LISTA.format(slug=slug, off=off)); await asyncio.sleep(PAUSA)
            d = r.json(); c = d.get("content") or []
            items += c; off += len(c)
            if not c or off >= d.get("totalFound", 0): break
        nombre, ofs = P.smartrecruiters(slug, items)
        # detalle solo de ofertas en Espana o remotas (para clasificar bien)
        n = 0
        for o in ofs:
            if n >= 150: break
            if o["paises_fuente"] == "ES" or o["remoto_flag"]:
                n += 1
                try:
                    r = await get(cli, SR_DET.format(slug=slug, id=o["id"].split(":")[-1])); await asyncio.sleep(PAUSA)
                    P.sr_detalle(o, r.json())
                except Invalida: pass
        return nombre, ofs
    url = URLS[prov].format(slug=slug)
    try:
        r = await get(cli, url)
    except Invalida:
        if prov == "personio":
            r = await get(cli, url.replace("jobs.personio.de", "jobs.personio.com"))
        else: raise
    if prov in ("personio", "teamtailor"):
        txt = r.text
        if not txt.lstrip().startswith("<"): raise Invalida("no xml")
        try: return getattr(P, prov)(slug, txt)
        except Exception as e: raise Invalida("xml roto " + str(e)[:50])
    try: d = r.json()
    except Exception: raise Invalida("no json")
    return getattr(P, prov)(slug, d)

def guardar(con, prov, slug, nombre, ofs, ahora):
    for o in ofs:
        con.execute("""INSERT INTO ofertas(id,proveedor,slug,empresa,titulo,ubicacion,departamento,url,descripcion,salario,publicada,actualizada,
              primera_vez,ultima_vez,activa,remoto_flag,modo_fuente,paises_fuente)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?,?,?)
              ON CONFLICT(id) DO UPDATE SET empresa=excluded.empresa,titulo=excluded.titulo,ubicacion=excluded.ubicacion,
              departamento=excluded.departamento,url=excluded.url,descripcion=excluded.descripcion,salario=excluded.salario,
              publicada=excluded.publicada,actualizada=excluded.actualizada,ultima_vez=excluded.ultima_vez,activa=1,
              remoto_flag=excluded.remoto_flag,modo_fuente=excluded.modo_fuente,paises_fuente=excluded.paises_fuente""",
            (o["id"], prov, slug, nombre, o["titulo"], o["ubicacion"], o["departamento"], o["url"], o["descripcion"], o["salario"],
             o["publicada"], o["actualizada"], ahora, ahora, o["remoto_flag"], o["modo_fuente"], o["paises_fuente"]))
    ids = [o["id"] for o in ofs]
    # desactivar las que ya no aparecen
    con.execute("UPDATE ofertas SET activa=0 WHERE proveedor=? AND slug=? AND ultima_vez<>?", (prov, slug, ahora))
    con.execute("""UPDATE empresas SET nombre=COALESCE(NULLIF(nombre,''),?), validada=?, ultimo_barrido=?, n_ofertas=?, estado='ok' WHERE proveedor=? AND slug=?""",
                (nombre, 1 if ofs else -1, ahora, len(ofs), prov, slug))

async def trabajador(prov, cola, cli, con, stats, total, pausa=PAUSA, abort=0):
    while True:
        if stats.get('abortado'): return
        try: slug = cola.get_nowait()
        except asyncio.QueueEmpty: return
        ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            nombre, ofs = await bajar(cli, prov, slug)
            guardar(con, prov, slug, nombre, ofs, ahora)
            stats["ok" if ofs else "vacia"] += 1; stats["ofertas"] += len(ofs)
        except Invalida as e:
            con.execute("UPDATE empresas SET validada=-1, ultimo_barrido=?, n_ofertas=0, estado=? WHERE proveedor=? AND slug=?", (ahora, "invalida " + str(e), prov, slug))
            stats["invalida"] += 1
            if str(e) == "403": stats["n403"] = stats.get("n403", 0) + 1
            if abort and stats["ok"] + stats["vacia"] == 0 and stats.get("n403", 0) >= abort:
                stats["abortado"] = True
                print(f"[{prov}] {abort} respuestas 403 seguidas: bloqueo, se deja para otro dia", flush=True)
                con.execute("UPDATE empresas SET validada=0, estado='pendiente 403' WHERE proveedor=? AND estado='invalida 403'", (prov,))
        except Exception as e:
            con.execute("UPDATE empresas SET estado=? WHERE proveedor=? AND slug=?", ("error " + type(e).__name__ + " " + str(e)[:80], prov, slug))
            stats["error"] += 1
        con.commit()
        hechos = sum(stats[k] for k in ("ok", "vacia", "invalida", "error"))
        if hechos % 250 == 0:
            print(f"[{prov}] {hechos}/{total} ok={stats['ok']} vacias={stats['vacia']} invalidas={stats['invalida']} errores={stats['error']} ofertas={stats['ofertas']}", flush=True)
        await asyncio.sleep(pausa)

async def proveedor(prov, slugs, con):
    cola = asyncio.Queue()
    for s in slugs: cola.put_nowait(s)
    conc, pausa, abort = AJUSTES.get(prov, (MAX_CONC, PAUSA, 0))
    stats = dict(ok=0, vacia=0, invalida=0, error=0, ofertas=0)
    t0 = time.time()
    async with httpx.AsyncClient(headers={"User-Agent": UA}, timeout=httpx.Timeout(60, connect=20), follow_redirects=True,
                                 limits=httpx.Limits(max_connections=conc, max_keepalive_connections=conc)) as cli:
        await asyncio.gather(*[trabajador(prov, cola, cli, con, stats, len(slugs), pausa, abort) for _ in range(conc)])
    print(f"[{prov}] FIN {len(slugs)} empresas en {time.time()-t0:.0f}s: {stats}", flush=True)

def prioridades(con):
    """Puntos por empresa segun lo que ya publico: 1 remoto desde Espana, 2 IA aplicada, 3 paises europeos que mas pagan."""
    con.create_function("es_ia", 1, lambda t: int(bool(RX_IA.search(t or ""))), deterministic=True)
    pago = " OR ".join("instr(pais,'%s')>0" % x for x in PAISES_PAGO)
    q = f"""SELECT proveedor, slug, max(modalidad IN ('remoto_espana','remoto_europa','remoto_global'))*100
            + max(es_ia(titulo))*30 + max({pago})*10 + max(elegible=1)*5
            FROM ofertas GROUP BY proveedor, slug"""
    return {(p, s): n or 0 for p, s, n in con.execute(q)}

async def principal(proveedores=None, limite=None, forzar=False, horas=20, prioridad=False, minimo=0):
    con = conectar()
    prio = prioridades(con) if prioridad or minimo else {}
    corte = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=horas)).strftime("%Y-%m-%dT%H:%M:%SZ")
    provs = proveedores or list(URLS) + ["smartrecruiters"]
    tareas = []
    for p in provs:
        q = "SELECT slug FROM empresas WHERE proveedor=?"
        if not forzar: q += " AND (ultimo_barrido IS NULL OR ultimo_barrido<'" + corte + "' OR (estado LIKE 'error%') OR estado LIKE 'pendiente%')"
        q += " ORDER BY slug"
        slugs = [r[0] for r in con.execute(q, (p,))]
        if prio: slugs.sort(key=lambda s: -prio.get((p, s), 0))
        # con minimo, las empresas nunca probadas entran siempre: aun no se sabe que publican
        if minimo:
            nuevas = {r[0] for r in con.execute("SELECT slug FROM empresas WHERE proveedor=? AND validada=0", (p,))}
            slugs = [s for s in slugs if prio.get((p, s), 0) >= minimo or s in nuevas]
        if limite: slugs = slugs[:limite]
        print(f"{p}: {len(slugs)} empresas por barrer", flush=True)
        if slugs: tareas.append(proveedor(p, slugs, con))
    await asyncio.gather(*tareas)

def main(**kw):
    asyncio.run(principal(**kw))
