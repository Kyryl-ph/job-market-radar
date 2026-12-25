"""Comprueba informe/index.html con node: sintaxis del JS, datos embebidos y ejecucion con un DOM simulado."""
import re, subprocess, sys, json, pathlib, tempfile
import os
RAIZ = pathlib.Path(__file__).parent
HTML = pathlib.Path(os.environ.get("BUSCADOR_INFORME", RAIZ / "informe")) / "index.html"
html = HTML.read_text(encoding="utf-8")
scripts = re.findall(r"<script(?: [^>]*)?>(.*?)</script>", html, re.S)
datos = [s for s in scripts if s.lstrip().startswith("{")]
codigo = [s for s in scripts if not s.lstrip().startswith("{")]
assert len(datos) == 1 and len(codigo) == 1, (len(datos), len(codigo))
D = json.loads(datos[0])
print("datos embebidos OK:", len(D["filas"]), "filas;", "stats:", D["stats"]["elegibles"])
tmp = pathlib.Path(tempfile.mkdtemp())
(tmp / "app.js").write_text(codigo[0], encoding="utf-8")
r = subprocess.run(["node", "--check", str(tmp / "app.js")], capture_output=True, text=True)
print("node --check:", "OK" if r.returncode == 0 else r.stderr)
if r.returncode: sys.exit(1)
# ejecucion con DOM simulado
sim = r"""
const fs=require('fs'); const els={};
function el(id){ if(!els[id]) els[id]={id:id,value:'',innerHTML:'',textContent:'',children:[],disabled:false,className:'',listeners:{},
  addEventListener(t,f){this.listeners[t]=f;}, getAttribute(){return '0';}, tagName:'DIV', offsetTop:0}; return els[id]; }
const datos = %s;
global.document={getElementById:(id)=> id==='datos' ? {textContent: datos} : el(id), querySelector:()=>({offsetTop:0}), querySelectorAll:()=>[]};
global.window={scrollTo(){}}; global.clearTimeout=clearTimeout;
eval(fs.readFileSync(%s,'utf8'));
const filas=(els.cuerpo.innerHTML.match(/<tr>/g)||[]).length;
console.log('filas pintadas en la pagina 1:', filas, '| cuenta:', els.cuenta.textContent, '| graficas:', (els.graficas.innerHTML.match(/class="fila"/g)||[]).length, 'barras');
// probar un filtro y la paginacion
els.ffam.value='software'; els.ffam.listeners.change();
console.log('con filtro software:', els.cuenta.textContent);
els.q.value='madrid'; els.q.listeners.input(); 
setTimeout(()=>{ console.log('buscador madrid:', els.cuenta.textContent); els.sig.listeners.click(); console.log(els.pagi.textContent); }, 400);
""" % (json.dumps(datos[0]), json.dumps(str(tmp / "app.js")))
(tmp / "sim.js").write_text(sim, encoding="utf-8")
r = subprocess.run(["node", str(tmp / "sim.js")], capture_output=True, text=True, encoding="utf-8")
print(r.stdout, r.stderr)
sys.exit(r.returncode)
