#!/usr/bin/env python3
"""Enseña cómo está acomodado un estado de cuenta, con los datos tapados. Es lo único de un PDF que debe ver un agente.

    python3 ver_pdf.py --lista              # tus PDF, numerados y sin su nombre
    python3 ver_pdf.py 1                    # el primero, página por página
    python3 ver_pdf.py 1 --paginas 2-3
    python3 ver_pdf.py 1 --ocr              # como lo lee el OCR, aunque el PDF traiga texto

Cada renglón sale así:   p2 y0.413 | x0.07 «99-ENE-9999» | x0.21 «XXXX XXXXXX» | x0.86 «9,999.99»
p = página, y = altura (0 arriba, 1 abajo), x = dónde empieza cada texto (0 izquierda, 1 derecha).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from finanzas import bancos, ocr
from finanzas.categorias import APP, CONFIG, config
from finanzas.tapar import mi_nombre, palabras, tapar


def carpeta() -> Path:
    return (APP / (config().get("carpeta_estados", "mis-datos/estados") if CONFIG.exists() else "mis-datos/estados")).resolve()


def pdfs() -> list[Path]:
    return sorted(carpeta().glob("*.pdf")) + sorted(carpeta().glob("*.PDF"))


def elegir(cual: str) -> Path:
    """Un número de la lista, o la ruta de un PDF."""
    lista = sorted(set(pdfs()))
    if cual.isdigit():
        if not 1 <= int(cual) <= len(lista):
            sys.exit(f"Hay {len(lista)} PDF en mis-datos/estados")
        return lista[int(cual) - 1]
    p = Path(cual).expanduser()
    if not p.is_file():
        sys.exit("No encontré ese PDF")
    return p


def cajas_de(pdf: Path, por_ocr: bool = False) -> tuple[list[ocr.Caja], str]:
    if not por_ocr and (c := ocr.leer_texto(pdf)):
        return c, "texto del propio PDF"
    return ocr.leer_cajas(ocr.correr_ocr(pdf)), "OCR"


def listar():
    todos = sorted(set(pdfs()))
    if not todos:
        return print("No hay PDF en mis-datos/estados")
    for i, p in enumerate(todos, 1):
        try:
            c, como = cajas_de(p)
            try:
                quien = bancos.detectar(c).clave
            except ValueError as ex:
                quien = "dos lectores lo reconocen" if "dos" in str(ex) else "SIN LECTOR"
            print(f"{i}. {quien} · {max((x.pag for x in c), default=0)} páginas · {como}")
        except ocr.ConClave:
            print(f"{i}. TIENE CONTRASEÑA: hay que exportar una copia sin ella desde Vista Previa")
        except Exception as ex:
            print(f"{i}. no se pudo abrir ({type(ex).__name__})")


def main():
    a = argparse.ArgumentParser(description="Un estado de cuenta con los datos tapados")
    a.add_argument("pdf", nargs="?")
    a.add_argument("--lista", action="store_true")
    a.add_argument("--paginas", default="", help="2 o 2-4")
    a.add_argument("--ocr", action="store_true")
    a.add_argument("--permitir", default="", help="letreros del banco que la persona ya revisó, separados por comas")
    o = a.parse_args()
    if o.lista or not o.pdf:
        return listar()
    try:
        cajas, como = cajas_de(elegir(o.pdf), o.ocr)
    except ocr.ConClave as ex:
        sys.exit(str(ex))
    de, _, al = o.paginas.partition("-")
    de, al = int(de or 1), int(al or de or 10**6)
    no, si = mi_nombre(), palabras(o.permitir)
    print(f"Leído con: {como}. Páginas: {max((c.pag for c in cajas), default=0)}. Las cifras son 9 y las letras X: los datos reales no salen.")
    for fila in ocr.renglones([c for c in cajas if de <= c.pag <= al]):
        y = sum(c.y for c in fila) / len(fila)
        print(f"p{fila[0].pag} y{y:.3f} | " + " | ".join(f"x{c.x:.2f} «{tapar(c.texto, no, si)}»" for c in fila))


if __name__ == "__main__":
    main()
