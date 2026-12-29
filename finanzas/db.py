"""Base de datos local (SQLite) en mis-datos/data/finanzas.db."""
from __future__ import annotations

import hashlib
import os
import sqlite3
from pathlib import Path

from . import bancos
from .bancos import Estado
from .categorias import Clasificador, config

DB = Path(os.environ.get("MISFINANZAS_DATOS") or Path(__file__).resolve().parent.parent / "mis-datos" / "data") / "finanzas.db"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS archivos (
    sha256 TEXT PRIMARY KEY, nombre TEXT, cuenta TEXT, inicio TEXT, fin TEXT,
    cuadra INTEGER, importado TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS movimientos (
    id TEXT PRIMARY KEY,
    cuenta TEXT, fecha TEXT, descripcion TEXT, detalle TEXT, referencia TEXT,
    monto REAL, comercio TEXT, categoria TEXT, tipo TEXT,
    categoria_manual TEXT,          -- si la corriges a mano en el dashboard
    revisar TEXT, archivo TEXT,
    comercio_manual TEXT            -- cuando el banco solo dice «Uber» y ya sabes qué restaurante fue
);
CREATE INDEX IF NOT EXISTS idx_mov_fecha ON movimientos(fecha);
-- Carátula de cada corte de la TC (lo que debías, fecha límite, intereses). Se vuelve a leer del PDF.
CREATE TABLE IF NOT EXISTS cortes (
    cuenta TEXT, corte TEXT, limite_pago TEXT, saldo REAL, no_intereses REAL, minimo REAL,
    saldo_meses REAL, intereses REAL, comisiones REAL, iva REAL, disponible REAL, limite_credito REAL,
    PRIMARY KEY (cuenta, corte)
);
CREATE TABLE IF NOT EXISTS ajustes (clave TEXT PRIMARY KEY, valor TEXT);
-- Lo que cambiaste a mano, con su antes y después (JSON), para poder deshacerlo.
CREATE TABLE IF NOT EXISTS historial (
    id INTEGER PRIMARY KEY AUTOINCREMENT, cuando TEXT DEFAULT (datetime('now','localtime')),
    tipo TEXT, clave TEXT, antes TEXT, despues TEXT, deshecho INTEGER DEFAULT 0
);
-- Depósitos de tu cliente cuyo dinero de impuestos ya apartaste (clave = UUID o fila del Excel)
CREATE TABLE IF NOT EXISTS apartados (clave TEXT PRIMARY KEY, fecha TEXT DEFAULT CURRENT_TIMESTAMP);
"""


def conectar() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    columnas = {r[1] for r in con.execute("PRAGMA table_info(archivos)")}
    if "saldo_final" not in columnas:          # bases creadas antes de guardar saldos
        con.execute("ALTER TABLE archivos ADD COLUMN saldo_final REAL")
    if "comercio_manual" not in {r[1] for r in con.execute("PRAGMA table_info(movimientos)")}:
        con.execute("ALTER TABLE movimientos ADD COLUMN comercio_manual TEXT")
    return con


def ajustes(con: sqlite3.Connection) -> dict[str, str]:
    return {r["clave"]: r["valor"] for r in con.execute("SELECT clave, valor FROM ajustes")}


def guardar_ajuste(con: sqlite3.Connection, clave: str, valor: str):
    con.execute("INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)", (clave, valor))
    con.commit()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cuentas(con: sqlite3.Connection) -> dict[str, str]:
    """clave -> nombre: las que nombraste en config.json y las que ya tienen algún estado."""
    vistas = [r[0] for r in con.execute("SELECT DISTINCT cuenta FROM archivos ORDER BY cuenta")]
    propias = config().get("cuentas", {})
    return {**propias, **{c: bancos.nombre(c) for c in vistas if c not in propias}}


def comprobar_origen(con: sqlite3.Connection):
    """Hay bancos que solo dicen que te lo mandaste tú, no desde dónde. Se pone de qué cuenta llegó si allá está el cargo:
    mismo monto, tres días o menos, y cada cargo sirve para una sola entrada. Si no aparece, no se inventa."""
    usados, nombres = set(), cuentas(con)
    for b in bancos.BANCOS.values():
        if not b.origen_mudo:
            continue
        for r in con.execute("SELECT id, fecha, monto, comercio_manual FROM movimientos WHERE cuenta=? AND monto>0 AND tipo='interno'"
                             " AND descripcion LIKE 'Transferencia recibida%' ORDER BY fecha, id", (b.clave,)).fetchall():
            par = next((s for s in con.execute(
                "SELECT id, cuenta FROM movimientos WHERE cuenta<>? AND tipo='interno' AND categoria<>'Pago de tarjeta' AND ABS(monto+?)<0.01"
                " AND ABS(julianday(fecha)-julianday(?))<=3 ORDER BY ABS(julianday(fecha)-julianday(?)), id",
                (b.clave, r["monto"], r["fecha"], r["fecha"])) if s["id"] not in usados), None)
            if par:
                usados.add(par["id"])
            if not r["comercio_manual"]:
                con.execute("UPDATE movimientos SET comercio=? WHERE id=?",
                            (f"{nombres.get(par['cuenta'], par['cuenta']) if par else 'No se sabe'} → {b.nombre}", r["id"]))


def guardar(con: sqlite3.Connection, estado: Estado, archivo_sha: str, nombre: str) -> int:
    """Inserta los movimientos. El id no depende del archivo, así que si dos estados se
    traslapan (o vuelves a importar el mismo mes) no se duplica nada."""
    vistos: dict[str, int] = {}
    nuevos = 0
    clasif = Clasificador()
    # Si ese periodo ya entró completo desde otro PDF, no lo insertamos otra vez: el OCR puede leer
    # distinta una letra del comercio y el id cambiaría.
    ya_cargado = estado.fin and con.execute(
        "SELECT 1 FROM archivos WHERE cuenta=? AND fin=? AND cuadra=1 AND sha256<>?",
        (estado.cuenta, str(estado.fin), archivo_sha)).fetchone()
    for m in ([] if ya_cargado else estado.movimientos):
        base = f"{m.cuenta}|{m.fecha}|{m.monto:.2f}|{m.descripcion}|{m.referencia}"
        n = vistos[base] = vistos.get(base, 0) + 1      # dos compras idénticas el mismo día
        mid = hashlib.sha1(f"{base}|{n}".encode()).hexdigest()[:16]
        comercio, categoria, tipo = clasif.clasificar(m.descripcion, m.detalle, m.monto)
        cur = con.execute(
            "INSERT OR IGNORE INTO movimientos (id, cuenta, fecha, descripcion, detalle, referencia,"
            " monto, comercio, categoria, tipo, revisar, archivo) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (mid, m.cuenta, m.fecha.isoformat(), m.descripcion, m.detalle, m.referencia,
             m.monto, comercio, categoria, tipo, m.revisar, nombre))
        nuevos += cur.rowcount
    # En una tarjeta el "saldo" es deuda, no dinero disponible: no lo guardamos.
    saldo = estado.saldo_final if not bancos.es_credito(estado.cuenta) else None
    con.execute("INSERT OR REPLACE INTO archivos (sha256, nombre, cuenta, inicio, fin, cuadra, saldo_final)"
                " VALUES (?,?,?,?,?,?,?)",
                (archivo_sha, nombre, estado.cuenta, str(estado.inicio), str(estado.fin), int(estado.cuadra), saldo))
    comprobar_origen(con)
    con.commit()
    return nuevos


def guardar_corte(con: sqlite3.Connection, cuenta: str, corte: str, r: dict):
    campos = ("limite_pago", "saldo", "no_intereses", "minimo", "saldo_meses", "intereses", "comisiones",
              "iva", "disponible", "limite_credito")
    con.execute(f"INSERT OR REPLACE INTO cortes (cuenta, corte, {', '.join(campos)})"
                f" VALUES ({', '.join('?' * (len(campos) + 2))})", (cuenta, corte, *(r[c] for c in campos)))
    con.commit()


def reclasificar(con: sqlite3.Connection):
    """Vuelve a aplicar las reglas a todo (respeta lo que corregiste a mano)."""
    clasif = Clasificador()
    for r in con.execute("SELECT id, descripcion, detalle, monto, comercio_manual FROM movimientos").fetchall():
        comercio, categoria, tipo = clasif.clasificar(r["descripcion"], r["detalle"] or "", r["monto"])
        if r["comercio_manual"]:
            comercio = r["comercio_manual"]
            if regla := clasif.por_comercio.get(comercio):
                categoria = regla["categoria"]
        con.execute("UPDATE movimientos SET comercio=?, categoria=?, tipo=? WHERE id=?",
                    (comercio, categoria, tipo, r["id"]))
    comprobar_origen(con)
    con.commit()
