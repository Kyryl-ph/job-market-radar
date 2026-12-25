"""Genera informe/index.html (autocontenido) y informe/ofertas_elegibles.csv."""
import csv, json, re, datetime, email.utils, pathlib
from db import conectar, RAIZ
import clasif_texto as CT

import os
SAL = pathlib.Path(os.environ.get("BUSCADOR_INFORME", RAIZ / "informe"))

def limpio(s):
    """Sin rayas largas ni guion doble en nada visible."""
    s = (s or "").replace("\u2014", "-").replace("\u2015", "-").replace("\u2e3a", "-")
    return re.sub(r"-{2,}", "-", s)

def fecha_iso(*cands):
    for c in cands:
        if not c: continue
        c = str(c).strip()
        m = re.match(r"(\d{4}-\d{2}-\d{2})", c)
        if m: return m.group(1)
        try:
            return email.utils.parsedate_to_datetime(c).strftime("%Y-%m-%d")
        except Exception:
            pass
    return ""

NOM_MOD = {"presencial": "Presencial", "hibrido": "Híbrido", "remoto_espana": "Remoto desde España", "remoto_europa": "Remoto Europa",
           "remoto_global": "Remoto global", "remoto_otro_pais": "Remoto otro país", "desconocido": "Sin determinar"}
LENG = {"es": "español", "en": "inglés", "de": "alemán", "fr": "francés", "it": "italiano", "pt": "portugués", "ca": "catalán", "nl": "neerlandés", "ru": "ruso", "zh": "chino", "ar": "árabe", "pl": "polaco"}

def main():
    con = conectar()
    q = lambda s, *a: con.execute(s, a).fetchone()[0]
    stats = dict(
        empresas_descubiertas=q("SELECT count(*) FROM empresas"),
        empresas_validadas=q("SELECT count(*) FROM empresas WHERE validada=1"),
        empresas_tecnologicas=q("SELECT count(*) FROM empresas WHERE es_tecnologica=1 AND validada=1"),
        ofertas_totales=q("SELECT count(*) FROM ofertas WHERE activa=1"),
        ofertas_tec=q("SELECT count(*) FROM ofertas o JOIN empresas e USING(proveedor,slug) WHERE o.activa=1 AND e.es_tecnologica=1"),
    )
    cur = con.execute("""SELECT o.empresa, e.nombre, o.slug, o.titulo, o.familia, o.nivel, o.modalidad, o.pais, o.ciudad, o.es_valencia, o.es_espana,
        o.url, o.publicada, o.actualizada, o.primera_vez, o.idiomas, o.salario, o.ubicacion, o.proveedor, o.descripcion
        FROM ofertas o JOIN empresas e USING(proveedor,slug)
        WHERE o.activa=1 AND e.es_tecnologica=1 AND o.elegible=1""")
    filas = []
    for (emp, enom, slug, tit, fam, niv, mod, pais, ciu, val, esp, url, pub, act, prim, idi, sal, ub, prov, desc) in cur:
        nombre = limpio((emp or enom or slug).strip())
        filas.append(dict(e=nombre, t=limpio(tit), f=fam, n=niv, m=mod, p=pais or "", c=ciu or "", v=int(val or 0), s=int(esp or 0), u=url,
                          d=fecha_iso(pub, act, prim), i=idi or "", l=limpio(ub)[:90], sa=limpio(sal)[:40], pr=prov, k=int(CT.requiere_codigo(tit, fam, desc))))
    filas.sort(key=lambda r: (r["d"], r["e"]), reverse=True)
    stats["elegibles"] = len(filas)
    stats["en_valencia"] = sum(r["v"] for r in filas)
    stats["en_espana"] = sum(r["s"] for r in filas)
    stats["remotas"] = sum(1 for r in filas if r["m"].startswith("remoto"))
    stats["generado"] = datetime.date.today().strftime("%d/%m/%Y")
    # estadisticas globales de tecnologicas (no solo elegibles)
    stats["tec_espana"] = q("SELECT count(*) FROM ofertas o JOIN empresas e USING(proveedor,slug) WHERE o.activa=1 AND e.es_tecnologica=1 AND o.es_espana=1")
    stats["tec_valencia"] = q("SELECT count(*) FROM ofertas o JOIN empresas e USING(proveedor,slug) WHERE o.activa=1 AND e.es_tecnologica=1 AND o.es_valencia=1")
    SAL.mkdir(exist_ok=True)
    # CSV
    with open(SAL / "ofertas_elegibles.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["empresa", "puesto", "familia", "nivel", "modalidad", "pais", "ciudad", "en_valencia", "ubicacion_original", "idiomas", "salario", "fecha", "url"])
        for r in filas:
            w.writerow([r["e"], r["t"], CT.NOMBRES_FAMILIA.get(r["f"], r["f"]), CT.NOMBRES_NIVEL.get(r["n"], r["n"]), NOM_MOD.get(r["m"], r["m"]),
                        r["p"], r["c"], "si" if r["v"] else "no", r["l"], ",".join(LENG.get(x, x) for x in r["i"].split(",") if x), r["sa"], r["d"], r["u"]])
    datos = json.dumps(dict(stats=stats, filas=[{k: v for k, v in r.items() if k not in ("s", "pr")} | {"s": r["s"]} for r in filas],
                            fam=CT.NOMBRES_FAMILIA, niv=CT.NOMBRES_NIVEL, mod=NOM_MOD, leng=LENG), ensure_ascii=False, separators=(",", ":"))
    datos = datos.replace("</", "<\\/").replace(" ", " ").replace(" ", " ")
    html = PLANTILLA.replace("__DATOS__", datos)
    assert "\u2014" not in html.replace(datos, "") and "--" not in html.replace(datos, ""), "raya en la plantilla"
    visible = json.dumps([{k: v for k, v in r.items() if k != "u"} for r in filas], ensure_ascii=False)
    assert "\u2014" not in visible and "--" not in visible, "raya en los datos visibles"
    (SAL / "index.html").write_text(html, encoding="utf-8")
    print(f"Informe: {len(filas)} ofertas elegibles, {len(html)/1e6:.1f} MB -> {SAL/'index.html'}")
    for k, v in stats.items(): print(f"  {k}: {v}")

PLANTILLA = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ofertas en empresas tecnológicas elegibles desde España</title>
<style>
*{box-sizing:border-box}
body{margin:0;font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif;background:#f5f6f8;color:#1c2330}
header{background:#14213d;color:#fff;padding:26px 32px}
header h1{margin:0 0 4px;font-size:24px}
header p{margin:0;color:#c5cbe0;max-width:900px}
main{max-width:1320px;margin:0 auto;padding:22px 24px 60px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:22px}
.card{background:#fff;border-radius:10px;padding:14px 16px;box-shadow:0 1px 3px rgba(20,33,61,.1)}
.card b{display:block;font-size:26px;color:#14213d}
.card span{font-size:13px;color:#566}
h2{font-size:18px;margin:26px 0 10px}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}
.tabs button{border:1px solid #c9cfdd;background:#fff;border-radius:18px;padding:6px 14px;cursor:pointer;font:inherit}
.tabs button.on{background:#14213d;color:#fff;border-color:#14213d}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px}
.graf{background:#fff;border-radius:10px;padding:14px 16px;box-shadow:0 1px 3px rgba(20,33,61,.1)}
.graf h3{margin:0 0 10px;font-size:15px}
.fila{display:grid;grid-template-columns:190px 1fr 56px;align-items:center;gap:8px;margin:4px 0;font-size:13px}
.fila .et{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fila .bar{background:#e8ebf3;border-radius:4px;height:14px}
.fila .bar i{display:block;height:14px;border-radius:4px;background:#3a6ea5}
.fila .num{text-align:right;color:#445}
.filtros{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0}
.filtros input,.filtros select{padding:8px 10px;border:1px solid #c9cfdd;border-radius:8px;font:inherit;background:#fff}
.filtros input[type=search]{flex:1;min-width:240px}
.filtros .chk{display:flex;align-items:center;gap:6px}
.filtros button{padding:8px 12px;border:1px solid #c9cfdd;border-radius:8px;background:#fff;cursor:pointer;font:inherit}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 3px rgba(20,33,61,.1)}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #edf0f5;vertical-align:top;font-size:14px}
th{background:#eef1f8;font-size:13px;cursor:pointer;white-space:nowrap}
td a{color:#1a56a0;text-decoration:none}
td a:hover{text-decoration:underline}
.pill{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;background:#e8ebf3;white-space:nowrap}
.pill.v{background:#fde8c8}
.pill.r{background:#d8f0dc}
.pag{display:flex;gap:10px;align-items:center;margin:12px 0}
.pag button{padding:6px 14px;border:1px solid #c9cfdd;border-radius:8px;background:#fff;cursor:pointer;font:inherit}
.pag button:disabled{opacity:.4;cursor:default}
.nota{font-size:13px;color:#566;margin-top:6px}
@media(max-width:700px){.fila{grid-template-columns:120px 1fr 48px}}
</style></head><body>
<header><h1>Qué puestos hay en empresas tecnológicas, y cuáles puedes pedir desde España</h1>
<p>Ofertas publicadas en las bolsas de empleo de las propias empresas (Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee, Personio y Teamtailor). Generado el <span id="gen"></span>. Solo se muestran las elegibles desde España: presenciales o híbridas en España, y remotas abiertas a residentes en España.</p></header>
<main>
<div class="cards" id="cards"></div>
<h2>Qué tipo de puestos hay</h2>
<div class="tabs" id="tabs"></div>
<div class="grid" id="graficas"></div>
<h2>Ofertas</h2>
<div class="filtros">
<input id="q" type="search" placeholder="Buscar por puesto, empresa o ciudad">
<select id="ffam"></select><select id="fniv"></select><select id="fmod"></select><select id="fpais"></select><select id="fval"></select><select id="fidi"></select><select id="ffec"></select>
<label class="chk"><input type="checkbox" id="fcod" checked> Ocultar las que piden programar</label><button id="limpiar" type="button">Quitar filtros</button>
</div>
<div class="nota" id="cuenta"></div>
<table><thead><tr><th data-o="e">Empresa</th><th data-o="t">Puesto</th><th data-o="f">Familia</th><th data-o="n">Nivel</th><th data-o="m">Modalidad</th><th data-o="p">Lugar</th><th data-o="d">Fecha</th></tr></thead><tbody id="cuerpo"></tbody></table>
<div class="pag"><button id="ant">Anterior</button><span id="pagi"></span><button id="sig">Siguiente</button></div>
<p class="nota">La clasificación se hace con reglas sobre el texto de cada oferta: puede haber errores, sobre todo en remotos cuyo alcance no se indica. Abre siempre la oferta original para comprobarlo.</p>
</main>
<script id="datos" type="application/json">__DATOS__</script>
<script>
"use strict";
var D = JSON.parse(document.getElementById('datos').textContent);
var S = D.stats, F = D.filas;
var NF = D.fam, NN = D.niv, NM = D.mod, NL = D.leng;
function fmt(n){ return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.'); }
function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
document.getElementById('gen').textContent = S.generado;
var tarjetas = [
 [S.empresas_validadas, 'empresas barridas con ofertas'],
 [S.empresas_tecnologicas, 'empresas tecnológicas'],
 [S.ofertas_totales, 'ofertas activas en total'],
 [S.ofertas_tec, 'ofertas de empresas tecnológicas'],
 [S.elegibles, 'elegibles desde España'],
 [S.en_espana, 'en España'],
 [S.en_valencia, 'en Valencia'],
 [S.remotas, 'remotas elegibles']
];
document.getElementById('cards').innerHTML = tarjetas.map(function(t){ return '<div class="card"><b>'+fmt(t[0])+'</b><span>'+t[1]+'</span></div>'; }).join('');

// graficas
var ambitos = [['todas','Todas las elegibles', function(r){return true;}], ['espana','Solo en España', function(r){return r.s===1;}],
 ['valencia','Solo Valencia', function(r){return r.v===1;}], ['remotas','Solo remotas', function(r){return r.m.indexOf('remoto')===0;}]];
var ambito = 0;
function contar(rows, clave){ var m = {}; rows.forEach(function(r){ var k = clave(r); m[k] = (m[k]||0)+1; }); return Object.keys(m).map(function(k){return [k,m[k]];}).sort(function(a,b){return b[1]-a[1];}); }
function barras(titulo, pares, max, color){
  var tope = 1; pares.forEach(function(p){ if(p[1]>tope) tope = p[1]; });
  var h = '<div class="graf"><h3>'+esc(titulo)+'</h3>';
  pares.slice(0, max).forEach(function(p){ h += '<div class="fila"><div class="et" title="'+esc(p[0])+'">'+esc(p[0])+'</div><div class="bar"><i style="width:'+Math.max(1,Math.round(100*p[1]/tope))+'%;background:'+color+'"></i></div><div class="num">'+fmt(p[1])+'</div></div>'; });
  if(!pares.length) h += '<div class="nota">Sin datos</div>';
  return h + '</div>';
}
function pintarGraficas(){
  var rows = F.filter(ambitos[ambito][2]);
  var ordenN = ['practicas','junior','medio','senior','lead','manager','director'];
  var niv = ordenN.map(function(k){ return [NN[k], rows.filter(function(r){return r.n===k;}).length]; });
  var h = barras('Por familia de puesto', contar(rows, function(r){return NF[r.f]||r.f;}), 20, '#3a6ea5');
  h += barras('Por nivel', niv, 20, '#5b8c5a');
  h += barras('Por modalidad', contar(rows, function(r){return NM[r.m]||r.m;}), 20, '#c47f2c');
  h += barras('Empresas que más contratan', contar(rows, function(r){return r.e;}), 15, '#7a4fa3');
  document.getElementById('graficas').innerHTML = h;
}
document.getElementById('tabs').innerHTML = ambitos.map(function(a,i){ return '<button data-i="'+i+'" class="'+(i===0?'on':'')+'">'+a[1]+'</button>'; }).join('');
document.getElementById('tabs').addEventListener('click', function(e){
  if(e.target.tagName!=='BUTTON') return;
  ambito = +e.target.getAttribute('data-i');
  Array.prototype.forEach.call(this.children, function(b,i){ b.className = (i===ambito?'on':''); });
  pintarGraficas();
});
pintarGraficas();

// filtros y tabla
function opciones(id, etiqueta, pares){
  document.getElementById(id).innerHTML = '<option value="">'+etiqueta+'</option>' + pares.map(function(p){ return '<option value="'+esc(p[0])+'">'+esc(p[1])+'</option>'; }).join('');
}
function porClave(clave){ var m={}; F.forEach(function(r){ var k=clave(r); if(k) m[k]=(m[k]||0)+1; }); return m; }
var mf = porClave(function(r){return r.f;}), mn = porClave(function(r){return r.n;}), mm = porClave(function(r){return r.m;}), mp = porClave(function(r){return r.p;});
opciones('ffam','Todas las familias', Object.keys(NF).filter(function(k){return mf[k];}).map(function(k){return [k, NF[k]+' ('+fmt(mf[k])+')'];}));
opciones('fniv','Todos los niveles', Object.keys(NN).filter(function(k){return mn[k];}).map(function(k){return [k, NN[k]+' ('+fmt(mn[k])+')'];}));
opciones('fmod','Todas las modalidades', Object.keys(NM).filter(function(k){return mm[k];}).map(function(k){return [k, NM[k]+' ('+fmt(mm[k])+')'];}));
opciones('fpais','Todos los países', Object.keys(mp).sort(function(a,b){return mp[b]-mp[a];}).map(function(k){return [k, k+' ('+fmt(mp[k])+')'];}));
opciones('fval','Valencia: da igual', [['si','Solo Valencia'],['no','Sin Valencia']]);
opciones('fidi','Idioma: da igual', [['es','Menciona español'],['en','Menciona inglés'],['ca','Menciona catalán']]);
opciones('ffec','Cualquier fecha', [['7','Últimos 7 días'],['30','Últimos 30 días'],['90','Últimos 90 días']]);
function desde(dias){ return dias ? new Date(Date.now() - dias*864e5).toISOString().slice(0,10) : ''; }
var filtradas = F, pagina = 0, TAM = 50, orden = ['d', -1];
function lugar(r){ var l = r.c ? r.c + ', ' + r.p : r.p; return l || r.l; }
function filtrar(){
  var q = document.getElementById('q').value.toLowerCase().trim();
  var ff = document.getElementById('ffam').value, fn = document.getElementById('fniv').value, fm = document.getElementById('fmod').value,
      fp = document.getElementById('fpais').value, fv = document.getElementById('fval').value, fi = document.getElementById('fidi').value;
  var ts = q ? q.split(/\s+/) : [];
  var min = desde(+document.getElementById('ffec').value), sinCod = document.getElementById('fcod').checked;
  filtradas = F.filter(function(r){
    if(ff && r.f!==ff) return false; if(fn && r.n!==fn) return false; if(fm && r.m!==fm) return false; if(fp && r.p!==fp) return false;
    if(sinCod && r.k) return false; if(min && r.d<min) return false;
    if(fv==='si' && !r.v) return false; if(fv==='no' && r.v) return false;
    if(fi && (','+r.i+',').indexOf(','+fi+',')<0) return false;
    if(ts.length){ var h = (r.t+' '+r.e+' '+r.c+' '+r.l).toLowerCase(); for(var i=0;i<ts.length;i+=1){ if(h.indexOf(ts[i])<0) return false; } }
    return true;
  });
  ordenar(); pagina = 0; pintar();
}
function ordenar(){
  var k = orden[0], s = orden[1];
  filtradas = filtradas.slice().sort(function(a,b){ var x = String(a[k]).toLowerCase(), y = String(b[k]).toLowerCase(); return x<y ? -s : x>y ? s : 0; });
}
function pintar(){
  var n = filtradas.length, pags = Math.max(1, Math.ceil(n/TAM));
  var ini = pagina*TAM, trozo = filtradas.slice(ini, ini+TAM);
  document.getElementById('cuerpo').innerHTML = trozo.map(function(r){
    var mod = '<span class="pill'+(r.m.indexOf('remoto')===0?' r':'')+'">'+esc(NM[r.m]||r.m)+'</span>';
    var lug = esc(lugar(r)) + (r.v ? ' <span class="pill v">Valencia</span>' : '');
    return '<tr><td>'+esc(r.e)+'</td><td><a href="'+esc(r.u)+'" target="_blank" rel="noopener noreferrer">'+esc(r.t)+'</a></td><td>'+esc(NF[r.f]||r.f)+'</td><td>'+esc(NN[r.n]||r.n)+'</td><td>'+mod+'</td><td>'+lug+'</td><td>'+esc(r.d)+'</td></tr>';
  }).join('');
  document.getElementById('cuenta').textContent = fmt(n)+' ofertas con estos filtros';
  document.getElementById('pagi').textContent = 'Página '+(pagina+1)+' de '+fmt(pags);
  document.getElementById('ant').disabled = pagina===0; document.getElementById('sig').disabled = pagina>=pags-1;
}
document.getElementById('limpiar').addEventListener('click', function(){ ['q','ffam','fniv','fmod','fpais','fval','fidi','ffec'].forEach(function(id){ document.getElementById(id).value=''; }); document.getElementById('fcod').checked=false; filtrar(); });
['ffam','fniv','fmod','fpais','fval','fidi','ffec','fcod'].forEach(function(id){ document.getElementById(id).addEventListener('change', filtrar); });
var tq; document.getElementById('q').addEventListener('input', function(){ clearTimeout(tq); tq = setTimeout(filtrar, 200); });
document.getElementById('ant').addEventListener('click', function(){ pagina -= 1; pintar(); window.scrollTo(0, document.querySelector('table').offsetTop - 80); });
document.getElementById('sig').addEventListener('click', function(){ pagina += 1; pintar(); window.scrollTo(0, document.querySelector('table').offsetTop - 80); });
Array.prototype.forEach.call(document.querySelectorAll('th'), function(th){ th.addEventListener('click', function(){
  var k = th.getAttribute('data-o'); orden = [k, orden[0]===k ? -orden[1] : 1]; ordenar(); pagina = 0; pintar(); }); });
filtrar();
</script></body></html>
"""
