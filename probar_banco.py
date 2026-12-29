#!/usr/bin/env python3
"""Prueba un lector con tus PDF reales, en tu Mac, sin enseñar ningún dato. No guarda nada.

    python3 probar_banco.py              # todos los PDF de mis-datos/estados
    python3 probar_banco.py 3            # solo el tercero de `ver_pdf.py --lista`
    python3 probar_banco.py 3 --ocr      # una sola lectura con el OCR, aunque el PDF traiga texto
    python3 probar_banco.py 3 --detalle  # además, dónde cayó cada renglón

Compara contra los totales que trae el propio PDF. Si no cuadra dice por dónde buscar (página, altura y tipo de falla),
nunca cuánto ni qué.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import itertools
import sys
import traceback
from pathlib import Path

from finanzas import bancos, ocr
from finanzas.bancos.base import TOL, Estado
from importar import leer_corte, leer_pdf
from ver_pdf import cajas_de, elegir, pdfs

BANCOS_DIR = Path(bancos.__file__).parent


def donde(m) -> str:
    return f"p{m.lugar[0]} y{m.lugar[1]:.3f}" if m.lugar[0] else "un renglón (llena `lugar` para saber cuál)"


def pistas(e: Estado) -> list[str]:
    """Qué suele explicar una diferencia. Solo dice en qué renglón, no de cuánto."""
    r = []
    for que, dice, calculado in e.verificacion:
        falta = round(dice - calculado, 2)
        if abs(falta) < TOL:
            continue
        r.append(f"  ✗ {que}: lo que sumé es {'menor' if calculado < dice else 'mayor'} que lo que dice el PDF")
        uno = [m for m in e.movimientos if abs(abs(m.monto) - abs(falta)) < TOL]
        doble = [m for m in e.movimientos if abs(2 * abs(m.monto) - abs(falta)) < TOL]
        if uno:
            r.append(f"      la diferencia es igual al monto de {donde(uno[0])}: sobra ahí, está repetido o trae el signo volteado")
        elif doble:
            r.append(f"      la diferencia es el doble del monto de {donde(doble[0])}: casi seguro trae el signo volteado")
        elif len(e.movimientos) < 200 and any(abs(abs(a.monto) + abs(b.monto) - abs(falta)) < TOL for a, b in itertools.combinations(e.movimientos, 2)):
            r.append("      la diferencia es la suma de dos renglones que sí leíste: revisa signos o repetidos")
        else:
            r.append("      ningún renglón leído la explica: seguramente falta alguno (¿otra página?, ¿otra sección?)")
    return r


def revisar(pdf: Path, detalle: bool, por_ocr: bool) -> bool:
    try:
        cajas, como = cajas_de(pdf, por_ocr)
        banco = bancos.detectar(cajas)
    except ocr.ConClave:
        print("  ✗ tiene contraseña: exporta una copia sin ella desde Vista Previa")
        return False
    except ValueError as ex:
        print("  ✗ " + ("lo reconocen dos lectores: afina `reconoce`" if "dos" in str(ex) else "ningún lector lo reconoce"))
        return False
    print(f"  banco: {banco.clave} ({banco.tipo}) · {como}")
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):     # por si el lector imprime algo
            # Igual que al importar: si no cuadra a la primera, se relee a otras resoluciones.
            e = banco.leer(cajas) if por_ocr else leer_pdf(pdf)
            car = (banco.caratula(cajas) if por_ocr else leer_corte(pdf, banco)) if banco.caratula else None
    except Exception as ex:                       # el mensaje puede traer el texto del PDF: solo se dice el tipo y la línea
        pasos = [t for t in traceback.extract_tb(ex.__traceback__) if Path(t.filename).parent == BANCOS_DIR]
        print(f"  ✗ el lector tronó: {type(ex).__name__}" + (f" en {Path(pasos[-1].filename).name}:{pasos[-1].lineno}" if pasos else ""))
        return False
    M = e.movimientos
    print(f"  {len(M)} movimientos: {sum(m.monto > 0 for m in M)} entradas y {sum(m.monto < 0 for m in M)} salidas · periodo {'sí' if e.inicio and e.fin else 'NO'}")
    malo = pistas(e)
    if e.cuenta != banco.clave or any(m.cuenta != banco.clave for m in M):
        malo.append("  ✗ el Estado o algún Movimiento no usa la clave del banco")
    if not e.inicio or not e.fin:
        malo.append("  ✗ no leí el periodo (inicio y fin)")
    elif e.inicio > e.fin:
        malo.append("  ✗ el inicio del periodo es después del fin")
    sin_fecha = [m for m in M if not m.fecha]
    if sin_fecha:
        malo.append(f"  ✗ {len(sin_fecha)} movimientos sin fecha, el primero en {donde(sin_fecha[0])}")
    elif e.inicio and e.fin and M:
        # Una compra puede tener fecha de unos días antes del corte, pero no de meses antes ni de después.
        lejos = [m for m in M if not -45 <= (m.fecha - e.inicio).days or (m.fecha - e.fin).days > 5]
        fuera = [m for m in M if not e.inicio <= m.fecha <= e.fin]
        if lejos:
            malo.append(f"  ✗ {len(lejos)} movimientos con fecha lejos del periodo, el primero en {donde(lejos[0])}: ¿día y mes al revés?, ¿el año?")
        elif len(fuera) * 2 > len(M):
            malo.append(f"  ✗ {len(fuera)} de {len(M)} movimientos caen fuera del periodo, el primero en {donde(fuera[0])}: revisa cómo lees la fecha")
    if ceros := [m for m in M if abs(m.monto) < 0.005]:
        malo.append(f"  ✗ {len(ceros)} movimientos en cero, el primero en {donde(ceros[0])}")
    if vacios := [m for m in M if not m.descripcion.strip()]:
        malo.append(f"  ✗ {len(vacios)} movimientos sin descripción, el primero en {donde(vacios[0])}")
    if not e.verificacion:
        malo.append("  ✗ SIN VERIFICAR: el lector no comparó contra ningún total del PDF")
    for que, dice, calculado in e.verificacion:
        if abs(dice - calculado) < TOL:
            print(f"  ✓ {que}: cuadra")
    if banco.tipo == "debito" and e.saldo_final is None:
        malo.append("  ✗ cuenta de débito sin saldo final")
    if banco.tipo == "credito":
        print("  " + ("✓ carátula: cuadra" if car and car.get("ok") else "! sin carátula comprobada: la app no sabrá cuánto debes ni la fecha límite"))
    if revisa := [m for m in M if m.revisar]:
        malo.append(f"  ✗ {len(revisa)} movimientos marcados para revisar, el primero en {donde(revisa[0])}")
    if detalle:
        for m in M:
            print(f"    {donde(m)} · {'entra' if m.monto > 0 else 'sale '} · fecha {'sí' if m.fecha else 'NO'} · descripción de {len(m.descripcion)} letras")
    print("\n".join(malo) if malo else "  LISTO: todo cuadra")
    return not malo


def main():
    a = argparse.ArgumentParser(description="Prueba los lectores sin enseñar datos")
    a.add_argument("pdf", nargs="?")
    a.add_argument("--detalle", action="store_true")
    a.add_argument("--ocr", action="store_true")
    o = a.parse_args()
    lista = [elegir(o.pdf)] if o.pdf else sorted(set(pdfs()))
    if not lista:
        sys.exit("No hay PDF en mis-datos/estados")
    bien = 0
    for i, p in enumerate(lista, 1):
        print(f"PDF {o.pdf if o.pdf and o.pdf.isdigit() else i}")
        bien += revisar(p, o.detalle, o.ocr)
    print(f"\n{bien} de {len(lista)} cuadran.")
    sys.exit(bien != len(lista))


if __name__ == "__main__":
    main()
