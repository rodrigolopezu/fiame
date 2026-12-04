<script setup>
// Registrar una venta al crédito: elegir cliente y productos, ver el cálculo y confirmar.
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { vendedor } from '../../api'
import Ayuda from '../../components/Ayuda.vue'
import Semaforo from '../../components/Semaforo.vue'
import VentaDetalle from '../../components/VentaDetalle.vue'
import { dinero } from '../../formato'

const ruta = useRoute()
const router = useRouter()
const clientes = ref([])
const productos = ref([])
const clienteId = ref(ruta.query.cliente ? Number(ruta.query.cliente) : null)
const carrito = ref([]) // { producto, cantidad }
const modalidad = ref('FIN_DE_MES')
const numeroCuotas = ref(3)
const tipoCambio = ref('')
const referenciaTC = ref(null)
const buscar = ref('')
const previa = ref(null)
const errorPrevia = ref('')
const error = ref('')
const guardando = ref(false)
const cambioPendiente = ref(null)

onMounted(async () => {
  try {
    const [cl, pr, tc] = await Promise.all([vendedor.clientes(), vendedor.productos(), vendedor.tipoCambio()])
    clientes.value = cl.filter((c) => c.estado === 'ACTIVO')
    productos.value = pr.filter((p) => p.activo)
    referenciaTC.value = tc
  } catch (e) { error.value = e.message }
})

const cliente = computed(() => clientes.value.find((c) => c.id === clienteId.value))
const visibles = computed(() => {
  const q = buscar.value.trim().toLowerCase()
  return productos.value.filter((p) => !q || `${p.nombre} ${p.marca || ''}`.toLowerCase().includes(q))
})
const catalogoModalidad = computed(() => visibles.value.filter((p) => admiteModalidad(p, modalidad.value)))
const bloqueantesCambio = computed(() => cambioPendiente.value
  ? carrito.value.filter((l) => !admiteModalidad(l.producto, cambioPendiente.value))
  : [])
const maximoCuotas = computed(() => cliente.value?.max_meses ?? 36)
const otraMoneda = computed(() => cliente.value && carrito.value.some((l) => l.producto.moneda !== cliente.value.moneda))
// Si el cliente debe en dólares, la tienda recibe dólares: se sugiere el tipo de cambio de compra.
// Si debe en soles y el producto está en dólares, se sugiere el de venta.
const sugerenciaTC = computed(() => {
  if (!referenciaTC.value || !cliente.value) return null
  return cliente.value.moneda === 'USD'
    ? { tipo: 'compra', valor: referenciaTC.value.compra }
    : { tipo: 'venta', valor: referenciaTC.value.venta }
})
const ayudaTC = computed(() => {
  if (!sugerenciaTC.value) return 'Soles por dólar. No se pudo obtener el tipo de cambio SUNAT: ingresa el valor del día.'
  const motivo = sugerenciaTC.value.tipo === 'compra'
    ? 'el cliente pagará en dólares'
    : 'el producto tiene precio en dólares y el cliente pagará en soles'
  return `Soles por dólar. Se aplica el tipo de cambio oficial de ${sugerenciaTC.value.tipo} del ${referenciaTC.value.fecha} (${referenciaTC.value.fuente}) porque ${motivo}. Queda fijo en la venta.`
})
watch(sugerenciaTC, (nueva) => { if (nueva) tipoCambio.value = nueva.valor }, { immediate: true })
const excesoLinea = computed(() => Math.max(
  0, Number(cliente.value?.linea?.usado || 0) - Number(cliente.value?.linea?.limite || 0),
).toFixed(2))
const sinCreditoDisponible = computed(() => cliente.value && Number(cliente.value.linea.disponible) <= 0)

watch(maximoCuotas, (maximo) => {
  if (Number(numeroCuotas.value) > maximo) numeroCuotas.value = maximo
})

function admiteModalidad(producto, modo) {
  return modo === 'CUOTAS' ? producto.permite_cuotas : producto.permite_pago_unico
}

function nombreModalidad(modo) {
  return modo === 'CUOTAS' ? 'cuotas' : 'fin de mes'
}

function cambiarModalidad(nueva) {
  if (nueva === modalidad.value) {
    cambioPendiente.value = null
    return
  }
  const incompatibles = carrito.value.filter((l) => !admiteModalidad(l.producto, nueva))
  if (incompatibles.length) {
    cambioPendiente.value = nueva
    return
  }
  modalidad.value = nueva
  cambioPendiente.value = null
}

function completarCambio(vaciar = false) {
  if (!cambioPendiente.value) return
  if (!vaciar && bloqueantesCambio.value.length) return
  if (vaciar) carrito.value = []
  modalidad.value = cambioPendiente.value
  cambioPendiente.value = null
}

function agregar(p) {
  if (!admiteModalidad(p, modalidad.value) || sinCreditoDisponible.value) return
  const linea = carrito.value.find((l) => l.producto.id === p.id)
  if (linea) linea.cantidad = String(Number(linea.cantidad) + 1)
  else carrito.value.push({ producto: p, cantidad: '1' })
}

function pedido() {
  return {
    cliente_id: clienteId.value,
    items: carrito.value.map((l) => ({ producto_id: l.producto.id, cantidad: l.cantidad })),
    modalidad: modalidad.value,
    numero_cuotas: modalidad.value === 'CUOTAS' ? Number(numeroCuotas.value) : null,
    tipo_cambio: otraMoneda.value && tipoCambio.value ? tipoCambio.value : null,
  }
}

// Vista previa calculada por el backend cada vez que cambia algo.
let temporizador
let versionPrevia = 0
watch([clienteId, carrito, modalidad, numeroCuotas, tipoCambio], () => {
  const version = ++versionPrevia
  clearTimeout(temporizador)
  previa.value = null
  errorPrevia.value = ''
  if (!clienteId.value || !carrito.value.length) return
  temporizador = setTimeout(async () => {
    try {
      const resultado = await vendedor.previsualizarVenta(pedido())
      if (version === versionPrevia) previa.value = resultado
    } catch (e) {
      if (version === versionPrevia) errorPrevia.value = e.message
    }
  }, 250)
}, { deep: true })

async function confirmar() {
  guardando.value = true
  error.value = ''
  try {
    const venta = await vendedor.registrarVenta(pedido())
    router.push({ path: `/vendedor/clientes/${venta.cliente_id}`, query: { venta: venta.numero } })
  } catch (e) {
    error.value = e.message
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <div class="pagina">
    <h1>Nueva venta al crédito</h1>
    <p v-if="error" class="aviso">{{ error }}</p>

    <div class="columnas">
      <div class="izquierda">
        <section class="panel">
          <label class="campo">
            <span>Cliente <Ayuda texto="Solo clientes activos. Las condiciones (tasa, corte y pago) son las del cliente." /></span>
            <select v-model="clienteId">
              <option :value="null" disabled>Elegir cliente…</option>
              <option v-for="c in clientes" :key="c.id" :value="c.id">{{ c.nombre }} · {{ c.numero_documento }}</option>
            </select>
          </label>
          <div v-if="cliente" class="resumen-cliente">
            <span>Disponible: <strong>{{ dinero(cliente.linea.disponible, cliente.moneda) }}</strong></span>
            <Semaforo :score="cliente.score" detalle />
            <span v-if="cliente.estados_vencidos" class="etiqueta error">{{ cliente.estados_vencidos }} estado(s) vencido(s)</span>
          </div>
          <p v-if="cliente && Number(excesoLinea) > 0" class="aviso alerta-linea">La deuda supera el límite actual en <strong>{{ dinero(excesoLinea, cliente.moneda) }}</strong>. No se pueden agregar nuevas ventas hasta que pague o se aumente el límite.</p>
          <p v-else-if="sinCreditoDisponible" class="aviso alerta-linea">El cliente no tiene crédito disponible. Debe realizar un pago o recibir un límite mayor antes de una nueva venta.</p>
        </section>

        <section class="panel">
          <h2>Modalidad de toda la venta</h2>
          <p class="suave descripcion-modalidad">Elige primero cómo pagará el cliente. El catálogo mostrará únicamente productos compatibles.</p>
          <div class="selector-modalidad" role="group" aria-label="Modalidad de pago de toda la venta">
            <button
              type="button"
              class="modalidad-boton"
              :class="{ activa: modalidad === 'FIN_DE_MES' }"
              :aria-pressed="modalidad === 'FIN_DE_MES'"
              @click="cambiarModalidad('FIN_DE_MES')"
            >
              <strong>Fin de mes</strong>
              <span>Un solo pago en la fecha del ciclo</span>
            </button>
            <button
              type="button"
              class="modalidad-boton"
              :class="{ activa: modalidad === 'CUOTAS' }"
              :aria-pressed="modalidad === 'CUOTAS'"
              @click="cambiarModalidad('CUOTAS')"
            >
              <strong>Cuotas</strong>
              <span>Pagos mensuales con método francés</span>
            </button>
          </div>
          <div v-if="cambioPendiente" class="aviso cambio-modalidad" role="alert">
            <p v-if="bloqueantesCambio.length">
              No se cambió la modalidad. {{ bloqueantesCambio.map((l) => l.producto.nombre).join(', ') }}
              {{ bloqueantesCambio.length === 1 ? 'no acepta' : 'no aceptan' }} {{ nombreModalidad(cambioPendiente) }}.
            </p>
            <p v-else>Los productos restantes sí aceptan {{ nombreModalidad(cambioPendiente) }}. Confirma el cambio de modalidad.</p>
            <div class="acciones-cambio">
              <button type="button" @click="cambioPendiente = null">Conservar carrito</button>
              <button v-if="bloqueantesCambio.length" type="button" class="primario" @click="completarCambio(true)">Vaciar carrito y cambiar</button>
              <button v-else type="button" class="primario" @click="completarCambio()">Cambiar modalidad</button>
            </div>
          </div>
        </section>

        <section class="panel">
          <div class="entre">
            <div>
              <h2>Catálogo para {{ nombreModalidad(modalidad) }}</h2>
              <p class="suave chico">{{ catalogoModalidad.length }} producto(s) compatible(s)</p>
            </div>
            <input
              v-model="buscar"
              class="buscar"
              :aria-label="`Buscar productos para ${nombreModalidad(modalidad)}`"
              :placeholder="`Buscar para ${nombreModalidad(modalidad)}`"
            />
          </div>
          <div class="catalogo">
            <button v-for="p in catalogoModalidad" :key="p.id" class="producto" type="button" :disabled="sinCreditoDisponible" @click="agregar(p)">
              <img :src="p.imagen_url || '/productos/arroz.svg'" :alt="p.nombre" />
              <span class="nombre">{{ p.nombre }}</span>
              <span class="suave chico">{{ p.marca }} · {{ p.unidad_medida }}</span>
              <span class="precio">{{ dinero(p.precio_lista, p.moneda) }}</span>
              <span class="chico suave">contado {{ dinero(p.precio_contado, p.moneda) }}</span>
              <span class="modos">
                <span v-if="p.permite_pago_unico" class="etiqueta neutra">Acepta fin de mes</span>
                <span v-if="p.permite_cuotas" class="etiqueta info">Acepta cuotas</span>
              </span>
            </button>
          </div>
          <p v-if="!catalogoModalidad.length" class="suave catalogo-vacio">No hay productos que coincidan con la búsqueda y esta modalidad.</p>
        </section>
      </div>

      <div class="derecha">
        <section class="panel">
          <div class="entre encabezado-pedido">
            <h2>Pedido</h2>
            <span class="etiqueta" :class="modalidad === 'CUOTAS' ? 'info' : 'neutra'">{{ nombreModalidad(modalidad) }}</span>
          </div>
          <p class="suave chico resumen-modalidad">Esta modalidad se aplicará a todos los productos del pedido.</p>
          <p v-if="!carrito.length" class="suave">Elige productos del catálogo.</p>
          <table v-else>
            <thead><tr><th>Producto</th><th>Cant.</th><th class="num">Precio lista</th><th></th></tr></thead>
            <tbody>
              <tr v-for="(l, i) in carrito" :key="l.producto.id">
                <td>
                  {{ l.producto.nombre }}
                  <div class="modos modos-carrito">
                    <span v-if="l.producto.permite_pago_unico" class="etiqueta neutra">Fin de mes</span>
                    <span v-if="l.producto.permite_cuotas" class="etiqueta info">Cuotas</span>
                  </div>
                </td>
                <td class="cantidad"><input v-model="l.cantidad" inputmode="decimal" /></td>
                <td class="num">{{ dinero(l.producto.precio_lista, l.producto.moneda) }}</td>
                <td><button class="icono" title="Quitar" @click="carrito.splice(i, 1)">×</button></td>
              </tr>
            </tbody>
          </table>

          <div class="grilla opciones-venta">
            <label v-if="modalidad === 'CUOTAS'" class="campo">
              <span>N.° de cuotas <Ayuda :texto="`Máximo del cliente: ${cliente?.max_meses ?? '—'}`" /></span>
              <input v-model.number="numeroCuotas" type="number" min="1" :max="maximoCuotas" step="1" />
            </label>
            <label v-if="otraMoneda" class="campo">
              <span>Tipo de cambio <Ayuda :texto="ayudaTC" /></span>
              <input v-model="tipoCambio" inputmode="decimal" placeholder="3.520" :readonly="Boolean(sugerenciaTC)" />
              <small v-if="sugerenciaTC" class="sugerencia-tc">Oficial SUNAT · {{ sugerenciaTC.tipo }}</small>
            </label>
          </div>
        </section>

        <p v-if="errorPrevia" class="aviso">{{ errorPrevia }}</p>
        <template v-if="previa">
          <VentaDetalle :venta="{ ...previa, cliente: null, estado: 'VIGENTE' }" />
          <button class="primario grande" :disabled="guardando || Boolean(cambioPendiente)" @click="confirmar">
            {{ guardando ? 'Registrando…' : `Confirmar venta · ${dinero(previa.modalidad === 'CUOTAS' ? previa.cuotas[0].cuota : previa.total, previa.moneda)}${previa.modalidad === 'CUOTAS' ? ` × ${previa.numero_cuotas} cuotas` : ''}` }}
          </button>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.pagina { display: flex; flex-direction: column; gap: 14px; }
h1 { font-size: 22px; }
.opciones-venta { grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); }
.sugerencia-tc { color: #667085; font-size: 12px; }
.columnas { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 16px; align-items: start; }
.izquierda, .derecha { display: flex; flex-direction: column; gap: 14px; }
.resumen-cliente { display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }
.alerta-linea { margin-top: 12px; color: #9f304b; border: 1px solid var(--error-borde); background: var(--error-suave); font-size: 11px; line-height: 1.45; }
.descripcion-modalidad { margin-top: 5px; }
.selector-modalidad { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-top: 12px; }
.modalidad-boton { display: flex; flex-direction: column; align-items: flex-start; gap: 3px; padding: 12px; text-align: left; }
.modalidad-boton strong { font-size: 14px; }
.modalidad-boton span { color: var(--suave); font-size: 12px; font-weight: 500; }
.modalidad-boton.activa { border-color: var(--marca); background: var(--marca-suave); box-shadow: 0 0 0 1px var(--marca); }
.modalidad-boton.activa strong { color: var(--marca-fuerte); }
.cambio-modalidad { display: flex; flex-direction: column; gap: 9px; margin-top: 12px; }
.acciones-cambio { display: flex; gap: 8px; flex-wrap: wrap; }
.buscar { max-width: 220px; }
.catalogo { display: grid; gap: 10px; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); }
.catalogo-vacio { margin-top: 12px; }
.producto { display: flex; flex-direction: column; align-items: flex-start; gap: 2px; text-align: left; padding: 10px; }
.producto:disabled { cursor: not-allowed; filter: grayscale(.2); }
.producto img { width: 56px; height: 56px; border-radius: 8px; margin-bottom: 4px; }
.nombre { font-weight: 600; }
.precio { font-weight: 650; font-variant-numeric: tabular-nums; margin-top: 4px; }
.modos { display: flex; gap: 4px; margin-top: 4px; flex-wrap: wrap; }
.modos-carrito { margin-top: 3px; }
.encabezado-pedido { align-items: center; }
.resumen-modalidad { margin: 4px 0 12px; }
.cantidad input { width: 70px; }
.grande { padding: 12px; font-size: 15px; }
@media (max-width: 1000px) { .columnas { grid-template-columns: 1fr; } }
@media (max-width: 560px) { .selector-modalidad { grid-template-columns: 1fr; } }
</style>
