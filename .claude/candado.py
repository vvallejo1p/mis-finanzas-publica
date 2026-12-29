#!/usr/bin/env python3
"""Candado para agentes: no deja abrir tus estados de cuenta, tu base ni tu configuración.

Claude Code lo corre antes de cada herramienta (ver settings.json). Salir con 2 la bloquea y le explica por qué.
Es una barrera contra descuidos, no una caja fuerte: quien pueda correr programas en tu Mac puede darle la vuelta.
"""
import json
import os
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
MIOS = APP / "mis-datos"
AYUDA = ("Bloqueado: ahí hay datos financieros reales. Para ver el acomodo de un PDF usa `python3 ver_pdf.py`, "
         "para probar un lector `python3 probar_banco.py`, y para ver la app usa el demo (`python3 demo.py`).")
# Los únicos comandos que pueden tocar mis-datos/: sus salidas no enseñan datos. Van solos, sin encadenar nada.
SEGUROS = re.compile(r"\s*(cd \S+ && )?(python3 (-B )?(ver_pdf|probar_banco)\.py( [^;&|<>`$()\n]*)?|(/usr/bin/)?open (\./)?mis-datos/estados/?|"
                     r"mkdir -p (\./)?mis-datos/estados/?)\s*")
SOSPECHA = re.compile(r"mis-datos|finanzas\.db|\.pdf\b|\.tsv\b|:8765|localhost/api|importar\.py|"
                      r"(config|reglas|reglas_usuario|telefono)\.json|MISFINANZAS_(DATOS|PRIVADO)", re.I)


def dentro(ruta: str) -> bool:
    p = Path(os.path.realpath(os.path.join(APP, os.path.expanduser(ruta))))
    return p == MIOS or MIOS in p.parents or p.suffix.lower() == ".pdf"


def bloquear(herramienta: str, e: dict) -> bool:
    if herramienta == "Bash":
        c = e.get("command", "")
        limpio = c.replace("config.ejemplo.json", "").replace("reglas.ejemplo.json", "")
        return bool(SOSPECHA.search(limpio)) and not SEGUROS.fullmatch(c)
    if herramienta.startswith("mcp__"):                     # un navegador también puede enseñar la app con tus datos
        return bool(re.search(r"(127\.0\.0\.1|localhost):8765|mis-datos", json.dumps(e)))
    rutas = [e.get(k) for k in ("file_path", "path", "notebook_path")] + list(e.get("files") or [])
    if any(isinstance(r, str) and dentro(r) for r in rutas):
        return True
    return herramienta in ("Grep", "Glob") and "mis-datos" in json.dumps(e)


if __name__ == "__main__":
    try:
        d = json.load(sys.stdin)
        malo = bloquear(d.get("tool_name", ""), d.get("tool_input") or {})
    except Exception:
        malo = True                                         # si no entiendo qué va a hacer, mejor no
    if malo:
        print(AYUDA, file=sys.stderr)
        sys.exit(2)
