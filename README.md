<a id="mapa"></a>

<img src="docs/mapa/portada.svg" width="100%" alt="Mis Finanzas: tu dinero es un planeta, defiéndelo">

<p align="center"><b>Español</b> · <a href="README.en.md">English</a><br><br>
<a href="#despegue"><b>🚀 Probarla en un minuto</b></a> &nbsp;·&nbsp; <a href="#agentes"><b>🤖 Cómo la instala Claude</b></a> &nbsp;·&nbsp; <a href="#escudo"><b>🔐 Privacidad</b></a> &nbsp;·&nbsp; <a href="#motor"><b>⚙️ Cómo funciona</b></a></p>

**Mis Finanzas** agarra los PDF que te manda tu banco, los lee en tu propia Mac y los convierte en un mundo que puedes defender. Si gastas de más, te atacan. Si pagas a tiempo, se encienden tus defensas. Si ahorras, conquistas planetas.

Los números son de verdad, comprobados contra lo que dice cada estado de cuenta. Lo de las naves es para que sí se te antoje abrirla.

<p align="center"><img src="docs/img/batalla.gif" width="100%" alt="Un rayo cristaliza el planeta hasta que llegan los refuerzos"><br><sub>Te pasaste de un límite: el rayo quema el planeta hasta que tu pago llega como refuerzo. Así se ve la app de verdad. Todos los datos de las imágenes son inventados.</sub></p>

**Solo para Mac**, y pensada para bancos de México. El demo corre en cualquier lado.

## 🎬 Un paseo rápido

<table>
<tr>
<td width="50%"><img src="docs/img/cabina.gif" alt="Una tarjeta sale de la cartera, se voltea y se abre como cabina"><br><b>Súbete a tu tarjeta.</b> Sale de la cartera, se voltea y se abre como cabina de nave.</td>
<td width="50%"><img src="docs/img/guerra.gif" alt="Un pago confirmado destruye la nave que se acercaba"><br><b>Paga y dispara.</b> Cada pago es una nave que se acerca. Confirmas que ya pagaste y cae.</td>
</tr>
<tr>
<td><img src="docs/img/barrio.gif" alt="Los negocios que visitas aparecen en una calle mes con mes"><br><b>Mira crecer tu barrio.</b> Los lugares donde gastas son una calle que cambia cada mes.</td>
<td><img src="docs/img/meta.gif" alt="Una nave llega a su planeta y la meta se vuelve colonia"><br><b>Conquista una meta.</b> La nave solo avanza con dinero que confirmaste que apartaste.</td>
</tr>
</table>

## 🗺️ Escoge a dónde quieres ir

**Este mapa se toca.** Cada planeta te lleva a su parte de la app.

<p align="center">
<a href="#inicio"><img src="docs/mapa/inicio.svg" width="33%" align="top" alt="Inicio: cómo voy hoy"></a><a href="#movimientos"><img src="docs/mapa/movimientos.svg" width="33%" align="top" alt="Movimientos: en qué se fue"></a><a href="#plan"><img src="docs/mapa/plan.svg" width="33%" align="top" alt="Plan: qué quiero lograr"></a><br>
<a href="#calendario"><img src="docs/mapa/calendario.svg" width="33%" align="top" alt="Calendario: qué viene"></a><a href="#cuentas"><img src="docs/mapa/cuentas.svg" width="33%" align="top" alt="Cuentas: cuánto tengo y cuánto debo"></a><a href="#impuestos"><img src="docs/mapa/impuestos.svg" width="33%" align="top" alt="Impuestos: qué le debo al SAT"></a><br>
<a href="#iphone"><img src="docs/mapa/iphone.svg" width="33%" align="top" alt="iPhone"></a><a href="#motor"><img src="docs/mapa/motor.svg" width="33%" align="top" alt="Cuarto de máquinas: cómo lo hace"></a><a href="#escudo"><img src="docs/mapa/escudo.svg" width="33%" align="top" alt="Escudo: privacidad"></a>
</p>

Cada sección trae sus funciones cerradas. Ábrelas y vas a encontrar dos cosas: **lo que ves** y **cómo lo hace**.

**¿Traes prisa?** Pruébala con datos inventados en un minuto: [así se prende el demo](#despegue).

### 🤖 Tu agente la instala por ti

La app viene con instrucciones para [Claude Code](https://claude.com/claude-code). Clónala, abre la carpeta con Claude y escribe:

| Escribes | Qué hace |
|---|---|
| `/instalar` | Revisa tu Mac, te guía para configurarla y comprueba que lea tus estados |
| `/agregar-banco` | Le enseña a leer un banco que todavía no conoce |

**Y lo hace sin ver tu dinero.** Trabaja con tus PDF tapados: ve dónde está cada columna, pero no qué dice. [Así funciona](#agentes).

<p align="center"><img src="docs/mapa/tapado.svg" width="100%" alt="A la izquierda, lo que hay en tu PDF. A la derecha, lo que ve el agente: cifras como 9 y nombres como X"></p>

### Las tres leyes de este universo

1. **Nunca asume.** Nada cuenta como pagado, apartado o ahorrado hasta que tú lo confirmas o tu banco lo demuestra.
2. **Si falta algo, lo dice.** Un mes incompleto se marca como incompleto. No rellena huecos ni inventa.
3. **Todo se puede deshacer.** Cada cambio que haces guarda cómo estaba antes.

<a id="inicio"></a>

---

<img src="docs/mapa/inicio.svg" width="150" align="right" alt="">

## 🌍 Inicio: ¿cómo voy hoy?

Un vistazo y ya sabes si tu mes va en paz o en guerra.

<br clear="right">

<p align="center"><img src="docs/img/inicio.jpg" width="88%" alt="Un límite pasado: el rayo ya cristalizó medio continente."><br><sub>Un límite pasado: el rayo ya cristalizó medio continente.</sub></p>

<details>
<summary><b>El planeta en guerra</b></summary>

**Lo que ves.** Tu situación vista desde el espacio. Cada enemigo es un límite de gasto en peligro, las naves aliadas son tus tarjetas y las defensas son tus declaraciones presentadas. Cuando te pasas de un límite, un rayo convierte parte del planeta en vidrio.

**Cómo lo hace.** Es una esfera hecha de triángulos, dibujada en un `canvas` sin ninguna librería 3D. El daño es proporcional: pasarte $50 deja una cicatriz; $2,000, medio continente. Si el gasto baja, lo verde regresa.

</details>

<details>
<summary><b>Te quedan para gastar</b></summary>

**Lo que ves.** Un solo número grande: lo que puedes gastar de aquí a fin de mes, y cuánto te toca hoy.

**Cómo lo hace.** `ingreso − pagos fijos − apartado del SAT − ahorro − lo ya gastado`. Si a una cuenta le falta su estado de este mes, estima esos días con tu ritmo de los últimos meses y te avisa que es un estimado. **¿Cómo salió este número?** abre la resta completa.

</details>

<details>
<summary><b>La batería del mes</b></summary>

**Lo que ves.** Una pila con lo que te queda y una rayita que marca lo que le queda al mes.

**Cómo lo hace.** Compara dos porcentajes: tu dinero libre contra los días que faltan. 8% de carga con 10% del mes por delante es apretado, pero no es emergencia.

</details>

<details>
<summary><b>Tizón y el gato</b></summary>

**Lo que ves.** Una mascota vive sobre la batería. Tizón es un coyote de obsidiana que nace de un huevo y crece hasta ser adulto.

**Cómo lo hace.** Reacciona a tu mes: juega si vas bien, se esconde si vas pasado y espera en la parada si algo se paga hoy o mañana. De noche duerme. También puedes poner tu propia imagen, que se queda en tu navegador.

<p align="center"><img src="docs/img/tizon.jpg" width="100%" alt="Tizón de huevo a adulto"></p>

</details>

<details>
<summary><b>Cápsulas de pago</b></summary>

**Lo que ves.** Cada cobro llega como una cápsula: en órbita si no ha caído, en tierra si ya puedes abrirla y repartirla.

**Cómo lo hace.** Junta tus facturas con los depósitos del banco. Aterriza cuando ve el depósito o cuando tú dices que ya cayó.

</details>

<details>
<summary><b>Tu semana, en combi</b></summary>

**Lo que ves.** Una combi recorre tus próximos siete días y se para donde hay algo que pagar.

**Cómo lo hace.** Usa los mismos eventos del calendario, así las dos pantallas nunca se contradicen.

<p align="center"><img src="docs/img/semana.jpg" width="88%" alt="La combi se para el viernes, día de pagar la tarjeta"></p>

</details>

<p align="right"><a href="#mapa">🗺️ Regresar al mapa</a></p>

<a id="movimientos"></a>

---

<img src="docs/mapa/movimientos.svg" width="150" align="right" alt="">

## 🛰️ Movimientos: ¿en qué se fue?

Todo tu historial, contado de nueve maneras. Escoge la que te haga más sentido.

<br clear="right">

<p align="center"><img src="docs/img/estacion.jpg" width="88%" alt="Cada gasto es una nave y cada categoría, un muelle. Las grises esperan que les des categoría."><br><sub>Cada gasto es una nave y cada categoría, un muelle. Las grises esperan que les des categoría.</sub></p>

<details>
<summary><b>La estación espacial</b></summary>

**Lo que ves.** Tus gastos atracados por categoría. Los de $600 o más llegan como cargueros. Tocas una nave y sale su ficha; tocas un muelle y sale su lista.

**Cómo lo hace.** Es otra forma de ver la misma lista, con los mismos filtros de año, mes y cuenta.

</details>

<details>
<summary><b>Clasificar, un comercio a la vez</b></summary>

**Lo que ves.** Tarjetas con lo que no reconoció. Dices qué es una vez y se acomodan todos los movimientos de ese lugar.

**Cómo lo hace.** Guarda una regla tuya, que manda sobre las que ya venían. La próxima vez que aparezca ese comercio, ya sabe.

</details>

<details>
<summary><b>Naves de paso</b></summary>

**Lo que ves.** Dinero que alguien te mandó y tú le pasaste igual a otra persona, como una nave que cruza tu estación sin atracar. Tú dices si solo pasó o si es tuyo.

**Cómo lo hace.** Busca dos transferencias del mismo monto, una de entrada y otra de salida, con tres días o menos entre ellas. Si confirmas, dejan de contar como ingreso y como gasto en toda la app. Las compras que costaron lo mismo no entran: son casualidad.

</details>

<details>
<summary><b>Historias</b></summary>

**Lo que ves.** Juntas lo que fue parte de lo mismo, como una graduación o un viaje: cuánto pusiste, cuánto te regresaron y cuánto te costó de verdad. Un hilo rojo une los papeles, como tablero de detective.

**Cómo lo hace.** La historia guarda **cuáles** movimientos la forman, no sus montos. Si algo se corrige, la historia se corrige sola. También sugiere días con tres compras o más, pero nunca las junta por su cuenta.

<p align="center"><img src="docs/img/historia.jpg" width="80%" alt="Un corcho con los gastos de una fiesta unidos por un hilo rojo"></p>

</details>

<details>
<summary><b>Mapa</b></summary>

**Lo que ves.** Tus compras con pines en un mapa de Apple.

**Cómo lo hace.** El banco solo da pistas, no direcciones. La app le pregunta a Apple por el nombre del lugar y **tú confirmas cada pin**. Una vez confirmado, sirve para todas las compras de ahí.

</details>

<details>
<summary><b>Tu barrio</b></summary>

**Lo que ves.** Los lugares a los que vas, convertidos en una calle. Le pones *play* y ves cómo abren, cierran y cambian con los meses.

**Cómo lo hace.** Cada giro tiene su arquitectura: taquería, farmacia, gasolinera, cine. Un negocio solo cierra si dejaste de ir en meses donde **sí** hay estados de cuenta: que falte un PDF no quiebra a nadie.

<p align="center"><img src="docs/img/barrio.gif" width="80%" alt="Tu barrio"></p>

</details>

<details>
<summary><b>Boletos</b></summary>

**Lo que ves.** Pases de abordar, boletos de camión y tickets de gasolina, apilados y listos para pasar.

**Cómo lo hace.** Solo pone lo que dice el banco. La ruta la escribes tú, y los viajes de Uber que copies de tu historial se unen al cargo que coincide al centavo. Esos traen su camino real: se dibuja encima del mapa y se puede mover y acercar.

<p align="center"><img src="docs/img/boletos.jpg" width="80%" alt="Boletos"></p>

</details>

<details>
<summary><b>Recibos</b></summary>

**Lo que ves.** Cada categoría imprime en su propio papel: menú del día, ticket de caja, receta, corcho de detective para lo que no se reconoce.

**Cómo lo hace.** Los datos son los mismos en todos; cambia el papel y, en algunos, un dato extra. El del súper junta un imán por cada compra del mes.

<p align="center"><img src="docs/img/recibos.jpg" width="80%" alt="Recibos"></p>

</details>

<details>
<summary><b>Pasaporte y libro de viaje</b></summary>

**Lo que ves.** Un sello por viaje y un libro con una postal por ciudad, con tus fotos y tus notas.

**Cómo lo hace.** El costo es lo que gastaste en esas fechas **menos** lo que habrías pagado igual en tu casa. Las ciudades salen de tu estado de cuenta.

</details>

<details>
<summary><b>La Quincena</b></summary>

**Lo que ves.** El periódico de tu mes: titular, qué subió, qué bajó y a dónde fuiste más. Trae también una pelea por rounds contra el mes anterior y una sola cosa para mejorar el siguiente.

**Cómo lo hace.** Compara contra tu promedio de hasta seis meses y solo usa cuentas que tengan estados en esos meses. Si no, una cuenta nueva parecería un gasto nuevo.

<p align="center"><img src="docs/img/resumen.jpg" width="80%" alt="La Quincena"></p>

</details>

<details>
<summary><b>Análisis y gastos hormiga</b></summary>

**Lo que ves.** En qué, dónde, cuándo y con qué pagas, más esas compritas que solas no duelen.

**Cómo lo hace.** Hormiga es una compra de hasta $200 que se repite. Deja fuera suscripciones, servicios y comisiones, porque esas no las decides en el momento.

</details>

<details>
<summary><b>Recibo de luz</b></summary>

**Lo que ves.** Cualquier categoría se puede leer como recibo de la CFE, con escalones.

**Cómo lo hace.** Básico hasta 75% de tu límite, intermedio hasta 100% y excedente lo que siga.

</details>

<details>
<summary><b>Cierre de mes</b></summary>

**Lo que ves.** Lo que anotaste a mano contra lo que llegó del banco.

**Cómo lo hace.** Empata por cuenta, monto, nombre y fecha cercana. Cuando el cargo real aparece, manda el del banco y tu nota deja de contar, para no sumarlo dos veces.

</details>

<p align="right"><a href="#mapa">🗺️ Regresar al mapa</a></p>

<a id="plan"></a>

---

<img src="docs/mapa/plan.svg" width="150" align="right" alt="">

## 🚀 Plan: ¿qué quiero lograr?

Aquí se decide el mes antes de que el mes decida por ti.

<br clear="right">

<p align="center"><img src="docs/img/metas.jpg" width="88%" alt="Una nave a 40% del camino y una colonia que ya se conquistó."><br><sub>Una nave a 40% del camino y una colonia que ya se conquistó.</sub></p>

<details>
<summary><b>Límites con vidas</b></summary>

**Lo que ves.** Cinco corazones por categoría. Se rompen de a medios conforme gastas.

**Cómo lo hace.** Si no pones límite, sugiere tu promedio de los últimos seis meses completos. También dice cuántos de esos meses lo habrías cumplido.

<p align="center"><img src="docs/img/limites.jpg" width="80%" alt="Límites con vidas"></p>

</details>

<details>
<summary><b>Sellos negros y tarjetas de sellos</b></summary>

**Lo que ves.** El sello de la comida chatarra, pero para tu gasto: **exceso de tacos**. Y tarjetas de cliente frecuente al revés, con un máximo de visitas que tú pones.

**Cómo lo hace.** Solo salen en cosas que sí puedes mover. A la familia y a los recibos de la casa no les pone sello.

</details>

<details>
<summary><b>En días de chamba</b></summary>

**Lo que ves.** Cuántos días trabajaste para pagar cada cosa.

**Cómo lo hace.** Tu día vale el promedio de tus últimos tres meses completos de facturas, sin impuestos, entre sus días hábiles. Es la misma medida para todos los meses, para que se puedan comparar.

<p align="center"><img src="docs/img/chamba.jpg" width="80%" alt="Una tarjeta de asistencia con los días que trabajaste para pagar tus gastos"></p>

</details>

<details>
<summary><b>Expediciones y metas</b></summary>

**Lo que ves.** Cada meta es una nave rumbo a otro planeta. Al llegar, plantas bandera y se vuelve colonia. También hay alcancías que se llenan, una foto que se revela y un rompecabezas de 24 piezas.

**Cómo lo hace.** `lo que falta ÷ los meses que quedan`. La nave **solo avanza con dinero que confirmaste que apartaste**. Tus fotos se achican, pierden la ubicación y se quedan en tu Mac.

<p align="center"><img src="docs/img/meta.gif" width="80%" alt="La nave llega y la meta se vuelve colonia"></p>

</details>

<details>
<summary><b>Repartir cada cobro</b></summary>

**Lo que ves.** Te cae un pago y lo divides: SAT, fijos, fondo y metas.

**Cómo lo hace.** Propone los montos, pero cada parte espera tu confirmación. Lo del SAT usa la misma marca que la página de Impuestos.

</details>

<details>
<summary><b>La liga</b></summary>

**Lo que ves.** Cada mes es un partido. Metes gol por cada límite que cumples y te anotan por cada uno que te pasas. Hay tarjetas, banca, fichajes y una copa.

**Cómo lo hace.** El minuto del gol es real: en contra, el día en que cruzaste el límite. Con 24 puntos en el año levantas la copa. Los fichajes son tus suscripciones: quién llegó, quién se fue y cuánto cuesta la plantilla.

<p align="center"><img src="docs/img/liga.jpg" width="80%" alt="La liga"></p>

</details>

<details>
<summary><b>La boleta</b></summary>

**Lo que ves.** Calificaciones por categoría, con rojos y con espacio para firmar de enterado.

**Cómo lo hace.** Aquí cuenta qué tan cerca quedaste: 8 es dentro del límite, 10 es holgado y 5 es muy pasado. También te dice cuál es la materia más fácil de subir.

<p align="center"><img src="docs/img/boleta.jpg" width="80%" alt="La boleta"></p>

</details>

<details>
<summary><b>Proyección y «¿Y si…?»</b></summary>

**Lo que ves.** Con cuánto cierras el mes si sigues así, y qué pasa si cambias algo.

**Cómo lo hace.** Lleva tu ritmo diario, sin pagos fijos, hasta el último día.

</details>

<details>
<summary><b>Emergencias</b></summary>

**Lo que ves.** Cuántos meses aguantas si deja de entrar dinero.

**Cómo lo hace.** `tu fondo ÷ lo que gastas al mes`. Tres meses es el mínimo y seis, el ideal.

</details>

<p align="right"><a href="#mapa">🗺️ Regresar al mapa</a></p>

<a id="calendario"></a>

---

<img src="docs/mapa/calendario.svg" width="150" align="right" alt="">

## ⚔️ Calendario: ¿qué viene?

Los pagos no llegan por sorpresa: se ven venir desde treinta días antes.

<br clear="right">

<p align="center"><img src="docs/img/guerra.gif" width="88%" alt="Mientras más cerca está el pago, más cerca está la nave."><br><sub>Mientras más cerca está el pago, más cerca está la nave.</sub></p>

<details>
<summary><b>Mapa de guerra</b></summary>

**Lo que ves.** Cada pago es un frente que se acerca a tu planeta. Lo aseguras con **Ya lo pagué** y queda guardado con su escudo.

**Cómo lo hace.** Un frente se asegura de dos formas: tú lo confirmas o tus estados muestran el pago. Que pase la fecha no lo da por pagado.

</details>

<details>
<summary><b>El calendario de pared</b></summary>

**Lo que ves.** Un paisaje por mes. Arrancas la hoja y cae.

**Cómo lo hace.** Junta la fecha límite de tus tarjetas, el SAT, tus cargos fijos, tus recordatorios y tus notas.

<p align="center"><img src="docs/img/calendario.jpg" width="70%" alt="Diciembre con sus pagos sellados"></p>

</details>

<details>
<summary><b>Suscripciones en cartelera</b></summary>

**Lo que ves.** Tus suscripciones como carteles de cine, con lo que cuestan al mes y al año.

**Cómo lo hace.** Las encuentra solas: mismo comercio, monto parecido (±5%) y unos 30 días entre cobros. Avisa si una subió. Si la marcas como cancelada y te vuelven a cobrar, **te acusa al banco**.

<p align="center"><img src="docs/img/cartelera.jpg" width="88%" alt="Suscripciones como carteles de cine"></p>

</details>

<p align="right"><a href="#mapa">🗺️ Regresar al mapa</a></p>

<a id="cuentas"></a>

---

<img src="docs/mapa/cuentas.svg" width="150" align="right" alt="">

## 💳 Cuentas: ¿cuánto tengo y cuánto debo?

Sacas una tarjeta de la cartera, se voltea y, con un botón, te subes a su nave.

<br clear="right">

<p align="center"><img src="docs/img/cabina.gif" width="88%" alt="La cabina de una tarjeta de crédito. Por la ventana se ve cómo va la guerra."><br><sub>La cabina de una tarjeta de crédito. Por la ventana se ve cómo va la guerra.</sub></p>

<details>
<summary><b>La cabina</b></summary>

**Lo que ves.** Un tablero por cuenta: escudo, siguiente misión, reporte de daños y últimos gastos en el radar.

**Cómo lo hace.** El escudo es tu crédito libre. Si debes mucho, el vidrio se estrella; si topas la tarjeta, la nave ya no pelea. Todo sale de su último estado de cuenta.

</details>

<details>
<summary><b>Estados de cuenta</b></summary>

**Lo que ves.** Una cuadrícula con qué meses tienes y cuáles faltan.

**Cómo lo hace.** La tarjeta se revisa por corte y las demás, por mes. Los que ya no puedas conseguir se marcan como **no necesarios** y deja de pedirlos.

</details>

<details>
<summary><b>Dinero sin rastro</b></summary>

**Lo que ves.** Cuánto dinero salió de una cuenta y todavía no se sabe a dónde fue.

**Cómo lo hace.** Usa los saldos: si un estado terminó en $5,000 y el siguiente que tienes empieza en $800, algo pasó en medio. El hueco se cierra solo cuando subes el estado que falta.

</details>

<details>
<summary><b>Faltas del banco</b></summary>

**Lo que ves.** Comisiones e intereses como faltas de futbol: falta, amarilla y roja directa.

**Cómo lo hace.** Las suma con IVA, explica por qué te las cobraron y te da la fecha para evitar la siguiente.

</details>

<p align="right"><a href="#mapa">🗺️ Regresar al mapa</a></p>

<a id="impuestos"></a>

---

<img src="docs/mapa/impuestos.svg" width="150" align="right" alt="">

## 🛡️ Impuestos: ¿qué le debo al SAT?

Hecha para quien factura en **RESICO** como persona física.

<br clear="right">

<p align="center"><img src="docs/img/defensa.jpg" width="88%" alt="Cada declaración presentada y pagada es una torreta encendida."><br><sub>Cada declaración presentada y pagada es una torreta encendida.</sub></p>

<details>
<summary><b>Tu línea de defensa</b></summary>

**Lo que ves.** Doce torretas, una por mes. La nave de los recargos se acerca conforme llega el vencimiento.

**Cómo lo hace.** Una torreta solo se enciende con lo que diga tu registro, nunca por la fecha. Que ya sea día 18 no quiere decir que pagaste.

</details>

<details>
<summary><b>ISR, IVA y retenciones</b></summary>

**Lo que ves.** Cuánto toca pagar, cuándo vence y cuánto tienes a favor.

**Cómo lo hace.** Lee tu Excel de facturas, recalcula el ISR con la tabla mensual de RESICO y el IVA, y descuenta las retenciones. El Excel solo se lee: nunca escribe en él.

</details>

<details>
<summary><b>Las cinco cartas</b></summary>

**Lo que ves.** Declaraciones, apartado, Excel contra banco, resumen y depósitos. Se voltean como naipes.

**Cómo lo hace.** **Excel contra banco** cruza cada factura con su depósito y señala lo que falta en cualquiera de los dos lados.

</details>

<details>
<summary><b>Buzón</b></summary>

**Lo que ves.** Cada factura es una carta.

**Cómo lo hace.** El matasellos cae cuando el depósito está en el banco o cuando tú confirmas que llegó.

<p align="center"><img src="docs/img/buzon.jpg" width="80%" alt="Facturas como sobres de correo aéreo; las cobradas traen matasellos"></p>

</details>

<details>
<summary><b>Archivero</b></summary>

**Lo que ves.** Un cajón por año y un folder por mes, con tus facturas, acuses y contratos.

**Cómo lo hace.** Lee tus carpetas como están. Nunca mueve, copia ni borra, y la página no conoce la ruta de los archivos.

</details>

<p align="right"><a href="#mapa">🗺️ Regresar al mapa</a></p>

<a id="iphone"></a>

---

<img src="docs/mapa/iphone.svg" width="150" align="right" alt="">

## 📱 iPhone: la misma app, en tu bolsa

Sin App Store ni servidor. Vive en [Scriptable](https://scriptable.app) y viaja por tu propio iCloud.

<br clear="right">

<details>
<summary><b>La app completa</b></summary>

**Lo que ves.** Todas las pantallas en tu teléfono, aunque no tengas señal.

**Cómo lo hace.** Tu Mac deja una copia cifrada en iCloud Drive y el iPhone la abre con tu clave. Lo que cambies allá regresa cifrado, y la Mac lo aplica cuando la abres, con las mismas revisiones.

</details>

<details>
<summary><b>Anotar un gasto en segundos</b></summary>

**Lo que ves.** Un botón, el monto y listo.

**Cómo lo hace.** Cada gasto es un renglón en un archivo de tu iCloud. La Mac lo lee una sola vez y lo empata con el cargo del banco cuando llegue.

</details>

<details>
<summary><b>El widget</b></summary>

**Lo que ves.** Cuánto te queda en tus límites, en la pantalla de inicio o en la de bloqueo.

**Cómo lo hace.** Recibe solo un resumen, sin movimientos ni saldos. En modo **calle** no trae números: es una calle que cambia con la hora y con tu mes.

</details>

<details>
<summary><b>Mandar un estado de cuenta</b></summary>

**Lo que ves.** Compartes el PDF desde el iPhone y aparece en la Mac.

**Cómo lo hace.** Viaja cifrado, se guarda junto a los demás y pasa por el mismo lector.

</details>

<p align="right"><a href="#mapa">🗺️ Regresar al mapa</a></p>

<a id="motor"></a>

---

<img src="docs/mapa/motor.svg" width="150" align="right" alt="">

## ⚙️ Cuarto de máquinas: cómo lo hace todo

Un PDF entra por un lado y del otro sale un planeta.

<br clear="right">

```mermaid
flowchart LR
    A["📄 PDF del banco"] --> B{"¿Trae texto?"}
    B -- Sí --> D["Lector de ese banco"]
    B -- No --> C["👁️ OCR de macOS<br/>en tu Mac"] --> D
    D --> E{"¿Cuadra con<br/>sus totales?"}
    E -- No --> F["Relee a otra<br/>resolución"] --> D
    E -- Sí --> G["🏷️ Comercio<br/>y categoría"]
    G --> H[("SQLite<br/>en tu Mac")]
    X["📊 Excel de facturas"] --> I
    H --> I["Servidor local<br/>127.0.0.1"]
    I --> J["🌍 La app"]
    I --> K["🔐 Copia cifrada"] --> L["📱 iPhone"]
```

<details>
<summary><b>Lee como contador desconfiado</b></summary>

**Lo que ves.** No basta con leer los números: tienen que cuadrar.

**Cómo lo hace.** Suma los movimientos y los compara con los totales del propio PDF. Si no cuadran, lo relee a otras resoluciones y se queda con la lectura correcta. Si ninguna cuadra, te lo dice en lugar de esconderlo.

</details>

<details>
<summary><b>Un lector por banco</b></summary>

**Lo que ves.** Tarjeta de crédito y débito de Santander, Mercado Pago y Consubanco.

**Cómo lo hace.** Cada banco acomoda sus columnas distinto, así que cada uno es un archivo en `finanzas/bancos/`. La app los descubre sola. Recibe el texto con su posición en la hoja y regresa movimientos y totales. Si el tuyo no está, `/agregar-banco` lo escribe.

</details>

<details>
<summary><b>Sabe quién es quién</b></summary>

**Lo que ves.** `PAYPAL UBRPAGOSMEX` se vuelve **Uber**, y una transferencia muestra a la persona y el concepto.

**Cómo lo hace.** Son reglas en orden, y gana la primera que coincide. Las tuyas van antes que las demás. Pasar dinero entre tus cuentas no cuenta como gasto ni como ingreso.

</details>

<details>
<summary><b>Nada entra dos veces</b></summary>

**Lo que ves.** Puedes subir el mismo PDF diez veces.

**Cómo lo hace.** La clave de cada movimiento sale de su cuenta, fecha, monto, descripción y referencia. Si ya existe, no se duplica.

</details>

<details>
<summary><b>Deshacer</b></summary>

**Lo que ves.** Un historial con el antes y el después de cada cambio.

**Cómo lo hace.** Guarda los últimos mil cambios hechos a mano, también los que llegan del iPhone.

</details>

<details>
<summary><b>Casi sin dependencias</b></summary>

**Lo que ves.** Ni React, ni npm, ni un *framework*.

**Cómo lo hace.** El servidor es la biblioteca estándar de Python y la interfaz completa vive en un solo `index.html`. El OCR y los mapas son programitas en Swift que usan lo que ya trae macOS.

</details>

### Dónde vive cada cosa

| Pieza | Qué hace |
|---|---|
| [`servidor.py`](servidor.py) | El servidor local y las revisiones de cada petición |
| [`importar.py`](importar.py) | Lee los PDF nuevos y comprueba que cuadren |
| [`finanzas/bancos/`](finanzas/bancos) | Un archivo por banco, y [la plantilla](finanzas/bancos/_plantilla.py) para el siguiente |
| [`finanzas/tapar.py`](finanzas/tapar.py) | Tapa los datos de un PDF antes de enseñárselo a un agente |
| [`finanzas/categorias.py`](finanzas/categorias.py) | Comercios, personas y reglas |
| [`finanzas/resico.py`](finanzas/resico.py) | ISR, IVA y cruce de facturas con depósitos |
| [`finanzas/telefono.py`](finanzas/telefono.py) | La copia cifrada para el iPhone |
| [`finanzas/historial.py`](finanzas/historial.py) | Deshacer |
| [`web/index.html`](web/index.html) | Toda la interfaz: planeta, liga, barrio y demás |
| [`ocr/`](ocr) y [`mapa/`](mapa) | Los ojos y los mapas, en Swift |
| [`iphone/`](iphone) | Widget, app y cifrado del lado del teléfono |
| [`macos/`](macos) | Ícono del Dock, respaldo cifrado y atajo de iPhone |
| [`demo.py`](demo.py) | Una persona inventada para enseñar la app |
| [`configurar.py`](configurar.py) | Deja todo listo la primera vez |
| [`ver_pdf.py`](ver_pdf.py) y [`probar_banco.py`](probar_banco.py) | Lo que usa un agente para agregar un banco sin ver tus datos |
| [`.claude/`](.claude) y [`CLAUDE.md`](CLAUDE.md) | Las guías y el candado para agentes |
| [`pruebas/`](pruebas) | Estados de cuenta inventados que comprueban a cada lector |

<p align="right"><a href="#mapa">🗺️ Regresar al mapa</a></p>

<a id="escudo"></a>

---

<img src="docs/mapa/escudo.svg" width="150" align="right" alt="">

## 🔐 Escudo: por qué nadie más lo ve

Son tus finanzas. La app está hecha como si alguien fuera a intentar entrar.

<br clear="right">

| Amenaza | Defensa |
|---|---|
| Alguien en tu red | El servidor solo escucha en `127.0.0.1`: desde otra computadora no existe |
| Una página web maliciosa abierta en tu navegador | Revisa `Host`, `Origin` y una marca propia antes de tocar tus datos |
| Código extraño en la app | Solo corre el script cuya huella coincide, y la página no puede hablar con nadie más |
| Alguien abre tu iCloud | La copia va con AES-256 y firma HMAC. Tu clave pasa por 600,000 vueltas de PBKDF2 y nunca se guarda |
| Subir datos a GitHub por accidente | El `.gitignore` funciona al revés: **todo está prohibido** salvo lo que se nombra |
| Que el demo enseñe tus datos | Python truena si el demo intenta abrir tus carpetas |
| Perder la Mac | `macos/respaldar.sh` crea un respaldo cifrado y lo abre para comprobar que sirve |

**Lo que sí sale de tu Mac, y nada más:**

- **Apple Maps:** el nombre del lugar que buscas y la zona del mapa. Nunca montos, fechas ni cuentas.
- **Tu iCloud:** la copia cifrada, el resumen del widget y los gastos que anotas en el iPhone. Los dos últimos no van cifrados por la app; los protege tu cuenta de iCloud.

Y nunca pide la contraseña de tu banco, porque no la necesita: trabaja con los PDF que tú bajas.

<a id="agentes"></a>

### Cómo ayuda un agente sin ver tus datos

Lo que lee un agente sale de tu Mac hacia la empresa que lo opera. Por eso, en lugar de tu estado de cuenta, ve esto: la página, la altura y dónde empieza cada texto.

```
p2 y0.413 | x0.07 «99-ENE-9999» | x0.21 «XXXX XXXXXX» | x0.86 «9,999.99»
```

```mermaid
sequenceDiagram
    participant P as 👤 Tú
    participant A as 🤖 Agente
    participant M as 💻 Tu Mac
    P->>A: /agregar-banco
    A->>M: ver_pdf.py
    M-->>A: el acomodo, con todo tapado
    A->>M: escribe el lector del banco
    A->>M: probar_banco.py
    Note over M: compara con los totales<br/>reales del PDF
    M-->>A: falta un renglón en la página 2
    A->>M: corrige y vuelve a probar
    M-->>A: LISTO, todo cuadra
    A-->>P: tu banco ya está en la app
```

1. **`ver_pdf.py` tapa todo** y solo deja pasar palabras de una lista corta, como «saldo», «cargo» o «enero». Un nombre queda tapado aunque nadie lo haya previsto.
2. **`probar_banco.py` compara en tu Mac** lo que leyó contra los totales reales del PDF. Al agente solo le dice si cuadra y en qué renglón buscar.
3. **`.claude/candado.py` lo detiene** si intenta abrir tus PDF, tu base o tu configuración.

**Lo que no hace:** de un monto tapado todavía se nota cuántos dígitos tiene. Y el candado evita descuidos, pero no es una caja fuerte: solo funciona en Claude Code, y un programa hecho para darle la vuelta podría. Si le adjuntas tú el PDF al chat, tampoco hay nada que lo tape.

<p align="right"><a href="#mapa">🗺️ Regresar al mapa</a></p>

<a id="despegue"></a>

---

## 🚀 Despegue

### Probarla con datos inventados

Necesitas Python 3.9 o más nuevo y nada más.

```bash
python3 demo.py
```

Inventa a una persona con cuentas, compras y facturas, abre el navegador y borra todo al cerrar. Arriba trae **Situaciones para probar**: ataca el planeta, estrella una nave, vence una declaración o conquista una meta.

### Usarla con tus estados de cuenta

**Con Claude Code:** abre esta carpeta y escribe `/instalar`.

**A mano:** necesitas las herramientas de Xcode, que son gratis y compilan el OCR y los mapas.

```bash
xcode-select --install
```

Configúrala. Pregunta tu nombre y si facturas en RESICO; lo que contestes se queda en tu Mac:

```bash
python3 configurar.py
```

Pon los PDF de tu banco en `mis-datos/estados/` y arranca:

```bash
./iniciar.sh
```

Todo lo tuyo vive en `mis-datos/`, que git ignora. Para respaldarlo, `./macos/respaldar.sh`.

Para tenerla en el Dock como cualquier app:

```bash
./macos/construir_app.sh
```

La página de Impuestos es solo para RESICO. Al configurarla te deja un Excel vacío para tus facturas. Si no facturas, se apaga y todo lo demás funciona igual.

### Lo que todavía no hace

- **Bancos:** ya lee Santander (débito y crédito), Mercado Pago y Consubanco. Los demás se agregan con `/agregar-banco`.
- **Una cuenta de cada tipo por banco.** Dos tarjetas de crédito del mismo banco se mezclarían.
- **PDF con contraseña:** hay que exportar una copia sin ella desde Vista Previa.
- **Una sola moneda:** pesos.

### ¿Le quieres meter mano?

Las pruebas usan estados de cuenta inventados y tardan unos segundos:

```bash
python3 -m unittest discover -s pruebas -t .
```

Para cambiar cómo se ve, edita `web/index.html` con el demo prendido y recarga. [`CLAUDE.md`](CLAUDE.md) trae las reglas del proyecto, y también le sirve a una persona.

### Preguntas rápidas

<details>
<summary><b>¿Cuesta algo?</b></summary>

La app no: es gratis y no tiene cuentas ni anuncios. Claude Code es aparte y tiene su propio costo, pero solo lo usas para instalar o para agregar un banco. También puedes hacer las dos cosas a mano.

</details>

<details>
<summary><b>¿Se conecta a mi banco?</b></summary>

No. Tú bajas el PDF de la página de tu banco y ella lo lee. Por eso tampoco se actualiza sola: ves lo que diga el último estado que subiste, más lo que anotes a mano.

</details>

<details>
<summary><b>¿Sirve si no soy de México?</b></summary>

Los límites, las metas y el planeta sí, si le agregas tu banco. La interfaz está en español y los montos, en pesos. La página de Impuestos es solo para RESICO y se puede apagar.

</details>

<details>
<summary><b>¿Y en Windows o Linux?</b></summary>

Solo el demo. La lectura de los PDF usa el OCR de macOS.

</details>

<details>
<summary><b>¿Cómo la borro?</b></summary>

Tira la carpeta: ahí están todos tus datos. Si la usaste en el iPhone, borra también los archivos de Mis Finanzas en la carpeta de Scriptable de tu iCloud.

</details>

### ¿Agregaste un banco?

Compártelo con un *pull request*: solo el lector y su prueba con datos inventados. **Nunca subas un estado de cuenta**, ni como ejemplo.

---

<p align="center"><sub>Las capturas salen del demo: personas, montos y comercios son inventados.<br>
El mapa se dibuja solo con <a href="docs/dibujar_mapa.py"><code>docs/dibujar_mapa.py</code></a>. Los cálculos de impuestos son una ayuda, no sustituyen a tu contador.<br>
Licencia <a href="LICENSE">MIT</a>. No tiene relación con ningún banco, con Apple ni con el SAT.</sub></p>
