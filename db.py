import sqlite3, pathlib
RAIZ = pathlib.Path(__file__).parent
import os
DB = pathlib.Path(os.environ.get("BUSCADOR_DB", RAIZ / "datos" / "empleo.db"))

ESQUEMA = """
CREATE TABLE IF NOT EXISTS empresas(
  proveedor TEXT, slug TEXT, nombre TEXT, origen TEXT,
  validada INTEGER DEFAULT 0,        -- 0 sin probar, 1 con ofertas, -1 sin ofertas o error
  es_tecnologica INTEGER DEFAULT 0,
  ultimo_barrido TEXT, n_ofertas INTEGER DEFAULT 0, estado TEXT,
  PRIMARY KEY(proveedor, slug));
CREATE TABLE IF NOT EXISTS ofertas(
  id TEXT PRIMARY KEY, proveedor TEXT, slug TEXT, empresa TEXT, titulo TEXT,
  ubicacion TEXT, departamento TEXT, url TEXT, descripcion TEXT, salario TEXT,
  publicada TEXT, actualizada TEXT, primera_vez TEXT, ultima_vez TEXT, activa INTEGER DEFAULT 1,
  remoto_flag INTEGER,
  pais TEXT, ciudad TEXT, es_espana INTEGER, es_valencia INTEGER, modalidad TEXT,
  elegible INTEGER, familia TEXT, nivel TEXT, idiomas TEXT);
CREATE INDEX IF NOT EXISTS ix_of_emp ON ofertas(proveedor, slug);
CREATE TABLE IF NOT EXISTS cc_paginas(crawl TEXT, patron TEXT, pagina INTEGER, n INTEGER, PRIMARY KEY(crawl,patron,pagina));
"""

def conectar():
    DB.parent.mkdir(exist_ok=True)
    c = sqlite3.connect(DB, timeout=60)
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(ESQUEMA)
    return c

def _migrar(c):
    cols = {r[1] for r in c.execute("PRAGMA table_info(ofertas)")}
    for col in ("modo_fuente TEXT", "paises_fuente TEXT", "evidencia TEXT"):
        if col.split()[0] not in cols:
            c.execute(f"ALTER TABLE ofertas ADD COLUMN {col}")
    ec = {r[1] for r in c.execute("PRAGMA table_info(empresas)")}
    if "yc" not in ec:
        c.execute("ALTER TABLE empresas ADD COLUMN yc INTEGER DEFAULT 0")
    c.commit()

_conectar0 = conectar
def conectar():
    c = _conectar0()
    _migrar(c)
    return c
