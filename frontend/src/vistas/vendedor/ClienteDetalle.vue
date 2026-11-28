<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  Archive, ArrowLeft, CalendarClock, CalendarDays, CircleDollarSign, CreditCard,
  ExternalLink, FileText, History, IdCard, KeyRound, MessageCircle, Pencil, Phone, ReceiptText,
  ShieldCheck, ShoppingBag, ShoppingCart, UserCheck, WalletCards,
} from 'lucide-vue-next'
import { vendedor } from '../../api'
import Ayuda from '../../components/Ayuda.vue'
import EstadoCuentaDetalle from '../../components/EstadoCuentaDetalle.vue'
import PagoDetalle from '../../components/PagoDetalle.vue'
import Semaforo from '../../components/Semaforo.vue'
import Termino from '../../components/Termino.vue'
import VentaDetalle from '../../components/VentaDetalle.vue'
import { dinero, fecha, tasa } from '../../formato'
import { tasaSimple } from '../../lenguaje'
import { vista as modoVista } from '../../vista'

const props = defineProps({ id: { type: String, required: true } })
const c = ref(null)
const vista = ref('estados')
const error = ref('')
const aviso = ref('')
const codigo = ref(null)
const ocultarVacios = ref(true)
const vistaInicializada = ref(false)

async function cargar() {
  try {
    const cliente = await vendedor.cliente(props.id)
    c.value = cliente
    if (!vistaInicializada.value) {
      const tieneEstadosConMovimientos = cliente.estados_cuenta.some((ec) => ec.lineas.length)
      if (!tieneEstadosConMovimientos && cliente.ventas.length) vista.value = 'ventas'
      vistaInicializada.value = true
    }
  } catch (e) { error.value = e.message }
}
onMounted(cargar)

const estados = computed(() => c.value.estados_cuenta.filter((ec) => !ocultarVacios.value || ec.lineas.length))
const ultimoPagoValido = computed(() => c.value.pagos.find((p) => p.estado === 'VALIDO')?.numero)
const pendientes = computed(() => c.value.estados_cuenta.filter((ec) => ec.estado !== 'PAGADO').length)
const iniciales = computed(() => {
  const partes = c.value?.nombre?.trim().split(/\s+/) || []
  return `${partes[0]?.[0] || ''}${partes.at(-1)?.[0] || ''}`.toUpperCase()
})
const telefonoMostrado = computed(() => {
  const telefono = c.value?.telefono || ''
  return /^9[0-9]{8}$/.test(telefono)
    ? `+51 ${telefono.slice(0, 3)} ${telefono.slice(3, 6)} ${telefono.slice(6)}`
    : (telefono || 'Sin teléfono')
})
const porcentajeLinea = computed(() => {
  const limite = Number(c.value?.linea?.limite || 0)
  return limite ? Math.min(100, Math.max(0, (Number(c.value.linea.usado) / limite) * 100)) : 0
})
const excesoLinea = computed(() => Math.max(
  0, Number(c.value?.linea?.usado || 0) - Number(c.value?.linea?.limite || 0),
).toFixed(2))
const lineaExcedida = computed(() => Number(excesoLinea.value) > 0)

async function accion(fn, exito) {
  error.value = ''
  aviso.value = ''
  try {
    await fn()
    aviso.value = exito
    await cargar()
  } catch (e) {
    error.value = e.message
  }
}

async function generarCodigo() {
  if (c.value.tiene_codigo && !confirm('Se generará un código nuevo y el anterior dejará de funcionar. ¿Continuar?')) return
  error.value = ''
  try {
    codigo.value = (await vendedor.generarCodigo(props.id)).codigo
    await cargar()
  } catch (e) { error.value = e.message }
}

const enlaceWhatsApp = computed(() => {
  if (!codigo.value || !c.value.telefono) return null
  const texto = `Hola ${c.value.nombres}, puedes consultar tu estado de cuenta en ${location.origin}/portal con el código ${codigo.value}.`
  const numero = c.value.telefono.startsWith('+') ? c.value.telefono.slice(1) : `51${c.value.telefono}`
  return `https://wa.me/${numero}?text=${encodeURIComponent(texto)}`
})

function anularVenta(v) {
  if (confirm(`¿Anular la venta ${v.numero}? Solo es posible si aún no entró en un estado de cuenta.`)) {
    accion(() => vendedor.anularVenta(v.numero), `Venta ${v.numero} anulada.`)
  }
}

function darDeBaja() {
  if (confirm('¿Dar de baja al cliente? Solo es posible si no tiene deuda.')) {
    accion(() => vendedor.darDeBaja(c.value.id), 'Cliente dado de baja.')
  }
}

function anularPago(p) {
  const motivo = prompt(`Motivo de la anulación del pago ${p.numero}:`)
  if (motivo) accion(() => vendedor.anularPago(p.numero, motivo), `Pago ${p.numero} anulado.`)
}
</script>

<template>
  <div v-if="c" class="pagina-detalle">
    <RouterLink to="/vendedor/clientes" class="volver-clientes"><ArrowLeft :size="16" /> Volver a clientes</RouterLink>

    <header class="cabecera-cliente">
      <div class="identidad-cliente">
        <div class="avatar-cliente" aria-hidden="true">{{ iniciales }}</div>
        <div class="datos-cliente">
          <div class="nombre-estado">
            <h1>{{ c.nombre }}</h1>
            <span class="estado-cliente" :class="c.estado === 'ACTIVO' ? 'activo' : 'baja'">
              {{ c.estado === 'ACTIVO' ? 'Cliente activo' : 'Dado de baja' }}
            </span>
          </div>
          <div class="metadatos-cliente">
            <span><IdCard :size="15" />{{ c.tipo_documento }} {{ c.numero_documento }}</span>
            <span><Phone :size="15" />{{ telefonoMostrado }}</span>
            <span><CalendarDays :size="15" />Cliente desde {{ fecha(c.fecha_alta) }}</span>
          </div>
        </div>
      </div>
      <nav v-if="c.estado === 'ACTIVO'" class="acciones-cliente" aria-label="Acciones del cliente">
        <RouterLink v-if="!lineaExcedida" class="boton-accion primario" :to="`/vendedor/ventas/nueva?cliente=${c.id}`"><ShoppingCart :size="17" />Nueva venta</RouterLink>
        <button v-else type="button" class="boton-accion primario venta-bloqueada" disabled title="El cliente debe pagar o necesita un límite mayor"><ShoppingCart :size="17" />Sin crédito disponible</button>
        <RouterLink v-if="pendientes" class="boton-accion" :to="`/vendedor/pagos/nuevo?cliente=${c.id}`"><CreditCard :size="17" />Registrar pago</RouterLink>
        <RouterLink class="boton-accion" :to="`/vendedor/clientes/${c.id}/editar`"><Pencil :size="16" />Editar</RouterLink>
      </nav>
    </header>

    <p v-if="error" class="aviso" role="alert">{{ error }}</p>
    <p v-if="aviso" class="aviso info" role="status">{{ aviso }}</p>

    <section class="resumen-grid" aria-label="Resumen del cliente">
      <article class="resumen-card credito" :class="{ excedida: lineaExcedida }">
        <div class="resumen-encabezado"><span class="icono-resumen"><WalletCards :size="19" /></span><span>{{ lineaExcedida ? 'Límite de crédito excedido' : (modoVista.simple ? 'Le puedes fiar' : 'Crédito disponible') }}</span></div>
        <strong class="valor-resumen">{{ dinero(c.linea.disponible, c.moneda) }}</strong>
        <p v-if="lineaExcedida">Ya debe {{ dinero(c.linea.usado, c.moneda) }} y supera el límite actual en <strong>{{ dinero(excesoLinea, c.moneda) }}</strong>.</p>
        <p v-else>{{ modoVista.simple ? `Ya debe ${dinero(c.linea.usado, c.moneda)} de un máximo de ${dinero(c.linea.limite, c.moneda)}` : `Usado ${dinero(c.linea.usado, c.moneda)} de ${dinero(c.linea.limite, c.moneda)}` }}</p>
        <span v-if="lineaExcedida" class="aviso-linea">No se pueden registrar nuevas ventas hasta liberar o aumentar la línea.</span>
        <div class="barra-linea" :class="{ excedida: lineaExcedida }" aria-hidden="true"><span :style="{ width: `${porcentajeLinea}%` }" /></div>
      </article>

      <article class="resumen-card deuda" :class="{ vencida: c.estados_vencidos }">
        <div class="resumen-encabezado"><span class="icono-resumen"><CircleDollarSign :size="19" /></span><span>{{ c.estados_vencidos ? (modoVista.simple ? 'Debe hoy' : 'Deuda con mora') : (modoVista.simple ? 'Tiene por pagar' : 'Deuda pendiente') }}</span></div>
        <strong class="valor-resumen">{{ dinero(c.estados_vencidos ? c.deuda_al_dia : c.deuda_pendiente, c.moneda) }}</strong>
        <p>{{ c.proximo_vencimiento ? `Próximo vencimiento: ${fecha(c.proximo_vencimiento)}` : 'Sin vencimientos próximos' }}</p>
        <span v-if="c.estados_vencidos" class="indicador-vencido">{{ c.estados_vencidos }} vencido(s)</span>
      </article>

      <article class="resumen-card comportamiento">
        <div class="resumen-encabezado"><span class="icono-resumen"><ShieldCheck :size="19" /></span><span>{{ modoVista.simple ? 'Comportamiento de pago' : 'Score crediticio' }} <Ayuda texto="Privado de la tienda. Puntualidad (50), días de mora promedio (20), deuda vencida hoy (20) y uso de la línea (10)." /></span></div>
        <div class="score-grande"><Semaforo :score="c.score" detalle /></div>
        <p v-if="c.score.detalle.estados_exigibles">
          <template v-if="modoVista.simple">Pagó a tiempo {{ c.score.detalle.pagos_a_tiempo }} de {{ c.score.detalle.estados_exigibles }} veces</template>
          <template v-else>{{ c.score.detalle.pagos_a_tiempo }} de {{ c.score.detalle.estados_exigibles }} pagados a tiempo · mora promedio {{ c.score.detalle.dias_mora_promedio }} días</template>
        </p>
        <p v-else>Se calculará cuando tenga pagos registrados.</p>
      </article>

      <article class="resumen-card condiciones">
        <div class="resumen-encabezado"><span class="icono-resumen"><CalendarClock :size="19" /></span><span>Condiciones del crédito</span></div>
        <template v-if="modoVista.simple">
          <strong class="condicion-principal">{{ tasaSimple(c.tasa_compensatoria.tea) }} al año</strong>
          <p>Interés por el crédito · recargo por atraso {{ tasaSimple(c.tasa_moratoria.tea) }} al año</p>
        </template>
        <template v-else>
          <strong class="condicion-principal">{{ c.tasa_compensatoria.descripcion }}</strong>
          <p><Termino clave="tea">TEA</Termino> {{ tasa(c.tasa_compensatoria.tea) }} · <Termino clave="moratorio">mora</Termino> {{ c.tasa_moratoria.descripcion }}</p>
        </template>
        <div class="chips-condiciones"><span>Corte {{ c.dia_corte }}</span><span>Pago {{ c.dia_pago }}</span><span>Hasta {{ c.max_meses }} cuotas</span></div>
      </article>
    </section>

    <section v-if="c.estado === 'ACTIVO'" class="portal-cliente">
      <div class="portal-icono"><KeyRound :size="23" /></div>
      <div class="portal-contenido">
        <div class="portal-titulo"><h2>Consulta del cliente</h2><span class="estado-portal" :class="{ listo: c.tiene_codigo }">{{ c.tiene_codigo ? 'Código activo' : 'Sin código' }}</span></div>
        <p>{{ c.nombres }} no necesita usuario ni contraseña: ingresa al portal con un código privado para consultar estados de cuenta, compras y pagos.</p>
        <p v-if="c.tiene_codigo && !codigo" class="nota-codigo">El código actual no se vuelve a mostrar. Reemplázalo solamente si el cliente lo perdió.</p>
        <div v-if="codigo" class="codigo-generado">
          <span class="codigo-valor"><small>Código temporal visible</small><strong>{{ codigo }}</strong></span>
          <a v-if="enlaceWhatsApp" class="compartir-whatsapp" :href="enlaceWhatsApp" target="_blank" rel="noopener"><MessageCircle :size="17" />Compartir por WhatsApp</a>
          <span v-else class="sin-telefono">Agrega un teléfono para compartirlo por WhatsApp.</span>
        </div>
      </div>
      <div class="portal-acciones">
        <RouterLink class="abrir-portal" to="/portal" target="_blank" rel="noopener"><ExternalLink :size="16" />Abrir portal</RouterLink>
        <button class="boton-codigo" @click="generarCodigo"><KeyRound :size="16" />{{ c.tiene_codigo ? 'Reemplazar código' : 'Crear código' }}</button>
      </div>
    </section>

    <section class="actividad-cliente">
      <header class="actividad-cabecera">
        <div class="actividad-identidad">
          <span class="actividad-icono"><History :size="21" aria-hidden="true" /></span>
          <div><p class="sobretitulo">Historial</p><h2>Actividad del cliente</h2><p class="actividad-descripcion">Consulta lo facturado, las compras realizadas y los pagos registrados.</p></div>
        </div>
        <span class="actividad-total"><strong>{{ c.estados_cuenta.length + c.ventas.length + c.pagos.length }}</strong> movimientos registrados</span>
      </header>
      <div class="pestanas-detalle" role="tablist" aria-label="Actividad del cliente">
        <button type="button" role="tab" :aria-selected="vista === 'estados'" :class="{ activa: vista === 'estados' }" @click="vista = 'estados'"><FileText :size="17" />Estados de cuenta <span>{{ c.estados_cuenta.length }}</span></button>
        <button type="button" role="tab" :aria-selected="vista === 'ventas'" :class="{ activa: vista === 'ventas' }" @click="vista = 'ventas'"><ShoppingBag :size="17" />Ventas <span>{{ c.ventas.length }}</span></button>
        <button type="button" role="tab" :aria-selected="vista === 'pagos'" :class="{ activa: vista === 'pagos' }" @click="vista = 'pagos'"><ReceiptText :size="17" />Pagos <span>{{ c.pagos.length }}</span></button>
      </div>

      <div class="contenido-actividad">
        <template v-if="vista === 'estados'">
          <div v-if="c.estados_cuenta.length" class="barra-filtros"><label class="check"><input v-model="ocultarVacios" type="checkbox" /> Ocultar estados sin movimientos</label></div>
          <div v-if="!estados.length" class="estado-vacio">
            <template v-if="c.estados_cuenta.length">
              <span class="vacio-icono"><FileText :size="27" /></span><h3>No hay estados con movimientos</h3>
              <p>El filtro está ocultando los periodos sin compras. Puedes mostrarlos para revisar todo el historial.</p>
              <button type="button" class="boton-accion" @click="ocultarVacios = false"><FileText :size="16" />Mostrar todos los estados</button>
            </template>
            <template v-else-if="c.ventas.length">
              <span class="vacio-icono pendiente"><CalendarClock :size="27" /></span><h3>Ventas registradas, corte pendiente</h3>
              <p>Ya {{ c.ventas.length === 1 ? 'hay 1 venta registrada' : `hay ${c.ventas.length} ventas registradas` }}. El primer estado de cuenta se generará automáticamente al llegar el día {{ c.dia_corte }} de corte.</p>
              <button type="button" class="boton-accion" @click="vista = 'ventas'"><ShoppingBag :size="16" />Ver ventas registradas</button>
            </template>
            <template v-else>
              <span class="vacio-icono"><FileText :size="27" /></span><h3>Aún no hay actividad de crédito</h3>
              <p>Registra la primera venta para iniciar el historial y generar su estado de cuenta en el próximo corte.</p>
              <RouterLink v-if="c.estado === 'ACTIVO'" class="boton-accion primario" :to="`/vendedor/ventas/nueva?cliente=${c.id}`"><ShoppingCart :size="16" />Registrar primera venta</RouterLink>
            </template>
          </div>
          <div v-else class="lista-actividad">
            <EstadoCuentaDetalle v-for="ec in estados" :key="ec.id" :ec="{ ...ec, cliente: null }" :nombre="c.nombre">
              <template #acciones>
                <RouterLink v-if="c.estado === 'ACTIVO' && ec.estado !== 'PAGADO' && Number(ec.total_a_pagar) > 0" class="accion-estado" :to="`/vendedor/pagos/nuevo?cliente=${c.id}`"><CreditCard :size="14" />Registrar pago</RouterLink>
              </template>
            </EstadoCuentaDetalle>
          </div>
        </template>

        <template v-else-if="vista === 'ventas'">
          <div v-if="!c.ventas.length" class="estado-vacio">
            <span class="vacio-icono"><ShoppingBag :size="27" /></span><h3>Todavía no hay ventas</h3>
            <p>Registra una venta para comenzar el historial de crédito de este cliente.</p>
            <RouterLink v-if="c.estado === 'ACTIVO'" class="boton-accion primario" :to="`/vendedor/ventas/nueva?cliente=${c.id}`"><ShoppingCart :size="16" />Nueva venta</RouterLink>
          </div>
          <div v-else class="lista-actividad"><VentaDetalle v-for="v in c.ventas" :key="v.numero" :venta="{ ...v, cliente: null }">
            <template #acciones><button v-if="v.estado === 'VIGENTE'" class="enlace chico" @click="anularVenta(v)">Anular</button></template>
          </VentaDetalle></div>
        </template>

        <template v-else>
          <div v-if="!c.pagos.length" class="estado-vacio">
            <span class="vacio-icono"><ReceiptText :size="27" /></span><h3>Todavía no hay pagos</h3>
            <p>{{ pendientes ? 'Cuando el cliente pague, registra aquí el monto recibido.' : 'Los pagos aparecerán cuando el cliente tenga una deuda pendiente.' }}</p>
            <RouterLink v-if="pendientes && c.estado === 'ACTIVO'" class="boton-accion primario" :to="`/vendedor/pagos/nuevo?cliente=${c.id}`"><CreditCard :size="16" />Registrar pago</RouterLink>
          </div>
          <div v-else class="historial-pagos">
            <header class="cabecera-pestana-pagos">
              <div class="pestana-pagos-identidad">
                <span class="pestana-pagos-icono"><ReceiptText :size="19" aria-hidden="true" /></span>
                <div><strong>Comprobantes de pago</strong><p>Revisa cuánto se recibió, qué cuentas cubrió y cuánto crédito se liberó.</p></div>
              </div>
              <div class="pestana-pagos-acciones">
                <span>{{ c.pagos.length }} {{ c.pagos.length === 1 ? 'comprobante' : 'comprobantes' }}</span>
                <RouterLink v-if="pendientes && c.estado === 'ACTIVO'" class="registrar-otro-pago" :to="`/vendedor/pagos/nuevo?cliente=${c.id}`"><CreditCard :size="14" />Registrar pago</RouterLink>
              </div>
            </header>
            <div class="lista-actividad"><PagoDetalle v-for="p in c.pagos" :key="p.numero" :pago="{ ...p, cliente: null }" :moneda="c.moneda">
              <template #acciones><button v-if="p.numero === ultimoPagoValido" class="enlace chico" @click="anularPago(p)">Anular</button></template>
            </PagoDetalle></div>
          </div>
        </template>
      </div>
    </section>

    <footer class="gestion-estado">
      <div><strong>{{ c.estado === 'ACTIVO' ? 'Gestión del cliente' : 'Cliente inactivo' }}</strong><p>{{ c.estado === 'ACTIVO' ? 'Dar de baja solo es posible cuando no mantiene deuda.' : 'Al reactivarlo podrá volver a registrar ventas y pagos.' }}</p></div>
      <button v-if="c.estado === 'ACTIVO'" class="boton-baja" @click="darDeBaja"><Archive :size="16" />Dar de baja</button>
      <button v-else class="boton-reactivar" @click="accion(() => vendedor.reactivar(c.id), 'Cliente reactivado.')"><UserCheck :size="16" />Reactivar cliente</button>
    </footer>
  </div>
  <p v-else-if="error" class="aviso">{{ error }}</p>
</template>

<style scoped>
.pagina-detalle { display: flex; flex-direction: column; gap: 18px; width: 100%; max-width: 1280px; margin: 0 auto; padding-bottom: 28px; }
.volver-clientes { display: inline-flex; align-items: center; gap: 6px; width: fit-content; color: #64748b; font-size: 12px; font-weight: 650; text-decoration: none; }
.volver-clientes:hover { color: var(--marca); }
.cabecera-cliente { display: flex; justify-content: space-between; align-items: center; gap: 24px; padding: 20px 22px; border: 1px solid #e1e6ef; border-radius: 16px; background: linear-gradient(120deg, #fff 0%, #fff 70%, #f6f3ff 100%); box-shadow: 0 8px 28px rgb(30 41 59 / 0.06); }
.identidad-cliente { display: flex; align-items: center; gap: 15px; min-width: 0; }
.avatar-cliente { display: grid; place-items: center; flex: 0 0 56px; height: 56px; border-radius: 16px; color: #fff; background: var(--marca-degradado); box-shadow: 0 8px 20px rgb(91 61 245 / 0.22); font-size: 18px; font-weight: 800; letter-spacing: 0.03em; }
.datos-cliente { min-width: 0; }
.nombre-estado { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
h1 { color: #172033; font-size: 27px; }
.estado-cliente { display: inline-flex; align-items: center; gap: 5px; padding: 4px 9px; border-radius: 999px; font-size: 10px; font-weight: 750; letter-spacing: 0.03em; text-transform: uppercase; }
.estado-cliente::before { content: ''; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.estado-cliente.activo { color: #087a61; background: #e7f6f1; }
.estado-cliente.baja { color: #64748b; background: #eef1f5; }
.metadatos-cliente { display: flex; align-items: center; gap: 8px 18px; flex-wrap: wrap; margin-top: 7px; color: #64748b; font-size: 12px; }
.metadatos-cliente span { display: inline-flex; align-items: center; gap: 6px; }
.acciones-cliente { display: flex; align-items: center; justify-content: flex-end; gap: 9px; flex-wrap: wrap; }
.boton-accion { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 38px; padding: 8px 14px; border: 1px solid var(--borde); border-radius: 10px; color: var(--texto); background: #fff; font-size: 12px; font-weight: 700; text-decoration: none; transition: 0.15s ease; }
.boton-accion:hover { border-color: var(--marca); box-shadow: 0 4px 14px rgb(30 41 59 / 0.08); }
.boton-accion:focus-visible { outline: 3px solid var(--lavanda); outline-offset: 2px; }
.boton-accion.primario { color: #fff; border-color: transparent; background: var(--marca-degradado); box-shadow: 0 5px 16px rgb(91 61 245 / 0.22); }
.boton-accion.venta-bloqueada { color: #9f304b; border-color: #f3c4ce; background: #fff1f4; box-shadow: none; opacity: 1; cursor: not-allowed; }
.resumen-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
.resumen-card { display: flex; flex-direction: column; min-width: 0; min-height: 172px; padding: 16px; border: 1px solid #e1e6ef; border-radius: 14px; background: #fff; box-shadow: 0 4px 18px rgb(30 41 59 / 0.045); }
.resumen-encabezado { display: flex; align-items: center; gap: 9px; color: #526075; font-size: 11px; font-weight: 750; letter-spacing: 0.02em; text-transform: uppercase; }
.resumen-encabezado > span:last-child { display: inline-flex; align-items: center; gap: 4px; min-width: 0; }
.icono-resumen { display: grid; place-items: center; flex: 0 0 34px; height: 34px; border-radius: 10px; }
.credito .icono-resumen { color: #2563a8; background: #eaf3fb; }
.deuda .icono-resumen { color: #9a6511; background: #fff4df; }
.comportamiento .icono-resumen { color: #087a61; background: #e7f6f1; }
.condiciones .icono-resumen { color: #6656a8; background: #f0edfb; }
.valor-resumen { margin-top: 16px; color: #172033; font-size: 25px; line-height: 1.1; letter-spacing: -0.035em; font-variant-numeric: tabular-nums; }
.resumen-card p { margin-top: 7px; color: #64748b; font-size: 11px; line-height: 1.45; }
.barra-linea { height: 5px; margin-top: auto; border-radius: 999px; overflow: hidden; background: #edf1f5; }
.barra-linea span { display: block; height: 100%; border-radius: inherit; background: #4d8bc4; }
.resumen-card.credito.excedida { border-color: #f1c2cc; background: linear-gradient(180deg, #fff 0%, #fff8fa 100%); }
.resumen-card.credito.excedida .icono-resumen { color: var(--error); background: var(--error-suave); }
.resumen-card.credito.excedida .valor-resumen { color: #9f304b; }
.aviso-linea { margin-top: 7px; color: #b13b56; font-size: 9px; font-weight: 700; line-height: 1.35; }
.barra-linea.excedida span { background: var(--error); }
.deuda.vencida { border-color: #f2c6cf; background: #fffafb; }
.deuda.vencida .icono-resumen { color: var(--error); background: var(--error-suave); }
.indicador-vencido { width: fit-content; margin-top: auto; padding: 3px 8px; border-radius: 999px; color: var(--error); background: var(--error-suave); font-size: 10px; font-weight: 750; }
.score-grande { margin-top: 17px; font-size: 17px; }
.condicion-principal { margin-top: 16px; color: #172033; font-size: 17px; }
.chips-condiciones { display: flex; gap: 5px; flex-wrap: wrap; margin-top: auto; padding-top: 10px; }
.chips-condiciones span { padding: 4px 7px; border-radius: 6px; color: #526075; background: #f2f4f7; font-size: 10px; font-weight: 650; }
.portal-cliente { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 14px; padding: 17px 18px; border: 1px solid #ddd8f8; border-radius: 14px; background: linear-gradient(120deg, #fff 0%, #faf9ff 100%); box-shadow: var(--sombra); }
.portal-icono { display: grid; place-items: center; width: 42px; height: 42px; border-radius: 12px; color: var(--marca); background: var(--marca-suave); }
.portal-contenido { min-width: 0; }
.portal-titulo { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
.portal-titulo h2 { color: #172033; font-size: 15px; }
.portal-contenido > p { margin-top: 3px; color: #64748b; font-size: 11px; }
.portal-contenido > p.nota-codigo { margin-top: 7px; color: #7c6d3f; font-size: 10px; }
.estado-portal { padding: 3px 7px; border-radius: 999px; color: #8a671e; background: #fff4d8; font-size: 9px; font-weight: 750; text-transform: uppercase; }
.estado-portal.listo { color: #087a61; background: #e7f6f1; }
.portal-acciones { display: flex; align-items: stretch; gap: 7px; }
.abrir-portal, .boton-codigo { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 38px; padding: 7px 12px; white-space: nowrap; border: 1px solid var(--borde); border-radius: 10px; background: #fff; color: var(--texto); font-size: 11px; font-weight: 700; text-decoration: none; }
.abrir-portal:hover, .boton-codigo:hover { border-color: var(--marca); }
.abrir-portal:focus-visible { outline: 3px solid var(--lavanda); outline-offset: 1px; }
.codigo-generado { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-top: 11px; padding-top: 11px; border-top: 1px solid #e8e5f6; }
.codigo-valor { display: flex; flex-direction: column; padding: 7px 11px; border-radius: 8px; background: #fff; border: 1px solid #dfdaf7; }
.codigo-valor small { color: #7a7596; font-size: 9px; text-transform: uppercase; }
.codigo-valor strong { color: var(--marca-fuerte); font-size: 16px; letter-spacing: 0.1em; }
.compartir-whatsapp { display: inline-flex; align-items: center; gap: 6px; color: #087a61; font-size: 11px; font-weight: 700; text-decoration: none; }
.sin-telefono { color: #8a671e; font-size: 10px; }
.actividad-cliente { overflow: hidden; border: 1px solid #dde3ec; border-radius: 16px; background: #f7f8fb; box-shadow: 0 8px 28px rgb(30 41 59 / 0.055); }
.actividad-cabecera { display: flex; align-items: center; justify-content: space-between; gap: 18px; padding: 18px 20px 14px; background: #fff; }
.actividad-identidad { display: flex; align-items: center; gap: 11px; }
.actividad-icono { display: grid; place-items: center; flex: 0 0 42px; height: 42px; border-radius: 12px; color: var(--marca); background: var(--marca-suave); }
.sobretitulo { margin-bottom: 2px; color: #7a7596; font-size: 9px; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; }
.actividad-cabecera h2 { color: #172033; font-size: 17px; }
.actividad-descripcion { margin-top: 4px; color: #738096; font-size: 10px; }
.actividad-total { display: flex; align-items: baseline; gap: 5px; padding: 7px 10px; border-radius: 9px; color: #738096; background: #f3f5f8; font-size: 9px; font-weight: 650; white-space: nowrap; }
.actividad-total strong { color: #344054; font-size: 13px; }
.pestanas-detalle { display: flex; gap: 8px; padding: 0 20px 13px; border-bottom: 1px solid #e1e6ed; overflow-x: auto; background: #fff; }
.pestanas-detalle button { display: inline-flex; align-items: center; gap: 7px; flex: 0 0 auto; min-height: 38px; padding: 8px 11px; border: 1px solid transparent; border-radius: 10px; color: #64748b; background: #f6f7f9; box-shadow: none; font-size: 11px; font-weight: 700; }
.pestanas-detalle button:hover { color: var(--marca); border-color: #ddd7fa; background: #faf9ff; }
.pestanas-detalle button.activa { color: var(--marca-fuerte); border-color: #d9d2ff; background: var(--marca-suave); box-shadow: inset 0 0 0 1px rgb(91 61 245 / .04); }
.pestanas-detalle button span { display: grid; place-items: center; min-width: 20px; height: 20px; padding: 0 6px; border-radius: 999px; color: #64748b; background: #eef1f5; font-size: 10px; }
.pestanas-detalle button.activa span { color: #fff; background: var(--marca); }
.contenido-actividad { padding: 18px 20px 20px; background: #f7f8fb; }
.barra-filtros { display: flex; justify-content: flex-end; margin-bottom: 12px; color: #64748b; }
.estado-vacio { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 220px; padding: 28px; text-align: center; }
.vacio-icono { display: grid; place-items: center; width: 54px; height: 54px; margin-bottom: 13px; border-radius: 16px; color: #6656a8; background: #f0edfb; }
.vacio-icono.pendiente { color: #9a6511; background: #fff4df; }
.estado-vacio h3 { color: #273248; font-size: 15px; }
.estado-vacio p { max-width: 48ch; margin: 6px 0 16px; color: #738096; font-size: 11px; line-height: 1.55; }
.lista-actividad { display: flex; flex-direction: column; gap: 14px; }
.historial-pagos { display: flex; flex-direction: column; gap: 14px; }
.cabecera-pestana-pagos { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 13px 14px; border: 1px solid #d9e8e3; border-radius: 12px; background: linear-gradient(120deg, #fff 0%, #f4fbf8 100%); }
.pestana-pagos-identidad { display: flex; align-items: center; gap: 10px; }
.pestana-pagos-icono { display: grid; place-items: center; flex: 0 0 36px; height: 36px; border-radius: 10px; color: #087a61; background: #def5ed; }
.pestana-pagos-identidad > div { display: flex; flex-direction: column; }
.pestana-pagos-identidad strong { color: #273248; font-size: 12px; }
.pestana-pagos-identidad p { margin-top: 2px; color: #738096; font-size: 9px; }
.pestana-pagos-acciones { display: flex; align-items: center; gap: 8px; }
.pestana-pagos-acciones > span { padding: 5px 8px; border-radius: 999px; color: #087a61; background: #e1f7ef; font-size: 9px; font-weight: 750; white-space: nowrap; }
.registrar-otro-pago { display: inline-flex; align-items: center; gap: 5px; padding: 7px 9px; border: 1px solid #bfe2d8; border-radius: 8px; color: #087a61; background: #fff; font-size: 9px; font-weight: 750; text-decoration: none; white-space: nowrap; }
.registrar-otro-pago:hover { border-color: #0c9f75; background: #f7fffc; }
.accion-estado { display: inline-flex; align-items: center; gap: 5px; padding: 5px 9px; border: 1px solid #d9d3fa; border-radius: 8px; color: var(--marca-fuerte); background: #f7f5ff; font-size: 10px; font-weight: 750; text-decoration: none; }
.accion-estado:hover { border-color: var(--marca); }
.gestion-estado { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 16px; border: 1px solid #e1e6ef; border-radius: 12px; background: #f8fafc; }
.gestion-estado strong { color: #3b465a; font-size: 12px; }
.gestion-estado p { margin-top: 2px; color: #7a8699; font-size: 10px; }
.boton-baja, .boton-reactivar { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; font-size: 11px; }
.boton-baja { color: #a8324c; border-color: #efccd4; background: #fffafb; }
.boton-reactivar { color: #087a61; border-color: #bfe2d8; background: #f7fffc; }
@media (max-width: 1050px) {
  .cabecera-cliente { align-items: flex-start; flex-direction: column; }
  .acciones-cliente { justify-content: flex-start; }
  .resumen-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 680px) {
  .pagina-detalle { gap: 14px; }
  .cabecera-cliente { padding: 17px; }
  .identidad-cliente { align-items: flex-start; }
  .avatar-cliente { flex-basis: 48px; height: 48px; border-radius: 14px; font-size: 15px; }
  h1 { font-size: 22px; }
  .metadatos-cliente { align-items: flex-start; flex-direction: column; gap: 5px; }
  .acciones-cliente { display: grid; grid-template-columns: 1fr 1fr; width: 100%; }
  .acciones-cliente .primario { grid-column: 1 / -1; }
  .resumen-grid { grid-template-columns: 1fr; }
  .portal-cliente { grid-template-columns: auto 1fr; align-items: start; }
  .portal-acciones { grid-column: 1 / -1; display: grid; grid-template-columns: 1fr 1fr; width: 100%; }
  .actividad-cabecera { align-items: flex-start; padding-inline: 15px; }
  .actividad-total { display: none; }
  .pestanas-detalle { padding-inline: 14px; }
  .contenido-actividad { padding: 14px; }
  .cabecera-pestana-pagos { align-items: flex-start; flex-direction: column; }
  .pestana-pagos-acciones { justify-content: space-between; width: 100%; }
  .gestion-estado { align-items: flex-start; flex-direction: column; }
}
</style>
