#!/usr/bin/env python3
"""Crea el atajo «Anotar gasto» para el iPhone, con tus cuentas y tus categorías más usadas.
Uso: python3 macos/crear_atajo.py   → deja «Anotar gasto.shortcut» en mis-datos/."""
import plistlib
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
from finanzas import db, iphone  # noqa: E402


def texto(*partes) -> dict:
    """Texto con variables: cada parte es un str o el resultado de otra acción."""
    s, adjuntos = "", {}
    for p in partes:
        if isinstance(p, dict):
            adjuntos[f"{{{len(s)}, 1}}"] = p
            s += "\ufffc"
        else:
            s += p
    return {"Value": {"string": s, "attachmentsByRange": adjuntos}, "WFSerializationType": "WFTextTokenString"}


def accion(nombre: str, salida: str = "", **p) -> tuple[dict, dict]:
    u = str(uuid.uuid4()).upper()
    return ({"WFWorkflowActionIdentifier": "is.workflow.actions." + nombre, "WFWorkflowActionParameters": {"UUID": u, **p}},
            {"Type": "ActionOutput", "OutputUUID": u, "OutputName": salida})


def armar(cuentas: list[str], categorias: list[str]) -> dict:
    acciones = []

    def pon(nombre, salida="", **p):
        a, ref = accion(nombre, salida, **p)
        acciones.append(a)
        return ref

    def elegir(pregunta, opciones):
        lista = pon("list", "List", WFItems=opciones)
        return pon("choosefromlist", "Chosen Item", WFChooseFromListActionPrompt=pregunta,
                   WFInput={"Value": lista, "WFSerializationType": "WFTextTokenAttachment"})

    monto = pon("ask", "Provided Input", WFAskActionPrompt="¿Cuánto gastaste?", WFInputType="Number")
    nombre = pon("ask", "Provided Input", WFAskActionPrompt="¿En qué?", WFInputType="Text")
    cuenta = elegir("¿Con qué pagaste?", cuentas)
    categoria = elegir("¿Qué categoría?", categorias)
    fecha = pon("format.date", "Formatted Date", WFDateFormatStyle="Custom", WFDateFormat="yyyy-MM-dd HH:mm:ss",
                WFDate=texto({"Type": "CurrentDate"}))
    linea = pon("gettext", "Text", WFTextActionText=texto(fecha, " | ", monto, " | ", nombre, " | ", categoria, " | ", cuenta))
    pon("file.append", "File", WFFilePath=iphone.NOMBRE, WFInput=texto(linea), WFAppendFileWriteMode="Append", WFAppendOnNewLine=True)
    pon("notification", WFNotificationActionTitle="Gasto anotado", WFNotificationActionBody=texto(nombre, ": $", monto),
        WFNotificationActionSound=False)
    return {"WFWorkflowActions": acciones, "WFWorkflowClientVersion": "2607.1.3", "WFWorkflowMinimumClientVersion": 900,
            "WFWorkflowMinimumClientVersionString": "900", "WFWorkflowIcon": {"WFWorkflowIconStartColor": 463140863, "WFWorkflowIconGlyphNumber": 59511},
            "WFWorkflowImportQuestions": [], "WFWorkflowInputContentItemClasses": [], "WFWorkflowOutputContentItemClasses": [],
            "WFWorkflowTypes": [], "WFWorkflowHasOutputFallback": False, "WFQuickActionSurfaces": []}


if __name__ == "__main__":
    con = db.conectar()
    usadas = [c for (c,) in con.execute("SELECT COALESCE(categoria_manual, categoria) c FROM movimientos WHERE tipo='gasto' AND fecha >= date('now','-6 months')"
                                        " GROUP BY c ORDER BY count(*) DESC") if c not in ("Por clasificar", "Impuestos", "Comisiones bancarias")]
    destino = APP / "mis-datos" / "Anotar gasto.shortcut"
    with tempfile.TemporaryDirectory() as t:
        crudo = Path(t) / "Anotar gasto.shortcut"
        crudo.write_bytes(plistlib.dumps(armar([*db.cuentas(con).values(), "Efectivo"], [iphone.AUTOMATICA, *usadas[:12]]), fmt=plistlib.FMT_BINARY))
        # Firma local, con tu cuenta: no se publica en ningún lado.
        r = subprocess.run(["shortcuts", "sign", "--mode", "people-who-know-me", "--input", str(crudo), "--output", str(destino)], capture_output=True, text=True)
    if r.returncode or not destino.exists():
        sys.exit("No se pudo firmar el atajo: " + r.stderr.strip())
    print("Listo:", destino)
