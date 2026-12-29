"""Archivero: lista los documentos que ya están en tus carpetas y los enseña. Solo lee: nunca mueve, copia ni borra."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

TIPOS = {".pdf": "application/pdf", ".xml": "text/plain; charset=utf-8", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
         ".png": "image/png", ".xlsx": ""}                # vacío = el navegador no lo abre: solo se muestra en Finder
PAPELES = ("Contratos", "Constancias y avisos SAT", "Declaración anual")


def _archivos(carpeta: Path, raiz: Path):
    """Documentos de una carpeta, sin ocultos ni accesos directos que lleven a otro lado."""
    if not carpeta.is_dir():
        return
    for f in sorted(carpeta.rglob("*")):
        partes = f.relative_to(raiz).parts
        if (f.suffix.lower() in TIPOS and not any(p.startswith((".", "~$")) for p in partes) and f.is_file()
                and f.resolve() == f):
            yield f


def indice(raiz: Path, estados: Path, con) -> dict[str, tuple[Path, dict]]:
    """-> {id: (ruta, datos)}. El id sale de la ruta: la página nunca manda rutas, solo un id que esté en esta lista."""
    raiz, estados, todo = raiz.resolve(), estados.resolve(), {}

    def pon(f: Path, base: Path, **datos):
        clave = hashlib.sha256(str(f).encode()).hexdigest()[:16]
        todo[clave] = (f, {"id": clave, "nombre": f.stem, "ext": f.suffix.lower()[1:], "se_abre": bool(TIPOS[f.suffix.lower()]), **datos})

    for anio in sorted(raiz.glob("20[0-9][0-9]")):
        for mes in sorted(anio.glob("[0-1][0-9]-*")):
            for f in _archivos(mes, raiz):
                carpeta = f.relative_to(mes).parts[0].lower()
                tipo = next((t for t in ("emitida", "gasto", "declaraci") if t in carpeta), "otro")
                pon(f, raiz, mes=f"{anio.name}-{mes.name[:2]}", tipo=tipo)
    for nombre in PAPELES:
        for f in _archivos(raiz / nombre, raiz):
            pon(f, raiz, mes="", tipo="papel", grupo=nombre)
    for f in sorted(raiz.glob("*.xlsx")):
        if not f.name.startswith((".", "~$")) and f.resolve() == f:
            pon(f, raiz, mes="", tipo="papel", grupo="Registro")
    leidos = {r["nombre"]: r for r in con.execute("SELECT nombre, cuenta, inicio, fin FROM archivos")}
    for f in _archivos(estados, estados):
        r = leidos.get(f.name)
        pon(f, estados, tipo="estado", mes=r["fin"][:7] if r else "",
            **({"cuenta": r["cuenta"], "inicio": r["inicio"], "fin": r["fin"]} if r else {"grupo": "Estados sin leer"}))
    return todo
