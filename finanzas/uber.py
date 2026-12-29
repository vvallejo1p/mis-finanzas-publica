"""Viajes de Uber que copiaste de tu historial (privado/viajes_uber.json).

Cada viaje se une solo al cargo del banco que coincide al centavo y en fecha. Si su estado
de cuenta todavía no llega, espera; si dos cargos podrían ser el mismo viaje, no adivina.
"""
import json
from datetime import date

from .categorias import PRIVADO

ARCHIVO = PRIVADO / "viajes_uber.json"
DIAS = 4                                               # lo que puede tardar el banco en registrar el cargo


def puntos(ruta: str) -> list[tuple[float, float]]:
    """La ruta comprimida (polyline de Google) -> [(lat, lon)]."""
    r, i, xy = [], 0, [0, 0]
    while i < len(ruta):
        for j in (0, 1):
            v = k = 0
            while True:
                b = ord(ruta[i]) - 63
                i, v, k = i + 1, v | (b & 31) << k, k + 5
                if b < 32:
                    break
            xy[j] += ~(v >> 1) if v & 1 else v >> 1
        r.append((xy[0] / 1e5, xy[1] / 1e5))
    return r


def rutas() -> list[list[tuple[float, float]]]:
    try:
        return [puntos(v["ruta"]) for v in json.loads(ARCHIVO.read_text())["viajes"] if v.get("ruta")]
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return []


def unir(movs: list) -> dict:
    """{id del movimiento: viaje}. La propina cobrada aparte lleva el mismo viaje con es_propina."""
    try:
        viajes = json.loads(ARCHIVO.read_text())["viajes"]
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("viajes_uber.json no se pudo leer:", e)
        return {}
    cargos = [m for m in movs if m["comercio"] == "Uber" and m["monto"] < 0]
    unidos = {}
    for v in viajes:
        dia, visible = date.fromisoformat(v["dia"]), {k: x for k, x in v.items() if k != "m"}
        for monto, es_propina in ((v["cobro"], False), (v.get("propina"), True)):
            iguales = [m["id"] for m in cargos if monto and m["id"] not in unidos
                       and abs(m["monto"] + monto) < 0.005 and 0 <= (date.fromisoformat(m["fecha"]) - dia).days <= DIAS]
            if len(iguales) == 1:
                unidos[iguales[0]] = {**visible, "es_propina": es_propina}
    return unidos
