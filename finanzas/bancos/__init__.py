"""Los bancos que la app sabe leer. Un archivo por banco: pon uno nuevo en esta carpeta y aparece solo."""
from __future__ import annotations

import importlib
import pkgutil

from ..ocr import Caja, texto_completo
from .base import Banco, Estado, Movimiento  # noqa: F401


def _cargar() -> dict[str, Banco]:
    todos: dict[str, Banco] = {}
    for m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        if m.name == "base" or m.name.startswith("_"):
            continue
        b = importlib.import_module(f"{__name__}.{m.name}").BANCO
        if b.clave in todos:
            raise ValueError(f"Dos bancos usan la clave {b.clave}")
        if b.tipo not in ("debito", "credito"):
            raise ValueError(f"{b.clave}: el tipo es debito o credito")
        todos[b.clave] = b
    return todos


BANCOS = _cargar()


def portada(cajas: list[Caja]) -> str:
    """Lo que ve `reconoce`. Solo las dos primeras páginas: más adelante salen nombres de otros bancos en las transferencias."""
    return texto_completo([c for c in cajas if c.pag <= 2]).upper()


def detectar(cajas: list[Caja]) -> Banco:
    """El banco de este PDF. Tiene que ser uno y solo uno: con dos candidatos es mejor avisar que adivinar."""
    texto = portada(cajas)
    quienes = [b for b in BANCOS.values() if b.reconoce(texto)]
    if not quienes:
        raise ValueError("No reconozco este estado de cuenta. Pídele a Claude: /agregar-banco")
    if len(quienes) > 1:
        raise ValueError("Lo reconocen dos lectores: " + " y ".join(b.clave for b in quienes))
    return quienes[0]


def leer(cajas: list[Caja]) -> Estado:
    return detectar(cajas).leer(cajas)


def es_credito(cuenta: str) -> bool:
    return cuenta in BANCOS and BANCOS[cuenta].tipo == "credito"


def nombre(cuenta: str) -> str:
    return BANCOS[cuenta].nombre if cuenta in BANCOS else cuenta
