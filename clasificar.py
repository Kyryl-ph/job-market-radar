"""Clasificacion por reglas: pais, ciudad, modalidad, familia, nivel, idiomas, elegibilidad y empresa tecnologica."""
import re, sqlite3, time
from db import conectar
from geo import *
import clasif_texto as CT

def R(p): return re.compile(p, re.I)

# ---- Senales de modalidad en el texto
RX_REM_FUERTE = R(r"(100\s?%\s*(remote|remoto|teletrabajo|a distancia)|fully[- ]remote|completely remote|entirely remote|remote[- ]first|remote[- ]only|this (is a |role is |position is |is a )?(fully |100% )?remote (position|role|job|opportunity)|(role|position|job) is (fully |100% )?remote|trabajo (100\s?%\s*)?(en )?remoto|teletrabajo (completo|total|100)|puesto remoto|modalidad remota|posicion remota|100\s?%\s*remot[oa]|remote within|remote (from|in) )")
RX_HIBRIDO = R(r"(\bhybrid\b|\bh.brido\b|\bhibrido\b|\bhybride\b|\b[1-4]\s*(-\s*[1-4]\s*)?(days?|d.as|dias|tage|jours)\b[^.\n]{0,30}\b(in|at|from|en|de|im|au)\b[^.\n]{0,12}\b(the |our |la |el |nuestra )?(office|oficina|onsite|on-site|b.ro|bureau)|(dias|d.as)\s*(a la semana\s*)?(en|de) (la )?(oficina|presencial)|modelo mixto|presencial y remoto|office and remote|teletrabajo parcial|flexible (working|work) (model|arrangement))")
RX_PRESENCIAL = R(r"(\bon[- ]?site\b|\bonsite\b|in[- ]office\b|\bpresencial\b|in[- ]person\b|\bvor ort\b|sur site|\bpr.sentiel|office[- ]based|\bon site\b|work from (our|the) office|desde la oficina|100\s?%\s*presencial)")

RX_REMOTO_TIT = re.compile(r"(?<![a-z0-9])(remote|remoto|remota|remotely|teletrabajo|telecommut\w*|home ?office|wfh|work from home|work from anywhere|fully remote|trabajo en remoto|teleworking|telework)(?![a-z0-9])")
REM_MODO = R(r"^(remote|fully|remoto|home ?office|telework|wfh|from home|remote ?\w*|fully ?remote|anywhere|remote-first|remote first)$")

def modo_fuente_norm(m):
    m = sin_acentos(m)
    if not m: return None
    if re.search(r"hybrid|hibrido|mixed|flex", m): return "hibrido"
    if re.search(r"remote|remoto|fully|anywhere|home|telework|wfh|distributed", m): return "remoto"
    if re.search(r"on[- ]?site|presencial|in[- ]office|in person|office|none|on_site|workplace", m): return "presencial"
    return None

# ---- Alcance de un trabajo remoto
CONTEXTO_ALCANCE = r"(remote|remoto|work|working|based|located|reside\w*|resident\w*|living|live|hiring|hire|candidates?|applicants?|eligible|authorized|authorised|open to|available|time ?zones?|only|must|desde|ubicad\w+|vivir|residir|residente\w*|contrat\w+|within|across|in the|timezone)"

def alcance_texto(txt):
    """Busca restricciones geograficas en el texto (descripcion o titulo). Devuelve (clase, evidencia) o (None, '')."""
    norm = quitar_noeu(sin_acentos(txt))
    ev = []
    # 1) Espana explicita junto a palabras de contexto
    rx_es = re.compile(r"(" + CONTEXTO_ALCANCE + r"[^.\n]{0,70}\b(spain|espana)\b|\b(spain|espana)\b[^.\n]{0,45}" + CONTEXTO_ALCANCE + r"|remoto\s+(desde|en)\s+espana|desde (cualquier (punto|lugar|parte) de )?espana|residir en espana|residentes en espana)")
    m = rx_es.search(norm)
    espana = bool(m)
    if m: ev.append("texto:" + m.group(0)[:60])
    # 2) Europa
    rx_eu = re.compile(r"(" + CONTEXTO_ALCANCE + r"[^.\n]{0,70}\b(europe|european|emea|eu|eea|cet|cest|european union|european time ?zones?|eu time ?zones?|gmt\+1|utc\+1|union europea|europa)\b|\b(europe|european|emea|eu|eea|cet|european union|union europea|europa)\b[^.\n]{0,40}" + CONTEXTO_ALCANCE + r")")
    m2 = rx_eu.search(norm)
    europa = bool(m2)
    if m2 and not m: ev.append("texto:" + m2.group(0)[:60])
    # 3) Global
    rx_gl = re.compile(r"((remote|remotely|work|working|hire|hiring|candidates?|apply|team)[^.\n]{0,50}(anywhere in the world|anywhere on earth|worldwide|from anywhere|any country|around the (world|globe))|(anywhere in the world|worldwide|around the (world|globe))[^.\n]{0,40}(remote|work|candidates?|apply|hire|hiring)|globally distributed|desde cualquier lugar del mundo|cualquier parte del mundo)")
    m3 = rx_gl.search(norm)
    glob = bool(m3)
    # 4) Restricciones a otros paises
    rx_otro = re.compile(r"(must (be )?(located|based|resid\w+|living)[^.\n]{0,50}|(be )?(authorized|authorised|eligible|legally entitled) to work (in|within)[^.\n]{0,40}|(based|located|residing|resident|living|reside)\s+(in|within|across)\s+(the\s+)?|open to candidates (in|from|located in)[^.\n]{0,20}|(only|must) (hiring|hire|accepting|accept|considering)[^.\n]{0,30}|us[- ]based|u\.s\.[- ]based|(in|within|from|across) the (us|u\.s\.|united states)\b|\b(est|pst|cst|mst|pacific|eastern|central) (time|hours|business hours|zone)|us time ?zones?|north america(n)? time ?zones?|latam time ?zones?)([^.\n]{0,60})")
    otros = set()
    for mm in rx_otro.finditer(norm):
        frag = mm.group(0)
        for c in RX_PAIS.findall(frag): otros.add(PAISES[c])
        if re.search(r"\b(us|u\.s\.|usa)\b|united states|(est|pst|cst|mst|pacific|eastern) ", frag): otros.add("US")
        if re.search(r"latam|latin america", frag): otros.add("LATAM")
        if re.search(r"north america", frag): otros.add("NA")
        if re.search(r"\b(apac|asia)\b", frag): otros.add("APAC")
    if espana: return "remoto_espana", "; ".join(ev)
    if europa and not (otros - {"ES"} and not (otros & UE_EEE)): return "remoto_europa", "; ".join(ev)
    if otros:
        if otros & {"ES"}: return "remoto_espana", "restriccion lista incluye ES"
        if len(otros & UE_EEE) >= 3 or "EU" in otros: return "remoto_europa", "lista de paises europeos"
        return "remoto_otro_pais", "texto:restringido a " + ",".join(sorted(otros))
    if glob: return "remoto_global", "texto:anywhere"
    return None, ""

_RX_RELLENO = re.compile(r"(?<![a-z0-9])(remote|remoto|remota|remotely|teletrabajo|telecommut\w*|home ?office|wfh|work from home|work from anywhere|distributed|fully remote|global|globally|worldwide|anywhere|hq|headquarters|home|office|work|from|in|the|and|or|of|based|only|first|flexible|hybrid|virtual|international|open|any|location|locations|worldwide|e|de|en|a|mundial|nacional|todo|el|mundo)(?![a-z0-9])")
def lugar_especifico(norm):
    r = _RX_RELLENO.sub(" ", norm)
    r = re.sub(r"[^a-z ]", " ", r)
    r = re.sub(r"\s+", " ", r).strip()
    return r if len(r) >= 4 else ""

def lugar_concreto(norm):
    r = RX_PAIS.sub(" ", norm)
    r = RX_EUROPA.sub(" ", r)
    r = RX_REGION_OTRA.sub(" ", r)
    r = _RX_RELLENO.sub(" ", r)
    r = re.sub(r"[^a-z ]", " ", r)
    r = re.sub(r"\s+", " ", r).strip()
    return len(r) >= 3

def geo_ubicacion(ub, paises_fuente, titulo):
    """Interpreta la ubicacion estructurada. Devuelve dict."""
    raw = re.sub(r"port of spain", "Trinidad and Tobago", quitar_noeu(ub or ""), flags=re.I)
    norm = sin_acentos(raw)
    es, ciudad, valencia = esp_marcas(norm, raw)
    cods = paises_en_total(norm, raw)
    europa = bool(RX_EUROPA.search(norm)) or bool(re.search(r"(?<![A-Za-z])(EU|EMEA|EEA)(?![A-Za-z])", raw))
    glob = bool(RX_GLOBAL.search(norm))
    # pais de la fuente estructurada: solo si la ubicacion no dice nada util
    if not cods and not es and not europa and not glob:
        for tok in re.split(r"[,|;]", paises_fuente or ""):
            tok = tok.strip()
            if not tok: continue
            if len(tok) == 2 and tok.upper() in NOMBRE_PAIS: cods.add(tok.upper())
            else:
                cc = PAISES.get(sin_acentos(tok))
                if cc: cods.add(cc)
    if es: cods.add("ES")
    otra_reg = bool(RX_REGION_OTRA.search(norm))
    remoto = bool(RX_REMOTO.search(norm)) or glob
    return dict(es=es, ciudad=ciudad, valencia=valencia, cods=cods, europa=europa, glob=glob, otra_reg=otra_reg, remoto=remoto, norm=norm)

def clasificar_geo_modalidad(o):
    ub, tit, desc = o["ubicacion"] or "", o["titulo"] or "", o["descripcion"] or ""
    g = geo_ubicacion(ub, o["paises_fuente"], tit)
    tn = sin_acentos(tit)
    dn = sin_acentos(desc)
    ev = []
    # --- 1. modalidad de trabajo (presencial / hibrido / remoto)
    mf = modo_fuente_norm(o["modo_fuente"])
    if o["proveedor"] == "teamtailor":
        mf = {"fully": "remoto", "hybrid": "hibrido", "none": "presencial"}.get((o["modo_fuente"] or "").strip().lower(), None) or modo_fuente_norm(o["modo_fuente"])
    remoto_fuente = (o["remoto_flag"] == 1)
    senal_rem_ub = g["remoto"]
    titulo_rem = bool(RX_REMOTO_TIT.search(tn)) and not re.search(r"remote (control|sensing|monitoring|access|desktop|work (support|tools))|remote (sales|support) (center|team)", tn)
    titulo_hib = bool(RX_HIBRIDO.search(tn)) or bool(RX_HIBRIDO.search(g["norm"]))
    modo = None
    if mf == "hibrido": modo, _e = "hibrido", "fuente:hibrido"
    elif mf == "remoto" or remoto_fuente: modo, _e = "remoto", "fuente:remoto"
    elif mf == "presencial" and not senal_rem_ub: modo, _e = "presencial", "fuente:presencial"
    else: _e = ""
    if modo is None:
        if titulo_hib: modo, _e = "hibrido", "titulo:hibrido"
        elif senal_rem_ub or titulo_rem: modo, _e = "remoto", "ubicacion/titulo:remoto"
    if modo is None:
        rf = RX_REM_FUERTE.search(desc)
        hib = RX_HIBRIDO.search(desc)
        pres = RX_PRESENCIAL.search(desc)
        if rf and not (hib and hib.start() < rf.start() - 0 and False): modo, _e = "remoto", "descripcion:" + rf.group(0)[:40]
        elif hib: modo, _e = "hibrido", "descripcion:" + hib.group(0)[:40]
        elif pres: modo, _e = "presencial", "descripcion:" + pres.group(0)[:40]
    # lo que dice el titulo manda sobre la marca del proveedor
    if re.search(r"100\s*%\s*remot|fully remote|full remote|totalmente remot|remote only|solo remoto", tn): modo, _e = "remoto", "titulo:remoto explicito"
    elif RX_HIBRIDO.search(tn) or re.search(r"presencial|on-?site|semipresencial", tn): 
        modo, _e = ("hibrido", "titulo:hibrido") if (RX_HIBRIDO.search(tn) or "semipresencial" in tn) else ("presencial", "titulo:presencial")
    # hibrido confirmado por el texto si la fuente decia remoto pero la ubicacion/titulo dice hibrido
    if modo == "remoto" and mf != "remoto" and not remoto_fuente and titulo_hib:
        modo = "hibrido"
    ev.append(_e)
    es_remoto = (modo == "remoto")
    # --- 2. pais
    cods = g["cods"]
    # --- 3. clase final
    ciudad = g["ciudad"] or ""
    if es_remoto:
        # alcance: ubicacion primero
        clase, e2 = None, ""
        otros = cods - {"ES"}
        # titulo con pais/region entre parentesis
        tg = geo_ubicacion(tit, "", "") if (not cods and not g["europa"] and not g["glob"]) else None
        if tg and (tg["cods"] or tg["europa"] or tg["glob"]):
            cods = cods | tg["cods"]; otros = cods - {"ES"}
            g["europa"] = g["europa"] or tg["europa"]; g["glob"] = g["glob"] or tg["glob"]
            e2 = "titulo:alcance"
        if "ES" in cods:
            clase = "remoto_espana" if (not otros and not g["europa"]) else "remoto_europa"
            if clase == "remoto_europa" and not g["europa"] and len(otros) and not (otros <= EUROPA_ISO | {"US", "CA"}):
                pass
            if "US" in otros and not g["europa"] and len(otros) == 1 and len(cods) == 2:
                clase = "remoto_europa"   # lista que incluye Espana
        elif g["europa"] and not (otros and not g["glob"] and (otros - EUROPA_ISO) and False):
            clase = "remoto_europa"
        elif g["glob"] and not otros:
            clase = "remoto_global"
        elif otros or g["otra_reg"]:
            clase = "remoto_otro_pais"; e2 = e2 or "ubicacion:" + ",".join(sorted(otros)) 
        elif lugar_especifico(g["norm"]):
            clase, e2 = "remoto_otro_pais", "ubicacion especifica: " + lugar_especifico(g["norm"])[:40]
        else:
            # remoto sin pais: mirar el texto
            clase, e2 = alcance_texto(desc[:5000])
            if clase is None:
                clase, e2 = "desconocido", "remoto sin alcance claro"
            else: e2 = e2
        # contradiccion: ubicacion global/europa pero el texto restringe a un pais concreto
        if clase in ("remoto_global",) and g["glob"]:
            c2, e3 = alcance_texto(desc[:5000])
            if c2 == "remoto_otro_pais": clase, e2 = c2, e3
        modalidad = clase
        ev.append(e2)
    elif modo == "hibrido": modalidad = "hibrido"
    elif modo == "presencial": modalidad = "presencial"
    else:
        # sin senales: solo region europea sin ciudad ni pais -> casi siempre remoto en Europa
        tgeo = geo_ubicacion(tit, "", "")
        if g["europa"] and not g["cods"] and not g["ciudad"] and not lugar_concreto(g["norm"]) and not tgeo["cods"] and not tgeo["otra_reg"]:
            modalidad = "remoto_europa"; ev.append("solo region europea, sin ciudad")
        # sin senales: ciudad concreta -> presencial por defecto
        elif g["ciudad"] or lugar_concreto(g["norm"]):
            modalidad = "presencial"; ev.append("por defecto: ubicacion concreta")
        else:
            modalidad = "desconocido"
    es_esp = g["es"]
    # elegibilidad
    if modalidad in ("presencial", "hibrido"): elegible = es_esp
    elif modalidad in ("remoto_espana", "remoto_europa", "remoto_global"): elegible = True
    elif modalidad == "desconocido": elegible = es_esp
    else: elegible = False
    # pais para mostrar
    if es_esp: pais = "España"
    elif modalidad == "remoto_europa": pais = "Europa"
    elif modalidad == "remoto_global": pais = "Global"
    elif cods:
        pais = NOMBRE_PAIS.get(sorted(cods)[0], sorted(cods)[0])
        if len(cods) > 1: pais = ", ".join(NOMBRE_PAIS.get(c, c) for c in sorted(cods)[:3])
    elif g["europa"]: pais = "Europa"
    else: pais = ""
    # Valencia
    val = g["valencia"]
    return dict(pais=pais, ciudad=ciudad, es_espana=int(bool(es_esp)), es_valencia=int(bool(val)), modalidad=modalidad,
                elegible=int(bool(elegible)), evidencia="; ".join(x for x in ev if x)[:200])

def clasificar_oferta(o):
    r = clasificar_geo_modalidad(o)
    r["familia"] = CT.familia(o["titulo"], o["departamento"], o["descripcion"])
    r["nivel"] = CT.nivel(o["titulo"], o["descripcion"])
    r["idiomas"] = CT.idiomas(o["titulo"], o["descripcion"])
    return r

def marcar_tecnologicas(con):
    con.execute("UPDATE empresas SET es_tecnologica=0")
    filas = con.execute("""SELECT proveedor, slug,
        SUM(activa) n,
        SUM(CASE WHEN activa=1 AND familia IN ('software','datos','infra','producto','preventa') THEN 1 ELSE 0 END) tec
        FROM ofertas GROUP BY proveedor, slug""").fetchall()
    for prov, slug, n, tec in filas:
        n = n or 0; tec = tec or 0
        if n and ((tec >= 2 and tec / n >= 0.2) or (tec >= 1 and tec / n >= 0.5)):
            con.execute("UPDATE empresas SET es_tecnologica=1 WHERE proveedor=? AND slug=?", (prov, slug))
    # YC: tecnologica si tiene al menos una oferta
    con.execute("UPDATE empresas SET es_tecnologica=1 WHERE yc=1 AND n_ofertas>0")
    con.commit()

COLS = ["id","proveedor","titulo","ubicacion","departamento","descripcion","modo_fuente","paises_fuente","remoto_flag"]

def _clasificar_lote(filas):
    sal = []
    for row in filas:
        o = dict(zip(COLS, row))
        r = clasificar_oferta(o)
        sal.append((r["pais"], r["ciudad"], r["es_espana"], r["es_valencia"], r["modalidad"], r["elegible"], r["familia"], r["nivel"], r["idiomas"], r["evidencia"], o["id"]))
    return sal

def _lotes(cur, tam=2000):
    while True:
        filas = cur.fetchmany(tam)
        if not filas: return
        yield filas

def main(solo_nuevas=False, nucleos=None):
    """Clasifica las ofertas repartiendo el trabajo entre los nucleos del procesador.
    solo_nuevas=True: solo las que aun no tienen modalidad (las recien descargadas)."""
    import os
    from multiprocessing import Pool
    con = conectar()
    t0 = time.time()
    rd = sqlite3.connect(con.execute("PRAGMA database_list").fetchone()[2], check_same_thread=False)  # el Pool lee los lotes desde otro hilo
    donde = " WHERE modalidad IS NULL" if solo_nuevas else ""
    cur = rd.execute("SELECT " + ",".join(COLS) + " FROM ofertas" + donde)
    nucleos = nucleos or max(1, (os.cpu_count() or 2) - 1)
    n, pend = 0, []
    sql = "UPDATE ofertas SET pais=?,ciudad=?,es_espana=?,es_valencia=?,modalidad=?,elegible=?,familia=?,nivel=?,idiomas=?,evidencia=? WHERE id=?"
    with Pool(nucleos) as pool:
        for sal in pool.imap_unordered(_clasificar_lote, _lotes(cur), chunksize=1):
            pend.extend(sal); n += len(sal)
            if len(pend) >= 20000:
                con.executemany(sql, pend); con.commit(); pend = []
                print(f"  clasificadas {n}", flush=True)
    if pend:
        con.executemany(sql, pend); con.commit()
    marcar_tecnologicas(con)
    print(f"Clasificadas {n} ofertas en {time.time()-t0:.0f}s con {nucleos} nucleos")
    print("tecnologicas:", con.execute("SELECT count(*) FROM empresas WHERE es_tecnologica=1").fetchone())
