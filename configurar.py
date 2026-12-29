#!/usr/bin/env python3
"""Deja la app lista en tu Mac. Córrelo tú, en tu Terminal: lo que contestas se queda en mis-datos/ y nadie más lo ve.

    python3 configurar.py                       # pregunta y configura
    python3 configurar.py --revisar             # solo dice qué falta (no enseña datos: lo puede correr un agente)
    python3 configurar.py --impuestos resico    # prende la página de Impuestos; "no" la apaga

Se puede correr las veces que quieras: nunca borra ni pisa lo que ya tenías.
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
MIOS = APP / "mis-datos"
PRIVADO = MIOS / "privado"
CONFIG, REGLAS = PRIVADO / "config.json", PRIVADO / "reglas.json"


def _guardar(ruta: Path, datos: dict):
    nuevo = ruta.with_suffix(".nuevo")
    nuevo.write_text(json.dumps(datos, ensure_ascii=False, indent=2))
    nuevo.chmod(0o600)
    nuevo.replace(ruta)


def requisitos() -> list[tuple[bool, str, str]]:
    swift = False
    if shutil.which("swiftc"):                    # sin las herramientas instaladas, swiftc existe pero solo abre un aviso
        swift = subprocess.run(["xcode-select", "-p"], capture_output=True).returncode == 0
    return [(platform.system() == "Darwin", "Mac", "La app usa el OCR de macOS: solo funciona en Mac. El demo sí corre en cualquier lado."),
            (sys.version_info >= (3, 9), "Python 3.9 o más nuevo", "Instala Python desde python.org"),
            (swift, "Herramientas de Xcode", "Corre: xcode-select --install   (son gratis; tarda unos minutos)")]


def revisar() -> bool:
    """Qué está listo y qué falta. No enseña nada tuyo."""
    todo = True
    for ok, que, ayuda in requisitos():
        print(f"{'✓' if ok else '✗'} {que}" + ("" if ok else f". {ayuda}"))
        todo &= ok
    listo = CONFIG.exists() and REGLAS.exists()
    print(f"{'✓' if listo else '✗'} Configuración" + ("" if listo else ". Corre: python3 configurar.py"))
    if listo:
        print(f"· Impuestos: {'RESICO' if json.loads(CONFIG.read_text()).get('impuestos', 'resico') == 'resico' else 'apagado'}")
    n = len({*(MIOS / "estados").glob("*.pdf"), *(MIOS / "estados").glob("*.PDF")})
    print(f"· PDF en mis-datos/estados: {n}")
    return todo and listo


def preguntar(texto: str) -> str:
    try:
        return input(texto).strip()
    except (EOFError, KeyboardInterrupt):
        sys.exit("\nNo se cambió nada.")


def impuestos(valor: str):
    c = json.loads(CONFIG.read_text())
    c["impuestos"] = valor
    _guardar(CONFIG, c)
    if valor == "resico":
        from finanzas import plantilla
        libro = (APP / c.get("registro_resico", "mis-datos/Registro RESICO.xlsx")).resolve()
        print("Creé tu Excel vacío de facturas: mis-datos/Registro RESICO.xlsx" if plantilla.crear(libro) else "Ya tenías tu Excel de facturas: no lo toqué.")
    print("Página de Impuestos: " + ("prendida" if valor == "resico" else "apagada"))


def main():
    a = argparse.ArgumentParser(description="Configura Mis Finanzas en tu Mac")
    a.add_argument("--revisar", action="store_true")
    a.add_argument("--impuestos", choices=("resico", "no"))
    o = a.parse_args()
    if o.revisar:
        sys.exit(not revisar())
    if faltan := [(q, h) for ok, q, h in requisitos() if not ok]:
        sys.exit("Antes falta:\n" + "\n".join(f"  {q}: {h}" for q, h in faltan))
    if o.impuestos and CONFIG.exists():
        return impuestos(o.impuestos)
    if not CONFIG.exists():
        if not sys.stdin.isatty():
            sys.exit("Esto lo corres tú en tu Terminal, porque pregunta tu nombre: python3 configurar.py")
        print("Lo que contestes se queda en esta Mac, en mis-datos/privado/.\n")
        nombre = ""
        while len(nombre) < 5:
            nombre = preguntar("Tu nombre completo, como sale en tu banco (sirve para reconocer cuando te mandas dinero a ti): ")
        resico = preguntar("¿Facturas por tu cuenta en RESICO, en México? [s/N]: ").lower().startswith("s")
        cliente = preguntar("¿Cómo aparece en tu banco quien más te paga? (Enter para saltarlo): ") if resico else ""
        for d in (PRIVADO, MIOS / "estados", MIOS / "archivo", MIOS / "data"):
            d.mkdir(parents=True, exist_ok=True, mode=0o700)
        MIOS.chmod(0o700)
        c = json.loads((APP / "config.ejemplo.json").read_text())
        c |= {"mi_nombre": " ".join(nombre.upper().split()), "impuestos": "no", "cliente": cliente or "tu cliente"}
        if not REGLAS.exists():
            r = json.loads((APP / "reglas.ejemplo.json").read_text())
            if cliente:
                import re
                r["reglas"].insert(0, {"patron": re.escape(cliente), "categoria": "Ingreso RESICO", "comercio": cliente})
            _guardar(REGLAS, r)
        _guardar(CONFIG, c)
        impuestos("resico" if resico else "no")
    else:
        print("Ya estaba configurada: no cambié tus datos.")
    print("Preparando el lector de PDF…")
    from finanzas import ocr
    ocr._compilar()
    print("\nListo. Pon los PDF de tu banco en mis-datos/estados/ y arranca con:  ./iniciar.sh")


if __name__ == "__main__":
    main()
