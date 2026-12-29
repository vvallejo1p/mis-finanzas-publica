---
name: instalar
description: Instala y configura Mis Finanzas en la Mac de la persona, de principio a fin. Úsala cuando pidan instalar, configurar, empezar o arrancar la app, o cuando algo de la instalación falle.
---

# Instalar Mis Finanzas

Lleva a la persona de la mano, un paso a la vez. Primero lee la sección de privacidad de `CLAUDE.md`: tú preparas la app, pero no ves sus datos.

## 1. Revisa qué falta

```bash
python3 configurar.py --revisar
```

- **No es Mac:** explica que la lectura de PDF usa el OCR de macOS. Ofrece el demo y detente ahí.
- **Faltan las herramientas de Xcode:** pídele que corra `xcode-select --install` en su Terminal y acepte la ventana. Son gratis y tardan unos minutos. Espera a que te diga que terminó.

## 2. Que la vea antes de darle sus datos

Ofrece el demo: `python3 demo.py`. Todo es inventado y se borra al cerrar. Si ya quiere empezar, sáltalo.

## 3. Configurar: lo hace la persona

Pídele que abra Terminal en esta carpeta y corra:

```bash
python3 configurar.py
```

Pregunta su nombre y si factura en RESICO. **Lo corre ella, no tú**, para que su nombre no pase por el chat. Cuando termine, comprueba con `python3 configurar.py --revisar`.

## 4. Sus estados de cuenta

1. Abre la carpeta: `open mis-datos/estados`
2. Pídele que baje de la página de su banco los estados en **PDF** (los originales, no capturas) y los ponga ahí. Con 3 meses ya sirve; con 6 o más salen las comparaciones.
3. Revisa cuáles se reconocen: `python3 ver_pdf.py --lista`

Según lo que salga:

- **Un banco conocido:** sigue.
- **`SIN LECTOR`:** usa la skill `/agregar-banco` para ese número.
- **`TIENE CONTRASEÑA`:** que la persona lo abra en Vista Previa con su contraseña y lo exporte como PDF con otro nombre, sin cifrar. Nunca le pidas la contraseña.

Después: `python3 probar_banco.py`. Todos deberían decir `LISTO`. Si uno conocido no cuadra, usa `/agregar-banco` para corregirlo.

## 5. Arrancar

Pídele que corra `./iniciar.sh`. La app importa los PDF y abre el navegador. No la abras tú: ahí ya están sus datos.

Para tenerla en el Dock, corre `./macos/construir_app.sh` y dile que arrastre `Mis Finanzas.app` al Dock. La primera vez macOS pide permiso para la carpeta: que lo acepte.

## 6. Primeros pasos en la app

Dile solo esto, y que vaya a su ritmo:

1. **Movimientos → Clasificar:** poner categoría a lo que no se reconoció.
2. **Plan → Límites:** cuánto quiere gastar como máximo en cada cosa.
3. **Plan → Metas:** para qué está ahorrando.

Cierra diciendo qué quedó funcionando y qué falta, sin adornar. Si algún PDF no cuadra, dilo.
