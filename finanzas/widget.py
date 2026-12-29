"""Resumen para el widget del iPhone: cuánto queda en cada límite. Va a la carpeta de Scriptable en tu iCloud, y solo
si esa app está instalada. No lleva movimientos ni saldos del banco; sí los nombres de tus cuentas (para que elijas con cuál
pagaste) y el nombre y la categoría de lo que anotaste en el iPhone."""
from __future__ import annotations

import json
import math
import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from . import db
from .categorias import SIN_CATEGORIA

CARPETA = Path.home() / "Library/Mobile Documents/iCloud~dk~simonbs~Scriptable/Documents"
NOMBRE = "Mis Finanzas widget.json"


def _numero(v) -> bool:
    return type(v) in (int, float) and math.isfinite(v) and abs(v) < 1e8


def validar(b: dict) -> dict:
    if not isinstance(b, dict) or set(b) != {"mes", "libre", "faltan", "ultimo", "cierre", "categorias", "leidos"} or type(b["faltan"]) is not bool or not re.fullmatch(r"(\d{4}-\d\d-\d\d)?", str(b["ultimo"])) or not re.fullmatch(r"\d{4}-\d{2}", str(b["mes"])) or not _numero(b["libre"]):
        raise ValueError("resumen")
    cats, leidos = b["categorias"], b["leidos"]
    if not isinstance(cats, list) or len(cats) > 60 or not isinstance(leidos, list) or len(leidos) > 2000:
        raise ValueError("resumen")
    for c in cats:
        if (not isinstance(c, dict) or set(c) != {"c", "tope", "gastado"} or not isinstance(c["c"], str) or not 0 < len(c["c"]) <= 60
                or not _numero(c["tope"]) or not _numero(c["gastado"])):
            raise ValueError("categoría")
    if not all(isinstance(x, str) and re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", x) for x in leidos):
        raise ValueError("leídos")
    k = b["cierre"]
    if k is not None and (not isinstance(k, dict) or set(k) != {"mes", "bien", "mal"} or not re.fullmatch(r"\d{4}-\d{2}", str(k["mes"]))
                          or not all(type(k[x]) is int and 0 <= k[x] <= 60 for x in ("bien", "mal"))):
        raise ValueError("cierre")
    return b


def _con_fecha(cierre: dict | None, viejo: dict) -> dict | None:
    """El día en que se supo cómo cerró un mes: la calle hace fiesta tres días. La primera vez no se sabe, y no hay fiesta."""
    if not cierre:
        return None
    antes = viejo.get("cierre") or {}
    if antes.get("mes") == cierre["mes"]:
        return {**cierre, "visto": antes.get("visto", "")}
    return {**cierre, "visto": f"{datetime.now():%Y-%m-%d}" if antes and antes["mes"] < cierre["mes"] else ""}


def guardar(con: sqlite3.Connection, resumen: dict) -> bool:
    """-> si escribió. Con la app Scriptable sin instalar no hace nada."""
    validar(resumen)
    if not CARPETA.is_dir():
        return False
    aprendidas = {}
    for clave, valor in db.ajustes(con).items():
        if re.fullmatch(r"anotado_[0-9a-f]{12}", clave) and valor:   # 12 = los que llegaron del iPhone
            a = json.loads(valor)
            if a["categoria"] != SIN_CATEGORIA:
                aprendidas[a["nombre"].lower()] = a["categoria"]
    destino = CARPETA / NOMBRE
    try:
        viejo = json.loads(destino.read_text("utf-8"))
    except (OSError, ValueError):
        viejo = {}
    if not isinstance(viejo, dict):
        viejo = {}
    nuevo = {**resumen, "cierre": _con_fecha(resumen["cierre"], viejo), "aprendidas": aprendidas, "cuentas": [*db.cuentas(con).values(), "Efectivo"]}
    viejo.pop("actualizado", None)
    if viejo == nuevo:
        return False
    tmp = destino.with_name(".mis-finanzas-widget.tmp")
    tmp.write_text(json.dumps({**nuevo, "actualizado": f"{datetime.now():%Y-%m-%d %H:%M}"}, ensure_ascii=False), "utf-8")
    os.replace(tmp, destino)
    return True
