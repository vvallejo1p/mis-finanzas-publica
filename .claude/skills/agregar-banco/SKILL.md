---
name: agregar-banco
description: Enseña a la app a leer el estado de cuenta de un banco nuevo, o corrige un lector que ya no cuadra. Úsala cuando la app diga «No reconozco este estado de cuenta», cuando mencionen un banco que no está en finanzas/bancos/, o cuando un PDF no cuadre.
---

# Agregar un banco

Un banco es **un archivo** en `finanzas/bancos/`. La app lo descubre sola: no hay que registrarlo en ningún lado. Vas a escribirlo sin ver un solo dato real.

Primero lee la sección de privacidad de `CLAUDE.md`. No abras el PDF, aunque la persona te lo adjunte.

## 1. Ubica el PDF

Tiene que estar en `mis-datos/estados`. Encuentra su número:

```bash
python3 ver_pdf.py --lista
```

Pregúntale a la persona **qué banco es y si la cuenta es de débito o de crédito**. Nada más. Si tiene varios meses, mejor: que los ponga todos.

## 2. Mira el acomodo

```bash
python3 ver_pdf.py 1
```

```
p2 y0.413 | x0.07 «99-ENE-9999» | x0.21 «XXXX XXXXXX» | x0.86 «9,999.99»
```

`p` página, `y` altura, `x` dónde empieza el texto; todo va de 0 a 1. Las cifras salen como 9 y lo que no es un letrero bancario como X. Si es largo, usa `--paginas 2-3`.

Apunta:

- **Letreros para reconocerlo** en las dos primeras páginas: el nombre del banco y uno del tipo de cuenta.
- **Periodo:** en qué renglón está y con qué formato de fecha.
- **La tabla:** qué la abre, qué la cierra y en qué `x` empieza cada columna. ¿El signo sale de la columna, de un `-` o de una palabra?
- **Renglones de detalle:** ¿un movimiento ocupa varios renglones?
- **Los totales que imprime el PDF:** saldo anterior, saldo final, total de depósitos y retiros (o de cargos y abonos). Sin al menos uno no se puede comprobar nada.

¿Un letrero que necesitas sale como `XXXX`? Pregúntale a la persona **qué letrero impreso** hay ahí, no qué datos. Si lo confirma: `python3 ver_pdf.py 1 --permitir "PALABRA"`.

## 3. Escribe el lector

Copia `finanzas/bancos/_plantilla.py` como `finanzas/bancos/<clave>.py`. Mira también uno de verdad que se parezca:

| Se parece a | Mira |
|---|---|
| Débito con columnas de depósito, retiro y saldo | `santander_debito.py` |
| Tarjeta de crédito, con carátula | `santander_tc.py` |
| Descripción repartida arriba y abajo de la fecha | `mercadopago.py` |
| Fechas separadas por espacios, movimientos de varios renglones | `consubanco.py` |

Reglas:

- **`clave`:** minúsculas y guion bajo, por ejemplo `bbva_debito`. Es una por tipo de cuenta. No la cambies después: identifica los movimientos en la base.
- **`tipo`:** `"debito"` o `"credito"`.
- **`reconoce`:** recibe en MAYÚSCULAS, con acentos, el texto de las dos primeras páginas. Pide **dos letreros**, y que uno sea el banco. Si un letrero se repite en otros bancos, no basta.
- **Signos:** entra > 0, sale < 0. En crédito, compra < 0 y pago > 0.
- **`verificacion`:** agrega `(nombre, lo que dice el PDF, lo que sumaste)` por cada total. Lo que dice el PDF siempre sale del PDF. Nunca lo calcules tú, ni ajustes un movimiento para que cuadre.
- **`lugar=(página, altura)`** en cada `Movimiento`: con eso `probar_banco.py` te dice dónde está la falla.
- **`saldo_final`** en débito: de ahí sale cuánto dinero tiene la persona.
- **`caratula`** en crédito: saldo, fecha límite, pago para no generar intereses. Regresa las mismas claves que la de `santander_tc.py`, y `ok` solo si las cuentas de la propia carátula cuadran; un dato que el PDF no traiga va en `None`. Sin ella los gastos entran, pero la app no sabe cuánto se debe ni cuándo pagar.
- `monto()` y `fecha()` de `finanzas/ocr.py` ya aguantan errores del OCR. Úsalas. `fecha()` entiende `03-ENE-2026` y `03-01-2026`; para otro formato conviértelo antes.
- Nada de `print`, y nada real en comentarios.

## 4. Pruébalo con los datos de verdad

```bash
python3 probar_banco.py 1 --detalle
```

No enseña montos: dice si cada total cuadra y, si no, por dónde buscar. Repite hasta que diga `LISTO`.

| Dice | Suele ser |
|---|---|
| ningún renglón leído la explica | Falta un renglón: otra página, un formato distinto, o cortaste la tabla antes |
| igual al monto de un renglón | Está repetido, o leíste un subtotal como movimiento |
| el doble del monto de un renglón | Signo volteado |
| fecha lejos del periodo | Día y mes al revés, o el año (¿el estado cruza de diciembre a enero?) |
| lo reconocen dos lectores | `reconoce` es muy general |

Luego corre `python3 probar_banco.py` completo: todos los meses del banco nuevo, y que los otros sigan igual. Si el PDF trae texto, prueba también `--ocr`.

**Si no logras que cuadre, dilo.** No lo entregues como listo ni quites la verificación.

## 5. Déjale una prueba inventada

En `pruebas/test_bancos.py` agrega una hoja con `cajas(...)` y ponla en `CASOS`. Copia el acomodo, **nunca** los datos: nombres, montos y fechas inventados.

```bash
python3 -m unittest discover -s pruebas -t .
```

## 6. Entrégalo

Pídele a la persona que abra la app otra vez: importa sola. Dile qué banco quedó, cuántos PDF cuadran y si falta algo, como la carátula.

Si quiere compartir el lector, ofrécele preparar un pull request con **solo** el lector y su prueba. Antes de subir nada, enséñale el diff y espera su sí.
