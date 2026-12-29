"""PLANTILLA: cópiala como mibanco.py y cámbiala. Los archivos que empiezan con _ no se cargan.

Lee una tabla de débito con esta forma, y comprueba tres totales:

    FECHA       DESCRIPCIÓN              DEPÓSITOS   RETIROS     SALDO
    03/ENE/26   TIENDA                               120.00      880.00
                REFERENCIA 123           <- renglón de detalle del movimiento de arriba
"""
from __future__ import annotations

import re

from ..ocr import MESES, Caja, es_monto, monto, renglones
from .base import Banco, Estado, Movimiento

CLAVE = "mibanco"                                     # minúsculas y guion bajo
DEPOSITOS, RETIROS, SALDO = 0.60, 0.72, 0.85          # dónde empieza cada columna, según ver_pdf.py
_FECHA = re.compile(r"^(\d{1,2})/([A-Z]{3})/(\d{2})\b", re.I)


def _fecha(texto: str):
    """`finanzas.ocr.fecha` ya entiende 03-ENE-2026 y 03-01-2026. Esto es para un formato distinto."""
    from datetime import date
    m = _FECHA.match(texto.strip())
    mes = m and MESES.get(m[2].upper())
    return date(2000 + int(m[3]), mes, int(m[1])) if mes else None


def leer(cajas: list[Caja]) -> Estado:
    e = Estado(CLAVE)
    depositos = retiros = None                        # los totales que imprime el PDF
    actual = None
    for fila in renglones(cajas):                     # de arriba a abajo; cada fila es una lista de cajas, de izquierda a derecha
        txt = " ".join(c.texto for c in fila)
        ultimo = monto(fila[-1].texto) if es_monto(fila[-1].texto) else None
        if "PERIODO" in txt.upper() and e.inicio is None:
            f = [_fecha(c) for c in re.findall(r"\d{1,2}/\w{3}/\d{2}", txt)]
            if len(f) == 2:
                e.inicio, e.fin = f
        elif txt.upper().startswith("SALDO ANTERIOR"):
            e.saldo_inicial = ultimo
        elif txt.upper().startswith("SALDO FINAL"):
            e.saldo_final = ultimo
        elif txt.upper().startswith("TOTAL DE DEPÓSITOS"):
            depositos = ultimo
        elif txt.upper().startswith("TOTAL DE RETIROS"):
            retiros = ultimo
        elif cuando := _fecha(fila[0].texto):
            importes = [c for c in fila if c.x >= DEPOSITOS and c.x < SALDO and es_monto(c.texto)]
            if not importes:
                continue
            valor = abs(monto(importes[0].texto)) * (1 if importes[0].x < RETIROS else -1)      # la columna decide el signo
            actual = Movimiento(CLAVE, cuando, " ".join(c.texto for c in fila[1:] if c.x < DEPOSITOS).strip(), valor,
                                lugar=(fila[0].pag, sum(c.y for c in fila) / len(fila)))         # para que probar_banco diga dónde
            e.movimientos.append(actual)
        elif actual and not importes_en(fila) and 0.15 <= fila[0].x < DEPOSITOS and fila[0].y - actual.lugar[1] < 0.05 and fila[0].pag == actual.lugar[0]:
            actual.detalle = f"{actual.detalle} | {txt}".strip(" |")

    # Lo que declara el PDF contra lo que sumamos. Sin esto la app no puede decir ✓.
    entra = round(sum(m.monto for m in e.movimientos if m.monto > 0), 2)
    sale = round(-sum(m.monto for m in e.movimientos if m.monto < 0), 2)
    if depositos is not None:
        e.verificacion.append(("Total de depósitos", depositos, entra))
    if retiros is not None:
        e.verificacion.append(("Total de retiros", retiros, sale))
    if e.saldo_inicial is not None and e.saldo_final is not None:
        e.verificacion.append(("Saldo final", e.saldo_final, round(e.saldo_inicial + entra - sale, 2)))
    return e


def importes_en(fila: list[Caja]) -> bool:
    return any(c.x >= DEPOSITOS and es_monto(c.texto) for c in fila)


BANCO = Banco(clave=CLAVE, nombre="Mi Banco", tipo="debito", leer=leer,
              reconoce=lambda t: "MI BANCO" in t and "CUENTA DE AHORRO" in t)      # dos letreros: el nombre y el tipo de cuenta
