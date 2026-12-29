# Mis Finanzas: guía para agentes

App local de finanzas personales para Mac. Lee los PDF del banco, comprueba que cuadren con sus propios totales y los enseña en `http://127.0.0.1:8765`. Python estándar, un solo `web/index.html` y dos programitas en Swift. Sin dependencias que instalar.

La persona que te habla puede no ser programadora. Háblale en su idioma, claro y corto, un paso a la vez.

## Privacidad: esto manda sobre todo lo demás

Todo lo que lees sale de esta Mac hacia tu proveedor. Los datos financieros de la persona no deben salir.

1. **Nunca abras** un estado de cuenta (PDF o captura), la base, ni nada dentro de `mis-datos/`. Tampoco si te lo adjuntan o te dan permiso: explícales por qué y usa las herramientas de abajo.
2. **Para ver el acomodo de un PDF:** `python3 ver_pdf.py`. Tapa cifras, nombres y comercios.
3. **Para probar un lector con datos reales:** `python3 probar_banco.py`. Dice si cuadra y dónde falla, sin enseñar montos.
4. **Para ver la app:** usa el demo (`python3 demo.py`, puerto 8766). Nunca abras el 8765 ni le pidas datos: ahí están los suyos.
5. No pidas nombre, RFC, números de cuenta, montos ni contraseñas en el chat. Si hace falta escribir algo personal, la persona lo pone en su Terminal con `python3 configurar.py`, o en la app.
6. No pongas `print` de datos en un lector, ni copies textos reales en código, pruebas, commits, issues o PR. Las pruebas llevan datos inventados.

`.claude/candado.py` bloquea lo más obvio. Si te detiene, no le busques la vuelta: usa la herramienta que te indica.

## Qué hacer según lo que te pidan

| Te piden | Haz |
|---|---|
| Instalar, configurar, empezar | Skill `/instalar` |
| «No reconozco este estado de cuenta», otro banco, un banco que dejó de cuadrar | Skill `/agregar-banco` |
| Apagar o prender Impuestos | `python3 configurar.py --impuestos no` (o `resico`) |
| Que un comercio vaya a otra categoría | Lo hace la persona en la app: toca el movimiento y cambia la categoría. La app se acuerda |
| Cambiar cómo se ve algo | `web/index.html`. Pruébalo en el demo |

## Mapa del código

| Dónde | Qué |
|---|---|
| `finanzas/bancos/` | Un archivo por banco. Se descubren solos. `_plantilla.py` es el punto de partida |
| `finanzas/bancos/base.py` | `Movimiento`, `Estado` y `Banco`: lo que todo lector regresa |
| `finanzas/ocr.py` | `Caja` (texto con posición), `renglones`, `monto`, `fecha` |
| `importar.py` | PDF → lector → comprobar → base. Si no cuadra, relee a otras resoluciones |
| `finanzas/categorias.py` | Comercio, categoría y tipo, con las reglas de la persona |
| `finanzas/resico.py` | Impuestos: solo RESICO persona física, México |
| `servidor.py` | Servidor local y revisión de cada petición |
| `web/index.html` | Toda la interfaz |

## Reglas del proyecto

- El servidor escucha solo en `127.0.0.1`. No quites las revisiones de `Host`, `Origin` ni `X-Mis-Finanzas`, y no expongas la app a internet.
- La app nunca da por hecho algo que la persona no confirmó: ni un pago, ni un ahorro, ni un origen. Si falta un dato, lo dice.
- Signos: entra dinero > 0, sale < 0. En una tarjeta de crédito, compra < 0 y pago > 0.
- Un estado que no cuadra se avisa; no se ajusta un número para que cuadre.
- Tiene que correr con Python 3.9, el que trae macOS.
- El `.gitignore` es una lista de permitidos: un archivo nuevo del proyecto hay que nombrarlo ahí. Nunca uses `git add -f`.

## Comprobar

```bash
python3 -m unittest discover -s pruebas -t .
```
