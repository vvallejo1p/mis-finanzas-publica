#!/usr/bin/env python3
"""Importa todos los PDFs de la carpeta de estados de cuenta.

    python3 importar.py                 # usa carpeta_estados de config.json
    python3 importar.py otra-carpeta

Para cada PDF: OCR (macOS Vision, local) -> lector del banco -> verifica que los totales
cuadren con los del PDF -> guarda en mis-datos/data/finanzas.db. Los PDFs ya importados se saltan.
"""
from __future__ import annotations

import sys
from pathlib import Path

from finanzas import db
from finanzas.categorias import config
from finanzas.ocr import OCR_CACHE, correr_ocr, leer_cajas, leer_texto
from finanzas.bancos import BANCOS, Banco, Estado, detectar

APP = Path(__file__).resolve().parent


# (escala, franjas) para releer un PDF cuyos totales no cuadraron a la primera.
RELECTURAS = [(3, 6), (4, 4), (4, 8), (5, 1), (5, 6), (4, 1), (6, 4), (6, 1), (5, 10)]


def sin_nombres(e: Estado) -> bool:
    """Los montos pueden cuadrar aunque se hayan perdido las descripciones."""
    return sum(not m.descripcion.strip() for m in e.movimientos) * 2 > len(e.movimientos)


def leer_pdf(pdf: Path) -> Estado:
    """Lee el PDF; si no cuadra, lo relee a otras resoluciones hasta que cuadre con sus totales."""
    def bien(e: Estado) -> bool:
        return e.cuadra and all(m.fecha for m in e.movimientos) and not sin_nombres(e)

    if cajas := leer_texto(pdf):
        try:
            if bien(e := detectar(cajas).leer(cajas)):
                return e
        except ValueError:
            pass                        # formato que solo entendemos por OCR
    cajas = leer_cajas(correr_ocr(pdf))
    banco = detectar(cajas)
    lecturas = [banco.leer(cajas)]
    if bien(lecturas[0]) or not banco.releer:
        return lecturas[0]
    candidatos = list(lecturas)
    for escala, franjas in RELECTURAS:
        lecturas.append(banco.leer(leer_cajas(correr_ocr(pdf, escala, franjas))))
        candidatos.append(lecturas[-1])
        if banco.fusionar:
            candidatos.append(banco.fusionar(lecturas))
        for e in candidatos[-2:]:
            if bien(e):
                return e
    return min(candidatos, key=lambda e: e.error)


def leer_corte(pdf: Path, banco: Banco) -> dict | None:
    """Carátula de un corte de tarjeta, de la primera lectura que se compruebe a sí misma."""
    def lecturas():
        yield leer_texto(pdf)
        yield leer_cajas(correr_ocr(pdf))
        for tsv in sorted(p for p in OCR_CACHE.iterdir() if p.name.startswith(f"{pdf.stem}@") and p.suffix == ".tsv"):
            yield leer_cajas(tsv)
    return next((r for r in map(banco.caratula, lecturas()) if r["ok"]), None)


def completar_cortes(con, carpeta: Path):
    """Guarda la carátula de los estados de tarjeta que aún no la tienen (también los ya importados)."""
    for a in con.execute("SELECT nombre, cuenta, fin FROM archivos a WHERE NOT EXISTS"
                         " (SELECT 1 FROM cortes c WHERE c.cuenta=a.cuenta AND c.corte=a.fin)").fetchall():
        pdf, banco = carpeta / a["nombre"], BANCOS.get(a["cuenta"])
        if not banco or not banco.caratula or not pdf.exists():
            continue
        try:
            r = leer_corte(pdf, banco)
        except Exception:                             # la carátula es un extra: no debe tumbar la importación
            r = None
        if r:
            db.guardar_corte(con, a["cuenta"], a["fin"], r)
        else:
            print(f"  ⚠ {pdf.name}: no pude comprobar la carátula (saldo y fecha límite de pago)")


def main():
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else (APP / config()["carpeta_estados"]).resolve()
    pdfs = sorted({*carpeta.glob("*.pdf"), *carpeta.glob("*.PDF")})
    if not pdfs:
        print(f"No hay PDFs en {carpeta}")
        return
    con = db.conectar()
    ya = {r[0] for r in con.execute("SELECT sha256 FROM archivos")}
    problemas = 0
    for pdf in pdfs:
        sha = db.sha256(pdf)
        if sha in ya:
            print(f"  · ya importado: {pdf.name}")
            continue
        try:
            estado = leer_pdf(pdf)
            sin_fecha = [m for m in estado.movimientos if m.fecha is None]
            if sin_fecha:
                raise ValueError(f"no pude leer la fecha de {len(sin_fecha)} movimiento(s): {sin_fecha[0].descripcion}")
            nuevos = db.guardar(con, estado, sha, pdf.name)
        except Exception as ex:                       # un PDF raro no debe tumbar todo
            print(f"  ✗ {pdf.name}: {ex}")
            problemas += 1
            continue
        marca = "✓" if estado.cuadra else "⚠"
        print(f"  {marca} {pdf.name}: {estado.cuenta} {estado.inicio} → {estado.fin}, "
              f"{len(estado.movimientos)} movimientos ({nuevos} nuevos)")
        if not estado.verificacion:
            print("      sin verificar: no encontré los totales del PDF")
            problemas += 1
        if sin_nombres(estado):
            print("      casi ningún movimiento trae descripción: los montos están bien, los nombres no")
            problemas += 1
        for que, pdf_v, calc in estado.verificacion:
            if abs(pdf_v - calc) >= 0.015:
                print(f"      {que}: el PDF dice {pdf_v:,.2f} y yo leí {calc:,.2f}")
                problemas += 1
        for m in estado.movimientos:
            if m.revisar:
                print(f"      revisar {m.fecha} {m.descripcion} {m.monto:,.2f}: {m.revisar}")
    completar_cortes(con, carpeta)
    total = con.execute("SELECT COUNT(*) FROM movimientos").fetchone()[0]
    print(f"\n{total} movimientos en la base." + (f" {problemas} cosa(s) por revisar." if problemas else ""))


if __name__ == "__main__":
    main()
