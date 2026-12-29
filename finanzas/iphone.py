"""Gastos anotados desde el iPhone. El widget y el atajo agregan cada uno renglones a su archivo en tu iCloud; aquí solo se leen:
    2027-01-05 13:45:10 | 145.50 | Tacos | Restaurantes y comida | Tarjeta de crédito
Cada renglón entra una sola vez: su clave sale del texto. Si lo quitas en la app, queda marcado y no regresa."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from . import db
from .categorias import SIN_CATEGORIA, Clasificador

NOMBRE = "Mis Finanzas gastos.txt"
CARPETA = Path.home() / "Library/Mobile Documents/iCloud~is~workflow~my~workflows/Documents"
CARPETA_WIDGET = Path.home() / "Library/Mobile Documents/iCloud~dk~simonbs~Scriptable/Documents"
AUTOMATICA = "Que la app decida"
MAX_BYTES = 2_000_000
# Cada gasto empieza con su fecha y hora, no con un renglón nuevo: el nombre puede traer un Enter.
INICIO = re.compile(r"(?=\d{4}-\d\d-\d\d \d\d:\d\d:\d\d \|)")
AVISAR_DIAS = 7


def monto_de(texto: str) -> float:
    """"145.5", "$1,450.50" o "145,5" (el iPhone lo escribe según su región)."""
    t = re.sub(r"[\s$]|MXN", "", texto)
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", t):
        t = t.replace(",", "")
    t = t.replace(",", ".")
    if not re.fullmatch(r"\d+(\.\d+)?", t):
        raise ValueError("monto")
    return round(float(t), 2)


def leer_renglon(linea: str, cuentas: dict[str, str]) -> dict:
    fecha, monto, resto = linea.split("|", 2)
    nombre, categoria, cuenta = resto.rsplit("|", 2)          # el nombre sí puede traer una barra
    cuando = datetime.strptime(fecha.strip(), "%Y-%m-%d %H:%M:%S")
    if not datetime(2020, 1, 1) < cuando < datetime.now() + timedelta(days=1):
        raise ValueError("fecha")
    clave = {v.casefold(): k for k, v in cuentas.items()} | {"efectivo": "efectivo"}
    r = {"nombre": re.sub(r"[\x00-\x1f]", " ", nombre).strip()[:60], "monto": monto_de(monto), "fecha": str(cuando.date()),
         "categoria": categoria.strip(), "cuenta": clave[cuenta.strip().casefold()]}
    if not r["nombre"] or not 0 < r["monto"] < 1e7 or not re.fullmatch(r"[^\x00-\x1f<>]{1,60}", r["categoria"]):
        raise ValueError("datos")
    return r


def decidir(con: sqlite3.Connection, nombre: str) -> str:
    """La categoría que ya usas para ese comercio; si es nuevo, la de tus reglas."""
    for (cat,) in con.execute("SELECT COALESCE(categoria_manual, categoria) FROM movimientos WHERE tipo='gasto' AND comercio=? COLLATE NOCASE"
                              " ORDER BY fecha DESC LIMIT 1", (nombre,)):
        return cat
    for (v,) in con.execute("SELECT valor FROM ajustes WHERE clave LIKE 'anotado\\_%' ESCAPE '\\' AND valor<>'' ORDER BY rowid DESC"):
        a = json.loads(v)
        if a["nombre"].casefold() == nombre.casefold() and a["categoria"] != SIN_CATEGORIA:
            return a["categoria"]
    _, cat, tipo = Clasificador().clasificar(nombre.upper(), "", -1.0)
    return cat if tipo == "gasto" else SIN_CATEGORIA


def importar(con: sqlite3.Connection, ruta: Path | None = None) -> dict:
    """Junta los dos archivos. Si uno no se puede leer truena: así nunca se da por leído algo que no se vio."""
    total = {"nuevos": 0, "malos": [], "leidos": []}
    for r in [ruta] if ruta else [CARPETA / NOMBRE, CARPETA_WIDGET / NOMBRE]:
        for k, v in _importar(con, r).items():
            total[k] += v
    total["leidos"] = total["leidos"][:2000]
    return total


def _importar(con: sqlite3.Connection, ruta: Path) -> dict:
    """-> {nuevos, malos, leidos: fecha y hora de los de este mes}. Nunca modifica el archivo del iPhone."""
    try:
        with open(ruta, "rb") as f:
            texto = f.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return {"nuevos": 0, "malos": []}
    if len(texto) > MAX_BYTES:
        return {"nuevos": 0, "malos": ["el archivo es demasiado grande"]}
    nuevos, malos, vistos, ya, leidos = 0, [], {}, db.ajustes(con), []
    for linea in INICIO.split(texto.decode("utf-8-sig", "replace")):
        linea = " ".join(linea.split())
        if not linea:
            continue
        if linea.startswith(f"{date.today():%Y-%m}") and len(leidos) < 2000:
            leidos.append(linea[:19])
        n = vistos[linea] = vistos.get(linea, 0) + 1
        clave = "anotado_" + hashlib.sha256(f"{linea}|{n}".encode()).hexdigest()[:12]
        if clave in ya:
            continue
        try:
            r = leer_renglon(linea, db.cuentas(con))
        except (ValueError, KeyError):
            if not re.search(r"^[^|]*\| *[$]?0*([.,]0+)? *\|", linea) and linea[:10] >= str(date.today() - timedelta(days=AVISAR_DIAS)):
                malos.append(linea[:80])                  # un gasto en $0 es una prueba: se ignora sin avisar
            continue
        if r["categoria"].casefold() == AUTOMATICA.casefold():
            r["categoria"] = decidir(con, r["nombre"])
        db.guardar_ajuste(con, clave, json.dumps(r, ensure_ascii=False))
        nuevos += 1
    return {"nuevos": nuevos, "malos": malos, "leidos": leidos}
