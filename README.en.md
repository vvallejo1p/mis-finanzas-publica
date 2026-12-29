<img src="docs/mapa/portada.svg" width="100%" alt="Mis Finanzas: your money is a planet, defend it">

<p align="right"><a href="README.md">Español</a> · <b>English</b></p>

**Mis Finanzas** ("My Finances") reads the PDF statements your bank sends you, on your own Mac, and turns them into a world you can defend. Overspend and you come under attack. Pay on time and your defenses light up. Save and you conquer planets.

The numbers are real and checked against the totals printed on each statement. The spaceships are there so you actually want to open it.

**Mac only** (macOS 12 or later), built for banks in Mexico, with a Spanish interface. The demo runs anywhere.

<p align="center"><img src="docs/img/inicio.jpg" width="88%" alt="Home: a planet under attack because one spending limit was exceeded"><br><sub>One limit exceeded: the beam has already turned half a continent to glass. All data in the screenshots is invented.</sub></p>

## Try it in a minute

You need Python 3.9 or later, and nothing else:

```bash
python3 demo.py
```

It invents a person with accounts, purchases and invoices, opens your browser, and deletes everything when you close it.

## 🤖 Your agent sets it up, without seeing your money

The repo ships with instructions for [Claude Code](https://claude.com/claude-code). Clone it, open the folder with Claude and type:

| You type | What it does |
|---|---|
| `/instalar` | Checks your Mac, guides you through setup and confirms your statements can be read |
| `/agregar-banco` | Teaches the app to read a bank it doesn't know yet |

Anything an agent reads leaves your computer, so it never gets the real statement. It gets this:

```
p2 y0.413 | x0.07 «99-ENE-9999» | x0.21 «XXXX XXXXXX» | x0.86 «9,999.99»
```

1. **[`ver_pdf.py`](ver_pdf.py) masks everything** except a short list of banking words. It is an allowlist, so a name is hidden even if nobody planned for it.
2. **[`probar_banco.py`](probar_banco.py) checks the parser on your Mac** against the statement's real totals. The agent only learns whether they match and which row to look at.
3. **[`.claude/candado.py`](.claude/candado.py) is a hook that blocks** opening your PDFs, database or settings.

**What it doesn't do:** a masked amount still shows how many digits it has. The hook prevents accidents, but it is not a vault: it only works in Claude Code, and a program written to get around it could.

## What's inside

| Page | Question it answers | Highlights |
|---|---|---|
| **Inicio** | How am I doing today? | A 3D planet drawn on a plain canvas, a monthly battery, a pet that reacts to your month |
| **Movimientos** | Where did it go? | A space station of expenses, stories, maps, a street of the places you visit, a monthly newspaper |
| **Plan** | What do I want? | Limits with lives, savings goals as expeditions, a football league, a school report card |
| **Calendario** | What's coming? | Payments approaching as fronts in a war map, subscriptions as film posters |
| **Cuentas** | What do I have and owe? | Cards that flip and open into a cockpit, missing statements, bank fees as fouls |
| **Impuestos** | What do I owe in tax? | For freelancers under Mexico's RESICO regime. It can be turned off |

<p align="center"><img src="docs/img/estacion.jpg" width="49%" alt="Expenses as ships docked by category"> <img src="docs/img/cabina.jpg" width="49%" alt="Cockpit of a credit card"><br><img src="docs/img/guerra.jpg" width="49%" alt="Upcoming payments as a war map"> <img src="docs/img/liga.jpg" width="49%" alt="Monthly limits as a football league"></p>

The [Spanish README](README.md) covers every feature, with what you see and how it works.

## How it works

```mermaid
flowchart LR
    A["📄 Bank PDF"] --> B{"Has text?"}
    B -- Yes --> D["That bank's parser"]
    B -- No --> C["👁️ macOS OCR<br/>on your Mac"] --> D
    D --> E{"Matches its own<br/>printed totals?"}
    E -- No --> F["Read again at another<br/>resolution"] --> D
    E -- Yes --> G["🏷️ Merchant<br/>and category"]
    G --> H[("SQLite<br/>on your Mac")]
    H --> I["Local server<br/>127.0.0.1"] --> J["🌍 The app"]
    I --> K["🔐 Encrypted copy"] --> L["📱 iPhone"]
```

- **It never assumes.** Nothing counts as paid or saved until you confirm it or your bank shows it.
- **If something is missing, it says so.** An incomplete month is marked as incomplete.
- **Almost no dependencies.** Python's standard library, one `index.html`, and two small Swift programs. No npm, no framework.
- **One file per bank** in [`finanzas/bancos/`](finanzas/bancos), discovered automatically.

## Privacy

- The server only listens on `127.0.0.1` and checks `Host`, `Origin` and its own header on every request.
- Everything of yours lives in `mis-datos/`. The `.gitignore` is an allowlist, so new files stay out of git unless they are named.
- Two things leave your Mac. Apple Maps gets the names of places you look up, never amounts or dates. Your own iCloud gets an encrypted copy, plus the widget summary and the expenses you note on the iPhone, which the app does not encrypt.
- It never asks for your bank password.

## Use it with your statements

With Claude Code, open the folder and type `/instalar`. By hand:

```bash
xcode-select --install
```

```bash
python3 configurar.py
```

Put your PDFs in `mis-datos/estados/`, then:

```bash
./iniciar.sh
```

## Limits

- It reads Santander Mexico (debit and credit), Mercado Pago and Consubanco. Add others with `/agregar-banco`.
- One account of each type per bank, and one currency (MXN).
- Password-protected PDFs must first be exported without the password from Preview.
- Tax figures are an aid, not a replacement for your accountant.

If you add a bank, a pull request with only the parser and its invented test is welcome. **Never upload a statement**, not even as an example.

---

<p align="center"><sub><a href="LICENSE">MIT</a> license. Not affiliated with any bank, Apple or the Mexican tax authority.</sub></p>
