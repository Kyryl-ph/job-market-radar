"""Punto de entrada: python barrer.py descubrir | descargar | clasificar | informe | mercado | todo
Opciones (clave=valor): proveedor=ashby,lever  limite=100  forzar=si  horas=20  cc=si  solo=nuevas (clasificar solo lo recien descargado)
  descargar: orden=prioridad (primero remoto Espana, IA y paises que mas pagan)  minimo=10 (solo empresas con esos puntos o mas, y las nuevas)
"""
import sys, time

def opciones(args):
    o = {}
    for a in args:
        if "=" in a:
            k, v = a.split("=", 1); o[k.strip()] = v.strip()
    return o

def cronometrar(nombre, fn):
    t0 = time.time()
    print(f"\n=== {nombre} ===", flush=True)
    fn()
    dt = time.time() - t0
    print(f"=== {nombre}: {dt/60:.1f} min ({dt:.0f} s) ===", flush=True)

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("descubrir", "descargar", "clasificar", "informe", "mercado", "todo"):
        print(__doc__); sys.exit(1)
    cmd, o = sys.argv[1], opciones(sys.argv[2:])
    if cmd in ("descubrir", "todo"):
        import discover
        cronometrar("descubrir", lambda: discover.main(common_crawl=o.get("cc") == "si"))
    if cmd in ("descargar", "todo"):
        import download
        provs = o["proveedor"].split(",") if o.get("proveedor") else None
        cronometrar("descargar", lambda: download.main(proveedores=provs, limite=int(o["limite"]) if o.get("limite") else None,
                                                       forzar=o.get("forzar") == "si", horas=float(o.get("horas", 20)),
                                                       prioridad=o.get("orden") == "prioridad", minimo=int(o.get("minimo", 0))))
    if cmd in ("clasificar", "todo"):
        import clasificar
        cronometrar("clasificar", lambda: clasificar.main(solo_nuevas=o.get("solo") == "nuevas"))
    if cmd in ("informe", "todo"):
        import informe
        cronometrar("informe", informe.main)
    if cmd in ("mercado", "todo"):
        import subprocess
        from pathlib import Path
        # aparte, porque reparte el trabajo en varios procesos. modo=nuevas (por defecto), todo o informe
        modo = o.get("modo", "todo" if cmd == "todo" else "nuevas")
        cronometrar("mercado", lambda: subprocess.run([sys.executable, "-u", str(Path(__file__).parent / "mercado.py"), modo], check=True))

if __name__ == "__main__":
    main()
