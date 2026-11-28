# FiaMe

Control de créditos (fiados) de tiendas de barrio. Trabajo final de SI642 Finanzas e
Ingeniería Económica.

La aplicación tiene tres partes:

- **Ingreso** (`/login`): una sola entrada para tres roles. El *superadministrador* da de alta y de
  baja a las tiendas; el *dueño* (administrador) registra a sus vendedores; el *vendedor* opera la
  tienda. Cada uno llega a su pantalla (`/superadmin`, `/admin`, `/vendedor`).
- **Vendedor** (`/vendedor`): el menú principal es un círculo con el resumen del día al centro y
  un anillo con cada sección (nueva venta, registrar pago, clientes, estados de cuenta, ventas,
  pagos, panel, catálogo, configuración y actividad). Desde cualquier sección se vuelve al
  círculo con el botón **Menú** o la tecla **Esc**. Una tienda puede tener varios vendedores, que comparten clientes, ventas y pagos.
- **Vista simple / detallada**: un interruptor general cambia el nivel de detalle con que se
  presenta la información (lenguaje cotidiano o términos financieros con su explicación). Los
  datos y las operaciones son los mismos en ambas vistas.
- **Portal del cliente** (`/portal`): el cliente consulta sus estados de cuenta, cuotas y
  constancias de pago con un código que le entrega el vendedor.
- **Simulador y calculadoras** (`/simulador`): herramienta de verificación de los cálculos,
  independiente de la base de datos.

## Estructura

```
docs/                    especificación, funcionamiento, modelo de datos, casos de prueba e informe
backend/
  app/finanzas/          núcleo financiero: tasas, fechas, cronograma, mora (funciones puras)
  app/dominio.py         reglas de negocio comunes: ventas, liquidación de pagos, score
  app/servicios/         operaciones sobre la base de datos: clientes, ventas, cortes, pagos
  app/simulador/         motor del simulador (sin base de datos)
  app/rutas*.py          endpoints: calculadoras, vendedor y portal
  app/semilla.py         datos de prueba
  tests/                 ejercicios del libro, casos de prueba y aplicación
frontend/                Vue 3 + Vite + Vue Router
referencia/              calculadora de referencia independiente (oráculo de los casos)
```

## Cómo levantarlo

**Backend** (Python 3.12 o superior). En local usa SQLite (`backend/fiame.db`), que se crea con
los datos de prueba la primera vez que arranca:

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```

La documentación interactiva de la API queda en http://127.0.0.1:8000/docs.

**Frontend** (Node 20 o superior), en otra terminal:

```bash
cd frontend
npm install
npm run dev
```

Abrir http://localhost:5180. El frontend redirige `/api` al backend del puerto 8000.

**Tests:** usan su propia base de datos temporal.

```bash
cd backend
.venv/bin/pytest -v
```

**Volver a los datos de prueba** (con el backend detenido):

```bash
cd backend
.venv/bin/python -m app.semilla --reiniciar
```

## Cuentas y registro

No hay registro público: cada cuenta la crea alguien con un rol superior.

1. El **superadministrador** registra la tienda junto con su dueño (administrador).
2. El **dueño** registra a los vendedores de su tienda.
3. El **vendedor** configura la tienda, el catálogo y registra a los clientes.
4. El **cliente** entra al portal con el código que le entrega el vendedor.

Las contraseñas nuevas tienen al menos 12 caracteres.

## Uso sin datos de prueba

Para una instalación limpia, definir estas variables antes de arrancar el backend:

| Variable | Para qué |
|---|---|
| `FIAME_DATOS_PRUEBA=0` | No crea la tienda ni las cuentas de prueba |
| `FIAME_SECRETO` | Clave con la que se firman las sesiones; obligatoria fuera de desarrollo |
| `FIAME_BD` | Dirección de la base de datos (por defecto, SQLite en `backend/fiame.db`) |
| `FIAME_MEDIA` | Carpeta persistente de las fotos de productos; el servidor debe enviar `/media` al backend |

Después de arrancar el backend una vez (crea las tablas), registrar al primer
superadministrador (con el mismo `FIAME_BD`):

```bash
cd backend
.venv/bin/python crear_superadmin.py
```

Pendiente antes de un uso real: el botón de adelantar la fecha sigue disponible para los
vendedores, y para PostgreSQL falta agregar su controlador a `requirements.txt`.

## Datos de prueba

| Qué | Dato |
|---|---|
| Tienda | Bodega Doña Rosa (TEA 24 %, moratoria TEA 36 %, corte 20, pago 26) |
| Vendedor | usuario `vendedor`, contraseña `fiame2026` |
| Dueño (administrador de la tienda) | usuario `dueno`, misma contraseña |
| Superadministrador | usuario `superadmin`, misma contraseña |
| Catálogo | 12 productos; la licuadora y el parlante importado (en dólares) permiten cuotas |
| Cliente 1 | Juan Pérez Quispe · TEA 24 % · paga a tiempo salvo una vez · código del portal `J7KQ-M4HP` |
| Cliente 2 | Ana Torres Ríos · TNA 30 % c. mensual · compra en dólares · estado de cuenta vencido · código `A7NT-X4PL` |

El historial de los clientes va de julio a septiembre de 2026. Para ver cortes, vencimientos y
mora sin esperar, el vendedor puede **adelantar la fecha del sistema** desde la barra superior
(solo en desarrollo; la fecha nunca retrocede).

## Verificación

- [docs/verificacion-libro.md](docs/verificacion-libro.md): ejercicios del libro del curso
  recalculados con el núcleo financiero.
- `backend/tests/test_aplicacion.py` compara el historial guardado en la base de datos con el
  simulador: ambos motores dan las mismas cifras.
