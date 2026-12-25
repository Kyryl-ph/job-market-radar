"""Que piden las empresas en cada tipo de empleo: skills, sueldos, idiomas, nivel, modalidad y paises.

  python mercado.py            lee solo las ofertas nuevas y rehace el informe (segundos o pocos minutos)
  python mercado.py todo       vuelve a leer todas (tambien quita las ofertas que ya se cerraron)
  python mercado.py informe    solo rehace la pagina con lo ya leido

Lee datos/empleo.db sin tocarla y guarda lo extraido en datos/mercado.db. Pagina: informe/mercado.html
"""
import datetime, email.utils, json, os, re, sqlite3, statistics, sys, time, urllib.request
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path
import mercado_reglas as M

RAIZ = Path(__file__).parent
ORIGEN = Path(os.environ.get("BUSCADOR_DB", RAIZ / "datos" / "empleo.db"))
DESTINO = Path(os.environ.get("MERCADO_DB", RAIZ / "datos" / "mercado.db"))
SALIDA = Path(os.environ.get("BUSCADOR_INFORME", RAIZ / "informe"))
PROCESOS = max(1, min(6, (os.cpu_count() or 2) // 2))   # deja libre medio ordenador
TROZO = 6000
MIN_TEXTO = 200        # menos caracteres que esto: la oferta cuenta, pero no sirve para skills
MIN_CELDA = 30         # con menos ofertas con texto no se enseñan porcentajes
MIN_SUELDOS = 15
TOPE_EMPRESA = 15      # como mucho estas ofertas con texto por empresa y puesto, para que una sola no marque las skills

ESQUEMA = """
CREATE TABLE IF NOT EXISTS o(fila INTEGER PRIMARY KEY, clave TEXT, empresa TEXT, puesto TEXT, nivel TEXT, paises TEXT, espana INTEGER,
  elegible INTEGER, modalidad TEXT, idiomas TEXT, fecha TEXT, texto INTEGER, anos INTEGER, smin INTEGER, smax INTEGER, skills TEXT);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS historico(dia TEXT, puesto TEXT, ofertas INTEGER, con_texto INTEGER, skills TEXT, PRIMARY KEY(dia, puesto));
"""

def fecha(*cands):
    for c in cands:
        c = str(c or "").strip()
        if re.match(r"\d{4}-\d\d-\d\d", c): return c[:10]
        try: return email.utils.parsedate_to_datetime(c).strftime("%Y-%m-%d")
        except Exception: pass
    return ""

def cambio_bce(con):
    """Tipos de cambio oficiales del BCE del dia; si no hay red, los ultimos guardados."""
    try:
        with urllib.request.urlopen("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml", timeout=20) as r:
            x = r.read().decode()
        d = {m[0]: float(m[1]) for m in re.findall(r"currency='(\w+)' rate='([\d.]+)'", x)}
        d["EUR"] = 1.0
        dia = re.search(r"time='([\d-]+)'", x).group(1)
        con.execute("INSERT OR REPLACE INTO meta VALUES('cambio',?)", (json.dumps([dia, d]),))
        return dia, d
    except Exception as e:
        f = con.execute("SELECT v FROM meta WHERE k='cambio'").fetchone()
        if not f: raise SystemExit(f"No hay tipos de cambio guardados y el BCE no responde: {e}")
        print("Aviso: el BCE no responde, uso el cambio guardado", flush=True)
        return tuple(json.loads(f[0]))

_con = _cambio = None
def _iniciar(cambio):
    global _con, _cambio
    _cambio = cambio
    _con = sqlite3.connect(f"file:{ORIGEN.as_posix()}?mode=ro", uri=True, timeout=60)

def _trozo(rango):
    """Extrae lo que interesa de un tramo de filas. Devuelve (leidas, filas)."""
    out, leidas = [], 0
    for (fila, slug, emp, tit, desc, sal, pub, act, prim, activa, pais, esp, eleg, mod, niv, idi) in _con.execute(
        """SELECT rowid,slug,empresa,titulo,descripcion,salario,publicada,actualizada,primera_vez,activa,pais,es_espana,elegible,modalidad,nivel,idiomas
           FROM ofertas WHERE rowid>=? AND rowid<?""", rango):
        leidas += 1
        if not activa: continue
        t = M.titulo_norm(tit)
        p = M.puesto(t)
        if not p: continue
        desc = desc or ""
        ok = len(desc) >= MIN_TEXTO
        s = M.sueldo(sal, _cambio)
        out.append((fila, f"{slug}|{re.sub(r'[^a-z0-9]+', ' ', t).strip()}", emp or slug, p, niv, pais or "", int(esp or 0), int(eleg or 0), mod, idi or "",
                    fecha(pub, act, prim), int(ok), M.anos(desc) if ok else None, s and s[0], s and s[1],
                    ",".join(map(str, M.skills(desc, f'{slug} {emp or str()}'))) if ok else None))
    return leidas, out

def leer(con, todo):
    v = con.execute("SELECT v FROM meta WHERE k='version'").fetchone()
    if not todo and (not v or v[0] != str(M.VERSION)):
        print("Reglas nuevas o primera vez: leo todas las ofertas", flush=True); todo = True
    ori = sqlite3.connect(f"file:{ORIGEN.as_posix()}?mode=ro", uri=True)
    tope = ori.execute("SELECT max(rowid) FROM ofertas").fetchone()[0] or 0
    ori.close()
    ult = con.execute("SELECT v FROM meta WHERE k='ultima_fila'").fetchone()
    desde = 1 if todo or not ult else int(ult[0]) + 1
    dia, cambio = cambio_bce(con)
    if desde > tope:
        print("No hay ofertas nuevas", flush=True); con.commit(); return
    trozos = [(i, min(i + TROZO, tope + 1)) for i in range(desde, tope + 1, TROZO)]
    t0 = time.time(); leidas = guardadas = 0
    # todo en una sola transaccion: si se corta a mitad, queda lo que habia
    if todo: con.execute("DELETE FROM o")
    with Pool(min(PROCESOS, len(trozos)), _iniciar, (cambio,)) as pool:
        for k, (n, filas) in enumerate(pool.imap_unordered(_trozo, trozos), 1):
            con.executemany("INSERT OR REPLACE INTO o VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", filas)
            leidas += n; guardadas += len(filas)
            if k % 25 == 0 or k == len(trozos):
                print(f"  {k}/{len(trozos)} tramos, {leidas} leidas, {guardadas} en puestos conocidos, {time.time()-t0:.0f} s", flush=True)
    for k, val in (("ultima_fila", tope), ("version", M.VERSION)):
        con.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, str(val)))
    if todo: con.execute("INSERT OR REPLACE INTO meta VALUES('leidas',?)", (str(leidas),))
    else:
        con.execute("UPDATE meta SET v=CAST(v AS INTEGER)+? WHERE k='leidas'", (leidas,))
    con.commit()

# ------------------------------------------------------------------ INFORME
EUROPA = set("España|Alemania|Francia|Países Bajos|Suecia|Italia|Polonia|Bélgica|Suiza|Austria|Grecia|Portugal|Irlanda|Dinamarca|Finlandia|Rumanía|Noruega|Reino Unido|Europa|Chequia|República Checa|Hungría|Bulgaria|Croacia|Eslovaquia|Eslovenia|Estonia|Letonia|Lituania|Luxemburgo|Malta|Chipre|Islandia".split("|"))
ZONAS = [("todo", "Todo el mundo"), ("es", "España"), ("eleg", "Se puede pedir desde España"), ("eu", "Europa"), ("us", "Estados Unidos")]
NIVELES = [("todos", "Todos los niveles"), ("ini", "Junior y medio"), ("alto", "Senior o más")]
_INI, _ALTO = {"junior", "medio"}, {"senior", "lead", "manager", "director"}
MODAL = [("presencial", "Presencial"), ("hibrido", "Híbrido"), ("remoto", "Remoto"), ("desconocido", "Sin determinar")]
LENG = {"es": "Español", "en": "Inglés", "de": "Alemán", "fr": "Francés", "it": "Italiano", "pt": "Portugués", "ca": "Catalán", "nl": "Neerlandés", "ru": "Ruso", "zh": "Chino", "ar": "Árabe", "pl": "Polaco"}

def cuartiles(v):
    return [round(x) for x in statistics.quantiles(v, n=4)] if len(v) > 1 else None

class Celda:
    __slots__ = ("n", "txt", "sk", "mod", "leng", "anos", "sal", "emp", "pais")
    def __init__(s):
        s.n = s.txt = 0; s.sk, s.mod, s.leng, s.emp, s.pais = Counter(), Counter(), Counter(), set(), Counter(); s.anos, s.sal = [], []

def informe(con):
    total_filas = con.execute("SELECT count(*) FROM o").fetchone()[0]
    celdas = defaultdict(Celda)
    vistas, por_emp, por_emp_s = set(), Counter(), Counter()
    # Una oferta repetida en 40 ciudades cuenta una vez por zona. Primero las que tienen texto.
    for (cl, emp, p, niv, paises, esp, eleg, mod, idi, txt, an, a, b, sk) in con.execute(
            "SELECT clave,empresa,puesto,nivel,paises,espana,elegible,modalidad,idiomas,texto,anos,smin,smax,skills FROM o ORDER BY texto DESC, smin IS NULL, fila DESC"):
        ps = [x.strip() for x in paises.split(",") if x.strip()]
        zonas = ["todo"] + (["es"] if esp else []) + (["eleg"] if eleg else []) + (["eu"] if EUROPA & set(ps) else []) + (["us"] if "Estados Unidos" in ps else [])
        nivs = ["todos"] + (["ini"] if niv in _INI else ["alto"] if niv in _ALTO else [])
        ids = [int(x) for x in sk.split(",")] if sk else []
        m = "remoto" if (mod or "").startswith("remoto") else (mod or "desconocido")
        for z in zonas:
            k = (cl, z)
            if k in vistas: continue
            vistas.add(k)
            usa = 0
            if txt:
                por_emp[emp, p, z] += 1
                usa = por_emp[emp, p, z] <= TOPE_EMPRESA
            usa_s = False
            if a:
                por_emp_s[emp, p, z] += 1
                usa_s = por_emp_s[emp, p, z] <= TOPE_EMPRESA
            for nv in nivs:
                for pp in (p, "*"):
                    c = celdas[pp, z, nv]
                    c.n += 1; c.emp.add(emp); c.mod[m] += 1
                    if len(ps) == 1: c.pais[ps[0]] += 1
                    if usa_s: c.sal.append((a + b) / 2)
                    if usa:
                        c.txt += 1; c.sk.update(ids); c.leng.update(x for x in idi.split(",") if x)
                        if an is not None: c.anos.append(an)
    unicas = celdas["*", "todo", "todos"].n
    datos = {}
    for (p, z, nv), c in celdas.items():
        d = dict(n=c.n, t=c.txt, e=len(c.emp), m=[c.mod[k] for k, _ in MODAL])
        if c.txt >= MIN_CELDA:
            base = celdas["*", z, nv]
            top = [(i, n) for i, n in c.sk.items() if n >= 3 and n / c.txt >= .01]
            top.sort(key=lambda x: -x[1])
            # [skill, % de ofertas, veces mas que en el resto de puestos]
            d["s"] = [[i, round(100 * n / c.txt, 1), round((n / c.txt) / (base.sk[i] / base.txt), 1)] for i, n in top[:90]]
            d["l"] = [[LENG.get(k, k), round(100 * n / c.txt, 1)] for k, n in c.leng.most_common(6) if n / c.txt >= .01]
            if len(c.anos) >= MIN_CELDA:
                d["a"] = [round(100 * sum(1 for x in c.anos if lo <= x <= hi) / len(c.anos)) for lo, hi in ((0, 1), (2, 3), (4, 5), (6, 9), (10, 99))] + [len(c.anos)]
        if len(c.sal) >= MIN_SUELDOS: d["eur"] = cuartiles(c.sal) + [len(c.sal)]
        elif c.sal: d["eurn"] = len(c.sal)
        if z == "todo" and nv == "todos": d["p"] = c.pais.most_common(6)
        datos[f"{p}|{z}|{nv}"] = d
    hoy = datetime.date.today().isoformat()
    for p, *_ in M.PUESTOS:
        c = celdas.get((p, "todo", "todos"))
        if c: con.execute("INSERT OR REPLACE INTO historico VALUES(?,?,?,?,?)", (hoy, p, c.n, c.txt, json.dumps({M.SKILLS[i]: n for i, n in c.sk.most_common(60)}, ensure_ascii=False)))
    con.commit()
    hist = defaultdict(list)
    for dia, p, n in con.execute("SELECT dia,puesto,ofertas FROM historico ORDER BY dia"): hist[p].append([dia, n])
    meta = dict(con.execute("SELECT k,v FROM meta"))
    pack = dict(
        generado=datetime.date.today().strftime("%d/%m/%Y"), cambio=json.loads(meta["cambio"])[0], leidas=int(meta.get("leidas", 0)),
        filas=total_filas, unicas=unicas, texto=celdas["*", "todo", "todos"].txt, empresas=len(celdas["*", "todo", "todos"].emp),
        puestos=M.PUESTOS, skills=M.SKILLS, grupo=[M.GRUPOS.index(M.GRUPO[i]) for i in range(len(M.SKILLS))], grupos=M.GRUPOS,
        zonas=ZONAS, niveles=NIVELES, modal=[n for _, n in MODAL], min=MIN_CELDA, minsal=MIN_SUELDOS, datos=datos, hist=hist)
    crudo = json.dumps(pack, ensure_ascii=False, separators=(",", ":"))
    crudo = re.sub(r"[\u2014\u2015]", "-", crudo).replace("</", "<\\/")
    plantilla = (RAIZ / "mercado_plantilla.html").read_text(encoding="utf-8")
    SALIDA.mkdir(exist_ok=True)
    (SALIDA / "mercado.json").write_text(crudo, encoding="utf-8")
    (SALIDA / "mercado.html").write_text(plantilla.replace("__DATOS__", crudo), encoding="utf-8")
    print(f"Informe: {unicas} ofertas distintas ({celdas['*','todo','todos'].txt} con texto) -> {SALIDA/'mercado.html'}", flush=True)

def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "nuevas"
    if modo not in ("nuevas", "todo", "informe"): print(__doc__); sys.exit(1)
    DESTINO.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DESTINO); con.executescript(ESQUEMA)
    t = time.time()
    if modo != "informe": leer(con, modo == "todo")
    informe(con)
    print(f"Total {time.time()-t:.0f} s", flush=True)

if __name__ == "__main__":
    main()
