# FiaMe — Funcionamiento

Documento vivo con las decisiones funcionales del sistema. Las reglas de cálculo
(fórmulas, redondeo, conteo de días) se detallan aparte en la especificación financiera.

## Roles

| Rol | Acceso | Qué puede hacer |
|---|---|---|
| Superadministrador (de FiaMe) | Usuario y clave | Da de alta y de baja a las tiendas y crea a su primer administrador; agrega administradores y restablece sus claves. **No ve** clientes, ventas ni pagos de ninguna tienda. |
| Administrador (dueño de la tienda) | Usuario y clave | Registra a los vendedores de su tienda, los activa o desactiva y restablece sus claves; consulta la lista de clientes. **No vende ni cobra** con esta cuenta: para eso se registra también como vendedor. |
| Vendedor | Usuario y clave | Gestiona catálogo, clientes, ventas a crédito, cobros y estados de cuenta de su tienda. |
| Cliente | Código del portal (sin cuenta) | Solo consulta su estado de cuenta, cuotas y constancias. No paga por la plataforma. |

- **Una tienda puede tener varios vendedores.** Todos ven y operan los mismos clientes, ventas y
  pagos de la tienda; cada venta y cada pago queda a nombre de quien lo registró y se muestra en
  las listas y en la sección Actividad. El cliente no ve ese dato en su portal.
- **Una sola puerta de entrada:** todos los roles ingresan por `/login` y el sistema los lleva a
  su pantalla. Cada pantalla y cada endpoint verifican el rol; las tiendas están aisladas entre sí.
- **Contraseñas:** mínimo 12 caracteres. Cada usuario puede cambiar la suya; el administrador
  restablece la de un vendedor y el superadministrador la de un administrador.
- **Baja de una tienda:** su personal pierde el acceso de inmediato (las sesiones abiertas dejan
  de servir en la siguiente petición), el portal de sus clientes se bloquea y no se borra ningún
  dato. Se puede reactivar.
- **Registro controlado:** las tiendas no se registran solas; las crea el superadministrador. Los
  vendedores los crea el administrador de cada tienda.

> El enunciado (punto 1) menciona acceso del cliente con usuario y clave. FiaMe lo resuelve
> con un código de consulta que genera el vendedor: el cliente no necesita crear una cuenta.

## Configuración de la tienda (valores predeterminados)

El vendedor define valores por defecto que se precargan al registrar un cliente y que
puede modificar para cada cliente según el riesgo que perciba:

- Límite de crédito
- Tipo de tasa (nominal / efectiva) y su valor; periodo de capitalización si es nominal
- Tasa moratoria (nominal / efectiva)
- Moneda
- Máximo número de meses
- Día de corte y día de pago

Cambiar los valores por defecto no afecta a clientes ya registrados.

## Catálogo

- Productos/servicios con: descripción, marca, proveedor (opcional), unidad de medida,
  imagen, precio contado, precio de lista (crédito), si permite pago único a fin de mes y
  si permite pago en cuotas. Al menos una modalidad debe estar habilitada.
- En **Nueva venta**, el vendedor elige primero la modalidad para toda la venta. El catálogo
  muestra únicamente los productos compatibles con ella; un producto que admite ambas aparece
  tanto en el catálogo de fin de mes como en el de cuotas.
- Sin inventario ni stock (fuera de alcance según el enunciado).

## Clientes

- Las condiciones de crédito son **por cliente**, no por venta.
- Cada venta a crédito guarda una **copia de las condiciones vigentes** del cliente
  (tipo y valor de tasa, capitalización, tasa moratoria). Si luego se cambian las
  condiciones del cliente, solo afectan a ventas nuevas.

## Moneda

- La moneda del crédito es la del cliente; los precios del catálogo tienen su moneda.
- Si difieren, la venta usa el **tipo de cambio oficial SUNAT** del día, obtenido de una API
  externa (apis.net.pe) y guardado en la base de datos:
  - cliente en dólares (producto en soles): tipo de cambio de **compra**, porque la tienda
    recibirá dólares;
  - cliente en soles (producto en dólares): tipo de cambio de **venta**.
- El vendedor no lo modifica. Si la API no responde, se usa el último valor guardado; solo si
  nunca se obtuvo uno, el vendedor lo ingresa.
- El valor aplicado queda guardado en la venta, y desde ahí la deuda, los estados de cuenta y
  los pagos van en la moneda del cliente.

## Ventas

- Solo se registran **ventas a crédito**. Las ventas al contado no pasan por la plataforma.
- Se usa el **precio de lista**.
- Modalidades:
  - **Pago único a fin de mes**: si la compra es antes del corte, se paga en la fecha de pago
    de ese mes; si es después del corte, en la del mes siguiente.
  - **En cuotas** (solo productos que lo permiten): el vendedor elige el número de cuotas al
    registrar la venta, sin exceder el máximo del cliente. Método francés vencido ordinario,
    meses de 30 días, con periodo de gracia total capitalizado hasta la primera fecha de pago.
- La modalidad se aplica a **todos los productos de la venta**. Todos deben permitir la modalidad
  elegida; el sistema no cambia automáticamente una elección ya realizada.
- Si unos productos solo admiten fin de mes y otros solo cuotas, se registran como ventas
  separadas. Cada venta conserva así su propio cálculo, vencimiento o cronograma.
- No se permite una venta que exceda el crédito disponible.
- Si se reduce el límite por debajo del capital que el cliente ya debe, el disponible se muestra en
  **S/ 0.00** (nunca negativo), se informa cuánto excede el límite y no se permiten nuevas ventas
  hasta que un pago libere línea o se aumente el límite.
- Una venta solo puede **anularse antes de ser incluida en un estado de cuenta**.
- Si el cliente tiene un estado de cuenta **vencido**, no se le pueden registrar ventas nuevas.
  La tienda puede desactivar este bloqueo en su configuración.

## Línea de crédito (revolvente)

- Una venta consume de la línea su **precio de lista**.
- La línea **se recupera al pagar**, como en una tarjeta de crédito:
  - Pago a fin de mes: al pagar se libera el precio de lista completo.
  - Cuotas: cada cuota pagada libera su amortización; al pagar la última se libera
    el saldo hasta completar el precio de lista original.

## Pagos

- Solo se paga contra un estado de cuenta ya generado en el corte, y **por su total**.
  No se permiten pagos parciales.
- Si hay varios estados pendientes, se paga **primero el más antiguo**. Se puede pagar solo
  ese o varios juntos, siempre completos y en orden.
- El monto lo calcula el sistema según la fecha del pago; el vendedor no lo escribe:
  - Hasta la fecha de pago (inclusive): el total del estado de cuenta. El interés
    compensatorio va hasta la fecha de pago pactada, aunque el cliente pague antes.
  - Después de la fecha de pago: el total más los **intereses por mora** (compensatorio
    por mora + moratorio), calculados sobre el capital inicial del estado de cuenta, no
    sobre el monto con intereses. El compensatorio corre desde la compra hasta el pago
    (menos el interés ya cobrado); el moratorio, solo por los días de atraso.
- Cada pago se guarda desglosado según el orden de imputación del Anexo A:
  - **Mora**: interés moratorio.
  - **Interés compensatorio**: interés de las compras y cuotas, más el compensatorio por mora.
  - **Capital**: precio de lista de las compras a fin de mes y amortización de las cuotas.
- La parte de capital libera la línea de crédito.
- Medio de pago (efectivo, Yape, Plin, transferencia u otro): el dinero se mueve fuera de la
  app, que no se conecta con ningún banco ni billetera. Antes de guardar el pago, el vendedor
  confirma que recibió el dinero. En Yape registra el código de seguridad de 3 dígitos; en
  Plin y transferencia, el banco y la referencia de la operación.
- Cada pago genera una **constancia** con el desglose, visible para el cliente.
- Un pago no se borra: se **anula** indicando el motivo (queda registrado).
- Fuera de alcance por ahora: adelantar pagos de compras que aún no entran en un corte
  y prepagar cuotas.

## Panel del vendedor

- **Vista general**: cuánto debe cobrar y en qué fechas, deuda vencida, clientes en mora.
- **Vista por cliente**: compras, cuotas, pagos, estado de cuenta e historial.

## Score crediticio privado

- Puntaje de 0 a 100 por cliente, visible **solo para el vendedor de esa tienda**, con un
  semáforo (verde / amarillo / rojo) derivado del puntaje.
- Sirve para decidir si bajar el límite o subir la tasa en el siguiente periodo.
- Ranking de clientes que más se demoran o que están vencidos.
- Se calcula sobre los estados de cuenta con deuda que ya son exigibles (pagados o vencidos):

  | Factor | Puntos | Cómo |
  |---|---|---|
  | Puntualidad | 50 | Proporción de estados de cuenta pagados hasta su fecha de pago |
  | Días de mora promedio | 20 | 0 días = 20; 30 días o más = 0 (lineal) |
  | Deuda vencida hoy | 20 | 20 si no tiene ningún estado de cuenta vencido; si no, 0 |
  | Uso de la línea | 10 | Hasta 50 % = 10; hasta 80 % = 5; más = 0 |

- Semáforo: **verde** ≥ 70, **amarillo** 40–69, **rojo** < 40. Un cliente sin pagos exigibles
  figura "sin historial" (70 puntos).

## Estado de cuenta (EC)

- Se genera **automáticamente** al cierre del día de corte (23:59:59), uno por cliente activo,
  **aunque no tenga nada que pagar** (en ese caso muestra total S/ 0.00 y nace como pagado),
  para que el cliente tenga su historial mensual.
- Guarda las **tasas vigentes del cliente al corte**; con ellas se calculan los intereses por
  mora si se paga tarde.
- Una vez generado **queda congelado**: no se edita. Refleja solo hechos conocidos al corte.
- Contenido:
  1. Cabecera: cliente, periodo, fecha de corte, fecha de pago, moneda, TEA compensatoria y
     moratoria, línea de crédito (total, usada, disponible).
  2. Compras a fin de mes del periodo, ordenadas por fecha: capital, días hasta la fecha de
     pago, interés compensatorio y total.
  3. Cuotas que vencen en esta fecha de pago: número de cuota, capital, interés y total.
  4. Totales: capital, interés compensatorio y **total a pagar**.
  5. Informativo: cuotas futuras pendientes, compras posteriores al corte (irán al siguiente EC)
     y **estados anteriores vencidos**, con su monto exigible y los días de atraso a la fecha
     de corte. No se proyecta mora a futuro.
- **Estados**: pendiente → pagado, o pendiente → vencido → pagado con mora.
- Un EC vencido sigue siendo su propio documento. El monto para pagarlo se calcula **al día**
  (exigible + intereses por mora hasta hoy). Cuando se paga, los intereses por mora aparecen
  como **ítem separado** en la liquidación y en la constancia.

## Vista simple y vista detallada

- Un interruptor general (en la barra del vendedor y en el portal) cambia el **nivel de
  detalle** de la información. Se recuerda en el dispositivo.
- **Los datos, los cálculos y las operaciones son los mismos en ambas vistas**: solo cambia
  qué se muestra y con qué palabras.
- **Simple** (por defecto): lenguaje cotidiano pensado para el bodeguero o el cliente, sin
  términos financieros. Por ejemplo: "Ana tenía que pagar S/ 30.72 hasta el sábado 05/09" y
  "Se atrasó 25 días: por el atraso se sumaron S/ 1.42, así que hoy debe S/ 32.14". Las
  frases se redactan según quién lee: el vendedor ("Juan debe…") o el cliente ("Debes…").
- **Detallada**: todas las cifras y términos (capital, TEA, amortización, intereses compensatorio y moratorio, línea liberada), cada término con un
  ícono **?** que explica su significado en una frase.
- El simulador se muestra siempre en vista detallada, porque es una herramienta de
  verificación.

## Fecha del sistema (solo desarrollo)

- Los estados de cuenta se generan al cierre de cada día de corte. En la versión local, cada
  operación genera primero los cortes que falten hasta la fecha del sistema, sin necesidad de
  una tarea programada.
- Para probar cortes, vencimientos y mora sin esperar días reales, el vendedor puede
  **adelantar** la fecha del sistema. La fecha nunca retrocede.

## Portal del cliente (código)

- El cliente entra a `/portal` con un código de 8 caracteres (`XXXX-XXXX`) que genera el vendedor.
  Se guarda solo su hash; el código se muestra una única vez y generar uno nuevo invalida el
  anterior. El vendedor puede compartirlo por WhatsApp.

- Estados de cuenta (todos, incluidos los de S/ 0.00) y su estado.
- Si tiene un EC vencido: cuánto debe **a hoy**, con el detalle de los intereses por mora.
- Resumen en vivo: línea disponible, compras del periodo en curso y cronograma de cuotas.
- Constancias de pago.
