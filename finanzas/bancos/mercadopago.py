"""Mercado Pago: cuenta digital."""
from __future__ import annotations

import re

from ..ocr import Caja, es_monto, fecha, monto
from .base import TOL, Banco, Estado, Movimiento

CLAVE = "mercadopago"


def leer(cajas: list[Caja]) -> Estado:
    e = Estado(CLAVE)
    entradas = salidas = None
    for c in cajas:
        for etiqueta in ("Saldo inicial:", "Saldo final:", "Entradas:", "Salidas:"):
            if etiqueta in c.texto:
                v = monto(c.texto.split(":", 1)[1])
                if etiqueta == "Saldo inicial:": e.saldo_inicial = v
                elif etiqueta == "Saldo final:": e.saldo_final = v
                elif etiqueta == "Entradas:": entradas = v
                else: salidas = v

    # Cada movimiento se ancla en su fecha; la descripción puede ocupar 1-2 líneas
    # arriba y abajo de la fecha, y el ID a veces se parte en dos líneas.
    anclas = [c for c in cajas if c.x < 0.24 and re.match(r"\d{2}-\d{2}-\d{4}", c.texto)]
    anclas.sort(key=lambda c: (c.pag, c.y))
    grupos = {id(a): [] for a in anclas}
    for c in cajas:
        if c in anclas or c.x < 0.2:         # la descripción empieza en 0.21 o 0.25, según el mes
            continue
        cercanas = [a for a in anclas if a.pag == c.pag and abs(a.y - c.y) < 0.03]
        if cercanas:
            a = min(cercanas, key=lambda a: abs(a.y - c.y))
            grupos[id(a)].append(c)

    saldo = e.saldo_inicial
    for a in anclas:
        g = sorted(grupos[id(a)], key=lambda c: (c.y, c.x))
        desc, ids, valor, nuevo_saldo = [], [], None, None
        if len(a.texto) > 10:                    # '26-08-2026 Ganancia'
            desc.append(a.texto[10:].strip())
        for c in g:
            if c.x >= 0.6 and es_monto(c.texto):
                if c.x < 0.74: valor = monto(c.texto)
                else: nuevo_saldo = monto(c.texto)
            elif 0.45 <= c.x < 0.6:
                ids.append(c.texto)
            elif c.x < 0.45:
                t = c.texto
                m = re.search(r"\s(\d{10,})$", t)    # ID pegado a la descripción
                if m:
                    ids.append(m.group(1)); t = t[:m.start()]
                desc.append(t)
        if valor is None:
            continue
        mv = Movimiento(CLAVE, fecha(a.texto), " ".join(desc).strip(), valor,
                        referencia="".join(ids).replace(" ", ""))
        if saldo is not None and nuevo_saldo is not None:
            delta = round(nuevo_saldo - saldo, 2)
            if abs(delta - mv.monto) >= TOL:
                if abs(abs(delta) - abs(mv.monto)) < TOL:
                    mv.monto = delta
                else:
                    mv.revisar = f"saldo no cuadra: esperaba {delta:+.2f}"
        if nuevo_saldo is not None:
            saldo = nuevo_saldo
        e.movimientos.append(mv)

    if e.movimientos:
        e.inicio = min(m.fecha for m in e.movimientos)
        e.fin = max(m.fecha for m in e.movimientos)
    ent = round(sum(m.monto for m in e.movimientos if m.monto > 0), 2)
    sal = round(sum(m.monto for m in e.movimientos if m.monto < 0), 2)
    if entradas is not None: e.verificacion.append(("Entradas", entradas, ent))
    if salidas is not None: e.verificacion.append(("Salidas", salidas, sal))
    if e.saldo_inicial is not None and e.saldo_final is not None:
        e.verificacion.append(("Saldo final", e.saldo_final, round(e.saldo_inicial + ent + sal, 2)))
    return e


BANCO = Banco(clave=CLAVE, nombre="MercadoPago", tipo="debito", leer=leer, releer=False, origen_mudo=True,
              reconoce=lambda t: "ESTADO DE SALDOS Y MOVIMIENTOS" in t and "MERCADO" in t)
