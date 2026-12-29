"""Lectura del OCR: cajas de texto -> renglones, y conversión de montos y fechas."""
from __future__ import annotations

import csv
import os
import re
import subprocess
from dataclasses import dataclass
from datetime import date
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
OCR_BIN = APP / "ocr" / "ocr"
OCR_CACHE = Path(os.environ.get("MISFINANZAS_DATOS") or APP / "mis-datos" / "data") / "ocr"


@dataclass
class Caja:
    pag: int
    x: float
    y: float      # centro vertical
    w: float
    h: float
    texto: str


def leer_texto(pdf: Path) -> list[Caja]:
    """El texto que trae el propio PDF (exacto). Vacío si el PDF es pura imagen."""
    _compilar()
    r = _correr(str(pdf), "texto", stdout=subprocess.PIPE)
    return _cajas(r.stdout.splitlines())


class ConClave(ValueError):
    pass


def _correr(*args, **k):
    r = subprocess.run([str(OCR_BIN), *args], stderr=subprocess.PIPE, text=True, **k)
    if r.returncode == 3:
        raise ConClave("el PDF tiene contraseña: ábrelo en Vista Previa, exporta una copia sin ella y usa esa")
    r.check_returncode()
    return r


def _compilar():
    fuente = APP / "ocr" / "ocr.swift"
    if not OCR_BIN.exists() or OCR_BIN.stat().st_mtime < fuente.stat().st_mtime:
        subprocess.run(["swiftc", "-O", str(fuente), "-o", str(OCR_BIN)], check=True)


def correr_ocr(pdf: Path, escala: int = 3, franjas: int = 1) -> Path:
    """Corre el OCR de macOS sobre el PDF (si no está en caché) y regresa el .tsv."""
    OCR_CACHE.mkdir(parents=True, exist_ok=True)
    tsv = OCR_CACHE / (f"{pdf.stem}.tsv" if (escala, franjas) == (3, 1) else f"{pdf.stem}@{escala}x{franjas}.tsv")
    if tsv.exists() and tsv.stat().st_size > 0:
        return tsv
    _compilar()
    tmp = tsv.with_suffix(".tmp")
    with open(tmp, "w") as out:
        _correr(str(pdf), str(escala), str(franjas), stdout=out)
    tmp.rename(tsv)
    return tsv


# Vision a veces regresa letras cirílicas idénticas a las latinas ('Аgо' en vez de 'Ago').
_HOMOGLIFOS = str.maketrans("АВСЕНКМОРТХаеорсуіу", "ABCEHKMOPTXaeopcyiy")


def leer_cajas(tsv: Path) -> list[Caja]:
    with open(tsv, newline="") as f:
        return _cajas(f)


def _cajas(lineas) -> list[Caja]:
    cajas = []
    for r in csv.reader(lineas, delimiter="\t", quoting=csv.QUOTE_NONE):
        if len(r) < 6:
            continue
        x, y, w, h = map(float, r[1:5])
        texto = "\t".join(r[5:]).strip().translate(_HOMOGLIFOS)
        cajas.append(Caja(int(r[0]), x, y + h / 2, w, h, texto))
    return cajas


def renglones(cajas: list[Caja], tolerancia: float = 0.005) -> list[list[Caja]]:
    """Agrupa cajas que están a la misma altura en la misma página. Ordenado de arriba a abajo."""
    filas: list[list[Caja]] = []
    for c in sorted(cajas, key=lambda c: (c.pag, c.y)):
        if filas and filas[-1][0].pag == c.pag and abs(filas[-1][-1].y - c.y) < tolerancia:
            filas[-1].append(c)
        else:
            filas.append([c])
    for f in filas:
        f.sort(key=lambda c: c.x)
    return filas


def texto_completo(cajas: list[Caja]) -> str:
    return "\n".join(" ".join(c.texto for c in f) for f in renglones(cajas))


# ---------- montos ----------
_MONTO = re.compile(r"^\$?\s*-?\s*\$?\s*\d[\d.,\s]*\d$|^\$?\s*-?\d$")


def es_monto(s: str) -> bool:
    s = s.strip()
    return bool(_MONTO.match(s)) and bool(re.search(r"[.,]\d{2}$", s))


def monto(s: str) -> float:
    """'$ 12,345.67' / '$1.234.56' / '$-1,000.00' / '12.345.67' -> float.
    El OCR a veces confunde coma y punto, así que el decimal es el último separador
    seguido de exactamente 2 dígitos."""
    s = s.strip().replace(" ", "")
    neg = "-" in s
    digits = re.sub(r"[^\d.,]", "", s)
    m = re.match(r"^(.*?)[.,](\d{2})$", digits)
    if m:
        entero, dec = re.sub(r"[.,]", "", m.group(1)) or "0", m.group(2)
        v = float(f"{entero}.{dec}")
    else:
        v = float(re.sub(r"[.,]", "", digits))
    return -v if neg else v


# ---------- fechas ----------
MESES = {"ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6,
         "JUL": 7, "AGO": 8, "SEP": 9, "SET": 9, "OCT": 10, "NOV": 11, "DIC": 12}

FECHA_TEXTO = re.compile(r"(\d{1,2})-([A-Za-z0-9]{3})-(\d{4})")   # '08-0ct-2026'
FECHA_LARGA = re.compile(r"(\d{1,2}) AL (\d{1,2}) DE ([A-Z]+) DE (\d{4})", re.I)   # estados de 2022-2023
FECHA_NUM = re.compile(r"(\d{2})-(\d{2})-(\d{4})")


def _mes(m: str) -> int | None:
    """'SFP' -> 9: acepta una sola letra mal leída, si solo hay un mes posible."""
    m = m.upper().replace("0", "O").replace("1", "I")
    if m in MESES:
        return MESES[m]
    posibles = {n for k, n in MESES.items() if sum(a != b for a, b in zip(k, m)) == 1}
    return posibles.pop() if len(posibles) == 1 else None


def fecha(s: str) -> date | None:
    m = FECHA_TEXTO.search(s)
    if m:
        mes = {"JUI": "JUL", "JU1": "JUL"}.get(m.group(2).upper(), m.group(2))  # 'JuI' leído por OCR
        if n := _mes(mes):
            try:
                return date(int(m.group(3)), n, int(m.group(1)))
            except ValueError:
                return None
    m = FECHA_NUM.search(s)
    if m:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    return None
