<a id="map"></a>

<img src="docs/mapa/en/portada.svg" width="100%" alt="Mis Finanzas: your money is a planet, defend it">

<p align="center"><a href="README.md">Español</a> · <b>English</b><br><br>
<a href="#liftoff"><b>🚀 Try it in a minute</b></a> &nbsp;·&nbsp; <a href="#agents"><b>🤖 How Claude sets it up</b></a> &nbsp;·&nbsp; <a href="#shield"><b>🔐 Privacy</b></a> &nbsp;·&nbsp; <a href="#engine"><b>⚙️ How it works</b></a></p>

**Mis Finanzas** ("My Finances") takes the PDF statements your bank sends you, reads them on your own Mac and turns them into a world you can defend. Overspend and you come under attack. Pay on time and your defenses light up. Save and you conquer planets.

The numbers are real, checked against what each statement says. The spaceships are there so you actually want to open it.

<p align="center"><img src="docs/img/batalla.gif" width="100%" alt="A beam turns the planet to glass until reinforcements arrive"><br><sub>You went over a limit: the beam burns the planet until your payment arrives as reinforcements. This is the real app. All data in the images is invented.</sub></p>

**Mac only**, built for banks in Mexico, with the interface in Spanish. The demo runs anywhere.

## 🎬 A quick tour

<table>
<tr>
<td width="50%"><img src="docs/img/cabina.gif" alt="A card leaves the wallet, flips and opens into a cockpit"><br><b>Climb into your card.</b> It leaves the wallet, flips over and opens into a ship's cockpit.</td>
<td width="50%"><img src="docs/img/guerra.gif" alt="A confirmed payment destroys the approaching ship"><br><b>Pay and fire.</b> Every payment is a ship closing in. Confirm you paid it and down it goes.</td>
</tr>
<tr>
<td><img src="docs/img/barrio.gif" alt="The shops you visit appear on a street month by month"><br><b>Watch your neighborhood grow.</b> The places where you spend are a street that changes every month.</td>
<td><img src="docs/img/meta.gif" alt="A ship reaches its planet and the goal becomes a colony"><br><b>Conquer a goal.</b> The ship only moves with money you confirmed you set aside.</td>
</tr>
</table>

## 🗺️ Choose where to go

**This map is clickable.** Each planet takes you to its part of the app.

<p align="center">
<a href="#home"><img src="docs/mapa/en/inicio.svg" width="33%" align="top" alt="Home: how am I doing today"></a><a href="#transactions"><img src="docs/mapa/en/movimientos.svg" width="33%" align="top" alt="Transactions: where did it go"></a><a href="#plan"><img src="docs/mapa/en/plan.svg" width="33%" align="top" alt="Plan: what do I want"></a><br>
<a href="#calendar"><img src="docs/mapa/en/calendario.svg" width="33%" align="top" alt="Calendar: what's coming"></a><a href="#accounts"><img src="docs/mapa/en/cuentas.svg" width="33%" align="top" alt="Accounts: what do I have and owe"></a><a href="#taxes"><img src="docs/mapa/en/impuestos.svg" width="33%" align="top" alt="Taxes: what do I owe the SAT"></a><br>
<a href="#iphone"><img src="docs/mapa/en/iphone.svg" width="33%" align="top" alt="iPhone"></a><a href="#engine"><img src="docs/mapa/en/motor.svg" width="33%" align="top" alt="Engine room: how it does it all"></a><a href="#shield"><img src="docs/mapa/en/escudo.svg" width="33%" align="top" alt="Shield: privacy"></a>
</p>

Each section keeps its features folded. Open one and you'll find two things: **what you see** and **how it does it**.

**In a hurry?** Try it with invented data in a minute: [here's how to start the demo](#liftoff).

### 🤖 Your agent installs it for you

The app ships with instructions for [Claude Code](https://claude.com/claude-code). Clone it, open the folder with Claude and type:

| You type | What it does |
|---|---|
| `/instalar` ("install") | Checks your Mac, guides you through setup and confirms it can read your statements |
| `/agregar-banco` ("add bank") | Teaches it to read a bank it doesn't know yet |

**And it does so without seeing your money.** It works with masked copies of your PDFs: it sees where each column is, but not what it says. [Here's how](#agents).

<p align="center"><img src="docs/mapa/en/tapado.svg" width="100%" alt="On the left, what your PDF says. On the right, what the agent sees: digits as 9 and names as X"></p>

### The three laws of this universe

1. **It never assumes.** Nothing counts as paid, set aside or saved until you confirm it or your bank proves it.
2. **If something is missing, it says so.** An incomplete month is marked as incomplete. It doesn't fill gaps or make things up.
3. **Everything can be undone.** Every change you make remembers what was there before.

<a id="home"></a>

---

<img src="docs/mapa/en/inicio.svg" width="150" align="right" alt="">

## 🌍 Home (*Inicio*): how am I doing today?

One glance tells you whether your month is at peace or at war.

<br clear="right">

<p align="center"><img src="docs/img/inicio.jpg" width="88%" alt="One limit exceeded: the beam has already turned half a continent to glass."><br><sub>One limit exceeded: the beam has already turned half a continent to glass.</sub></p>

<details>
<summary><b>The planet at war</b></summary>

**What you see.** Your situation from space. Each enemy is a spending limit in danger, the allied ships are your cards, and the defenses are the tax returns you've filed. Go over a limit and a beam turns part of the planet to glass.

**How it does it.** It's a sphere made of triangles, drawn on a `canvas` without any 3D library. Damage is proportional: $50 over leaves a scar; $2,000, half a continent. If spending goes down, the green comes back.

</details>

<details>
<summary><b>What you have left to spend</b></summary>

**What you see.** One big number: what you can spend from now to the end of the month, and how much of it is for today.

**How it does it.** `income − fixed payments − tax set aside − savings − already spent`. If an account is missing this month's statement, it estimates those days from your pace over recent months and tells you it's an estimate. **¿Cómo salió este número?** ("Where does this number come from?") opens the full subtraction.

</details>

<details>
<summary><b>The month's battery</b></summary>

**What you see.** A battery with what you have left and a line marking how much of the month remains.

**How it does it.** It compares two percentages: your free money against the days to go. 8% charge with 10% of the month ahead is tight, but not an emergency.

</details>

<details>
<summary><b>Tizón and the cat</b></summary>

**What you see.** A pet lives on top of the battery. Tizón is an obsidian coyote that hatches from an egg and grows into an adult.

**How it does it.** It reacts to your month: it plays if you're doing well, hides if you've overspent and waits at the bus stop if something is due today or tomorrow. At night it sleeps. You can also use your own image, which stays in your browser.

<p align="center"><img src="docs/img/tizon.jpg" width="100%" alt="Tizón from egg to adult"></p>

</details>

<details>
<summary><b>Payment capsules</b></summary>

**What you see.** Each payment you're owed arrives as a capsule: in orbit if it hasn't landed, on the ground once you can open it and split it.

**How it does it.** It matches your invoices with bank deposits. The capsule lands when it sees the deposit or when you say the money arrived.

</details>

<details>
<summary><b>Your week, by van</b></summary>

**What you see.** A Mexican *combi* drives through your next seven days and stops wherever there's something to pay.

**How it does it.** It uses the same events as the calendar, so the two screens never contradict each other.

<p align="center"><img src="docs/img/semana.jpg" width="88%" alt="The van stops on Friday, the day the card is due"></p>

</details>

<p align="right"><a href="#map">🗺️ Back to the map</a></p>

<a id="transactions"></a>

---

<img src="docs/mapa/en/movimientos.svg" width="150" align="right" alt="">

## 🛰️ Transactions (*Movimientos*): where did it go?

Your whole history, told in nine ways. Pick the one that makes the most sense to you.

<br clear="right">

<p align="center"><img src="docs/img/estacion.jpg" width="88%" alt="Every expense is a ship and every category a dock. The gray ones are waiting for a category."><br><sub>Every expense is a ship and every category a dock. The gray ones are waiting for a category.</sub></p>

<details>
<summary><b>The space station</b></summary>

**What you see.** Your expenses docked by category. Those of $600 or more arrive as freighters. Tap a ship to see its details; tap a dock to see its list.

**How it does it.** It's another way to look at the same list, with the same year, month and account filters.

</details>

<details>
<summary><b>Categorize, one merchant at a time</b></summary>

**What you see.** Cards with whatever it didn't recognize. Say what it is once and every transaction from that place falls into line.

**How it does it.** It saves a rule of yours, which beats the built-in ones. Next time that merchant shows up, it already knows.

</details>

<details>
<summary><b>Ships passing through</b></summary>

**What you see.** Money someone sent you that you passed on to someone else, like a ship crossing your station without docking. You say whether it just passed through or is yours.

**How it does it.** It looks for two transfers of the same amount, one in and one out, three days apart or less. If you confirm, they stop counting as income and spending across the whole app. Purchases that happened to cost the same are left out: they're a coincidence.

</details>

<details>
<summary><b>Stories</b></summary>

**What you see.** You group what belonged to the same thing, like a graduation or a trip: how much you put in, how much you got back and what it really cost you. Red string connects the notes, like a detective's board.

**How it does it.** A story stores **which** transactions belong to it, not their amounts. If something gets corrected, the story corrects itself. It also suggests days with three or more purchases, but never groups them on its own.

<p align="center"><img src="docs/img/historia.jpg" width="80%" alt="A corkboard with a party's expenses joined by red string"></p>

</details>

<details>
<summary><b>Map</b></summary>

**What you see.** Your purchases as pins on an Apple map.

**How it does it.** The bank only gives hints, not addresses. The app asks Apple for the place name and **you confirm each pin**. Once confirmed, it works for every purchase there.

</details>

<details>
<summary><b>Your neighborhood</b></summary>

**What you see.** The places you go to, turned into a street. Press *play* and watch them open, close and change over the months.

**How it does it.** Each kind of business has its own architecture: taco stand, pharmacy, gas station, cinema. A business only closes if you stopped going in months that **do** have statements: a missing PDF doesn't put anyone out of business.

<p align="center"><img src="docs/img/barrio.gif" width="80%" alt="Your neighborhood"></p>

</details>

<details>
<summary><b>Tickets</b></summary>

**What you see.** Boarding passes, bus tickets and gas receipts, stacked and ready to flip through.

**How it does it.** It only prints what the bank says. You write the route, and the Uber trips you copy from your history are matched to the charge that agrees to the cent. Those bring their real path, drawn over a map you can move and zoom.

<p align="center"><img src="docs/img/boletos.jpg" width="80%" alt="Tickets"></p>

</details>

<details>
<summary><b>Receipts</b></summary>

**What you see.** Each category prints on its own paper: a daily menu, a till receipt, a prescription, a detective's corkboard for what it doesn't recognize.

**How it does it.** The data is the same in all of them; the paper changes and some add an extra fact. The supermarket one collects a fridge magnet for each purchase of the month.

<p align="center"><img src="docs/img/recibos.jpg" width="80%" alt="Receipts"></p>

</details>

<details>
<summary><b>Passport and travel book</b></summary>

**What you see.** A stamp for each trip and a book with a postcard per city, with your photos and notes.

**How it does it.** The cost is what you spent on those dates **minus** what you would have paid at home anyway. The cities come from your statement.

</details>

<details>
<summary><b>La Quincena, your newspaper</b></summary>

**What you see.** The newspaper of your month: a headline, what went up, what went down and where you went most. It also has a boxing match against the previous month and a single thing to improve in the next.

**How it does it.** It compares against your average of up to six months and only uses accounts that have statements in those months. Otherwise, a new account would look like new spending.

<p align="center"><img src="docs/img/resumen.jpg" width="80%" alt="La Quincena"></p>

</details>

<details>
<summary><b>Analysis and "ant" expenses</b></summary>

**What you see.** On what, where, when and with what you pay, plus those little purchases that don't hurt on their own. In Mexico they're called *gastos hormiga*, ant expenses.

**How it does it.** An ant is a purchase of up to $200 that repeats. It leaves out subscriptions, services and fees, because you don't decide those on the spot.

</details>

<details>
<summary><b>Electricity bill</b></summary>

**What you see.** Any category can be read as a bill from CFE, Mexico's power company, with its price tiers.

**How it does it.** Basic up to 75% of your limit, intermediate up to 100% and excess after that.

</details>

<details>
<summary><b>Month close</b></summary>

**What you see.** What you noted by hand against what came from the bank.

**How it does it.** It matches by account, amount, name and nearby date. When the real charge appears, the bank's version wins and your note stops counting, so nothing is added twice.

</details>

<p align="right"><a href="#map">🗺️ Back to the map</a></p>

<a id="plan"></a>

---

<img src="docs/mapa/en/plan.svg" width="150" align="right" alt="">

## 🚀 Plan: what do I want to achieve?

Here you decide the month before the month decides for you.

<br clear="right">

<p align="center"><img src="docs/img/metas.jpg" width="88%" alt="A ship 40% of the way there and a colony already conquered."><br><sub>A ship 40% of the way there and a colony already conquered.</sub></p>

<details>
<summary><b>Limits with lives</b></summary>

**What you see.** Five hearts per category. They break in halves as you spend.

**How it does it.** If you don't set a limit, it suggests your average over the last six complete months. It also tells you in how many of those months you'd have kept it.

<p align="center"><img src="docs/img/limites.jpg" width="80%" alt="Limits with lives"></p>

</details>

<details>
<summary><b>Black labels and stamp cards</b></summary>

**What you see.** The black warning label Mexico puts on junk food, but for your spending: **excess tacos**. And loyalty cards in reverse, with a maximum number of visits that you set.

**How it does it.** They only appear on things you can actually change. Family and household bills never get a label.

</details>

<details>
<summary><b>In days of work</b></summary>

**What you see.** How many days you worked to pay for each thing.

**How it does it.** Your day is worth the average of your last three complete months of invoices, after tax, divided by their working days. The same measure is used for every month, so they can be compared.

<p align="center"><img src="docs/img/chamba.jpg" width="80%" alt="A time card with the days you worked to pay for your spending"></p>

</details>

<details>
<summary><b>Expeditions and goals</b></summary>

**What you see.** Each goal is a ship bound for another planet. On arrival you plant a flag and it becomes a colony. There are also piggy banks that fill up, a photo that develops and a 24-piece puzzle.

**How it does it.** `what's missing ÷ the months left`. The ship **only moves with money you confirmed you set aside**. Your photos are shrunk, lose their location and stay on your Mac.

<p align="center"><img src="docs/img/meta.gif" width="80%" alt="The ship arrives and the goal becomes a colony"></p>

</details>

<details>
<summary><b>Split every payment you receive</b></summary>

**What you see.** A payment lands and you divide it: taxes, fixed costs, emergency fund and goals.

**How it does it.** It proposes the amounts, but each part waits for your confirmation. The tax part uses the same mark as the Taxes page.

</details>

<details>
<summary><b>The league</b></summary>

**What you see.** Every month is a football match. You score for each limit you keep and concede for each one you break. There are cards, a bench, transfers and a cup.

**How it does it.** The minute of the goal is real: for own goals, it's the day you crossed the limit. With 24 points in the year you lift the cup. The transfers are your subscriptions: who arrived, who left and what the squad costs.

<p align="center"><img src="docs/img/liga.jpg" width="80%" alt="The league"></p>

</details>

<details>
<summary><b>The report card</b></summary>

**What you see.** Grades per category, with red marks and a space for a parent to sign.

**How it does it.** Here what counts is how close you came: 8 is within the limit, 10 is comfortable and 5 is way over. It also tells you which subject is easiest to improve.

<p align="center"><img src="docs/img/boleta.jpg" width="80%" alt="The report card"></p>

</details>

<details>
<summary><b>Forecast and "What if…?"</b></summary>

**What you see.** How you'll close the month if you keep going like this, and what happens if you change something.

**How it does it.** It carries your daily pace, without fixed payments, to the last day.

</details>

<details>
<summary><b>Emergencies</b></summary>

**What you see.** How many months you can hold out if money stops coming in.

**How it does it.** `your fund ÷ what you spend per month`. Three months is the minimum and six, the ideal.

</details>

<p align="right"><a href="#map">🗺️ Back to the map</a></p>

<a id="calendar"></a>

---

<img src="docs/mapa/en/calendario.svg" width="150" align="right" alt="">

## ⚔️ Calendar (*Calendario*): what's coming?

Payments don't take you by surprise: you see them coming thirty days out.

<br clear="right">

<p align="center"><img src="docs/img/guerra.gif" width="88%" alt="The closer the payment, the closer the ship."><br><sub>The closer the payment, the closer the ship.</sub></p>

<details>
<summary><b>War map</b></summary>

**What you see.** Each payment is a front approaching your planet. You secure it with **Ya lo pagué** ("I paid it") and it's stored with its shield.

**How it does it.** A front is secured in two ways: you confirm it or your statements show the payment. A date going by doesn't count as paid.

</details>

<details>
<summary><b>The wall calendar</b></summary>

**What you see.** One landscape per month. Tear the page off and it falls.

**How it does it.** It gathers your cards' due dates, tax deadlines, fixed charges, reminders and notes.

<p align="center"><img src="docs/img/calendario.jpg" width="70%" alt="December with its payments stamped"></p>

</details>

<details>
<summary><b>Subscriptions, now showing</b></summary>

**What you see.** Your subscriptions as film posters, with what they cost per month and per year.

**How it does it.** It finds them on its own: same merchant, similar amount (±5%) and about 30 days between charges. It tells you if one went up. If you mark one as cancelled and it charges you again, **it raises the alarm**.

<p align="center"><img src="docs/img/cartelera.jpg" width="88%" alt="Subscriptions as film posters"></p>

</details>

<p align="right"><a href="#map">🗺️ Back to the map</a></p>

<a id="accounts"></a>

---

<img src="docs/mapa/en/cuentas.svg" width="150" align="right" alt="">

## 💳 Accounts (*Cuentas*): what do I have and what do I owe?

Take a card out of the wallet, it flips over and, with one button, you climb into its ship.

<br clear="right">

<p align="center"><img src="docs/img/cabina.gif" width="88%" alt="The cockpit of a credit card. Through the window you can see how the war is going."><br><sub>The cockpit of a credit card. Through the window you can see how the war is going.</sub></p>

<details>
<summary><b>The cockpit</b></summary>

**What you see.** A dashboard per account: shield, next mission, damage report and latest expenses on the radar.

**How it does it.** The shield is your free credit. Owe a lot and the glass cracks; max out the card and the ship stops fighting. Everything comes from its latest statement.

</details>

<details>
<summary><b>Statements</b></summary>

**What you see.** A grid with the months you have and the ones you're missing.

**How it does it.** Cards are checked by billing cycle and the rest by month. Those you can no longer get can be marked as **not needed** and it stops asking.

</details>

<details>
<summary><b>Money without a trace</b></summary>

**What you see.** How much money left an account without it being clear where it went.

**How it does it.** It uses the balances: if one statement ended at $5,000 and the next one you have starts at $800, something happened in between. The gap closes by itself when you add the missing statement.

</details>

<details>
<summary><b>Bank fouls</b></summary>

**What you see.** Fees and interest as football fouls: foul, yellow card and straight red.

**How it does it.** It adds them up with VAT, explains why you were charged and gives you the date to avoid the next one.

</details>

<p align="right"><a href="#map">🗺️ Back to the map</a></p>

<a id="taxes"></a>

---

<img src="docs/mapa/en/impuestos.svg" width="150" align="right" alt="">

## 🛡️ Taxes (*Impuestos*): what do I owe the SAT?

Made for people who invoice under **RESICO**, Mexico's simplified regime for freelancers and small businesses. The SAT is the Mexican tax authority. If this isn't you, turn the page off.

<br clear="right">

<p align="center"><img src="docs/img/defensa.jpg" width="88%" alt="Each return filed and paid is a lit turret."><br><sub>Each return filed and paid is a lit turret.</sub></p>

<details>
<summary><b>Your line of defense</b></summary>

**What you see.** Twelve turrets, one per month. The surcharge ship gets closer as the deadline approaches.

**How it does it.** A turret only lights up with what your records say, never because of the date. It being the 18th doesn't mean you paid.

</details>

<details>
<summary><b>Income tax, VAT and withholdings</b></summary>

**What you see.** How much is due, when it's due and how much you have in your favor.

**How it does it.** It reads your Excel file of invoices, recalculates income tax (ISR) with RESICO's monthly table and VAT (IVA), and subtracts the withholdings. The Excel is read only: it never writes to it.

</details>

<details>
<summary><b>The five cards</b></summary>

**What you see.** Returns, money set aside, Excel against bank, summary and deposits. They flip like playing cards.

**How it does it.** **Excel against bank** matches each invoice with its deposit and points out what's missing on either side.

</details>

<details>
<summary><b>Mailbox</b></summary>

**What you see.** Each invoice is a letter.

**How it does it.** The postmark lands when the deposit is in the bank or when you confirm it arrived.

<p align="center"><img src="docs/img/buzon.jpg" width="80%" alt="Invoices as airmail envelopes; the paid ones carry a postmark"></p>

</details>

<details>
<summary><b>Filing cabinet</b></summary>

**What you see.** A drawer per year and a folder per month, with your invoices, tax receipts and contracts.

**How it does it.** It reads your folders as they are. It never moves, copies or deletes, and the page doesn't know the path of the files.

</details>

<p align="right"><a href="#map">🗺️ Back to the map</a></p>

<a id="iphone"></a>

---

<img src="docs/mapa/en/iphone.svg" width="150" align="right" alt="">

## 📱 iPhone: the same app, in your pocket

No App Store and no server. It lives in [Scriptable](https://scriptable.app) and travels through your own iCloud.

<br clear="right">

<details>
<summary><b>The whole app</b></summary>

**What you see.** Every screen on your phone, even without a signal.

**How it does it.** Your Mac leaves an encrypted copy in iCloud Drive and the iPhone opens it with your passphrase. What you change there comes back encrypted, and the Mac applies it when you open it, with the same checks.

</details>

<details>
<summary><b>Note an expense in seconds</b></summary>

**What you see.** One button, the amount and done.

**How it does it.** Each expense is a line in a file in your iCloud. The Mac reads it only once and matches it with the bank's charge when it arrives.

</details>

<details>
<summary><b>The widget</b></summary>

**What you see.** How much is left in your limits, on the Home Screen or the Lock Screen.

**How it does it.** It receives only a summary, without transactions or balances. In **street** mode it shows no numbers: it's a street that changes with the time of day and with your month.

</details>

<details>
<summary><b>Send a statement</b></summary>

**What you see.** Share the PDF from the iPhone and it appears on the Mac.

**How it does it.** It travels encrypted, is stored with the others and goes through the same parser.

</details>

<p align="right"><a href="#map">🗺️ Back to the map</a></p>

<a id="engine"></a>

---

<img src="docs/mapa/en/motor.svg" width="150" align="right" alt="">

## ⚙️ Engine room: how it does it all

A PDF goes in one side and a planet comes out the other.

<br clear="right">

```mermaid
flowchart LR
    A["📄 Bank PDF"] --> B{"Has text?"}
    B -- Yes --> D["That bank's parser"]
    B -- No --> C["👁️ macOS OCR<br/>on your Mac"] --> D
    D --> E{"Matches its<br/>own totals?"}
    E -- No --> F["Reads again at<br/>another resolution"] --> D
    E -- Yes --> G["🏷️ Merchant<br/>and category"]
    G --> H[("SQLite<br/>on your Mac")]
    X["📊 Excel of invoices"] --> I
    H --> I["Local server<br/>127.0.0.1"]
    I --> J["🌍 The app"]
    I --> K["🔐 Encrypted copy"] --> L["📱 iPhone"]
```

<details>
<summary><b>It reads like a suspicious accountant</b></summary>

**What you see.** Reading the numbers isn't enough: they have to add up.

**How it does it.** It adds up the transactions and compares them with the totals in the PDF itself. If they don't match, it reads it again at other resolutions and keeps the correct reading. If none matches, it tells you instead of hiding it.

</details>

<details>
<summary><b>One parser per bank</b></summary>

**What you see.** Santander credit card and debit, Mercado Pago and Consubanco.

**How it does it.** Every bank lays out its columns differently, so each one is a file in `finanzas/bancos/`. The app discovers them by itself. A parser receives the text with its position on the page and returns transactions and totals. If yours isn't there, `/agregar-banco` writes it.

</details>

<details>
<summary><b>It knows who's who</b></summary>

**What you see.** `PAYPAL UBRPAGOSMEX` becomes **Uber**, and a transfer shows the person and the concept.

**How it does it.** They're ordered rules, and the first match wins. Yours go before the rest. Moving money between your own accounts counts as neither spending nor income.

</details>

<details>
<summary><b>Nothing gets in twice</b></summary>

**What you see.** You can add the same PDF ten times.

**How it does it.** Each transaction's key comes from its account, date, amount, description and reference. If it already exists, it isn't duplicated.

</details>

<details>
<summary><b>Undo</b></summary>

**What you see.** A history with the before and after of every change.

**How it does it.** It keeps the last thousand changes made by hand, including the ones that arrive from the iPhone.

</details>

<details>
<summary><b>Almost no dependencies</b></summary>

**What you see.** No React, no npm, no framework.

**How it does it.** The server is Python's standard library and the whole interface lives in a single `index.html`. The OCR and the maps are small Swift programs that use what macOS already includes.

</details>

### Where everything lives

| Piece | What it does |
|---|---|
| [`servidor.py`](servidor.py) | The local server and the checks on every request |
| [`importar.py`](importar.py) | Reads new PDFs and checks that they add up |
| [`finanzas/bancos/`](finanzas/bancos) | One file per bank, and [the template](finanzas/bancos/_plantilla.py) for the next one |
| [`finanzas/tapar.py`](finanzas/tapar.py) | Masks the data in a PDF before showing it to an agent |
| [`finanzas/categorias.py`](finanzas/categorias.py) | Merchants, people and rules |
| [`finanzas/resico.py`](finanzas/resico.py) | Income tax, VAT and matching invoices with deposits |
| [`finanzas/telefono.py`](finanzas/telefono.py) | The encrypted copy for the iPhone |
| [`finanzas/historial.py`](finanzas/historial.py) | Undo |
| [`web/index.html`](web/index.html) | The whole interface: planet, league, neighborhood and the rest |
| [`ocr/`](ocr) and [`mapa/`](mapa) | The eyes and the maps, in Swift |
| [`iphone/`](iphone) | Widget, app and encryption on the phone's side |
| [`macos/`](macos) | Dock icon, encrypted backup and iPhone shortcut |
| [`demo.py`](demo.py) | An invented person to show the app |
| [`configurar.py`](configurar.py) | Gets everything ready the first time |
| [`ver_pdf.py`](ver_pdf.py) and [`probar_banco.py`](probar_banco.py) | What an agent uses to add a bank without seeing your data |
| [`.claude/`](.claude) and [`CLAUDE.md`](CLAUDE.md) | The guides and the guardrail for agents |
| [`pruebas/`](pruebas) | Invented statements that check every parser |

<p align="right"><a href="#map">🗺️ Back to the map</a></p>

<a id="shield"></a>

---

<img src="docs/mapa/en/escudo.svg" width="150" align="right" alt="">

## 🔐 Shield: why nobody else sees it

These are your finances. The app is built as if someone were going to try to get in.

<br clear="right">

| Threat | Defense |
|---|---|
| Someone on your network | The server only listens on `127.0.0.1`: from another computer it doesn't exist |
| A malicious web page open in your browser | It checks `Host`, `Origin` and a mark of its own before touching your data |
| Foreign code in the app | Only the script whose hash matches can run, and the page can't talk to anyone else |
| Someone opens your iCloud | The copy uses AES-256 and an HMAC signature. Your passphrase goes through 600,000 rounds of PBKDF2 and is never stored |
| Uploading data to GitHub by accident | The `.gitignore` works backwards: **everything is forbidden** except what is named |
| The demo showing your data | Python crashes if the demo tries to open your folders |
| Losing the Mac | `macos/respaldar.sh` creates an encrypted backup and opens it to check that it works |

**What does leave your Mac, and nothing else:**

- **Apple Maps:** the name of the place you look up and the area of the map. Never amounts, dates or accounts.
- **Your iCloud:** the encrypted copy, the widget's summary and the expenses you note on the iPhone. The app doesn't encrypt the last two; your iCloud account protects them.

And it never asks for your bank password, because it doesn't need it: it works with the PDFs you download.

<a id="agents"></a>

### How an agent helps without seeing your data

Whatever an agent reads leaves your Mac for the company that runs it. So instead of your statement, it sees this: the page, the height and where each text starts.

```
p2 y0.413 | x0.07 «99-ENE-9999» | x0.21 «XXXX XXXXXX» | x0.86 «9,999.99»
```

```mermaid
sequenceDiagram
    participant P as 👤 You
    participant A as 🤖 Agent
    participant M as 💻 Your Mac
    P->>A: /agregar-banco
    A->>M: ver_pdf.py
    M-->>A: the layout, fully masked
    A->>M: writes the bank's parser
    A->>M: probar_banco.py
    Note over M: compares with the PDF's<br/>real totals
    M-->>A: a row is missing on page 2
    A->>M: fixes it and tries again
    M-->>A: READY, everything adds up
    A-->>P: your bank is in the app
```

1. **`ver_pdf.py` masks everything** and only lets through words from a short list, like "balance", "charge" or "January" in Spanish. A name is masked even if nobody planned for it.
2. **`probar_banco.py` compares on your Mac** what it read against the PDF's real totals. The agent is only told whether it adds up and which row to look at.
3. **`.claude/candado.py` stops it** if it tries to open your PDFs, your database or your settings.

**What it doesn't do:** a masked amount still shows how many digits it has. And the guardrail prevents accidents, but it isn't a vault: it only works in Claude Code, and a program written to get around it could. If you attach the PDF to the chat yourself, nothing masks it either.

<p align="right"><a href="#map">🗺️ Back to the map</a></p>

<a id="liftoff"></a>

---

## 🚀 Liftoff

### Try it with invented data

You need Python 3.9 or later and nothing else.

```bash
python3 demo.py
```

It invents a person with accounts, purchases and invoices, opens the browser and deletes everything when you close it. At the top you'll find **Situaciones para probar** ("Situations to try"): attack the planet, crash a ship, let a tax return expire or conquer a goal.

### Use it with your statements

**With Claude Code:** open this folder and type `/instalar`.

**By hand:** you need Xcode's command line tools, which are free and compile the OCR and the maps.

```bash
xcode-select --install
```

Set it up. It asks for your name and whether you invoice under RESICO; your answers stay on your Mac:

```bash
python3 configurar.py
```

Put your bank's PDFs in `mis-datos/estados/` and start it:

```bash
./iniciar.sh
```

Everything of yours lives in `mis-datos/`, which git ignores. To back it up, `./macos/respaldar.sh`.

To keep it in the Dock like any other app:

```bash
./macos/construir_app.sh
```

The Taxes page is only for RESICO. When you set it up, it leaves you an empty Excel file for your invoices. If you don't invoice, turn it off and everything else works the same.

### What it doesn't do yet

- **Banks:** it reads Santander Mexico (debit and credit), Mercado Pago and Consubanco. The others are added with `/agregar-banco`.
- **One account of each type per bank.** Two credit cards from the same bank would get mixed up.
- **Password-protected PDFs:** you have to export a copy without the password from Preview.
- **A single currency:** Mexican pesos.

### Want to tinker?

The tests use invented statements and take a few seconds:

```bash
python3 -m unittest discover -s pruebas -t .
```

To change how it looks, edit `web/index.html` with the demo running and reload. [`CLAUDE.md`](CLAUDE.md) (in Spanish) has the project's rules, and it's useful for humans too.

### Quick questions

<details>
<summary><b>Does it cost anything?</b></summary>

The app doesn't: it's free, with no accounts and no ads. Claude Code is separate and has its own cost, but you only use it to install or to add a bank. You can also do both by hand.

</details>

<details>
<summary><b>Does it connect to my bank?</b></summary>

No. You download the PDF from your bank's website and it reads it. That's also why it doesn't update itself: you see what the last statement you added says, plus whatever you note by hand.

</details>

<details>
<summary><b>Is it useful if I'm not in Mexico?</b></summary>

The limits, the goals and the planet are, if you add your bank. The interface is in Spanish and the amounts in pesos. The Taxes page is only for RESICO and can be turned off.

</details>

<details>
<summary><b>What about Windows or Linux?</b></summary>

Only the demo. Reading the PDFs uses macOS's OCR.

</details>

<details>
<summary><b>How do I delete it?</b></summary>

Throw the folder away: all your data is in there. If you used it on the iPhone, also delete the Mis Finanzas files in Scriptable's folder in your iCloud.

</details>

### Did you add a bank?

Share it with a pull request: only the parser and its test with invented data. **Never upload a statement**, not even as an example.

---

<p align="center"><sub>The screenshots come from the demo: people, amounts and merchants are invented.<br>
The map draws itself with <a href="docs/dibujar_mapa.py"><code>docs/dibujar_mapa.py</code></a>. The tax calculations are an aid, not a substitute for your accountant.<br>
<a href="LICENSE">MIT</a> license. Not affiliated with any bank, Apple or the SAT.</sub></p>
