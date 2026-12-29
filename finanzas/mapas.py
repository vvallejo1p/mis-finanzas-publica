"""Lugares y mapas, con MapKit de Apple (mapa/mapa.swift). Sin cuenta y sin llaves.

Lo único que sale de tu Mac es el texto que buscas y la zona del mapa. Nunca montos, fechas ni cuentas.
Cada mapa se guarda en data/mapas: verlo otra vez no vuelve a preguntar.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import threading
from pathlib import Path

from .categorias import APP, config
from .db import DB

FUENTE, PROGRAMA = APP / "mapa" / "mapa.swift", APP / "mapa" / "mapa"
CARPETA = DB.parent / "mapas"
TAMANOS = {"ancho": (960, 480), "chico": (480, 420)}
MAX_MAPAS = 300
LEJOS = 60
CANDADO = threading.Lock()


class SinMapa(Exception):
    pass


def _respuesta(texto: str):
    """MapKit a veces escribe avisos suyos antes o después del JSON."""
    for m in re.finditer(r"[\[{]", texto):
        try:
            return json.JSONDecoder().raw_decode(texto, m.start())[0]
        except ValueError:
            pass
    raise ValueError("sin respuesta")


def _correr(peticion: dict):
    with CANDADO:
        try:
            if not PROGRAMA.exists() or PROGRAMA.stat().st_mtime < FUENTE.stat().st_mtime:
                subprocess.run(["/usr/bin/xcrun", "swiftc", "-O", "-suppress-warnings", str(FUENTE), "-o", str(PROGRAMA)],
                               check=True, capture_output=True, timeout=120)
            r = subprocess.run([str(PROGRAMA)], input=json.dumps(peticion).encode(), capture_output=True, timeout=25, check=True)
            return _respuesta(r.stdout.decode("utf-8", "replace"))
        except (OSError, subprocess.SubprocessError, ValueError) as ex:
            raise SinMapa(type(ex).__name__) from ex


def buscar(texto, cerca=None, ciudad=False) -> list[dict]:
    if not (isinstance(texto, str) and re.fullmatch(r"[^\x00-\x1f|$]{2,60}", texto.strip())
            and not re.search(r"\d{5,}|\d\.\d\d\b|[A-ZÑ&]{3,4} ?\d{6}|\bRFC\b", texto, re.I)):      # ni montos, ni RFC, ni cuentas
        raise ValueError("búsqueda")
    if cerca is not None and not (isinstance(cerca, list) and len(cerca) == 2 and all(type(n) in (int, float) for n in cerca) and abs(cerca[0]) <= 85 and abs(cerca[1]) <= 180):
        raise ValueError("zona")
    centro = cerca or (None if ciudad else config().get("mapa_centro"))      # una ciudad de viaje no queda cerca de tu casa
    p = {"buscar": texto.strip(), **({"cerca": centro} if centro else {})}
    r = ciudad and _correr({**p, "calle": True}) or _correr(p) or _correr({**p, "calle": True})
    for l in r:                                            # qué tan lejos queda de tu ciudad
        l["km"] = round(math.hypot((l["lat"] - centro[0]) * 111, (l["lon"] - centro[1]) * 111 * math.cos(math.radians(centro[0])))) if centro else 0
    if ciudad:                                             # la ciudad antes que los hoteles que llevan su nombre
        return sorted(r, key=lambda l: l["n"].casefold() != texto.strip().casefold())
    return sorted(r, key=lambda l: l["km"] > LEJOS)


def dibujar(caja, tamano, oscuro) -> dict:
    """caja: [x, y, ancho] de 0 a 1 sobre el mundo en Mercator. -> {img}: el nombre del mapa."""
    w, h = TAMANOS[tamano]
    if not (isinstance(caja, list) and len(caja) == 3 and all(type(n) in (int, float) and 0 <= n <= 1 for n in caja) and caja[2] >= 3e-6):
        raise ValueError("zona")
    x, y, ancho = (round(n, 9) for n in caja)
    if x + ancho > 1 or y + ancho * h / w > 1:
        raise ValueError("zona")
    p = {"caja": [x, y, ancho, ancho * h / w], "w": w, "h": h, "oscuro": oscuro is True}
    clave = hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:16]
    png = imagen(clave)
    if not png.exists():
        CARPETA.mkdir(mode=0o700, parents=True, exist_ok=True)
        _correr({**p, "foto": str(png)})
        png.chmod(0o600)
        for viejo in sorted(CARPETA.glob("*.png"), key=lambda f: f.stat().st_mtime, reverse=True)[MAX_MAPAS:]:
            viejo.unlink(missing_ok=True)
    return {"img": clave}


# ---------- hojas para el iPhone: tus zonas ya dibujadas, porque allá no hay quien las pida ----------
HOJAS = DB.parent / "mapas-iphone"
METRO, LADO = 1 / 37.9e6, 1000
NIVELES = (1.2, 3, 8, 20, 60, 200, 800, 3000)              # metros por punto


def hojas(lugares: list[tuple[float, float]], niveles=NIVELES) -> list[list[float]]:
    """[(lat, lon)] -> cajas [x, y, ancho]. En cada nivel, los lugares cercanos comparten hoja, y siempre sobra orilla para moverse."""
    puntos = sorted({((lon + 180) / 360, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2) for lat, lon in lugares if abs(lat) < 85 and abs(lon) <= 180})
    r = [[0, 0, 1]] if puntos else []
    for nivel in reversed(niveles):
        w, faltan = nivel * LADO * METRO, puntos
        while faltan:
            grupo = [faltan[0]]
            for p in faltan[1:]:
                g = grupo + [p]
                if all(max(q[i] for q in g) - min(q[i] for q in g) <= w * .45 for i in (0, 1)):
                    grupo = g
            faltan = [p for p in faltan if p not in grupo]
            r.append([round(min(1 - w, max(0, (max(q[i] for q in grupo) + min(q[i] for q in grupo)) / 2 - w / 2)), 9) for i in (0, 1)] + [round(w, 9)])
    return r


def hojas_de_rutas(rutas: list[list[tuple[float, float]]]) -> list[list[float]]:
    """Todo el camino a nivel de calle, y con más detalle donde empieza y donde termina."""
    camino = []
    for r in rutas:
        for (a, b), (c, d) in zip(r, r[1:]):                 # en una recta larga hay pocos puntos: se agregan cada 700 m
            n = max(1, math.ceil(math.hypot((c - a) * 111000, (d - b) * 111000) / 700))
            camino += [(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n + 1)]
    puntas = [p for r in rutas if r for p in (r[0], r[-1])]
    return hojas(camino, NIVELES[1:]) + hojas(puntas, NIVELES[:1])[1:]


def hoja(caja: list[float], oscuro: bool) -> bytes:
    """JPEG de esa zona. Se guarda: solo la primera vez le pregunta a Apple."""
    clave = hashlib.sha256(json.dumps([caja, LADO, oscuro]).encode()).hexdigest()[:16]
    jpg, png = HOJAS / f"{clave}.jpg", HOJAS / f"{clave}.png"
    if not jpg.exists():
        HOJAS.mkdir(mode=0o700, parents=True, exist_ok=True)
        _correr({"caja": [*caja, caja[2]], "w": LADO, "h": LADO, "oscuro": oscuro, "foto": str(png)})
        try:
            subprocess.run(["/usr/bin/sips", "-s", "format", "jpeg", "-s", "formatOptions", "38", str(png), "--out", str(jpg)], check=True, capture_output=True, timeout=25)
        except (OSError, subprocess.SubprocessError) as ex:
            jpg.unlink(missing_ok=True)
            raise SinMapa(type(ex).__name__) from ex
        finally:
            png.unlink(missing_ok=True)
        jpg.chmod(0o600)
    return jpg.read_bytes()


def limpiar_hojas(cajas: list[list[float]]):
    """Las de lugares que ya no están."""
    usa = {hashlib.sha256(json.dumps([c, LADO, o]).encode()).hexdigest()[:16] for c in cajas for o in (True, False)}
    for f in HOJAS.glob("*.jpg"):
        if f.stem not in usa:
            f.unlink(missing_ok=True)


def imagen(clave: str) -> Path:
    return CARPETA / f"{clave}.png"
