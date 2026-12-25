"""Descubre slugs de empresas con el indice de Common Crawl. Una peticion a la vez."""
import re, time, sys, json, httpx
from db import conectar

UA = "Mozilla/5.0 (compatible; barredor-empleo/1.0)"
# (proveedor, patron CDX, regex para extraer el slug de la URL)
PATRONES = [
 ("greenhouse","boards.greenhouse.io/*", r"^https?://boards\.greenhouse\.io/(?:embed/job_board\?for=)?([a-z0-9][a-z0-9_-]*)"),
 ("greenhouse","job-boards.greenhouse.io/*", r"^https?://job-boards\.greenhouse\.io/([a-z0-9][a-z0-9_-]*)"),
 ("lever","jobs.lever.co/*", r"^https?://jobs\.lever\.co/([A-Za-z0-9][A-Za-z0-9_.-]*)"),
 ("ashby","jobs.ashbyhq.com/*", r"^https?://jobs\.ashbyhq\.com/([A-Za-z0-9][A-Za-z0-9_.%-]*)"),
 ("workable","apply.workable.com/*", r"^https?://apply\.workable\.com/([a-z0-9][a-z0-9_-]*)"),
 ("smartrecruiters","jobs.smartrecruiters.com/*", r"^https?://jobs\.smartrecruiters\.com/([A-Za-z0-9][A-Za-z0-9_-]*)"),
 ("smartrecruiters","careers.smartrecruiters.com/*", r"^https?://careers\.smartrecruiters\.com/([A-Za-z0-9][A-Za-z0-9_-]*)"),
 ("recruitee","*.recruitee.com", r"^https?://([a-z0-9][a-z0-9-]*)\.recruitee\.com"),
 ("personio","*.jobs.personio.de", r"^https?://([a-z0-9][a-z0-9-]*)\.jobs\.personio\.de"),
 ("personio","*.jobs.personio.com", r"^https?://([a-z0-9][a-z0-9-]*)\.jobs\.personio\.com"),
 ("teamtailor","*.teamtailor.com", r"^https?://([a-z0-9][a-z0-9-]*)\.teamtailor\.com"),
]
EXCLUIR = {"www","api","app","embed","jobs","careers","support","help","blog","assets","static","cdn","docs","mail","status","developers","partners","apply","career","login","auth","admin","career-pages","about","test","demo","staging","recruitee","teamtailor","lever","greenhouse","workable","personio","ashby","smartrecruiters","sitemap.xml","robots.txt","favicon.ico","oauth","sso","companies","company","search","pages","jobs-widget"}

def crawls(cli, n):
    r = cli.get("https://index.commoncrawl.org/collinfo.json"); r.raise_for_status()
    return [c["id"] for c in r.json()][:n]

def pedir(cli, url, params):
    for i in range(8):
        try:
            r = cli.get(url, params=params)
            if r.status_code == 200: return r.text
            if r.status_code == 404: return ""   # pagina fuera de rango
        except httpx.HTTPError as e:
            pass
        time.sleep(5 * (i + 1))
    return None

def main(n_crawls=3, max_paginas=80):
    con = conectar()
    cli = httpx.Client(headers={"User-Agent": UA}, timeout=120)
    ids = crawls(cli, n_crawls)
    print("crawls:", ids, flush=True)
    for crawl in ids:
        for prov, patron, rx in PATRONES:
            rx = re.compile(rx)
            nuevos = 0
            base = f"https://index.commoncrawl.org/{crawl}-index"
            # numero de paginas
            txt = pedir(cli, base, {"url": patron, "output": "json", "showNumPages": "true"})
            try: npag = json.loads(txt)["pages"] if txt else max_paginas
            except Exception: npag = max_paginas
            npag = min(npag, max_paginas)
            for p in range(npag):
                if con.execute("SELECT 1 FROM cc_paginas WHERE crawl=? AND patron=? AND pagina=?", (crawl, patron, p)).fetchone():
                    continue
                time.sleep(1.5)
                txt = pedir(cli, base, {"url": patron, "output": "json", "fl": "url", "page": p})
                if txt is None:
                    print(f"  {crawl} {patron} pag {p}: fallo, sigo", flush=True); continue
                slugs = set()
                for ln in txt.splitlines():
                    try: u = json.loads(ln)["url"]
                    except Exception: continue
                    m = rx.match(u)
                    if m:
                        s = m.group(1)
                        if s.lower() not in EXCLUIR: slugs.add(s)
                for s in slugs:
                    cur = con.execute("INSERT OR IGNORE INTO empresas(proveedor,slug,origen) VALUES(?,?,?)", (prov, s, f"commoncrawl:{crawl}"))
                    nuevos += cur.rowcount
                con.execute("INSERT OR REPLACE INTO cc_paginas VALUES(?,?,?,?)", (crawl, patron, p, len(slugs)))
                con.commit()
                if not txt.strip(): break
            print(f"{crawl} {patron}: +{nuevos} nuevos ({npag} paginas)", flush=True)
    print("total empresas:", con.execute("SELECT proveedor,count(*) FROM empresas GROUP BY 1").fetchall())

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
