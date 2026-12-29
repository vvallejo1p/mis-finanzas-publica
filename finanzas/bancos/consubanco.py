"""Consubanco: Consucuenta (la que da BanKaya)."""
from __future__ import annotations

import re

from ..ocr import Caja, es_monto, fecha, monto, renglones
from .base import Banco, Estado, Movimiento

CLAVE = "consubanco"


def leer(cajas: list[Caja]) -> Estado:
    """Consucuenta (la de BanKaya). Las transferencias se escriben igual que las de Santander, para que las
    mismas reglas las entiendan. El banco no dice quién te mandó, solo el concepto."""
    e = Estado(CLAVE)
    resumen: dict[str, float] = {}
    tot_abono = tot_cargo = None
    actual, extra, dentro = None, [], False

    def cierra():
        if actual is None:
            return
        texto, partes = " ".join(extra), []
        if m := re.search(r"\bA: ?([A-Z ]*?)\s*\d*(\d{4})\b", texto):
            banco = m[1].strip()
            partes += ([f"ENVIADO A {banco}"] if banco else []) + [f"A LA CUENTA ****{m[2]}"]
        if "PAGO DE SERVICIOS" in actual.descripcion:
            partes.append(re.sub(r"\d{7,}", "", texto.split(" A: ")[-1].split(" Referencia")[0]).strip())
        for i, t in enumerate(extra):
            if t.startswith("Clave de rastreo"):
                partes.append(t.upper())
                if concepto := " ".join(x for x in extra[i + 1:] if not x.startswith("Referencia")):
                    partes.append(f"CONCEPTO {concepto}")
            elif t.startswith("Referencia"):
                actual.referencia = t.split()[-1]
        actual.detalle = " | ".join(["CUENTA CONSUBANCO", *partes])
        e.movimientos.append(actual)

    for fila in renglones(cajas):
        txt = " ".join(c.texto for c in fila)
        if m := re.search(r"Periodo (\d{2}) al (\d{2}) de (\w{3})\w* del? (\d{4})", txt):
            e.inicio, e.fin = (fecha(f"{d}-{m[3]}-{m[4]}") for d in (m[1], m[2]))
        for etiqueta in ("Saldo Inicial del Periodo", "Saldo final (+)"):
            for a, b in zip(fila, fila[1:]):
                if a.texto.startswith(etiqueta) and a.x < 0.2 and es_monto(b.texto):
                    resumen[etiqueta] = monto(b.texto)
        if txt.startswith("Saldo inicial del periodo") and fila[0].pag > 1:
            dentro = True
            continue
        if not dentro or txt.startswith("Este documento"):
            continue
        importes = [c for c in fila if c.x >= 0.6 and es_monto(c.texto)]
        if txt.startswith("TOTAL/Saldo final"):
            if len(importes) == 3:
                tot_abono, tot_cargo = monto(importes[0].texto), monto(importes[1].texto)
            break
        izq = fila[0].x < 0.15 and fecha(re.sub(r"\s+", "-", fila[0].texto.strip()))
        if izq and len(importes) >= 2:
            cierra()
            extra = []
            valor = abs(monto(importes[0].texto)) * (1 if importes[0].x < 0.72 else -1)       # columna Abono o Cargo
            desc = " ".join(c.texto for c in fila[1:] if c.x < 0.6)
            sentido = "ABONO" if valor > 0 else "PAGO"
            desc = re.sub(r"^Transferencia SPEI Hr\. ?", f"{sentido} TRANSFERENCIA SPEI HORA ", desc)
            desc = re.sub(r"^(ABONO|CARGO) POR TRANSF TERCEROS.*", f"{sentido} TRANSFERENCIA TERCEROS", desc)
            actual = Movimiento(CLAVE, izq, re.sub(r" DE:$", "", desc).strip(), valor)
        elif actual is not None and fila[0].x < 0.6 and fila[0].x >= 0.15:
            extra.append(txt.strip())
    cierra()
    e.saldo_inicial, e.saldo_final = resumen.get("Saldo Inicial del Periodo"), resumen.get("Saldo final (+)")
    ent = round(sum(m.monto for m in e.movimientos if m.monto > 0), 2)
    sal = round(-sum(m.monto for m in e.movimientos if m.monto < 0), 2)
    if tot_abono is not None: e.verificacion += [("Abonos", tot_abono, ent), ("Cargos", tot_cargo, sal)]
    if e.saldo_inicial is not None and e.saldo_final is not None:
        e.verificacion.append(("Saldo final", e.saldo_final, round(e.saldo_inicial + ent - sal, 2)))
    return e


BANCO = Banco(clave=CLAVE, nombre="Consubanco", tipo="debito", leer=leer,
              reconoce=lambda t: "CONSUBANCO" in t and "CONSUCUENTA" in t)
