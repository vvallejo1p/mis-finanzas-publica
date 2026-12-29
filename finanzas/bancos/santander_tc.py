"""Santander: tarjeta de crédito."""
from __future__ import annotations

import re
from collections import Counter

from ..ocr import FECHA_TEXTO, Caja, es_monto, fecha, monto, renglones
from .base import TOL, Banco, Estado, Movimiento

CLAVE = "santander_tc"


def _limpia_desc(c: Caja, col_x: float) -> str:
    """El OCR a veces lee la línea vertical de la tabla como '[', '|', 'L' o 'I' pegada
    al inicio. Si la caja empieza antes que la columna, quitamos ese primer carácter."""
    t = c.texto
    if c.x < col_x - 0.003 and len(t) > 2 and t[0] in "[|!lIL1" and t[1].isupper():
        t = t[1:]
    return re.sub(r"\bPAY PAL\b", "PAYPAL", t).strip()


_ABONO_TC = re.compile(r"PAGO POR TRANSFERENCIA|SU PAGO|CASH ?BACK|PAGO RECIBIDO|BONIFICACI|DEVOLUCI|"
                       r"REEMBOLSO|CANCELACI|ABONO", re.I)


def leer(cajas: list[Caja]) -> Estado:
    e = Estado(CLAVE)
    total_cargos = total_abonos = None
    for fila in renglones(cajas):
        txt = " ".join(c.texto for c in fila)
        if "Periodo:" in txt:
            fs = [fecha(f) for f in re.findall(r"\d{1,2}-\w{3}-\d{4}", re.sub(r"\s*-\s*", "-", txt))]
            if len(fs) == 2 and all(fs):
                e.inicio, e.fin = fs
        if "Fecha de corte" in txt and e.fin is None:
            e.fin = fecha(txt)          # si el renglón "Periodo:" salió mal
        if re.search(r"Total (de )?cargos\b", txt, re.I) and es_monto(fila[-1].texto):
            total_cargos = monto(fila[-1].texto)
        if re.search(r"Total (de )?abonos\b", txt, re.I) and es_monto(fila[-1].texto):
            total_abonos = monto(fila[-1].texto)

        # Las dos fechas (operación y cargo) pueden venir en cajas separadas, juntas en una
        # ('07-May-2026 |08-May-2026|PP ITUNES') o partidas ('03-' + '-Oct-2026').
        izq = [c for c in fila if c.x < 0.22]
        txt_izq = re.sub(r"(\d)-\s+-?([A-Za-z0-9]{3}-)", r"\1-\2", " ".join(c.texto for c in izq))
        txt_izq = re.sub(r"(\d)\s*-?[\s(]+-?([A-Za-z0-9]{3}-\d{4})", r"\1-\2", txt_izq)   # '27 -Oct-2025'
        fechas = [f for f in FECHA_TEXTO.finditer(txt_izq) if fecha(f.group())]
        if len(fechas) < 2:          # la tabla de meses sin intereses solo trae una fecha
            continue
        importes = [c for c in fila if c.x >= 0.84 and es_monto(c.texto)]
        if not importes:
            continue
        desc_cajas = [c for c in fila if 0.21 <= c.x < 0.84 and c not in izq and c not in importes]
        descripcion = _limpia_desc(desc_cajas[0], 0.24) if desc_cajas else ""
        pegado = txt_izq[fechas[1].end():].strip(" |[]")   # '12-Ago-2026 | MERCADO PAGO'
        if pegado:
            descripcion = (pegado + " " + descripcion).strip()
        resto = [c.texto for c in desc_cajas[1:] if c.texto.strip("+- ")]
        signo_menos = any(c.texto.strip() == "-" for c in fila if 0.76 <= c.x < 0.86)
        es_abono = signo_menos or bool(_ABONO_TC.search(descripcion))
        valor = abs(monto(importes[-1].texto))
        e.movimientos.append(Movimiento(
            CLAVE, fecha(fechas[0].group()), descripcion,
            valor if es_abono else -valor,
            referencia=" ".join(resto), lugar=(fila[0].pag, sum(c.y for c in fila) / len(fila))))

    if e.inicio is None and e.movimientos:      # el OCR no pudo leer el renglón "Periodo:"
        e.inicio = min(m.fecha for m in e.movimientos)
    _verificar(e, total_cargos, total_abonos)
    return e


def _verificar(e: Estado, total_cargos: float | None, total_abonos: float | None):
    e.verificacion = []
    cargos = sum(-m.monto for m in e.movimientos if m.monto < 0)
    abonos = sum(m.monto for m in e.movimientos if m.monto > 0)
    # Si el OCR no vio el '-' de un abono, sobra justo ese monto en cargos y falta en abonos.
    if total_cargos is not None and total_abonos is not None:
        sobra = round(cargos - total_cargos, 2)
        if sobra > 0 and abs(round(total_abonos - abonos, 2) - sobra) < TOL:
            m = next((m for m in reversed(e.movimientos) if abs(m.monto + sobra) < TOL), None)
            if m:
                m.monto = sobra
                m.referencia = (m.referencia + " (abono: signo corregido al cuadrar)").strip()
                cargos, abonos = cargos - sobra, abonos + sobra
    if total_cargos is not None:
        e.verificacion.append(("Total de cargos", total_cargos, round(cargos, 2)))
    if total_abonos is not None:
        e.verificacion.append(("Total de abonos", total_abonos, round(abonos, 2)))


def fusionar(lecturas: list[Estado]) -> Estado:
    """Junta varias lecturas del mismo PDF: cada renglón se reconoce por su página y altura, y
    fecha, texto y monto se deciden por mayoría. Los totales del PDF dicen si quedó bien."""
    def mayoria(vals):
        return Counter(vals).most_common(1)[0][0]

    grupos: list[list[Movimiento]] = []
    for m in sorted((m for e in lecturas for m in e.movimientos), key=lambda m: m.lugar):
        g = grupos[-1] if grupos else None
        if g and g[0].lugar[0] == m.lugar[0] and abs(g[0].lugar[1] - m.lugar[1]) < 0.005:
            g.append(m)
        else:
            grupos.append([m])
    r = Estado(CLAVE)
    r.inicio = mayoria([e.inicio for e in lecturas if e.inicio] or [None])
    r.fin = mayoria([e.fin for e in lecturas if e.fin] or [None])
    for g in grupos:
        desc = mayoria([m.descripcion for m in g if m.descripcion] or [""])
        ref = mayoria([m.referencia for m in g if "signo corregido" not in m.referencia] or [""])
        abono = sum(m.monto > 0 for m in g) * 2 > len(g)
        valor = mayoria([abs(m.monto) for m in g])
        r.movimientos.append(Movimiento(CLAVE, mayoria([m.fecha for m in g]), desc,
                                        valor if abono else -valor, referencia=ref, lugar=g[0].lugar))
    totales = {q: mayoria([v for e in lecturas for n, v, _ in e.verificacion if n == q] or [None])
               for q in ("Total de cargos", "Total de abonos")}
    _verificar(r, totales["Total de cargos"], totales["Total de abonos"])
    return r


# ---------- carátula: lo que debes, cuándo pagar y qué te cobraron ----------
_CARATULA = {      # campo: etiqueta en la carátula del estado
    "no_intereses": r"^.*Pago para no generar intereses:",
    "minimo": r"^.*Pago m[ií]nimo:",
    "intereses": r"^Monto de intereses(?!.*pagad)",
    "comisiones": r"^Monto de comisiones(?! totales)",
    "iva": r"^IVA de intereses",
    "saldo_regular": r"Saldo cargos regulares:",
    "saldo_meses": r"Saldo cargos a meses:",
    "saldo": r"Saldo deudor total:",
    "limite_credito": r"L[ií]mite de cr[ée]dito:",
    "disponible": r"Cr[ée]dito disponible:",
}


def caratula(cajas: list[Caja]) -> dict:
    """Lee la carátula. 'ok' solo si el propio estado se comprueba a sí mismo:
    regulares + meses = total, y límite - disponible = total."""
    r: dict = dict.fromkeys(_CARATULA)
    r["limite_pago"] = None
    for fila in renglones([c for c in cajas if c.pag <= 3]):
        for i, c in enumerate(fila):
            if r["limite_pago"] is None and re.search(r"Fecha l[ií]mite de pago", c.texto, re.I):
                f = fecha(re.sub(r"\s*-\s*", "-", " ".join(x.texto for x in fila[i:])))
                r["limite_pago"] = str(f) if f else None
            for campo, etiqueta in _CARATULA.items():
                if r[campo] is None and re.search(etiqueta, c.texto, re.I):
                    v = next((monto(x.texto) for x in fila[i + 1:] if es_monto(x.texto)), None)
                    if v is not None:
                        r[campo] = v
    def suma(total, *partes):
        return None not in (total, *partes) and abs(total - sum(partes)) < TOL
    r["ok"] = bool(r["limite_pago"] and r["no_intereses"] is not None and r["intereses"] is not None
                   and (suma(r["saldo"], r["saldo_regular"], r["saldo_meses"])
                        or suma(r["saldo"], r["no_intereses"], r["saldo_meses"]))
                   and suma(r["limite_credito"], r["disponible"], r["saldo"]))
    return r


BANCO = Banco(clave=CLAVE, nombre="TC Santander", tipo="credito", leer=leer, caratula=caratula, fusionar=fusionar,
              reconoce=lambda t: "SANTANDER" in t and ("TARJETA TITULAR" in t or "PAGO PARA NO GENERAR INTERESES" in t)
              and "CUENTA DE CHEQUES" not in t)
