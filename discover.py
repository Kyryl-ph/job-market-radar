"""Descubrimiento de empresas: listas abiertas de GitHub (kalil0321/ats-scrapers), Y Combinator abierto y Common Crawl."""
import csv, io, json, pathlib, re, unicodedata, httpx
from db import conectar, RAIZ

FUENTES = RAIZ / "datos" / "fuentes"
GH = "https://raw.githubusercontent.com/kalil0321/ats-scrapers/main/ats-companies/{}.csv"
PROVS = ["greenhouse", "lever", "ashby", "workable", "smartrecruiters", "recruitee", "personio", "teamtailor"]
YC = "https://yc-oss.github.io/api/companies/all.json"

def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)

def descargar(url, destino):
    if destino.exists() and destino.stat().st_size > 1000: return destino.read_bytes()
    r = httpx.get(url, timeout=120, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    destino.write_bytes(r.content)
    return r.content

def desde_github(con):
    FUENTES.mkdir(parents=True, exist_ok=True)
    for p in PROVS:
        try: b = descargar(GH.format(p), FUENTES / f"{p}.csv")
        except Exception as e:
            print(f"  github {p}: FALLO {e}"); continue
        n = 0
        for r in csv.DictReader(io.StringIO(b.decode("utf-8"))):
            slug = (r.get("slug") or "").strip()
            if not slug: continue
            cur = con.execute("INSERT OR IGNORE INTO empresas(proveedor,slug,nombre,origen) VALUES(?,?,?,?)", (p, slug, r.get("name", ""), "github:kalil0321/ats-scrapers"))
            n += cur.rowcount
        con.commit()
        print(f"  github {p}: {n} nuevos", flush=True)

def desde_yc(con):
    """Marca como YC las empresas cuyo nombre normalizado coincide con una empresa de YC (señal de tecnologica)."""
    try: b = descargar(YC, FUENTES / "yc.json")
    except Exception as e:
        print("  YC: FALLO", e); return
    nombres = {norm(c["name"]) for c in json.loads(b) if c.get("name")}
    nombres.discard("")
    hechas = 0
    for prov, slug, nombre in con.execute("SELECT proveedor,slug,nombre FROM empresas").fetchall():
        if norm(slug) in nombres or (nombre and norm(nombre) in nombres):
            con.execute("UPDATE empresas SET yc=1 WHERE proveedor=? AND slug=?", (prov, slug)); hechas += 1
    con.commit()
    print(f"  YC: {len(nombres)} empresas en el directorio, {hechas} coinciden con empresas descubiertas")

def main(common_crawl=False):
    con = conectar()
    print("Descubriendo empresas...")
    desde_github(con)
    desde_yc(con)
    if common_crawl:
        import discover_cc; discover_cc.main()
    print(con.execute("SELECT proveedor,count(*) FROM empresas GROUP BY 1").fetchall())
