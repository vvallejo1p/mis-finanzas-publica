"""Santander: débito (Supercuenta, Select y cuenta de cheques)."""
from __future__ import annotations

import re

from ..ocr import FECHA_LARGA, Caja, es_monto, fecha, monto, renglones
from .base import TOL, Banco, Estado, Movimiento

CLAVE = "santander_debito"
_INICIO_DEB = re.compile(r"^(\d{2}-[A-Z0-9]{3}-\d{4})[\s|]+(\d+)[\s|]+(.*)$", re.I)


def leer(cajas: list[Caja]) -> Estado:
    e = Estado(CLAVE)
    dentro = False
    saldo = None
    actual: Movimiento | None = None
    tot_dep = tot_ret = None
    volteados: list[Movimiento] = []

    for fila in renglones(cajas):
        txt = " ".join(c.texto for c in fila)
        m = re.search(r"PERIODO DEL (\S+) AL (\S+)", txt)
        if m and e.inicio is None:
            e.inicio, e.fin = fecha(m.group(1)), fecha(m.group(2))
        if e.inicio is None and "PERIODO" in txt and (m := FECHA_LARGA.search(txt)):
            d1, d2, mes, anio = m.groups()
            e.inicio, e.fin = (fecha(f"{d}-{mes[:3]}-{anio}") for d in (d1, d2))
        if "DETALLE DE MOVIMIENTOS CUENTA DE CHEQUES" in txt.upper():
            dentro = True
            continue
        if not dentro:
            continue
        if re.search(r"DETALLE DE MOVIMIENTOS DINERO CRECIENTE", txt, re.I):
            break                       # 2022-2023: sigue la tabla de la inversión, que es otra cuenta
        if "SALDO FINAL DEL PERIODO ANTERIOR" in txt:
            if es_monto(fila[-1].texto) and e.saldo_inicial is None:
                saldo = e.saldo_inicial = monto(fila[-1].texto)
            continue
        if "SALDO FINAL DEL PERIODO" in txt:
            if es_monto(fila[-1].texto):
                e.saldo_final = monto(fila[-1].texto)
            break

        izq = [c for c in fila if c.x < 0.58]
        importes = [c for c in fila if c.x >= 0.58 and es_monto(c.texto)]
        izq_txt = " ".join(c.texto for c in izq).strip()
        ini = _INICIO_DEB.match(izq_txt)

        if ini and importes:
            dep = sum(monto(c.texto) for c in importes if c.x < 0.71)
            ret = sum(monto(c.texto) for c in importes if 0.71 <= c.x < 0.84)
            nuevo_saldo = next((monto(c.texto) for c in importes if c.x >= 0.84), None)
            mv = Movimiento(CLAVE, fecha(ini.group(1)), ini.group(3).strip(),
                            round(dep - ret, 2), referencia=ini.group(2))
            if saldo is not None and nuevo_saldo is not None:
                delta = round(nuevo_saldo - saldo, 2)
                if abs(delta - mv.monto) >= TOL:
                    if abs(abs(delta) - abs(mv.monto)) < TOL:
                        mv.monto = delta          # el OCR puso el monto en la columna equivocada
                        volteados.append(mv)
                    else:
                        mv.revisar = f"saldo no cuadra: esperaba {delta:+.2f}"
            if nuevo_saldo is not None:
                saldo = nuevo_saldo
            e.movimientos.append(mv)
            actual = mv
        elif izq and not importes and actual and 0.14 <= izq[0].x < 0.30:
            actual.detalle = (actual.detalle + " | " + izq_txt).strip(" |")
        elif importes and (not izq_txt or izq_txt.upper() == "TOTAL"):
            vals = [(c.x, monto(c.texto)) for c in importes]
            tot_dep = next((v for x, v in vals if x < 0.71), tot_dep)
            tot_ret = next((v for x, v in vals if 0.71 <= x < 0.84), tot_ret)
            if izq_txt.upper() == "TOTAL" and vals[-1][0] >= 0.84:   # 2022-2023: el saldo final va aquí
                e.saldo_final = vals[-1][1]

    def sumas():
        return (round(sum(m.monto for m in e.movimientos if m.monto > 0), 2),
                round(sum(-m.monto for m in e.movimientos if m.monto < 0), 2))

    dep, ret = sumas()
    # Un saldo leído en el renglón vecino puede voltear un signo que estaba bien: si los totales
    # del PDF cuadran sin voltear, nos quedamos con la columna original.
    if volteados and tot_dep is not None and tot_ret is not None and abs(dep - tot_dep) >= TOL:
        for m in volteados: m.monto = -m.monto
        if abs(sumas()[0] - tot_dep) < TOL and abs(sumas()[1] - tot_ret) < TOL:
            dep, ret = sumas()
        else:
            for m in volteados: m.monto = -m.monto
    if tot_dep is not None:
        e.verificacion.append(("Total depósitos", tot_dep, dep))
    if tot_ret is not None:
        e.verificacion.append(("Total retiros", tot_ret, ret))
    if e.saldo_inicial is not None and e.saldo_final is not None:
        e.verificacion.append(("Saldo final", e.saldo_final, round(e.saldo_inicial + dep - ret, 2)))
    if e.cuadra:                        # lo mal leído fue el saldo del renglón, no el movimiento
        for m in e.movimientos:
            m.revisar = ""
    return e


BANCO = Banco(clave=CLAVE, nombre="Débito Santander", tipo="debito", leer=leer,
              reconoce=lambda t: "SANTANDER" in t and ("SUPERCUENTA" in t or "CUENTA DE CHEQUES" in t))
