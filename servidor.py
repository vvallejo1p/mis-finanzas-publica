#!/usr/bin/env python3
"""Dashboard local: http://127.0.0.1:8765  (solo accesible desde tu Mac).

    python3 servidor.py

Al arrancar importa en segundo plano los PDFs nuevos de mis-datos/estados/. Mientras el dashboard
está abierto la página avisa cada minuto que sigue viva; si pasan APAGADO_MIN minutos sin
noticias de ella, el servidor se apaga solo (así la app del Dock no deja nada corriendo).

Escuchar solo en 127.0.0.1 no basta: cualquier página abierta en tu navegador puede intentar
hablarle. Por eso cada petición pasa por Handler._revisar() antes de tocar tus datos.

Acceso desde tu celular (opcional): con "acceso_privado" en mis-datos/privado/config.json acepta además lo
que llegue por Tailscale Serve, solo de tu usuario. Sigue escuchando únicamente en 127.0.0.1.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from finanzas import archivo, db, historial, iphone, mapas, resico, telefono, widget, uber
from finanzas.categorias import REGLAS, REGLAS_USUARIO, config, regla_de_comercio

APP = Path(__file__).resolve().parent
WEB = APP / "web"

# Algunas categorías cambian el tipo: moverlas ahí las saca de gastos/ingresos.
TIPO_POR_CATEGORIA = {"Entre mis cuentas": "interno", "Pago de tarjeta": "interno", "Inversión": "inversion",
                      **config().get("tipo_por_categoria", {})}

DEMO = os.environ.get("MISFINANZAS_DEMO") == "1"      # datos inventados: lo enciende demo.py
SOLO_LECTURA = False
APAGADO_MIN = 15
MAX_JSON = 64 * 1024
MAX_FOTO = 1024 * 1024
MAX_FOTOS = 600
MAX_HEIC = 25 * 1024 * 1024
FOTOS = db.DB.parent / "fotos"
MAX_PDF = 40 * 1024 * 1024
AJUSTE_VALIDO = re.compile(r"equipo|frente_\d{4}-\d{2}-\d{2}_[a-z0-9]{6,12}|fondo_monto|fondo_ahorro|pago_tc_\d{4}-\d{2}-\d{2}|tope_[^\x00-\x1f<>]{1,60}|"
                           r"cancelada_[^\x00-\x1f<>]{1,90}|(recordatorio|meta|anotado|pendiente|viaje)_[a-z0-9]{6,12}|"
                           r"factura_([a-f0-9]{16}|anotado_[a-z0-9]{6,12})|facturable_[^\x00-\x1f<>]{1,90}|(ingreso|cierre|firma)_\d{4}-\d{2}|paso_[a-f0-9]{16}|anoto_todo|"
                           r"sinestado_[a-z0-9_]{2,40}_\d{4}-\d{2}|reparto_[A-Za-z0-9-]{4,40}|"
                           r"lugar_([a-f0-9]{16}|anotado_[a-z0-9]{6,12}|[A-ZÑ0-9 ]{3,15})|(historia|plaza)_[a-z0-9]{6,12}|aviso_(sat_\d{6}|factura_\d{4}-\d{2})|postal_[a-z0-9]{6,12}~[A-ZÑ0-9 ]{2,40}|(visita|compra)_([a-f0-9]{16}|anotado_[a-z0-9]{6,12})|boleto_([a-f0-9]{16}|anotado_[a-z0-9]{6,12})|(sellos|poster)_[^\x00-\x1f<>]{1,90}")
IMPORTANDO = threading.Lock()


def acceso_privado() -> tuple[str, str] | None:
    """(dirección, usuario) de Tailscale. Si falta cualquiera de los dos, el acceso está apagado."""
    a = config().get("acceso_privado") or {}
    direccion, usuario = str(a.get("direccion") or "").strip().lower(), str(a.get("usuario") or "").strip().lower()
    if DEMO or not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)*\.ts\.net", direccion) or "@" not in usuario:
        return None
    return direccion, usuario


ACCESO = acceso_privado()
ESTADO = {"importando": False, "salida": "", "iphone": 0, "iphone_malos": [], "iphone_leidos": None,   # None = aún no se ha podido leer
          "ultimo_contacto": time.time()}


def datos() -> dict:
    llegaron, leidos = ESTADO["iphone"], ESTADO["iphone_leidos"]     # antes que la base: así nunca dice "leído" de más
    con = db.conectar()
    movs = [dict(r) for r in con.execute(
        "SELECT id, cuenta, fecha, descripcion, detalle, referencia, monto, comercio,"
        " COALESCE(categoria_manual, categoria) AS categoria, tipo,"
        " categoria_manual IS NOT NULL AS manual, revisar FROM movimientos ORDER BY fecha DESC, id")]
    for m in movs:
        if m["categoria"] in TIPO_POR_CATEGORIA:
            m["tipo"] = TIPO_POR_CATEGORIA[m["categoria"]]
        elif m["manual"] and m["tipo"] in ("interno", "inversion"):   # lo sacaste a mano de "entre mis cuentas"
            m["tipo"] = "gasto" if m["monto"] < 0 else "ingreso"
    archivos = [dict(r) for r in con.execute(
        "SELECT nombre, cuenta, inicio, fin, cuadra, saldo_final FROM archivos ORDER BY cuenta, inicio")]
    cortes = [dict(r) for r in con.execute("SELECT * FROM cortes ORDER BY cuenta, corte")]
    reglas = json.loads(REGLAS.read_text())["reglas"]
    if REGLAS_USUARIO.exists():
        reglas += json.loads(REGLAS_USUARIO.read_text())["reglas"]
    categorias = sorted({r["categoria"] for r in reglas} | {m["categoria"] for m in movs} | {"Por clasificar"})
    return {"movimientos": movs, "archivos": archivos, "cortes": cortes, "categorias": categorias, "cuentas": db.cuentas(con), "impuestos": con_impuestos(), "ciudades": config().get("ciudades_banco", []), "cliente": config().get("cliente", "tu cliente"),
            "importando": ESTADO["importando"], "salida_importar": ESTADO["salida"], "demo": DEMO, "metas_mes": True, "frentes": True, "pasos": True, "solo_lectura": SOLO_LECTURA, "iphone": llegaron, "iphone_leidos": leidos, "iphone_malos": ESTADO["iphone_malos"], "telefono": None if DEMO or SOLO_LECTURA else telefono.estado(), "ajustes": db.ajustes(con), "historial": historial.lista(con), "viajes_uber": {} if DEMO else uber.unir(movs)}


def cambiar_categoria(body: dict) -> dict:
    con = db.conectar()
    m = con.execute("SELECT * FROM movimientos WHERE id=?", (body["id"],)).fetchone()
    if not m:
        return {"ok": False, "error": "no existe"}
    cat = body["categoria"]
    if not isinstance(cat, str) or not re.fullmatch(r"[^\x00-\x1f<>]{1,60}", cat):
        return {"ok": False, "error": "categoría no válida"}
    if body.get("todos"):
        # Regla nueva por comercio: aplica a este y a los futuros PDFs.
        tipo, clave = "comercio", json.dumps(["comercio:" + m["comercio"], m["comercio"]], ensure_ascii=False)
        antes = historial.leer(con, tipo, clave)
        regla_de_comercio(m["comercio"], cat, TIPO_POR_CATEGORIA.get(cat))
        con.execute("UPDATE movimientos SET categoria_manual=NULL WHERE comercio=?", (m["comercio"],))
        db.reclasificar(con)
    else:
        tipo, clave = "categoria", m["id"]
        antes = historial.leer(con, tipo, clave)
        con.execute("UPDATE movimientos SET categoria_manual=? WHERE id=?", (cat, body["id"]))
        con.commit()
    return {"ok": True, "cambio": historial.anotar(con, tipo, clave, antes, historial.leer(con, tipo, clave))}


def importar() -> dict:
    with IMPORTANDO:        # dos importaciones a la vez se estorbarían
        return _importar()


def _importar() -> dict:
    ESTADO["importando"] = True
    try:
        r = subprocess.run([sys.executable, str(APP / "importar.py")], capture_output=True, text=True, cwd=APP)
        salida = (r.stdout + r.stderr).strip()
        # Solo vale la pena mostrar el resultado si hubo PDFs nuevos o problemas.
        sin_novedad = ("ya importado", "movimientos en la base", "No hay PDFs")
        ESTADO["salida"] = "" if all(any(s in l for s in sin_novedad) or not l.strip()
                                     for l in salida.splitlines()) else salida
        return {"ok": r.returncode == 0, "salida": salida}
    finally:
        ESTADO["importando"] = False


def subir(nombre: str, datos: bytes) -> dict:
    """Guarda un PDF arrastrado al dashboard en la carpeta de estados (no lo importa todavía)."""
    nombre = re.sub(r"[\x00-\x1f/\\:]", "_", Path(unquote(nombre)).name).lstrip(".")[-120:]
    if not nombre.lower().endswith(".pdf") or not datos.startswith(b"%PDF-"):
        return {"ok": False, "error": f"{nombre or 'El archivo'} no es un PDF"}
    destino = (APP / config().get("carpeta_estados", "mis-datos/estados")).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / nombre
    if ruta.exists() and ruta.read_bytes() != datos:   # mismo nombre, otro archivo: no lo pisamos
        ruta = destino / f"{ruta.stem} ({time.strftime('%Y%m%d-%H%M%S')}).pdf"
    ruta.write_bytes(datos)
    return {"ok": True, "nombre": ruta.name}


def recordatorio_valido(valor: str) -> bool:
    """Un pago que agregaste a mano: {nombre, monto, fecha, cada: 0 una vez | 1 mes | 12 año}. Vacío = borrado."""
    if not valor:
        return True
    if len(valor) > 300:
        return False
    r = json.loads(valor)
    date.fromisoformat(r["fecha"])
    return (set(r) == {"nombre", "monto", "fecha", "cada"} and isinstance(r["nombre"], str) and 0 < len(r["nombre"].strip()) <= 60
            and type(r["monto"]) in (int, float) and 0 < r["monto"] < 1e7 and type(r["cada"]) is int and r["cada"] in (0, 1, 12))


def _numero(v, tope: float, cero: bool = False) -> bool:
    return type(v) in (int, float) and (0 <= v if cero else 0 < v) and v < tope


def _nombre(v) -> bool:
    return isinstance(v, str) and 0 < len(v.strip()) <= 60


def meta_valida(valor: str) -> bool:
    """Una meta de ahorro: {nombre, monto, llevo, fecha}, y si quieres {icono, foto, desde, base}: desde qué día y con cuánto
    empezaste, para medir tu paso. {nace, lograda, mes}: cuándo la creaste, cuándo la juntaste y cuánto echaste cada mes. Vacío = borrada."""
    if not valor:
        return True
    if len(valor) > 6000:
        return False
    r = json.loads(valor)
    date.fromisoformat(r["fecha"])
    for k in ("nace", "lograda"):
        date.fromisoformat(r.get(k, r["fecha"]))
    mes = r.get("mes", {})
    date.fromisoformat(r.get("desde", r["fecha"]))
    return ({"nombre", "monto", "llevo", "fecha"} <= set(r) <= {"nombre", "monto", "llevo", "fecha", "icono", "foto", "desde", "base", "nace", "lograda", "mes"}
            and isinstance(mes, dict) and all(re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", k) and _numero(v, 1e8, True) for k, v in mes.items())
            and _nombre(r["nombre"]) and _numero(r["monto"], 1e8) and _numero(r["llevo"], 1e8, True)
            and r.get("icono", "cochinito") in ("cochinito", "maleta", "casa", "frasco", "polaroid", "rompe")
            and re.fullmatch(r"[a-f0-9]{16}", r.get("foto", "0" * 16)) is not None and _numero(r.get("base", 0), 1e8, True))


def viaje_valido(valor: str) -> bool:
    """Un viaje para el pasaporte: {nombre, de, a}, y si quieres {antes}: lo que pagaste antes de salir, y {casa}: de dónde saliste y a dónde regresaste. Vacío = borrado."""
    if not valor:
        return True
    r = json.loads(valor) if len(valor) <= 700 else {}
    return ({"nombre", "de", "a"} <= set(r) <= {"nombre", "de", "a", "antes", "casa"} and _nombre(r["nombre"]) and len(r["nombre"]) <= 30
            and date.fromisoformat(r["de"]) <= date.fromisoformat(r["a"]) and _numero(r.get("antes", 0), 1e7, True)
            and ("casa" not in r or bool(r["casa"]) and r["casa"] != "no" and lugar_valido(json.dumps(r["casa"]))))


def historia_valida(valor: str) -> bool:
    """Lo que pasó detrás de unos gastos: {n: nombre, t: texto, g: [ids de gastos], r: [ids de lo que te regresaron]}. Vacío = borrada."""
    if not valor:
        return True
    r = json.loads(valor) if len(valor) <= 6000 else None
    ids = lambda L, menos: (isinstance(L, list) and menos <= len(L) <= 80 and all(isinstance(g, str) and re.fullmatch(r"[a-f0-9]{16}|anotado_[a-z0-9]{6,12}", g) for g in L)
                            and len(set(L)) == len(L))
    return (isinstance(r, dict) and {"n", "t", "g"} <= set(r) <= {"n", "t", "g", "r"} and _nombre(r["n"]) and isinstance(r["t"], str) and len(r["t"]) <= 400
            and ids(r["g"], 1) and ids(r.get("r", []), 0))


def lugar_valido(valor: str) -> bool:
    """Dónde queda un comercio: {n: nombre, d: dirección, c: ciudad, lat, lon}. "no" = no es un lugar. Vacío = sin poner."""
    if valor in ("", "no"):
        return True
    r = json.loads(valor) if len(valor) <= 500 else None
    return (isinstance(r, dict) and set(r) == {"n", "d", "c", "lat", "lon"} and all(isinstance(r[k], str) and len(r[k]) <= 160 for k in "ndc") and r["n"] != ""
            and type(r["lat"]) in (int, float) and abs(r["lat"]) <= 85 and type(r["lon"]) in (int, float) and abs(r["lon"]) <= 180)


def plaza_valida(valor: str) -> bool:
    """Una plaza comercial: un lugar más "p", la palabra con la que sale en tus estados (o vacía). Vacío = la quitaste."""
    if not valor:
        return True
    r = json.loads(valor) if len(valor) <= 600 else None
    return (isinstance(r, dict) and isinstance(p := r.pop("p", None), str) and re.fullmatch(r"([A-ZÑ0-9][A-ZÑ0-9 ]{2,19})?", p) is not None
            and lugar_valido(json.dumps(r)))


def equipo_valido(valor: str) -> bool:
    """Tu equipo en la liga: {n: nombre, a: color, b: color, p: diseño de la playera}. Vacío = el original."""
    if not valor:
        return True
    r = json.loads(valor) if len(valor) <= 160 else None
    return (isinstance(r, dict) and set(r) == {"n", "a", "b", "p"} and _nombre(r["n"]) and len(r["n"]) <= 24
            and all(isinstance(r[c], str) and re.fullmatch(r"#[0-9a-f]{6}", r[c]) for c in "ab")
            and r["p"] in ("liso", "rayas", "aros", "mitad", "banda"))


def documentos() -> dict:
    """El archivero. En el demo va vacío: nunca lista tus carpetas."""
    if DEMO:
        return {}
    c = config()
    return archivo.indice(APP / c.get("carpeta_archivo", "mis-datos/archivo"), APP / c.get("carpeta_estados", "mis-datos/estados"), db.conectar())


def documento(clave) -> Path:
    if not (isinstance(clave, str) and re.fullmatch(r"[a-f0-9]{16}", clave) and (d := documentos().get(clave))):
        raise Rechazo(404, "no encontrado")
    return d[0]


def poster_valido(valor: str) -> bool:
    """El cartel de una suscripción: {n: nombre que le pusiste, f: figura}. Al menos uno de los dos. Vacío = el original."""
    if not valor:
        return True
    r = json.loads(valor) if len(valor) <= 120 else None
    return (isinstance(r, dict) and bool(r) and set(r) <= {"n", "f"} and ("n" not in r or _nombre(r["n"]) and len(r["n"]) <= 30)
            and re.fullmatch(r"[a-z]{2,12}", r.get("f", "avion")) is not None)


def guardar_foto(imagen) -> str:
    """Guarda la foto de una meta o de un viaje en data/fotos y -> su nombre. La página ya la mandó chica y sin ubicación."""
    datos = base64.b64decode(imagen, validate=True) if isinstance(imagen, str) else b""
    if not (datos.startswith(b"\xff\xd8\xff") and datos.endswith(b"\xff\xd9")):
        raise Rechazo(400, "solo fotos JPG")
    nombre = hashlib.sha256(datos).hexdigest()[:16]
    FOTOS.mkdir(mode=0o700, parents=True, exist_ok=True)
    f = FOTOS / f"{nombre}.jpg"
    if not f.exists():
        if sum(1 for _ in FOTOS.glob("*.jpg")) >= MAX_FOTOS:
            raise Rechazo(413, "demasiadas fotos")
        f.write_bytes(datos)
        f.chmod(0o600)
    return nombre


def heic_a_jpg(datos: bytes) -> bytes:
    """Las fotos del iPhone (HEIC) no las abre Chrome: la Mac las convierte. No guarda nada; los archivos de paso se borran."""
    if not re.match(rb"....ftyp(heic|heix|hevc|heim|heis|mif1|msf1)", datos[:12], re.S):
        raise Rechazo(400, "no es una foto HEIC")
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / "a.heic", Path(d) / "b.jpg"
        a.write_bytes(datos)
        try:
            subprocess.run(["/usr/bin/sips", "-s", "format", "jpeg", "-Z", "1600", str(a), "--out", str(b)], check=True, capture_output=True, timeout=40)
            return b.read_bytes()
        except (OSError, subprocess.SubprocessError) as ex:
            raise Rechazo(400, "no pude abrir esa foto") from ex


def postal_valida(valor: str) -> bool:
    """Una parada de un viaje: {n: nombre, t: texto, f: [fotos], l: lugar, no: no fue parada, si: sí estuve, d: desde qué día y a: hasta cuál, si la agregaste tú}. Todo es opcional. Vacío = como sale de tus gastos."""
    if not valor:
        return True
    r = json.loads(valor) if len(valor) <= 3000 else None
    return (isinstance(r, dict) and bool(r) and set(r) <= {"n", "t", "f", "l", "no", "si", "d", "a"} and ("n" not in r or _nombre(r["n"]) and len(r["n"]) <= 40)
            and isinstance(r.get("t", ""), str) and len(r.get("t", "")) <= 600 and r.get("no", True) is True and r.get("si", True) is True and ("d" not in r or bool(date.fromisoformat(r["d"])))
            and ("a" not in r or 0 < (date.fromisoformat(r["a"]) - date.fromisoformat(r["d"])).days <= 200)
            and isinstance(f := r.get("f", []), list) and len(f) <= 8 and len(set(map(str, f))) == len(f) and all(isinstance(x, str) and re.fullmatch(r"[a-f0-9]{16}", x) for x in f)
            and ("l" not in r or bool(r["l"]) and r["l"] != "no" and lugar_valido(json.dumps(r["l"]))))


def anotado_valido(valor: str) -> bool:
    """Un gasto que anotaste: {nombre, monto, fecha, categoria, cuenta}. Vacío = borrado."""
    if not valor:
        return True
    if len(valor) > 400:
        return False
    r = json.loads(valor)
    date.fromisoformat(r["fecha"])
    return (set(r) == {"nombre", "monto", "fecha", "categoria", "cuenta"} and _nombre(r["nombre"]) and _nombre(r["categoria"])
            and _numero(r["monto"], 1e7) and r["cuenta"] in {*db.cuentas(db.conectar()), "efectivo"})


def pendiente_valido(valor: str) -> bool:
    """Algo por hacer: {texto} y, si quieres, {fecha}. Vacío = ya lo hiciste."""
    if not valor:
        return True
    r = json.loads(valor) if len(valor) <= 400 else {}
    if "fecha" in r and not (isinstance(r["fecha"], str) and re.fullmatch(r"\d{4}-\d\d-\d\d", r["fecha"]) and date.fromisoformat(r["fecha"])):
        return False
    return set(r) - {"fecha"} == {"texto"} and isinstance(r["texto"], str) and re.fullmatch(r"[^\x00-\x1f]{1,140}", r["texto"].strip()) is not None


def reparto_valido(valor: str) -> bool:
    """Lo que ya apartaste de un cobro, solo lo que confirmaste: {fijos|fondo|meta_x: monto}; cayo: 1 = ya te llegó;
    dia = fecha del cobro, para reconocerlo si su factura cambia de folio."""
    if not valor:
        return True
    r = json.loads(valor) if len(valor) <= 900 else None
    return isinstance(r, dict) and all(v == 1 and type(v) is int if k == "cayo" else
                                       isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) if k == "dia" else
                                       re.fullmatch(r"fijos|fondo|meta_[a-z0-9]{6,12}", k) and _numero(v, 1e8) for k, v in r.items())


def boleto_valido(valor: str) -> bool:
    """De dónde a dónde fue un viaje: {de, para}. Vacío = sin ruta."""
    if not valor:
        return True
    r = json.loads(valor) if len(valor) <= 200 else {}
    return set(r) == {"de", "para"} and all(isinstance(v, str) and re.fullmatch(r"[^\x00-\x1f]{1,30}", v.strip()) for v in r.values())


# factura_: "pedir" se puede facturar | "lista" ya la tienes | "no". facturable_: desde qué día ese comercio siempre se factura.
# paso_<id de lo que entró>: el id de lo que salió (solo pasó por tu cuenta) | "no" (son cosas distintas). Vacío = sin contestar.
# sellos_: máximo de visitas al mes a ese comercio (1 a 60). Vacío = sin máximo.
VALIDAR = {**dict.fromkeys(("sellos",), lambda v: re.fullmatch(r"([1-9]|[1-5]\d|60)?", v) is not None), "reparto": reparto_valido, "boleto": boleto_valido, "recordatorio": recordatorio_valido, "meta": meta_valida, "viaje": viaje_valido, "equipo": equipo_valido, "historia": historia_valida, "lugar": lugar_valido, "plaza": plaza_valida, "postal": postal_valida, "visita": lambda v: v in ("", "no"), "compra": lambda v: v in ("", "si", "pago"), "poster": poster_valido, "anotado": anotado_valido, "pendiente": pendiente_valido,
           "paso": lambda v: re.fullmatch(r"([a-f0-9]{16}|no)?", v) is not None,
           "aviso": lambda v: v in ("", "1"), "factura": lambda v: v in ("", "pedir", "lista", "no"), "firma": lambda v: not v or bool(re.fullmatch(r"\d{4}-\d\d-\d\d", v) and date.fromisoformat(v)), "facturable": lambda v: not v or bool(date.fromisoformat(v))}


def ajuste_valido(clave: str, valor: str) -> bool:
    if not AJUSTE_VALIDO.fullmatch(clave):
        return False
    if v := VALIDAR.get(clave.split("_")[0]):
        return v(valor)
    if clave.startswith("ingreso_"):                   # la página lo usa como número
        return re.fullmatch(r"(\d{1,8}(\.\d{1,2})?)?", valor) is not None
    return len(valor) <= 40


def con_impuestos() -> bool:
    """La página de Impuestos es para RESICO. Se apaga con "impuestos": "no" en tu config.json."""
    return config().get("impuestos", "resico") == "resico"


def datos_resico() -> dict:
    if not con_impuestos():
        return {"error": "Impuestos está apagado", "apagado": True}
    excel = ruta_excel()
    try:
        return resico.calcular(excel, db.conectar())
    except Exception as ex:          # Excel abierto a medio guardar, hoja renombrada, etc.
        return {"error": f"No pude leer {excel.name}: {ex}"}


def ruta_excel() -> Path:
    return (APP / config().get("registro_resico", "mis-datos/Registro RESICO.xlsx")).resolve()


def cambiar_ajuste(body: dict) -> dict:
    clave, valor = str(body["clave"]), str(body["valor"])
    if not ajuste_valido(clave, valor):
        raise Rechazo(400, "ajuste no válido")
    con = db.conectar()
    antes = historial.leer(con, "ajuste", clave)
    db.guardar_ajuste(con, clave, valor)
    return {"ok": True, "cambio": historial.anotar(con, "ajuste", clave, antes, valor)}


def cambiar_apartado(body: dict) -> dict:
    con, clave = db.conectar(), str(body["clave"])
    antes = historial.leer(con, "apartado", clave)
    resico.marcar_apartado(con, clave, bool(body["hecho"]))
    return {"ok": True, "cambio": historial.anotar(con, "apartado", clave, antes, "1" if body["hecho"] else None)}


# ---------- la app en tu iPhone ----------
TELEFONO = threading.RLock()


def aplicar_del_telefono(con, c: dict) -> int | None:
    """Pasa por las mismas revisiones que un cambio hecho aquí. -> su renglón en el historial."""
    if c["tipo"] == "ajuste":
        if not ajuste_valido(c["clave"], str(c["despues"] or "")):
            raise ValueError("ajuste no válido")
        r = cambiar_ajuste({"clave": c["clave"], "valor": c["despues"] or ""})
    elif c["tipo"] == "apartado":
        r = cambiar_apartado({"clave": c["clave"], "hecho": bool(c["despues"])})
    elif c["tipo"] == "categoria":
        r = cambiar_categoria({"id": c["clave"], "categoria": c["despues"]})
    else:
        m = con.execute("SELECT id FROM movimientos WHERE comercio=? ORDER BY id=? DESC LIMIT 1", (c["clave"], str(c["pide"]["id"]))).fetchone()
        if not m:
            raise ValueError("comercio")
        r = cambiar_categoria({"id": m["id"], "categoria": c["pide"]["categoria"], "todos": True})
    if not r["ok"]:
        raise ValueError(r["error"])
    return r["cambio"] and r["cambio"]["id"]


def copia_telefono() -> dict:
    # Los documentos se listan, pero solo se abren en la Mac: los archivos no viajan.
    return {"datos": datos(), "resico": datos_resico(), "documentos": [{**d, "se_abre": False} for _, d in documentos().values()]}


def _telefono():
    con = db.conectar()
    try:
        telefono.recoger(con, aplicar_del_telefono)
        if not ESTADO["importando"] and ESTADO["iphone_leidos"] is not None:
            telefono.copiar(con, ruta_excel(), db.DB, copia_telefono)
    finally:
        con.close()


def estados_del_telefono():
    """PDF que mandaste desde el iPhone: se guardan con los demás y se leen. Va fuera del candado porque leer tarda."""
    con = db.conectar()
    try:
        if telefono.recoger_estados(con, subir):
            importar()
            telefono.ESTADO["recogidos"] += 1             # la página abierta se entera y se recarga
            telefono.ESTADO["huella"] = None
    finally:
        con.close()


def vigilar_telefono():
    """Cada 20 s: recoge lo que cambiaste en el iPhone y, si algo es distinto, le deja una copia nueva."""
    aviso = ""
    while True:
        try:
            con = db.conectar()
            try:
                telefono.preparar_mapas(con)
            finally:
                con.close()
            with TELEFONO:
                _telefono()
            telefono.limpiar_mapas()
            estados_del_telefono()
            aviso = ""
        except Exception as ex:
            if aviso != type(ex).__name__:
                aviso = type(ex).__name__
                print("No pude ponerme al día con el iPhone:", type(ex).__name__)
        time.sleep(20)


def vigilar_iphone():
    """Revisa cada 20 s lo que anotaste en el iPhone. Va en su propio hilo: si iCloud tarda, la app no espera."""
    aviso = ""
    while True:
        try:
            con = db.conectar()
            try:
                r = iphone.importar(con)
            finally:
                con.close()
            ESTADO["iphone_leidos"] = r.get("leidos", [])
            ESTADO["iphone"] += r["nuevos"]
            ESTADO["iphone_malos"] = r["malos"]
            aviso = ""
        except Exception as ex:                        # sin permiso de iCloud, base ocupada…: se reintenta
            if type(ex).__name__ != aviso:
                aviso = type(ex).__name__
                print("No pude leer los gastos del iPhone:", aviso)
        time.sleep(20)


def vigilar_inactividad(server: ThreadingHTTPServer):
    while True:
        time.sleep(30)
        if time.time() - ESTADO["ultimo_contacto"] > APAGADO_MIN * 60 and not ESTADO["importando"]:
            print("Sin actividad: apagando.")
            server.shutdown()
            return


def politica(html: bytes) -> str:
    """CSP: solo corre el script que viene en index.html (por su huella) y la página no habla con nadie más."""
    huellas = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s).digest()).decode() + "'"
                       for s in re.findall(rb"<script>(.*?)</script>", html, re.S))
    return (f"default-src 'none'; script-src {huellas or chr(39) + 'none' + chr(39)}; style-src 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class Rechazo(Exception):
    def __init__(self, code: int, texto: str):
        super().__init__(texto)
        self.code = code


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version = "MisFinanzas", ""
    timeout = 60

    def end_headers(self):
        for k, v in {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                     "Referrer-Policy": "no-referrer", "Cross-Origin-Resource-Policy": "same-origin",
                     "Cross-Origin-Opener-Policy": "same-origin"}.items():
            self.send_header(k, v)
        super().end_headers()

    def _revisar(self, cambia: bool):
        """Corta lo que no venga de tu propio dashboard."""
        puerto = self.server.server_address[1]
        host = self.headers.get_all("Host", [])
        # Lo que pasó por un proxy trae estos encabezados: nunca cuenta como local, aunque diga 127.0.0.1.
        if any(k.lower().startswith(("tailscale-", "x-forwarded-", "forwarded")) for k in self.headers) or (
                ACCESO and host == [ACCESO[0]]):
            quien = [q.strip().lower() for q in self.headers.get_all("Tailscale-User-Login", [])]
            if not ACCESO or host != [ACCESO[0]] or quien != [ACCESO[1]]:      # Funnel (público) no trae usuario
                print("Acceso privado rechazado")
                raise Rechazo(403, "acceso no permitido")
            esquema = "https://"
        elif host in ([f"127.0.0.1:{puerto}"], [f"localhost:{puerto}"]):
            esquema = "http://"
        else:                                                                  # un dominio ajeno apuntado a tu Mac
            raise Rechazo(403, "host no permitido")
        origen = self.headers.get("Origin")
        if origen is not None and origen != esquema + host[0]:
            raise Rechazo(403, "origen no permitido")
        if self.path.startswith("/api/") and self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
            raise Rechazo(403, "origen no permitido")
        # Otra página no puede mandar este encabezado sin pedir permiso antes, y nunca se lo damos.
        if cambia and self.headers.get("X-Mis-Finanzas") != "1":
            raise Rechazo(403, "falta la marca del dashboard")

    def _cuerpo(self, maximo: int) -> bytes:
        largo = self.headers.get("Content-Length", "0")
        if "Transfer-Encoding" in self.headers or not re.fullmatch(r"\d{1,12}", largo):
            raise Rechazo(400, "tamaño no válido")
        if int(largo) > maximo:
            raise Rechazo(413, "demasiado grande")
        return self.rfile.read(int(largo))

    def _atender(self, accion, cambia: bool):
        try:
            self._revisar(cambia)
            ESTADO["ultimo_contacto"] = time.time()
            accion()
        except Rechazo as ex:
            self.close_connection = True
            self._json({"ok": False, "error": str(ex)}, ex.code)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            self.close_connection = True
        except (KeyError, TypeError, ValueError, AttributeError, sqlite3.Error) as ex:
            print(f"Petición no válida a {self.path.split('?')[0]!r}: {type(ex).__name__}")
            self._json({"ok": False, "error": "petición no válida"}, 400)

    def do_GET(self):
        self._atender(self._get, cambia=False)

    def do_POST(self):
        self._atender(self._post, cambia=True)

    def _json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _get(self):
        if self.path == "/api/ping":
            return self._json({"ok": True, "importando": ESTADO["importando"], "iphone": ESTADO["iphone"], "leidos": len(ESTADO["iphone_leidos"] or []),
                               "telefono": telefono.ESTADO["recogidos"]})
        if self.path == "/api/datos":
            return self._json(datos())
        if self.path == "/api/resico":
            return self._json(datos_resico())
        if self.path == "/api/documentos":
            return self._json({"documentos": [d for _, d in documentos().values()]})
        if self.path.startswith("/api/documento/"):
            f = documento(self.path.removeprefix("/api/documento/"))
            if not (tipo := archivo.TIPOS[f.suffix.lower()]):
                raise Rechazo(415, "ese archivo no se abre aquí")
            data = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Disposition", "inline; filename*=UTF-8''" + urllib.parse.quote(f.name))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if m := re.fullmatch(r"/api/foto/([a-f0-9]{16})", self.path):
            foto = FOTOS / f"{m[1]}.jpg"
            if not foto.is_file():
                return self._json({"error": "no encontrado"}, 404)
            data = foto.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if m := re.fullmatch(r"/api/mapa/([a-f0-9]{16})", self.path):
            if not (f := mapas.imagen(m[1])).is_file():
                return self._json({"error": "no encontrado"}, 404)
            data = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        f = WEB / ("index.html" if self.path in ("/", "") else self.path.lstrip("/"))
        if not f.resolve().is_relative_to(WEB) or not f.is_file():
            return self._json({"error": "no encontrado"}, 404)
        tipo = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png"}.get(f.suffix, "application/octet-stream")
        data = f.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", tipo + ("; charset=utf-8" if tipo.startswith("text/") else ""))
        if f.suffix == ".html":
            self.send_header("Content-Security-Policy", politica(data))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _post(self):
        if DEMO and self.path in ("/api/subir", "/api/importar"):
            raise Rechazo(403, "el demo no lee PDFs")
        if self.path == "/api/subir":
            return self._json(subir(self.headers.get("X-Nombre", ""),
                                    self._cuerpo(MAX_PDF)))
        if self.path == "/api/foto":
            return self._json({"ok": True, "foto": guardar_foto(json.loads(self._cuerpo(MAX_FOTO))["imagen"])})
        if self.path == "/api/heic":
            if DEMO:
                raise Rechazo(403, "el demo no convierte fotos")
            return self._json({"ok": True, "imagen": base64.b64encode(heic_a_jpg(self._cuerpo(MAX_HEIC))).decode()})
        body = json.loads(self._cuerpo(MAX_JSON) or b"{}")
        if self.path == "/api/categoria":
            return self._json(cambiar_categoria(body))
        if self.path == "/api/importar":
            return self._json(importar())
        if self.path == "/api/ajuste":
            return self._json(cambiar_ajuste(body))
        if self.path == "/api/mostrar":                    # abre Finder con el documento seleccionado; no lo ejecuta
            subprocess.run(["/usr/bin/open", "-R", str(documento(body["id"]))], check=False, timeout=10)
            return self._json({"ok": True})
        if self.path in ("/api/lugar", "/api/mapa"):       # lo único que le pregunta algo a Apple; el demo no sale a internet
            if DEMO:
                raise Rechazo(403, "el demo no usa mapas")
            try:
                return self._json({"ok": True, **({"lugares": mapas.buscar(body["q"], body.get("cerca"), body.get("ciudad") is True)} if self.path == "/api/lugar" else
                                                  mapas.dibujar(body["caja"], body["tamano"], body.get("oscuro")))})
            except mapas.SinMapa as ex:
                print("Sin mapa:", ex)
                raise Rechazo(503, "Apple Maps no contestó") from ex
        if self.path == "/api/widget":
            if DEMO:
                raise Rechazo(403, "el demo no escribe en iCloud")
            try:
                return self._json({"ok": True, "escrito": widget.guardar(db.conectar(), body)})
            except ValueError as ex:
                raise Rechazo(400, "resumen no válido") from ex
        if self.path == "/api/apartado":
            return self._json(cambiar_apartado(body))
        if self.path == "/api/telefono":                   # la app en tu iPhone: encender con tu clave, o apagar
            if DEMO or SOLO_LECTURA:
                raise Rechazo(403, "el demo no escribe en iCloud")
            with TELEFONO:
                _telefono()                                # primero lo que ya habías cambiado allá
                if body.get("clave") is None:
                    telefono.apagar()
                else:
                    telefono.poner_clave(body["clave"])
                    _telefono()
            return self._json({"ok": True, "telefono": telefono.estado()})
        if self.path == "/api/deshacer":
            if type(body["id"]) is not int:
                raise Rechazo(400, "cambio no válido")
            try:
                return self._json({"ok": True, "cambio": historial.alternar(db.conectar(), body["id"])})
            except historial.NoSePuede as ex:
                return self._json({"ok": False, "error": str(ex)})
        self._json({"error": "no encontrado"}, 404)

    def log_message(self, *args):
        pass


def main():
    puerto = config().get("puerto", 8765)
    print(f"Dashboard en http://127.0.0.1:{puerto}   (Ctrl-C para cerrar)")
    server = ThreadingHTTPServer(("127.0.0.1", puerto), Handler)
    if not DEMO:
        threading.Thread(target=importar, daemon=True).start()
        threading.Thread(target=vigilar_iphone, daemon=True).start()
        if not SOLO_LECTURA:
            threading.Thread(target=vigilar_telefono, daemon=True).start()
    if ACCESO:
        # Disponible desde el celular: no se apaga sola y, conectada a la corriente, la Mac no se duerme mientras viva.
        print("Acceso privado encendido")
        subprocess.Popen(["/usr/bin/caffeinate", "-s", "-w", str(os.getpid())])
    else:
        threading.Thread(target=vigilar_inactividad, args=(server,), daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
