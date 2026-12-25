"""Un lector por proveedor. Cada uno devuelve ofertas normalizadas."""
import json, re, xml.etree.ElementTree as ET
from textos import limpiar_html

def _o(prov, slug, oid, **kw):
    d = dict(id=f"{prov}:{slug}:{oid}", titulo="", ubicacion="", departamento="", url="", descripcion="",
             salario="", publicada="", actualizada="", remoto_flag=None, modo_fuente="", paises_fuente="")
    d.update(kw)
    return d

def _join(xs, sep=" | "):
    out = []
    for x in xs:
        if x and x not in out: out.append(x)
    return sep.join(out)

# ---------- Greenhouse ----------
def greenhouse(slug, data):
    out = []
    nombre = ""
    for j in data.get("jobs", []):
        nombre = nombre or j.get("company_name", "")
        meta = [str(m.get("value")) for m in (j.get("metadata") or []) if m and re.search(r"(?i)location type|workplace|remote|work type|modalidad", str(m.get("name")))
                and m.get("value")]
        offs = [o.get("name", "") for o in (j.get("offices") or [])]
        loc = _join([(j.get("location") or {}).get("name", "")] + offs)
        deps = [d.get("name", "") for d in (j.get("departments") or [])]
        out.append(_o("greenhouse", slug, j["id"], titulo=j.get("title", ""), ubicacion=loc,
                      departamento=_join(deps, " / "), url=j.get("absolute_url", ""),
                      descripcion=limpiar_html(j.get("content")), publicada=j.get("first_published") or "",
                      actualizada=j.get("updated_at") or "", modo_fuente=_join(meta)))
    return nombre, out

# ---------- Lever ----------
def lever(slug, data):
    out = []
    if not isinstance(data, list): return "", out
    for j in data:
        c = j.get("categories") or {}
        locs = [c.get("location")] + list(c.get("allLocations") or [])
        desc = (j.get("descriptionPlain") or "") + "\n" + "\n".join(
            (l.get("text", "") + "\n" + limpiar_html(l.get("content"))) for l in (j.get("lists") or [])) + "\n" + (j.get("additionalPlain") or "")
        sal = j.get("salaryRange") or {}
        s = ""
        if sal.get("min"): s = f"{sal.get('min')} - {sal.get('max')} {sal.get('currency','')} {sal.get('interval','')}".strip()
        ts = j.get("createdAt")
        import datetime
        pub = datetime.datetime.fromtimestamp(ts/1000, datetime.timezone.utc).strftime("%Y-%m-%d") if ts else ""
        out.append(_o("lever", slug, j["id"], titulo=j.get("text", ""), ubicacion=_join(locs),
                      departamento=_join([c.get("department"), c.get("team")], " / "), url=j.get("hostedUrl", ""),
                      descripcion=desc.strip()[:5000], salario=s, publicada=pub,
                      modo_fuente=j.get("workplaceType") or "", paises_fuente=j.get("country") or ""))
    return "", out

# ---------- Ashby ----------
def ashby(slug, data):
    out = []
    for j in data.get("jobs", []):
        if j.get("isListed") is False: continue
        locs = [j.get("location")] + [s.get("location") for s in (j.get("secondaryLocations") or [])]
        addr = (j.get("address") or {}).get("postalAddress") or {}
        paises = [addr.get("addressCountry")] + [((s.get("address") or {}).get("postalAddress") or {}).get("addressCountry") for s in (j.get("secondaryLocations") or [])]
        comp = (j.get("compensation") or {}).get("compensationTierSummary") or ""
        desc = j.get("descriptionPlain") or limpiar_html(j.get("descriptionHtml"), 10**6)
        out.append(_o("ashby", slug, j["id"], titulo=(j.get("title") or "").strip(), ubicacion=_join(locs),
                      departamento=_join([j.get("department"), j.get("team")], " / "), url=j.get("jobUrl", ""),
                      descripcion=desc[:5000], salario=comp, publicada=j.get("publishedAt") or "",
                      remoto_flag=(1 if j.get("isRemote") else 0) if j.get("isRemote") is not None else None,
                      modo_fuente=j.get("workplaceType") or "", paises_fuente=_join(paises)))
    return "", out

# ---------- Workable ----------
def workable(slug, data):
    out = []
    nombre = data.get("name", "")
    for j in data.get("jobs", []):
        locs = j.get("locations") or []
        ub = _join([_join([l.get("city"), l.get("region"), l.get("country")], ", ") for l in locs]) or _join([j.get("city"), j.get("state"), j.get("country")], ", ")
        out.append(_o("workable", slug, j.get("shortcode") or j.get("id"), titulo=j.get("title", ""), ubicacion=ub,
                      departamento=j.get("department") or "", url=j.get("url") or j.get("shortlink") or "",
                      descripcion=limpiar_html(j.get("description")), publicada=j.get("published_on") or j.get("created_at") or "",
                      remoto_flag=1 if j.get("telecommuting") else 0, modo_fuente="remote" if j.get("telecommuting") else "",
                      paises_fuente=_join([l.get("countryCode") for l in locs])))
    return nombre, out

# ---------- Recruitee ----------
def recruitee(slug, data):
    out = []
    nombre = ""
    for j in data.get("offers", []):
        if j.get("status") not in (None, "published"): continue
        nombre = nombre or j.get("company_name", "")
        locs = [l.get("name") + ", " + (l.get("country") or "") for l in (j.get("locations") or []) if l.get("name")]
        ub = _join(locs) or j.get("location", "")
        modo = "remote" if j.get("remote") else ("hybrid" if j.get("hybrid") else ("on_site" if j.get("on_site") else ""))
        sal = j.get("salary") or {}
        s = f"{sal.get('min')} - {sal.get('max')} {sal.get('currency','')} {sal.get('period','')}" if sal.get("min") else ""
        out.append(_o("recruitee", slug, j["id"], titulo=j.get("title", ""), ubicacion=ub, departamento=j.get("department") or "",
                      url=j.get("careers_url", ""), descripcion=limpiar_html((j.get("description") or "") + "\n" + (j.get("requirements") or "")),
                      salario=s, publicada=j.get("published_at") or j.get("created_at") or "", actualizada=j.get("updated_at") or "",
                      remoto_flag=1 if j.get("remote") else 0, modo_fuente=modo, paises_fuente=j.get("country_code") or ""))
    return nombre, out

# ---------- SmartRecruiters (la lista no trae descripcion) ----------
def smartrecruiters(slug, items):
    out = []
    nombre = ""
    for j in items:
        nombre = nombre or (j.get("company") or {}).get("name", "")
        l = j.get("location") or {}
        modo = "remote" if l.get("remote") else ("hybrid" if l.get("hybrid") else "")
        ub = l.get("fullLocation") or _join([l.get("city"), l.get("region"), l.get("country")], ", ")
        dep = _join([(j.get("department") or {}).get("label"), (j.get("function") or {}).get("label")], " / ")
        out.append(_o("smartrecruiters", slug, j["id"], titulo=j.get("name", ""), ubicacion=ub, departamento=dep,
                      url=f"https://jobs.smartrecruiters.com/{slug}/{j['id']}", publicada=j.get("releasedDate") or "",
                      remoto_flag=1 if l.get("remote") else 0, modo_fuente=modo, paises_fuente=(l.get("country") or "").upper()))
    return nombre, out

def sr_detalle(o, det):
    secs = ((det.get("jobAd") or {}).get("sections") or {})
    txt = "\n".join(limpiar_html(s.get("text"), 3000) for s in secs.values() if isinstance(s, dict))
    o["descripcion"] = txt[:5000]
    if det.get("postingUrl"): o["url"] = det["postingUrl"]

# ---------- Personio (XML) ----------
def personio(slug, texto):
    out = []
    root = ET.fromstring(texto)
    nombre = ""
    for p in root.findall("position"):
        g = lambda t: (p.findtext(t) or "").strip()
        nombre = nombre or g("subcompany")
        descs = []
        for jd in p.findall("jobDescriptions/jobDescription"):
            descs.append((jd.findtext("name") or "") + "\n" + limpiar_html(jd.findtext("value")))
        pid = g("id")
        out.append(_o("personio", slug, pid, titulo=g("name"), ubicacion=g("office"), departamento=g("department"),
                      url=f"https://{slug}.jobs.personio.de/job/{pid}", descripcion="\n".join(descs)[:5000],
                      publicada=g("createdAt")[:10]))
    return nombre, out

# ---------- Teamtailor (RSS) ----------
_TT = "{https://teamtailor.com/locations}"
def teamtailor(slug, texto):
    out = []
    root = ET.fromstring(texto)
    nombre = (root.findtext("channel/title") or "").strip()
    for it in root.iter("item"):
        locs, paises = [], []
        for l in it.iter(_TT + "location"):
            ciudad = (l.findtext(_TT + "city") or "").strip(); pais = (l.findtext(_TT + "country") or "").strip()
            locs.append(_join([ciudad, pais], ", ")); paises.append(pais)
        guid = (it.findtext("guid") or it.findtext("link") or "").strip()
        rem = (it.findtext("remoteStatus") or "").strip()
        out.append(_o("teamtailor", slug, guid.rstrip("/").split("/")[-1], titulo=(it.findtext("title") or "").strip(),
                      ubicacion=_join(locs), departamento=_join([it.findtext(_TT + "department"), it.findtext(_TT + "role")], " / "),
                      url=(it.findtext("link") or "").strip(), descripcion=limpiar_html(it.findtext("description")),
                      publicada=(it.findtext("pubDate") or "").strip(), modo_fuente=rem, remoto_flag=(1 if rem in ("fully", "remote") else None)))
    return nombre, out
