"""La app dentro de tu iPhone, sin internet ni servidores: la Mac deja una copia cifrada en tu iCloud (carpeta de Scriptable)
y recoge, también cifrado, lo que cambies en el teléfono. La clave no se guarda: de ella sale la llave, y esa se queda en privado/."""
from __future__ import annotations

import base64
import ctypes
import gzip
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
import unicodedata
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote

from . import db, historial, mapas, uber
from .categorias import APP, PRIVADO

CARPETA = Path(os.environ.get("MISFINANZAS_TELEFONO") or Path.home() / "Library/Mobile Documents/iCloud~dk~simonbs~Scriptable/Documents")
AJUSTES = PRIVADO / "telefono.json"
NOMBRE = "Mis Finanzas app"
VUELTAS = 600_000
MIN_CLAVE = 10
MAX_BYTES = 4_000_000
MAX_ESTADO = 60_000_000
ICONO = re.compile(r"\A// Variables used by Scriptable\.\n//[^\n]*\n// icon-color[^\n]*\n")
CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; "
       "connect-src 'none'; form-action 'none'")
_64 = lambda b: base64.b64encode(b).decode()


# ---------- cifrado: AES-256 de macOS, con un sello HMAC para notar si algo cambió ----------
def _aes(cifrar: bool, llave: bytes, iv: bytes, datos: bytes) -> bytes:
    lib = ctypes.CDLL("/usr/lib/libSystem.dylib")
    lib.CCCrypt.argtypes = [ctypes.c_uint32] * 3 + [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t,
                                                    ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    lib.CCCrypt.restype = ctypes.c_int32
    sale, n = ctypes.create_string_buffer(len(datos) + 16), ctypes.c_size_t()
    if lib.CCCrypt(0 if cifrar else 1, 0, 1, llave, 32, iv, datos, len(datos), sale, len(sale), ctypes.byref(n)):
        raise ValueError("no se pudo cifrar" if cifrar else "no se pudo abrir")
    return sale.raw[:n.value]


def cerrar(obj, k: dict, para: str, **aparte) -> str:
    """«para» (copia o cambios) va en el sello: un archivo no puede hacerse pasar por el otro."""
    llave, iv = base64.b64decode(k["llave"]), secrets.token_bytes(16)
    c = _aes(True, llave[:32], iv, gzip.compress(json.dumps(obj, ensure_ascii=False).encode()))
    return json.dumps({**aparte, "v": 1, "gz": 1, "sal": k["sal"], "vueltas": k["vueltas"], "iv": _64(iv), "datos": _64(c),
                       "sello": _64(hmac.new(llave[32:], para.encode() + iv + c, hashlib.sha256).digest())})


def abrir(texto: str, k: dict, para: str):
    b, llave = json.loads(texto), base64.b64decode(k["llave"])
    iv, c = base64.b64decode(b["iv"]), base64.b64decode(b["datos"])
    if len(iv) != 16 or not hmac.compare_digest(base64.b64decode(b["sello"]), hmac.new(llave[32:], para.encode() + iv + c, hashlib.sha256).digest()):
        raise ValueError("sello")
    datos = _aes(False, llave[:32], iv, c)
    return json.loads(gzip.decompress(datos) if b.get("gz") else datos)


# ---------- la clave ----------
def _leer() -> dict:
    try:
        return json.loads(AJUSTES.read_text())
    except FileNotFoundError:
        return {"encendido": False, "llaves": []}


def _guardar(a: dict):
    tmp = AJUSTES.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        json.dump(a, f)
    os.replace(tmp, AJUSTES)


def poner_clave(clave: str):
    """Las llaves anteriores se conservan para poder abrir cambios que el teléfono guardó antes de cambiar la clave."""
    if not isinstance(clave, str) or not MIN_CLAVE <= len(clave) <= 200:
        raise ValueError("clave")
    sal = secrets.token_bytes(16)
    llave = hashlib.pbkdf2_hmac("sha256", unicodedata.normalize("NFC", clave).encode(), sal, VUELTAS, 64)
    _guardar({"encendido": True, "llaves": [*_leer()["llaves"][-3:], {"sal": _64(sal), "vueltas": VUELTAS, "llave": _64(llave)}]})
    ESTADO["huella"] = None


def apagar():
    a = _leer()
    _guardar({**a, "encendido": False})
    (CARPETA / (NOMBRE + ".json")).unlink(missing_ok=True)
    _limpiar("")
    ESTADO["mapas"] = {}
    for f in CARPETA.glob(NOMBRE + " mapas *.json"):
        f.unlink(missing_ok=True)
    ESTADO["huella"] = None


def estado() -> dict:
    a, f = _leer(), CARPETA / (NOMBRE + ".json")
    hecha = f"{datetime.fromtimestamp(f.stat().st_mtime):%Y-%m-%d %H:%M}" if a["encendido"] and f.is_file() else ""
    return {"encendido": a["encendido"], "scriptable": CARPETA.is_dir(), "hecha": hecha, "recogidos": ESTADO["recogidos"], "error": ESTADO["error"]}


# ---------- la copia ----------
ESTADO = {"mapas": {}, "mapas_espera": 0.0, "huella": None, "recogidos": 0, "error": "", "malos": set()}


def _escribir(ruta: Path, texto: str):
    tmp = ruta.with_name("." + ruta.name + ".tmp")
    tmp.write_text(texto, "utf-8")
    os.replace(tmp, ruta)


def _limpiar(menos: str):
    """Quita las páginas de versiones anteriores."""
    for f in CARPETA.glob(NOMBRE + "*.html"):
        if f.name != menos and re.fullmatch(re.escape(NOMBRE) + r"( [0-9a-f]{12})?\.html", f.name):
            f.unlink(missing_ok=True)


def pagina() -> str:
    h, js = (APP / "web/index.html").read_text("utf-8"), (APP / "iphone/telefono.js").read_text("utf-8")
    marca = '<meta name="viewport" content="width=device-width, initial-scale=1">'
    if h.count(marca) != 1:
        raise ValueError("página")
    return h.replace(marca, f'{marca}<meta http-equiv="Content-Security-Policy" content="{CSP}"><script>/*TEL_CAJA*/</script><script>{js}</script>')


def _huella(excel: Path, base: Path) -> tuple:
    """Barata: solo fechas de archivos. Si nada cambió, no se vuelve a calcular ni a escribir."""
    fs = [base, base.with_name(base.name + "-wal"), excel, APP / "web/index.html", *sorted((APP / "iphone").glob("*.js")), *sorted(PRIVADO.glob("*.json"))]
    return (str(date.today()), json.dumps(ESTADO["mapas"]), (CARPETA / (NOMBRE + ".json")).exists(), *((f.stat().st_mtime_ns, f.stat().st_size) if f.exists() else 0 for f in fs))


def copiar(con: sqlite3.Connection, excel: Path, base: Path, arma) -> bool:
    """-> si escribió. «arma» devuelve {datos, resico, documentos}."""
    a = _leer()
    if not a["encendido"] or not CARPETA.is_dir() or (h := _huella(excel, base)) == ESTADO["huella"]:
        return False
    _tabla(con)
    todo = {**arma(), "hecha": f"{datetime.now():%Y-%m-%d %H:%M}", "mapas": ESTADO["mapas"],
            "estados": estados(con),
            "recogidos": [[i, bool(d)] for i, d in con.execute("SELECT id, deshecho FROM telefono ORDER BY id DESC LIMIT 2000")]}
    # iCloud baja cada archivo por su lado: la copia dice qué página le toca, y cada versión de la página tiene su propio nombre.
    html = pagina()
    version = hashlib.sha256(html.encode()).hexdigest()[:12]
    guion = CARPETA / (NOMBRE + ".js")
    antes, texto = guion.read_text("utf-8") if guion.is_file() else "", (APP / "iphone/Mis Finanzas app.js").read_text("utf-8")
    icono = ICONO.match(antes)                             # si solo le cambiaste el icono en Scriptable, se respeta
    if ICONO.sub("", antes) != ICONO.sub("", texto):
        _escribir(guion, (icono.group() if icono else ICONO.match(texto).group()) + ICONO.sub("", texto))
    if not (CARPETA / f"{NOMBRE} {version}.html").is_file():
        _escribir(CARPETA / f"{NOMBRE} {version}.html", html)
    _escribir(CARPETA / (NOMBRE + ".json"), cerrar(todo, a["llaves"][-1], "copia", pagina=version))
    _limpiar(f"{NOMBRE} {version}.html")
    ESTADO["huella"] = (*h[:2], True, *h[3:])
    return True


def preparar_mapas(con: sqlite3.Connection):
    """Tus mapas ya dibujados, en un archivo por tema: el iPhone solo abre el que usa. La primera vez tarda; va en su propio hilo."""
    a = _leer()
    if not a["encendido"] or not CARPETA.is_dir() or time.time() < ESTADO["mapas_espera"]:
        return
    lugares = []
    for clave, valor in db.ajustes(con).items():
        if clave.startswith("lugar_") and valor and valor != "no":
            v = json.loads(valor)
            lugares.append((v["lat"], v["lon"]))
    zonas, viajes, k, listos = mapas.hojas(lugares), mapas.hojas_de_rutas(uber.rutas()), a["llaves"][-1], {}
    try:                                                   # tus viajes de Uber van aparte: solo se bajan si abres uno
        for tema, cajas in (("oscuro", zonas), ("claro", zonas), ("viajes", viajes)):
            if not cajas:
                continue
            version = hashlib.sha256(json.dumps([cajas, tema, k["sal"], mapas.LADO]).encode()).hexdigest()[:12]
            r = CARPETA / f"{NOMBRE} mapas {version}.json"
            if not r.is_file():
                todo = [{"c": c, "i": _64(mapas.hoja(c, tema == "oscuro"))} for c in cajas]
                if _leer()["llaves"][-1]["sal"] != k["sal"] or not _leer()["encendido"]:      # cambiaste la clave mientras se dibujaban
                    return
                _escribir(r, cerrar(todo, k, "mapas"))
            listos[tema] = version
    except mapas.SinMapa as ex:                              # sin internet: se intenta más tarde
        ESTADO["mapas_espera"] = time.time() + 600
        print("Mapas para el iPhone: Apple Maps no contestó:", ex)
        return
    if listos != ESTADO["mapas"]:
        ESTADO["mapas"] = listos
        mapas.limpiar_hojas(zonas + viajes)


def limpiar_mapas():
    """Los de antes se quitan cuando la copia ya apunta a los nuevos."""
    usa = {f"{NOMBRE} mapas {v}.json" for v in ESTADO["mapas"].values()}
    for f in CARPETA.glob(NOMBRE + " mapas *.json") if usa else ():
        if f.name not in usa:
            f.unlink(missing_ok=True)


# ---------- lo que cambiaste en el teléfono ----------
def _tabla(con: sqlite3.Connection):
    con.execute("CREATE TABLE IF NOT EXISTS telefono (id INTEGER PRIMARY KEY, deshecho INTEGER, historial INTEGER)")
    con.execute("CREATE TABLE IF NOT EXISTS telefono_estados (id TEXT PRIMARY KEY, nombre TEXT, sha256 TEXT, cuando TEXT DEFAULT (datetime('now','localtime')))")


def estados(con: sqlite3.Connection) -> list[dict]:
    """Los últimos PDF que mandaste desde el iPhone y qué salió de cada uno. Sin «fin», la Mac no lo pudo leer."""
    return [dict(zip(("nombre", "cuenta", "fin", "cuadra"), r)) for r in con.execute(
        "SELECT t.nombre, a.cuenta, a.fin, a.cuadra FROM telefono_estados t LEFT JOIN archivos a ON a.sha256=t.sha256 ORDER BY t.cuando DESC, t.rowid DESC LIMIT 5")]


def recoger_estados(con: sqlite3.Connection, subir) -> int:
    """Abre los estados de cuenta que mandaste, los guarda en tu carpeta privada y solo entonces los borra de iCloud."""
    a, n = _leer(), 0
    if not a["encendido"]:
        return 0
    _tabla(con)
    for f in sorted(CARPETA.glob(NOMBRE + " estado *.json")):
        if not (m := re.fullmatch(re.escape(NOMBRE) + r" estado ([0-9a-f]{16})\.json", f.name)) or f.stat().st_size > MAX_ESTADO:
            continue
        try:
            texto = f.read_text("utf-8")
            sal = json.loads(texto)["sal"]
            e = abrir(texto, next(k for k in a["llaves"] if k["sal"] == sal), "estado")
            if e["id"] != m[1] or not isinstance(e["nombre"], str):
                raise ValueError("estado")
            pdf = base64.b64decode(e["pdf"], validate=True)
        except (ValueError, KeyError, TypeError, StopIteration, OSError) as ex:   # a medio bajar o dañado: se queda ahí y se vuelve a intentar
            if f.name not in ESTADO["malos"]:
                ESTADO["malos"].add(f.name)
                print("No pude abrir un estado del iPhone:", type(ex).__name__)
            continue
        if not con.execute("SELECT 1 FROM telefono_estados WHERE id=?", (m[1],)).fetchone():
            r = subir(quote(e["nombre"]), pdf)
            con.execute("INSERT INTO telefono_estados (id, nombre, sha256) VALUES (?,?,?)", (m[1], r.get("nombre") or e["nombre"][:120], hashlib.sha256(pdf).hexdigest()))
            con.commit()
            n += 1
        f.unlink(missing_ok=True)
    return n


def _valido(c) -> bool:
    return (isinstance(c, dict) and type(c.get("id")) is int and 0 < c["id"] < 2**53 and type(c.get("deshecho")) is bool
            and c.get("tipo") in ("ajuste", "categoria", "comercio", "apartado") and isinstance(c.get("clave"), str) and len(c["clave"]) <= 200
            and re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", str(c.get("cuando"))) is not None)


def _despues(con: sqlite3.Connection, tipo: str, clave: str, cuando: str) -> bool:
    """¿Cambiaste lo mismo en la Mac más tarde? Para la categoría de un movimiento también cuenta la de su comercio."""
    pares = [(tipo, clave)]
    if tipo == "categoria" and (m := con.execute("SELECT comercio FROM movimientos WHERE id=?", (clave,)).fetchone()):
        pares.append(("comercio", json.dumps(["comercio:" + m[0], m[0]], ensure_ascii=False)))
    return any(con.execute("SELECT 1 FROM historial WHERE tipo=? AND clave=? AND cuando>? AND deshecho=0", (*p, cuando)).fetchone() for p in pares)


def recoger(con: sqlite3.Connection, aplicar) -> int:
    """Aplica cada cambio una sola vez. Si en la Mac cambiaste lo mismo después, se queda lo de la Mac.
    aplicar(con, cambio) -> su renglón del historial, o None si no cambió nada."""
    a, n = _leer(), 0
    if not a["encendido"]:
        return 0
    _tabla(con)
    mal = False
    for k in a["llaves"]:
        r = CARPETA / f"{NOMBRE} cambios {base64.b64decode(k['sal']).hex()[:8]}.json"
        if not r.is_file() or r.stat().st_size > MAX_BYTES:
            continue
        try:
            cola = abrir(r.read_text("utf-8"), k, "cambios")
            if not isinstance(cola, list) or len(cola) > 5000:
                raise ValueError("cambios")
        except (ValueError, KeyError, TypeError) as ex:      # a medio bajar o dañado: se queda ahí y se vuelve a intentar
            if ESTADO["error"] != "archivo":
                print("No pude leer los cambios del iPhone:", type(ex).__name__)
            ESTADO["error"], mal = "archivo", True
            continue
        for c in cola:
            if not _valido(c):
                continue
            ya = con.execute("SELECT deshecho, historial FROM telefono WHERE id=?", (c["id"],)).fetchone()
            if ya and bool(ya[0]) == c["deshecho"]:
                continue
            h = ya[1] if ya else None
            try:
                if ya and h:
                    historial.alternar(con, h)
                    n += 1
                elif not c["deshecho"]:
                    clave = json.dumps(["comercio:" + c["clave"], c["clave"]], ensure_ascii=False) if c["tipo"] == "comercio" else c["clave"]
                    if not _despues(con, c["tipo"], clave, c["cuando"]):
                        h = aplicar(con, c)
                        n += h is not None
                        if h:                          # con la hora en que lo hiciste, no en la que llegó
                            con.execute("UPDATE historial SET cuando=? WHERE id=?", (c["cuando"], h))
            except (ValueError, KeyError, TypeError, AttributeError, historial.NoSePuede) as ex:
                print("Un cambio del iPhone no se pudo aplicar:", type(ex).__name__)
            con.execute("INSERT OR REPLACE INTO telefono (id, deshecho, historial) VALUES (?,?,?)", (c["id"], c["deshecho"], h))
            con.commit()
    if not mal:
        ESTADO["error"] = ""
    ESTADO["recogidos"] += n
    return n
