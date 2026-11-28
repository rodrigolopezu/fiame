<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  AlertCircle, Ban, CalendarClock, CheckCircle2, ChevronDown, ChevronUp,
  PackageCheck, Plus, Search, ShoppingBag, WalletCards, X,
} from 'lucide-vue-next'
import { vendedor } from '../../api'
import VentaDetalle from '../../components/VentaDetalle.vue'
import { dinero, fecha } from '../../formato'
import { diaYFecha } from '../../lenguaje'

const ventas = ref([])
const filtro = ref('TODAS')
const modalidad = ref('TODAS')
const busqueda = ref('')
const abierta = ref(null)
const error = ref('')
const cargando = ref(true)
const ventaAnular = ref(null)
const anulando = ref(false)
const errorAnulacion = ref('')

const FILTROS = [
  ['TODAS', 'Todas'],
  ['VIGENTE', 'Por pagar'],
  ['PAGADA', 'Pagadas'],
  ['ANULADA', 'Anuladas'],
]

async function cargar() {
  cargando.value = true
  error.value = ''
  try { ventas.value = await vendedor.ventas() } catch (e) { error.value = e.message }
  finally { cargando.value = false }
}
onMounted(cargar)

const conteos = computed(() => Object.fromEntries(
  FILTROS.map(([estado]) => [estado, estado === 'TODAS' ? ventas.value.length : ventas.value.filter((v) => v.estado === estado).length]),
))

function normalizar(texto) {
  return String(texto || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
}

const filtradas = computed(() => {
  const texto = normalizar(busqueda.value.trim())
  return ventas.value.filter((v) => {
    const coincideEstado = filtro.value === 'TODAS' || v.estado === filtro.value
    const coincideModalidad = modalidad.value === 'TODAS' || v.modalidad === modalidad.value
    const contenido = normalizar([v.numero, v.cliente, ...v.items.map((i) => i.descripcion)].join(' '))
    return coincideEstado && coincideModalidad && (!texto || contenido.includes(texto))
  })
})

function totalPorMoneda(lista) {
  const totales = lista.reduce((acumulado, venta) => {
    acumulado[venta.moneda] = (acumulado[venta.moneda] || 0) + Number(venta.capital)
    return acumulado
  }, {})
  const textos = Object.entries(totales).map(([monedaVenta, total]) => dinero(total.toFixed(2), monedaVenta))
  return textos.length ? textos.join(' · ') : 'Sin capital registrado'
}

const vigentes = computed(() => ventas.value.filter((v) => v.estado === 'VIGENTE'))
const pagadas = computed(() => ventas.value.filter((v) => v.estado === 'PAGADA'))
const anuladas = computed(() => ventas.value.filter((v) => v.estado === 'ANULADA'))
const capitalVigente = computed(() => totalPorMoneda(vigentes.value))
const capitalPagado = computed(() => totalPorMoneda(pagadas.value))

function resumenProductos(venta) {
  const nombres = venta.items.slice(0, 2).map((i) => i.descripcion)
  return `${nombres.join(', ')}${venta.items.length > 2 ? ` y ${venta.items.length - 2} más` : ''}`
}

function unidades(venta) {
  return venta.items.reduce((total, item) => total + Number(item.cantidad), 0)
}

function vencimiento(venta) {
  return venta.modalidad === 'CUOTAS' ? venta.cuotas[0]?.fecha_vencimiento : venta.fecha_pago
}

function textoEstado(estado) {
  return { VIGENTE: 'Por pagar', PAGADA: 'Pagada', ANULADA: 'Anulada' }[estado] || estado
}

function alternarDetalle(numero) {
  abierta.value = abierta.value === numero ? null : numero
}

function limpiarFiltros() {
  filtro.value = 'TODAS'
  modalidad.value = 'TODAS'
  busqueda.value = ''
}

function solicitarAnulacion(venta) {
  ventaAnular.value = venta
  errorAnulacion.value = ''
}

function cerrarAnulacion() {
  if (anulando.value) return
  ventaAnular.value = null
  errorAnulacion.value = ''
}

async function confirmarAnulacion() {
  if (!ventaAnular.value || anulando.value) return
  anulando.value = true
  errorAnulacion.value = ''
  const numero = ventaAnular.value.numero
  try {
    await vendedor.anularVenta(numero)
    ventaAnular.value = null
    if (abierta.value === numero) abierta.value = null
    await cargar()
  } catch (e) { errorAnulacion.value = e.message }
  finally { anulando.value = false }
}
</script>

<template>
  <main class="pagina-ventas">
    <header class="cabecera-pagina">
      <div class="titulo-pagina">
        <span class="icono-titulo"><ShoppingBag :size="25" aria-hidden="true" /></span>
        <div>
          <p class="sobretitulo">Gestión comercial</p>
          <h1>Ventas</h1>
          <p>Consulta las compras al crédito, sus condiciones y el estado de cada pago.</p>
        </div>
      </div>
      <RouterLink class="nueva-venta" to="/vendedor/ventas/nueva"><Plus :size="19" aria-hidden="true" />Nueva venta</RouterLink>
    </header>

    <section class="resumen-ventas" aria-label="Resumen de ventas">
      <article class="resumen-card total"><span class="resumen-icono"><ShoppingBag :size="21" /></span><span><small>Ventas registradas</small><strong>{{ ventas.length }}</strong><em>Historial completo</em></span></article>
      <article class="resumen-card vigentes"><span class="resumen-icono"><CalendarClock :size="21" /></span><span><small>Ventas por pagar</small><strong>{{ vigentes.length }}</strong><em>{{ capitalVigente }} de capital</em></span></article>
      <article class="resumen-card pagadas"><span class="resumen-icono"><CheckCircle2 :size="21" /></span><span><small>Ventas pagadas</small><strong>{{ pagadas.length }}</strong><em>{{ capitalPagado }} recuperado</em></span></article>
      <article class="resumen-card anuladas"><span class="resumen-icono"><Ban :size="21" /></span><span><small>Ventas anuladas</small><strong>{{ anuladas.length }}</strong><em>No afectan la deuda</em></span></article>
    </section>

    <section class="panel-filtros" aria-label="Filtros de ventas">
      <div class="busqueda-venta"><Search :size="19" aria-hidden="true" /><input v-model="busqueda" type="search" placeholder="Buscar por cliente, producto o número de venta" aria-label="Buscar ventas" /><button v-if="busqueda" type="button" aria-label="Limpiar búsqueda" @click="busqueda = ''"><X :size="17" /></button></div>
      <label class="filtro-modalidad"><span>Modalidad</span><select v-model="modalidad"><option value="TODAS">Todas las modalidades</option><option value="FIN_DE_MES">Pago único</option><option value="CUOTAS">En cuotas</option></select></label>
      <nav class="filtros-estado" aria-label="Filtrar ventas por estado">
        <button v-for="[valor, nombre] in FILTROS" :key="valor" type="button" :class="{ activo: filtro === valor }" @click="filtro = valor">{{ nombre }} <span>{{ conteos[valor] }}</span></button>
      </nav>
    </section>

    <div v-if="error" class="mensaje-error" role="alert"><AlertCircle :size="19" /><span><strong>No pudimos cargar las ventas</strong>{{ error }}</span><button type="button" @click="cargar">Reintentar</button></div>

    <section class="panel-listado">
      <header class="encabezado-listado"><div><PackageCheck :size="20" /><span><strong>Historial de ventas</strong><small>{{ filtradas.length }} {{ filtradas.length === 1 ? 'resultado' : 'resultados' }}</small></span></div><small>Selecciona una venta para consultar todo su detalle</small></header>

      <div v-if="cargando" class="estado-listado cargando"><span class="cargador"></span><strong>Cargando ventas…</strong><small>Estamos preparando el historial de la tienda.</small></div>
      <div v-else-if="!filtradas.length" class="estado-listado vacio">
        <span class="vacio-icono"><Search :size="25" /></span>
        <strong>{{ ventas.length ? 'No encontramos ventas con esos filtros' : 'Aún no hay ventas registradas' }}</strong>
        <small>{{ ventas.length ? 'Prueba con otro cliente, producto, estado o modalidad.' : 'Registra la primera venta para comenzar el historial.' }}</small>
        <button v-if="ventas.length" type="button" @click="limpiarFiltros">Limpiar filtros</button>
        <RouterLink v-else class="accion-vacia" to="/vendedor/ventas/nueva">Registrar primera venta</RouterLink>
      </div>

      <div v-else class="tabla-scroll tabla-ventas">
        <table>
          <thead><tr><th>Venta</th><th>Cliente</th><th>Productos</th><th>Forma de pago</th><th class="num">Capital</th><th>Estado</th><th><span class="solo-lector">Acciones</span></th></tr></thead>
          <tbody>
            <template v-for="v in filtradas" :key="v.numero">
              <tr class="fila-venta" :class="{ abierta: abierta === v.numero, anulada: v.estado === 'ANULADA' }" tabindex="0" :aria-expanded="abierta === v.numero" @click="alternarDetalle(v.numero)" @keydown.enter.prevent="alternarDetalle(v.numero)" @keydown.space.prevent="alternarDetalle(v.numero)">
                <td class="celda-venta"><span class="numero-venta">#{{ v.numero }}</span><small>{{ fecha(v.fecha) }}</small></td>
                <td class="celda-cliente"><RouterLink :to="`/vendedor/clientes/${v.cliente_id}`" @click.stop>{{ v.cliente }}</RouterLink><small>Ver perfil del cliente</small></td>
                <td class="celda-productos"><strong>{{ resumenProductos(v) }}</strong><small>{{ unidades(v) }} {{ unidades(v) === 1 ? 'unidad' : 'unidades' }} en {{ v.items.length }} {{ v.items.length === 1 ? 'producto' : 'productos' }}</small></td>
                <td class="celda-plan"><span class="icono-plan"><WalletCards :size="17" /></span><span><strong>{{ v.modalidad === 'CUOTAS' ? `${v.numero_cuotas} cuotas` : 'Pago único' }}</strong><small>{{ v.modalidad === 'CUOTAS' ? 'Primera cuota' : 'Paga hasta' }}: {{ diaYFecha(vencimiento(v)) }}</small></span></td>
                <td class="num celda-capital"><strong>{{ dinero(v.capital, v.moneda) }}</strong><small>Capital utilizado</small></td>
                <td><span class="estado-venta" :class="v.estado.toLowerCase()"><CheckCircle2 v-if="v.estado === 'PAGADA'" :size="15" /><Ban v-else-if="v.estado === 'ANULADA'" :size="15" /><CalendarClock v-else :size="15" />{{ textoEstado(v.estado) }}</span></td>
                <td class="celda-expandir"><button type="button" :aria-label="`${abierta === v.numero ? 'Ocultar' : 'Mostrar'} detalle de la venta ${v.numero}`" @click.stop="alternarDetalle(v.numero)"><ChevronUp v-if="abierta === v.numero" :size="19" /><ChevronDown v-else :size="19" /></button></td>
              </tr>
              <tr v-if="abierta === v.numero" class="fila-detalle"><td colspan="7"><VentaDetalle :venta="{ ...v, cliente: null }"><template #acciones><button v-if="v.estado === 'VIGENTE'" class="accion-anular" type="button" @click="solicitarAnulacion(v)"><Ban :size="14" />Anular venta</button></template></VentaDetalle></td></tr>
            </template>
          </tbody>
        </table>
      </div>
    </section>

    <Teleport to="body">
      <div v-if="ventaAnular" class="modal-fondo" @mousedown.self="cerrarAnulacion">
        <section class="modal-anulacion" role="alertdialog" aria-modal="true" aria-labelledby="titulo-anulacion" aria-describedby="texto-anulacion" tabindex="-1" @keydown.esc="cerrarAnulacion">
          <header><span class="modal-alerta"><AlertCircle :size="24" /></span><span><small>Acción delicada</small><h2 id="titulo-anulacion">¿Anular la venta #{{ ventaAnular.numero }}?</h2></span><button type="button" aria-label="Cerrar" :disabled="anulando" @click="cerrarAnulacion"><X :size="20" /></button></header>
          <div class="modal-contenido"><p id="texto-anulacion">La venta dejará de formar parte de la deuda de <strong>{{ ventaAnular.cliente }}</strong>. Solo puede anularse mientras todavía no esté incluida en un estado de cuenta.</p><div class="venta-a-anular"><span><small>Productos</small><strong>{{ resumenProductos(ventaAnular) }}</strong></span><span><small>Capital</small><strong>{{ dinero(ventaAnular.capital, ventaAnular.moneda) }}</strong></span></div><div v-if="errorAnulacion" class="mensaje-error compacto" role="alert"><AlertCircle :size="18" /><span>{{ errorAnulacion }}</span></div></div>
          <footer><button type="button" :disabled="anulando" @click="cerrarAnulacion">Conservar venta</button><button class="boton-anular" type="button" :disabled="anulando" @click="confirmarAnulacion">{{ anulando ? 'Anulando…' : 'Sí, anular venta' }}</button></footer>
        </section>
      </div>
    </Teleport>
  </main>
</template>

<style scoped>
/* Vista de gestión de ventas: la composición se mantiene encapsulada en esta pantalla. */
.pagina-ventas { display: flex; flex-direction: column; gap: 18px; width: 100%; max-width: 1500px; margin: 0 auto; padding-bottom: 30px; }
.cabecera-pagina { display: flex; align-items: center; justify-content: space-between; gap: 24px; }
.titulo-pagina { display: flex; align-items: center; gap: 14px; }
.icono-titulo { display: grid; place-items: center; flex: 0 0 52px; height: 52px; border-radius: 15px; color: var(--marca); background: var(--marca-suave); }
.sobretitulo { color: #667085; font-size: 13px; font-weight: 800; letter-spacing: .09em; text-transform: uppercase; }
.titulo-pagina h1 { margin-top: 2px; color: #172033; font-size: 28px; }
.titulo-pagina > div > p:last-child { margin-top: 4px; color: #64748b; font-size: 15px; }
.nueva-venta, .accion-vacia { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 44px; padding: 10px 17px; border-radius: 11px; color: #fff; background: var(--marca-degradado); box-shadow: 0 6px 18px rgb(91 61 245 / .24); font-size: 14px; font-weight: 750; text-decoration: none; }
.resumen-ventas { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 13px; }
.resumen-card { display: flex; align-items: center; gap: 13px; min-width: 0; padding: 16px; border: 1px solid #e0e5ed; border-radius: 14px; background: #fff; box-shadow: 0 4px 16px rgb(30 41 59 / .04); }
.resumen-card > span:last-child { display: flex; flex-direction: column; min-width: 0; }
.resumen-icono { display: grid; place-items: center; flex: 0 0 42px; height: 42px; border-radius: 12px; color: var(--marca); background: var(--marca-suave); }
.resumen-card.vigentes .resumen-icono { color: #a15f00; background: #fff2d9; }
.resumen-card.pagadas .resumen-icono { color: #087a61; background: #e1f5ef; }
.resumen-card.anuladas .resumen-icono { color: #64748b; background: #eef1f5; }
.resumen-card small { color: #667085; font-size: 13px; font-weight: 700; }
.resumen-card strong { margin-top: 2px; color: #1d2939; font-size: 24px; line-height: 1.2; }
.resumen-card em { overflow: hidden; margin-top: 3px; color: #667085; font-size: 12px; font-style: normal; text-overflow: ellipsis; white-space: nowrap; }
.panel-filtros { display: grid; grid-template-columns: minmax(290px, 1fr) 240px auto; align-items: end; gap: 14px; padding: 15px; border: 1px solid #e0e5ed; border-radius: 14px; background: #fff; box-shadow: 0 4px 16px rgb(30 41 59 / .035); }
.busqueda-venta { position: relative; display: flex; align-items: center; }
.busqueda-venta > svg { position: absolute; left: 13px; color: #7b8799; pointer-events: none; }
.busqueda-venta input { min-height: 44px; padding-left: 42px; padding-right: 42px; border-color: #d8dee8; font-size: 14px; }
.busqueda-venta button { position: absolute; right: 6px; display: grid; place-items: center; width: 32px; height: 32px; padding: 0; border: 0; color: #667085; background: transparent; }
.filtro-modalidad { display: flex; flex-direction: column; gap: 5px; color: #526075; font-size: 13px; font-weight: 700; }
.filtro-modalidad select { min-height: 44px; border-color: #d8dee8; font-size: 14px; }
.filtros-estado { display: flex; gap: 5px; padding: 4px; border-radius: 11px; background: #f1f3f7; }
.filtros-estado button { display: inline-flex; align-items: center; gap: 6px; min-height: 36px; padding: 7px 10px; border: 0; color: #64748b; background: transparent; font-size: 13px; white-space: nowrap; box-shadow: none; }
.filtros-estado button span { display: grid; place-items: center; min-width: 22px; height: 22px; padding: 0 6px; border-radius: 999px; color: #667085; background: #fff; font-size: 11px; }
.filtros-estado button.activo { color: var(--marca-fuerte); background: #fff; box-shadow: 0 2px 8px rgb(30 41 59 / .08); }
.filtros-estado button.activo span { color: #fff; background: var(--marca); }
.mensaje-error { display: flex; align-items: center; gap: 10px; padding: 13px 15px; border: 1px solid #f2bdc8; border-radius: 12px; color: #b42343; background: #fff5f7; font-size: 14px; }
.mensaje-error > span { display: flex; flex: 1; flex-direction: column; }
.mensaje-error button { border-color: #efb8c4; color: #a8324c; background: #fff; }
.panel-listado { overflow: hidden; border: 1px solid #dfe4ec; border-radius: 15px; background: #fff; box-shadow: 0 6px 22px rgb(30 41 59 / .045); }
.encabezado-listado { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 15px 18px; border-bottom: 1px solid #e5e9ef; background: #fafbfc; }
.encabezado-listado > div { display: flex; align-items: center; gap: 10px; color: var(--marca); }
.encabezado-listado > div > span { display: flex; flex-direction: column; }
.encabezado-listado strong { color: #273248; font-size: 15px; }
.encabezado-listado small { margin-top: 2px; color: #667085; font-size: 12px; }
.estado-listado { display: flex; align-items: center; justify-content: center; flex-direction: column; min-height: 280px; padding: 30px; text-align: center; }
.estado-listado strong { margin-top: 12px; color: #273248; font-size: 17px; }
.estado-listado small { max-width: 480px; margin-top: 6px; color: #667085; font-size: 14px; line-height: 1.5; }
.estado-listado button, .accion-vacia { margin-top: 16px; }
.vacio-icono { display: grid; place-items: center; width: 54px; height: 54px; border-radius: 16px; color: var(--marca); background: var(--marca-suave); }
.cargador { width: 30px; height: 30px; border: 3px solid #ded8ff; border-top-color: var(--marca); border-radius: 50%; animation: girar .8s linear infinite; }
@keyframes girar { to { transform: rotate(360deg); } }
.tabla-ventas { width: 100%; }
.tabla-ventas table { min-width: 1050px; }
.tabla-ventas th { padding: 12px 14px; color: #667085; background: #fff; font-size: 12px; font-weight: 800; letter-spacing: .035em; text-transform: uppercase; }
.tabla-ventas td { padding: 14px; border-bottom-color: #e9edf2; vertical-align: middle; }
.fila-venta { cursor: pointer; outline: none; transition: background-color .15s; }
.fila-venta:hover, .fila-venta:focus-visible, .fila-venta.abierta { background: #faf9ff; }
.fila-venta:focus-visible { box-shadow: inset 3px 0 var(--marca); }
.fila-venta.anulada { opacity: .68; }
.celda-venta > span, .celda-venta > small, .celda-cliente > a, .celda-cliente > small, .celda-productos > strong, .celda-productos > small, .celda-capital > strong, .celda-capital > small { display: block; }
.numero-venta { color: #4935b2; font-size: 15px; font-weight: 800; }
.celda-venta small, .celda-cliente small, .celda-productos small, .celda-capital small { margin-top: 4px; color: #7a8699; font-size: 12px; }
.celda-cliente a { color: #273248; font-size: 14px; font-weight: 750; text-decoration: none; }
.celda-cliente a:hover { color: var(--marca); text-decoration: underline; }
.celda-productos { max-width: 330px; }
.celda-productos strong { overflow: hidden; color: #344054; font-size: 14px; font-weight: 650; text-overflow: ellipsis; white-space: nowrap; }
.celda-plan { display: flex; align-items: center; gap: 9px; min-width: 205px; }
.icono-plan { display: grid; place-items: center; flex: 0 0 34px; height: 34px; border-radius: 10px; color: #9a6511; background: #fff2db; }
.celda-plan > span:last-child { display: flex; flex-direction: column; }
.celda-plan strong { color: #344054; font-size: 14px; }
.celda-plan small { margin-top: 3px; color: #667085; font-size: 12px; text-transform: capitalize; }
.celda-capital strong { color: #172033; font-size: 16px; }
.estado-venta { display: inline-flex; align-items: center; gap: 6px; padding: 6px 10px; border-radius: 999px; font-size: 12px; font-weight: 800; white-space: nowrap; }
.estado-venta.vigente { color: #9a5b00; background: #fff1d6; }
.estado-venta.pagada { color: #087a61; background: #dff5ed; }
.estado-venta.anulada { color: #64748b; background: #eef1f5; }
.celda-expandir { width: 54px; text-align: right; }
.celda-expandir button { display: grid; place-items: center; width: 36px; height: 36px; padding: 0; border-color: #dce1e9; color: #5f6b7c; background: #fff; }
.fila-detalle > td { padding: 16px 18px 20px; background: #f6f7fb; }
.fila-detalle :deep(.venta-simple) { box-shadow: 0 8px 28px rgb(30 41 59 / .07); }
.accion-anular { display: inline-flex; align-items: center; gap: 5px; padding: 6px 9px; border: 1px solid #efc1cb; border-radius: 8px; color: #b42343; background: #fff; font-size: 12px; }
.solo-lector { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
.modal-fondo { position: fixed; z-index: 1000; inset: 0; display: grid; place-items: center; padding: 20px; background: rgb(15 23 42 / .58); backdrop-filter: blur(3px); }
.modal-anulacion { width: min(560px, 100%); overflow: hidden; border: 1px solid #e2dce4; border-radius: 18px; outline: none; background: #fff; box-shadow: 0 28px 80px rgb(15 23 42 / .28); }
.modal-anulacion > header { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 12px; padding: 19px 21px; border-bottom: 1px solid #eee2e5; background: #fff8fa; }
.modal-alerta { display: grid; place-items: center; width: 46px; height: 46px; border-radius: 13px; color: #c63252; background: #ffe7ed; }
.modal-anulacion header > span:nth-child(2) { display: flex; flex-direction: column; }
.modal-anulacion header small { color: #a8324c; font-size: 12px; font-weight: 800; letter-spacing: .07em; text-transform: uppercase; }
.modal-anulacion h2 { margin-top: 3px; color: #2d1d24; font-size: 21px; }
.modal-anulacion header > button { display: grid; place-items: center; width: 38px; height: 38px; padding: 0; border-color: #ead9dd; color: #667085; background: #fff; }
.modal-contenido { display: flex; flex-direction: column; gap: 15px; padding: 20px 21px; }
.modal-contenido > p { color: #475467; font-size: 15px; line-height: 1.55; }
.modal-contenido > p strong { color: #273248; }
.venta-a-anular { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 18px; padding: 14px 15px; border: 1px solid #e4e7ec; border-radius: 11px; background: #f9fafb; }
.venta-a-anular span { display: flex; flex-direction: column; min-width: 0; }
.venta-a-anular small { color: #667085; font-size: 12px; }
.venta-a-anular strong { overflow: hidden; margin-top: 3px; color: #273248; font-size: 14px; text-overflow: ellipsis; white-space: nowrap; }
.mensaje-error.compacto { padding: 10px 12px; }
.modal-anulacion > footer { display: flex; justify-content: flex-end; gap: 10px; padding: 15px 21px; border-top: 1px solid #e8ebef; background: #fafbfc; }
.modal-anulacion footer button { min-height: 43px; padding: 9px 15px; font-size: 14px; }
.modal-anulacion .boton-anular { border-color: #c63252; color: #fff; background: #c63252; }
@media (max-width: 1120px) {
  .resumen-ventas { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .panel-filtros { grid-template-columns: minmax(260px, 1fr) 220px; }
  .filtros-estado { grid-column: 1 / -1; width: fit-content; }
}
@media (max-width: 700px) {
  .cabecera-pagina { align-items: flex-start; flex-direction: column; }
  .nueva-venta { width: 100%; }
  .resumen-ventas { grid-template-columns: 1fr; }
  .panel-filtros { grid-template-columns: 1fr; }
  .filtros-estado { grid-column: auto; width: 100%; overflow-x: auto; }
  .encabezado-listado { align-items: flex-start; flex-direction: column; }
  .encabezado-listado > small { display: none; }
  .modal-fondo { padding: 0; place-items: end center; }
  .modal-anulacion { border-radius: 18px 18px 0 0; }
  .modal-anulacion > footer { flex-direction: column-reverse; }
  .modal-anulacion footer button { width: 100%; }
}
</style>
