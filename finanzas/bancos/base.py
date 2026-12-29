"""Lo que comparten todos los lectores de banco.

Cada lector recibe las cajas de texto del PDF (con su posición) y regresa un Estado con sus movimientos
y una lista de verificaciones: los totales que el propio PDF declara contra lo que sumamos. Así un error
de lectura se ve, en lugar de esconderse.

Convención de signo: monto > 0 entra dinero a la cuenta, monto < 0 sale.
En una tarjeta de crédito, una compra es < 0 y un pago a la tarjeta es > 0.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Callable

from ..ocr import Caja

TOL = 0.015  # tolerancia de centavos al cuadrar


@dataclass
class Movimiento:
    cuenta: str
    fecha: date
    descripcion: str
    monto: float
    referencia: str = ""
    detalle: str = ""
    revisar: str = ""      # por qué este movimiento no cuadró, si aplica
    lugar: tuple[int, float] = (0, 0.0)   # página y altura del renglón, para comparar lecturas


@dataclass
class Estado:
    cuenta: str
    inicio: date | None = None
    fin: date | None = None
    saldo_inicial: float | None = None
    saldo_final: float | None = None
    movimientos: list[Movimiento] = field(default_factory=list)
    verificacion: list[tuple[str, float, float]] = field(default_factory=list)  # (qué, PDF, calculado)

    @property
    def cuadra(self) -> bool:
        """Solo es cierto si se pudo comparar algo: sin totales que comparar no hay ✓."""
        return bool(self.verificacion) and all(abs(a - b) < TOL for _, a, b in self.verificacion)

    @property
    def error(self) -> float:
        """Qué tan lejos quedó de los totales del PDF (para elegir la mejor lectura)."""
        return sum(abs(a - b) for _, a, b in self.verificacion) if self.verificacion else float("inf")


@dataclass(frozen=True)
class Banco:
    """Una cuenta que la app sabe leer. Cada archivo de esta carpeta define una y la llama BANCO."""
    clave: str                                        # así se guarda en la base: minúsculas y guion bajo; no la cambies después
    nombre: str                                       # así se ve en la app
    tipo: str                                         # "debito" (tu dinero) o "credito" (lo que debes)
    reconoce: Callable[[str], bool]                   # recibe el texto en MAYÚSCULAS de las dos primeras páginas
    leer: Callable[[list[Caja]], Estado]
    caratula: Callable[[list[Caja]], dict] | None = None        # solo crédito: saldo, fecha límite, intereses
    fusionar: Callable[[list[Estado]], Estado] | None = None    # opcional: junta varias lecturas por OCR
    releer: bool = True                               # si no cuadra, probar el OCR a otras resoluciones
    origen_mudo: bool = False                         # el banco no dice de qué cuenta tuya llegó el dinero
