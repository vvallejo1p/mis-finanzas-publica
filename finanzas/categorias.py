"""Asigna comercio, categoría y tipo a cada movimiento usando reglas.json + reglas_usuario.json.

Tu configuración y tus reglas traen nombres, montos y comercios: viven en mis-datos/privado/, que git ignora.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
PRIVADO = Path(os.environ.get("MISFINANZAS_PRIVADO") or APP / "mis-datos" / "privado")
REGLAS = PRIVADO / "reglas.json"
REGLAS_USUARIO = PRIVADO / "reglas_usuario.json"
CONFIG = PRIVADO / "config.json"

SIN_CATEGORIA = "Por clasificar"

_PREFIJOS = re.compile(r"^(PAYPAL|PP|MERCADOPAGO|MERPAGO|Pago|CLIP MX\*?|STRIPE|STR|"
                       r"Transferencia enviada|Transferencia recibida|CONSUMO LOCAL AJENO)\s+", re.I)


def config() -> dict:
    if not CONFIG.exists():
        raise SystemExit("Falta configurar la app. Corre: python3 configurar.py")
    return json.loads(CONFIG.read_text())


def _cargar() -> list[dict]:
    nombre = re.escape(config()["mi_nombre"])
    reglas = []
    for archivo in (REGLAS_USUARIO, REGLAS):        # las del usuario tienen prioridad
        if archivo.exists():
            for r in json.loads(archivo.read_text())["reglas"]:
                if "de_comercio" in r:
                    continue
                r = dict(r)
                r["_re"] = re.compile(r["patron"].replace("{mi_nombre}", nombre), re.I)
                reglas.append(r)
    return reglas


def comercio_por_defecto(descripcion: str) -> str:
    d = descripcion.strip(" [|")
    while (nuevo := _PREFIJOS.sub("", d)) != d:
        d = nuevo
    d = re.sub(r"\s+(\d[\w]*|T\d+|CUE)$", "", d)       # números de tienda al final
    return d.title() or "Sin descripción"


OTRAS = "Otras transferencias"


def _sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.upper()) if not unicodedata.combining(c))


def nombre_de_transferencia(descripcion: str, detalle: str, personas: dict | None = None) -> str:
    """Quién mandó o recibió, si el banco lo dice; si no, el concepto que se escribió. "" = el texto no dice nada."""
    quien = concepto = ""
    if m := re.search(r"\bCLIENTE ([^|(]+)", detalle or ""):
        quien = m[1]
    elif m := re.match(r"Transferencia (?:recibida|enviada) (.+)", descripcion, re.I):
        quien = m[1]
    elif m := re.match(r"(?:PAGO|CARGO|ABONO) TRANSF(?:ERENCIA)?(?: RAPIDA)? (?:SPEI|SANTANDER|ENLACE) (?!HORA )(.+)", descripcion, re.I):
        concepto = re.sub(r"\s+(RFC|REC|IVA|REF)\b.*$", "", m[1], flags=re.I).strip()
        if a := re.match(r"TRANSFERENCIA A (.+)", concepto, re.I):
            quien, concepto = ("" if descripcion.upper().startswith("ABONO") else a[1]), ""
            if not quien:                                  # entre cuentas Santander solo sale tu propio nombre
                return "Transferencia sin nombre"
    if not quien and not concepto and re.match(r"(PAGO|ABONO) TRANSFERENCIA (SPEI HORA|TERCEROS)", descripcion):
        m = re.search(r"\bCONCEPTO ([^|]+)", detalle or "")
        if not m or re.match(r"transferencia\b|[\d\s]*$", m[1].strip(), re.I):
            return "Transferencia sin nombre"
        concepto = m[1].strip()
    if quien:
        quien = re.sub(r"(?<=\w)\?(?=\w)", "ñ", re.sub(r"[,/\s]+", " ", quien)).strip()
        for empieza, apodo in (personas or {}).items():
            if _sin_acentos(quien).startswith(_sin_acentos(empieza)):
                return apodo
        return quien.title()
    return f"Transferencia: {concepto[0].upper()}{concepto[1:].lower()}" if concepto else ""


class Clasificador:
    def __init__(self):
        self.reglas = _cargar()
        self.personas = config().get("personas", {})
        self.por_comercio = {r["de_comercio"]: r for r in reglas_usuario() if "de_comercio" in r}

    def clasificar(self, descripcion: str, detalle: str, monto: float) -> tuple[str, str, str]:
        """-> (comercio, categoria, tipo). Si cambiaste la categoría de todo un comercio, esa manda."""
        comercio, categoria, tipo = self._por_reglas(descripcion, detalle, monto)
        if r := self.por_comercio.get(comercio):
            return comercio, r["categoria"], r.get("tipo") or ("gasto" if monto < 0 else "ingreso")
        return comercio, categoria, tipo

    def _por_reglas(self, descripcion: str, detalle: str, monto: float) -> tuple[str, str, str]:
        texto = f"{descripcion} {detalle}"
        for r in self.reglas:
            if "monto" in r and abs(monto - r["monto"]) >= 0.01:   # regla para un movimiento específico
                continue
            if r["_re"].search(texto):
                tipo = r.get("tipo") or ("gasto" if monto < 0 else "ingreso")
                comercio = r.get("comercio")
                if not comercio or comercio == OTRAS:
                    comercio = nombre_de_transferencia(descripcion, detalle, self.personas) or comercio or comercio_por_defecto(descripcion)
                return comercio, r["categoria"], tipo
        if monto > 0 and abs(monto) < 5 and not descripcion:   # renglón de rendimiento sin texto
            return "Rendimientos MercadoPago", "Rendimientos y cashback", "ingreso"
        tipo = "gasto" if monto < 0 else "ingreso"
        nombre = nombre_de_transferencia(descripcion, detalle, self.personas) or comercio_por_defecto(descripcion)
        return nombre, SIN_CATEGORIA if tipo == "gasto" else "Otros ingresos", tipo


def reglas_usuario() -> list[dict]:
    return json.loads(REGLAS_USUARIO.read_text())["reglas"] if REGLAS_USUARIO.exists() else []


def poner_regla_usuario(patron: str, era: dict | None):
    """Deja la regla de ese patrón como estaba: {lugar, regla}, o sin regla si no había."""
    datos = json.loads(REGLAS_USUARIO.read_text()) if REGLAS_USUARIO.exists() else {"reglas": []}
    datos["reglas"] = [r for r in datos["reglas"] if r["patron"] != patron]
    if era:
        datos["reglas"].insert(era["lugar"], era["regla"])
    REGLAS_USUARIO.write_text(json.dumps(datos, ensure_ascii=False, indent=2))


def regla_de_comercio(comercio: str, categoria: str, tipo: str | None = None):
    """Todo ese comercio va a esta categoría. Se busca por el nombre que ves en la app, no por el texto del banco:
    «Gasolina» puede venir del banco con muchos nombres distintos."""
    patron = "comercio:" + comercio
    regla = {"patron": patron, "de_comercio": comercio, "categoria": categoria} | ({"tipo": tipo} if tipo else {})
    poner_regla_usuario(patron, {"lugar": 0, "regla": regla})
