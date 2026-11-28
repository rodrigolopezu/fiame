<script setup>
// Registrar el pago de uno o varios estados de cuenta, completos y del más antiguo al
// más reciente. El monto lo calcula el sistema a la fecha de hoy, con la mora si corresponde.
import { computed, onMounted, ref, watch } from 'vue'
import {
  AlertCircle, Banknote, CalendarClock, CheckCircle2, CircleDollarSign, ReceiptText,
  RotateCcw, ShieldCheck, Smartphone, UserRound, WalletCards, X,
} from 'lucide-vue-next'
import { useRoute } from 'vue-router'
import { vendedor } from '../../api'
import Ayuda from '../../components/Ayuda.vue'
import PagoDetalle from '../../components/PagoDetalle.vue'
import Potencia from '../../components/Potencia.vue'
import Termino from '../../components/Termino.vue'
import { dinero, fecha, MEDIOS } from '../../formato'
import { diaYFecha, mes, primerNombre } from '../../lenguaje'
import { vista } from '../../vista'

const ruta = useRoute()
const clientes = ref([])
const clienteId = ref(ruta.query.cliente ? Number(ruta.query.cliente) : null)
const cantidad = ref(1)
const medio = ref('EFECTIVO')
const liq = ref(null)
const error = ref('')
const aviso = ref('')
const constancia = ref(null)
const guardando = ref(false)
const cargando = ref(false)
const confirmando = ref(false)
const codigoSeguridad = ref('')
const entidadPago = ref('')
const referenciaPago = ref('')
const ingresoVerificado = ref(false)
const intentoConfirmar = ref(false)
const dialogoConfirmacion = ref(null)

async function cargarClientes() {
  cargando.value = true
  try {
    clientes.value = (await vendedor.clientes()).filter((c) => c.estado === 'ACTIVO')
  } catch (e) { error.value = e.message }
  finally { cargando.value = false }
}

onMounted(async () => {
  await cargarClientes()
  if (!clienteId.value) return
  const solicitado = clientes.value.find((c) => c.id === clienteId.value)
  if (!solicitado || Number(solicitado.deuda_pendiente) <= 0) {
    aviso.value = solicitado
      ? `${solicitado.nombre} está al día y no tiene una deuda que registrar como pago.`
      : 'El cliente solicitado no está disponible.'
    clienteId.value = null
    return
  }
  cargarLiquidacion()
})

const cliente = computed(() => clientes.value.find((c) => c.id === clienteId.value))
const clientesConDeuda = computed(() => clientes.value.filter((c) => Number(c.deuda_pendiente) > 0))
const clientesAlDia = computed(() => clientes.value.filter((c) => Number(c.deuda_pendiente) <= 0))
const nombreMedio = computed(() => MEDIOS.find(([valor]) => valor === medio.value)?.[1] || medio.value)
const esYape = computed(() => medio.value === 'YAPE')
const esPlin = computed(() => medio.value === 'PLIN')
const esTransferencia = computed(() => medio.value === 'TRANSFERENCIA')
const esEfectivo = computed(() => medio.value === 'EFECTIVO')
const esDigital = computed(() => ['YAPE', 'PLIN', 'TRANSFERENCIA'].includes(medio.value))
const codigoValido = computed(() => !esYape.value || /^\d{3}$/.test(codigoSeguridad.value))
const requiereDatosBancarios = computed(() => esPlin.value || esTransferencia.value)
const entidadValida = computed(() => !requiereDatosBancarios.value || entidadPago.value.trim().length >= 2)
const referenciaValida = computed(() => !requiereDatosBancarios.value || referenciaPago.value.trim().length >= 4)
const confirmacionValida = computed(() => ingresoVerificado.value && codigoValido.value && entidadValida.value && referenciaValida.value)

async function cargarLiquidacion() {
  liq.value = null
  error.value = ''
  if (!clienteId.value) return
  aviso.value = ''
  try { liq.value = await vendedor.liquidacion(clienteId.value, cantidad.value) } catch (e) { error.value = e.message }
}
watch(clienteId, () => { cantidad.value = 1; constancia.value = null; cargarLiquidacion() })
watch(cantidad, cargarLiquidacion)

function imprimir() {
  window.print()
}

function abrirConfirmacion() {
  if (!liq.value || guardando.value) return
  codigoSeguridad.value = ''
  entidadPago.value = ''
  referenciaPago.value = ''
  ingresoVerificado.value = false
  intentoConfirmar.value = false
  error.value = ''
  confirmando.value = true
  requestAnimationFrame(() => dialogoConfirmacion.value?.focus())
}

function cerrarConfirmacion() {
  if (guardando.value) return
  confirmando.value = false
  intentoConfirmar.value = false
}

function limitarCodigo(evento) {
  codigoSeguridad.value = evento.target.value.replace(/\D/g, '').slice(0, 3)
}

function limitarReferencia(evento) {
  referenciaPago.value = evento.target.value.slice(0, 40).toUpperCase()
}

async function registrar() {
  if (guardando.value) return
  intentoConfirmar.value = true
  if (!confirmacionValida.value) return
  guardando.value = true
  error.value = ''
  try {
    constancia.value = await vendedor.registrarPago({
      cliente_id: clienteId.value,
      cantidad_estados: cantidad.value,
      medio: medio.value,
      entidad: requiereDatosBancarios.value ? entidadPago.value.trim() : null,
      referencia: esYape.value ? codigoSeguridad.value : (requiereDatosBancarios.value ? referenciaPago.value.trim() : null),
    })
    confirmando.value = false
    liq.value = null
    await cargarClientes()
  } catch (e) {
    error.value = e.message
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <div class="pagina">
    <header class="cabecera-pagina">
      <div class="titulo-pagina">
        <span class="icono-titulo"><CircleDollarSign :size="23" aria-hidden="true" /></span>
        <div><p class="sobretitulo">Cobranza</p><h1>Registrar pago</h1><p>{{ vista.simple ? 'Cobra las cuentas completas, comenzando siempre por la más antigua.' : 'Los estados de cuenta se pagan completos y en orden, del más antiguo al más reciente.' }}</p></div>
      </div>
      <div class="pasos-pago" aria-label="Proceso para registrar el pago">
        <span :class="{ activo: !clienteId, completo: clienteId }"><i>1</i>Cliente</span>
        <span :class="{ activo: clienteId && !constancia, completo: constancia }"><i>2</i>Revisar</span>
        <span :class="{ activo: constancia }"><i>3</i>Constancia</span>
      </div>
    </header>

    <section class="panel panel-seleccion">
      <header class="encabezado-seccion">
        <div><span class="icono-seccion"><UserRound :size="19" aria-hidden="true" /></span><span><strong>¿Quién está pagando?</strong><small>Todos tus clientes aparecen; solo se habilitan quienes tienen una deuda pendiente.</small></span></div>
        <span v-if="!cargando" class="resumen-clientes"><strong>{{ clientesConDeuda.length }}</strong> con deuda · <strong>{{ clientesAlDia.length }}</strong> al día</span>
      </header>
      <div v-if="cargando" class="cargando-clientes"><span class="cargador"></span>Cargando clientes…</div>
      <div v-else class="controles-pago">
        <label class="campo campo-cliente">
          <span>Cliente <Ayuda texto="Los clientes al día también aparecen, pero están deshabilitados porque no existe una deuda que cobrar." /></span>
          <select v-model="clienteId">
            <option :value="null" disabled>Elegir cliente…</option>
            <optgroup v-if="clientesConDeuda.length" label="Con deuda pendiente">
              <option v-for="c in clientesConDeuda" :key="c.id" :value="c.id">{{ c.nombre }} · debe {{ dinero(c.deuda_pendiente, c.moneda) }}</option>
            </optgroup>
            <optgroup v-if="clientesAlDia.length" label="Al día — sin deuda para cobrar">
              <option v-for="c in clientesAlDia" :key="c.id" :value="c.id" disabled>{{ c.nombre }} · al día</option>
            </optgroup>
          </select>
          <small>{{ clientes.length }} {{ clientes.length === 1 ? 'cliente registrado' : 'clientes registrados' }} en total.</small>
        </label>
        <label v-if="liq" class="campo">
          <span>{{ vista.simple ? 'Meses a pagar' : 'Estados de cuenta a pagar' }} <Ayuda texto="Cuántos estados de cuenta pendientes paga, empezando por el más antiguo." /></span>
          <select v-model.number="cantidad">
            <option v-for="n in liq.pendientes" :key="n" :value="n">{{ n }}</option>
          </select>
        </label>
        <label v-if="liq" class="campo">
          <span>Medio de pago <Ayuda texto="Solo informativo: el pago se recibe fuera del sistema." /></span>
          <select v-model="medio"><option v-for="[v, n] in MEDIOS" :key="v" :value="v">{{ n }}</option></select>
        </label>
      </div>
      <div v-if="!cargando && !clientesConDeuda.length" class="todos-al-dia"><CheckCircle2 :size="18" /><span><strong>No hay pagos pendientes</strong><small>Todos los clientes activos están al día.</small></span></div>
      <div v-else-if="!cargando && !clienteId && !constancia" class="guia-seleccion"><WalletCards :size="20" /><span>Selecciona un cliente con deuda para calcular automáticamente cuánto debe pagar hoy, incluida la mora si corresponde.</span></div>
    </section>

    <div v-if="error" class="mensaje estado-error" role="alert"><AlertCircle :size="18" /><span>{{ error }}</span></div>
    <div v-if="aviso" class="mensaje estado-aviso" role="status"><AlertCircle :size="18" /><span>{{ aviso }}</span></div>

    <section v-if="liq && vista.simple" class="liquidacion-simple">
      <header class="cabecera-liquidacion">
        <div><p class="sobretitulo">Monto calculado al {{ fecha(liq.fecha) }}</p><h2>{{ primerNombre(cliente?.nombre) }} debe pagar hoy</h2><p>El pago se aplicará primero a la cuenta pendiente más antigua.</p></div>
        <span class="total-liquidacion"><small>Total a recibir</small><strong>{{ dinero(liq.total, cliente?.moneda) }}</strong></span>
      </header>
      <div class="resumen-liquidacion">
        <div><span class="resumen-icono"><ReceiptText :size="18" /></span><span><small>Cuentas incluidas</small><strong>{{ cantidad }} de {{ liq.pendientes }} pendientes</strong></span></div>
        <div><span class="resumen-icono medio"><WalletCards :size="18" /></span><span><small>Medio de pago</small><strong>{{ MEDIOS.find(([v]) => v === medio)?.[1] }}</strong></span></div>
        <div><span class="resumen-icono libera"><RotateCcw :size="18" /></span><span><small>Crédito que se libera</small><strong>{{ dinero(liq.linea_liberada, cliente?.moneda) }}</strong></span></div>
      </div>
      <section class="cuentas-cobradas">
        <div class="cuentas-titulo">
          <span><ReceiptText :size="18" aria-hidden="true" />Detalle del cobro</span>
          <small>{{ cantidad }} {{ cantidad === 1 ? 'cuenta incluida' : 'cuentas incluidas' }} · de la más antigua a la más reciente</small>
        </div>
        <ul>
          <li v-for="d in liq.detalle" :key="d.estado_cuenta" :class="{ 'cuenta-vencida': d.dias_mora }">
            <span class="cuenta-icono" :class="{ atrasada: d.dias_mora }" aria-hidden="true"><CalendarClock :size="21" /></span>
            <span class="cuenta-datos">
              <span class="cuenta-identidad">
                <strong>Cuenta de {{ mes(d.estado_cuenta) }}</strong>
                <span v-if="d.dias_mora" class="estado-cuenta vencida"><AlertCircle :size="15" aria-hidden="true" />Vencida · {{ d.dias_mora }} {{ d.dias_mora === 1 ? 'día de atraso' : 'días de atraso' }}</span>
                <span v-else class="estado-cuenta al-dia"><CheckCircle2 :size="15" aria-hidden="true" />Sin atraso</span>
              </span>
              <span class="fecha-vencimiento"><span>Fecha límite de pago</span><strong>{{ diaYFecha(d.fecha_pago_pactada) }}</strong></span>
              <span v-if="d.dias_mora" class="desglose-recargo">
                <span>Deuda pendiente <strong>{{ dinero(d.exigible, cliente?.moneda) }}</strong></span>
                <span>Recargo por atraso <strong>+ {{ dinero(d.recargo_mora, cliente?.moneda) }}</strong></span>
              </span>
              <span v-else class="sin-recargo">Esta cuenta no tiene cargos adicionales por atraso.</span>
            </span>
            <span class="cuenta-total"><small>Total de esta cuenta</small><strong>{{ dinero(d.total, cliente?.moneda) }}</strong></span>
          </li>
        </ul>
      </section>
      <footer class="confirmar-pago">
        <span><ShieldCheck :size="20" /><span><strong>Último paso: verificar el ingreso</strong><small>FiaMe solicitará una confirmación antes de guardar el pago.</small></span></span>
        <button class="primario grande" :disabled="guardando" @click="abrirConfirmacion">
          {{ `Revisar y confirmar ${dinero(liq.total, cliente?.moneda)}` }}
        </button>
      </footer>
    </section>

    <section v-else-if="liq" class="panel liquidacion-detallada">
      <header class="detalle-encabezado"><div><p class="sobretitulo">Cálculo financiero</p><h2>Liquidación al {{ fecha(liq.fecha) }}</h2></div><strong>{{ dinero(liq.total, cliente?.moneda) }}</strong></header>
      <div class="tabla-scroll">
        <table>
          <thead>
            <tr><th>Estado de cuenta</th><th class="num"><Termino clave="exigible">Exigible</Termino></th><th class="num">Días de mora</th><th class="num"><Termino clave="compensatorioMora">Comp. por mora</Termino></th><th class="num"><Termino clave="moratorio">Moratorio</Termino></th><th class="num">Total</th></tr>
          </thead>
          <tbody>
            <tr v-for="d in liq.detalle" :key="d.estado_cuenta">
              <td>{{ d.estado_cuenta }} <span class="suave chico">vence {{ fecha(d.fecha_pago_pactada) }}</span></td>
              <td class="num">{{ dinero(d.exigible, cliente?.moneda) }}</td>
              <td class="num"><span :class="{ 'etiqueta error': d.dias_mora }">{{ d.dias_mora }}</span></td>
              <td class="num">{{ dinero(d.interes_compensatorio_mora, cliente?.moneda) }}<div v-if="d.dias_mora" class="chico suave">× [<Potencia :tea="d.tea_compensatoria" :dias="d.dias_mora" menos-uno />]</div></td>
              <td class="num">{{ dinero(d.interes_moratorio, cliente?.moneda) }}<div v-if="d.dias_mora" class="chico suave">× [<Potencia :tea="d.tea_moratoria" :dias="d.dias_mora" menos-uno />]</div></td>
              <td class="num"><strong>{{ dinero(d.total, cliente?.moneda) }}</strong></td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="total detalle-total">
        <div class="desglose chico">
          <Termino clave="imputacion">Desglose</Termino>
          <span>Mora <strong>{{ dinero(liq.total_mora, cliente?.moneda) }}</strong></span>
          <span>→ Interés compensatorio <strong>{{ dinero(liq.total_interes, cliente?.moneda) }}</strong></span>
          <span>→ Capital <strong>{{ dinero(liq.total_capital, cliente?.moneda) }}</strong></span>
          <span class="suave">Libera {{ dinero(liq.linea_liberada, cliente?.moneda) }} de la línea</span>
        </div>
        <button class="primario grande" :disabled="guardando" @click="abrirConfirmacion">
          {{ `Revisar y confirmar ${dinero(liq.total, cliente?.moneda)}` }}
        </button>
      </div>
    </section>

    <template v-if="constancia">
      <div class="mensaje pago-exitoso" role="status"><CheckCircle2 :size="19" /><span><strong>Pago registrado correctamente</strong><small>Esta constancia también está disponible para el cliente en su portal.</small></span></div>
      <PagoDetalle :pago="constancia" :moneda="cliente?.moneda || 'PEN'">
        <template #acciones><button class="enlace chico" @click="imprimir">Imprimir</button></template>
      </PagoDetalle>
    </template>

    <Teleport to="body">
      <div v-if="confirmando" class="modal-fondo" @mousedown.self="cerrarConfirmacion">
        <section
          ref="dialogoConfirmacion"
          class="modal-confirmacion"
          role="dialog"
          aria-modal="true"
          aria-labelledby="titulo-confirmacion"
          aria-describedby="descripcion-confirmacion"
          tabindex="-1"
          @keydown.esc="cerrarConfirmacion"
        >
          <header class="modal-cabecera">
            <span class="modal-icono"><ShieldCheck :size="25" aria-hidden="true" /></span>
            <span>
              <small>Confirmación final</small>
              <h2 id="titulo-confirmacion">Verifica antes de registrar</h2>
            </span>
            <button class="cerrar-modal" type="button" aria-label="Cerrar confirmación" :disabled="guardando" @click="cerrarConfirmacion"><X :size="21" /></button>
          </header>

          <div class="modal-contenido">
            <p id="descripcion-confirmacion" class="instruccion-principal">El pago cambiará estas cuentas a <strong>pagadas</strong> y liberará la línea de crédito del cliente.</p>

            <div class="resumen-confirmacion">
              <span><small>Cliente</small><strong>{{ cliente?.nombre }}</strong></span>
              <span class="importe-confirmacion"><small>Total recibido</small><strong>{{ dinero(liq?.total, cliente?.moneda) }}</strong></span>
              <span><small>Medio de pago</small><strong>{{ nombreMedio }}</strong></span>
              <span><small>Cuentas incluidas</small><strong>{{ cantidad }}</strong></span>
            </div>

            <section v-if="esYape" class="verificacion-yape">
              <header><Smartphone :size="22" aria-hidden="true" /><span><strong>Comprueba el ingreso en Yape</strong><small>No aceptes una captura como única prueba.</small></span></header>
              <ul>
                <li><CheckCircle2 :size="17" aria-hidden="true" />Busca el pago en <strong>Mostrar movimientos</strong> de la cuenta receptora.</li>
                <li><CheckCircle2 :size="17" aria-hidden="true" />Compara el nombre, el importe y la hora del movimiento.</li>
                <li><CheckCircle2 :size="17" aria-hidden="true" />Copia el código de seguridad que aparece en la notificación recibida.</li>
              </ul>
              <label class="campo-codigo" for="codigo-yape">
                <span>Código de seguridad de Yape</span>
                <input
                  id="codigo-yape"
                  :value="codigoSeguridad"
                  type="text"
                  inputmode="numeric"
                  autocomplete="off"
                  maxlength="3"
                  placeholder="000"
                  aria-describedby="ayuda-codigo-yape"
                  :aria-invalid="intentoConfirmar && !codigoValido"
                  @input="limitarCodigo"
                />
                <small id="ayuda-codigo-yape">Debe tener exactamente 3 dígitos.</small>
                <span v-if="intentoConfirmar && !codigoValido" class="error-campo" role="alert">Ingresa el código de seguridad de 3 dígitos.</span>
              </label>
            </section>

            <section v-else-if="esPlin" class="verificacion-bancaria plin">
              <header><Smartphone :size="22" aria-hidden="true" /><span><strong>Comprueba el ingreso en el banco afiliado a Plin</strong><small>La constancia del cliente sirve como referencia, pero confirma el abono en tu propia cuenta.</small></span></header>
              <ul>
                <li><CheckCircle2 :size="17" aria-hidden="true" />Abre la aplicación del banco donde recibes tus pagos por Plin.</li>
                <li><CheckCircle2 :size="17" aria-hidden="true" />Busca el movimiento y compara el importe, remitente, fecha y hora.</li>
                <li><CheckCircle2 :size="17" aria-hidden="true" />Si todavía no aparece, espera y no registres el pago como recibido.</li>
              </ul>
              <div class="datos-bancarios">
                <label>
                  <span>Banco donde verificaste el ingreso</span>
                  <input v-model="entidadPago" type="text" maxlength="40" autocomplete="off" placeholder="Ej. BBVA o Interbank" :aria-invalid="intentoConfirmar && !entidadValida" />
                  <small>Indica la aplicación bancaria que revisaste.</small>
                  <span v-if="intentoConfirmar && !entidadValida" class="error-campo" role="alert">Indica el banco receptor.</span>
                </label>
                <label>
                  <span>Referencia o celular del remitente</span>
                  <input :value="referenciaPago" type="text" maxlength="40" autocomplete="off" placeholder="Ej. 9876 o PLIN-45821" :aria-invalid="intentoConfirmar && !referenciaValida" @input="limitarReferencia" />
                  <small>Usa el dato que se muestre en el detalle del movimiento.</small>
                  <span v-if="intentoConfirmar && !referenciaValida" class="error-campo" role="alert">Ingresa al menos 4 caracteres.</span>
                </label>
              </div>
            </section>

            <section v-else-if="esTransferencia" class="verificacion-bancaria transferencia">
              <header><WalletCards :size="22" aria-hidden="true" /><span><strong>Comprueba el abono de la transferencia</strong><small>No la confirmes si figura pendiente, retenida o solo existe una captura.</small></span></header>
              <ul>
                <li><CheckCircle2 :size="17" aria-hidden="true" />Revisa los movimientos de la cuenta bancaria receptora.</li>
                <li><CheckCircle2 :size="17" aria-hidden="true" />Confirma que el abono esté procesado y coincida con el importe y remitente.</li>
                <li><CheckCircle2 :size="17" aria-hidden="true" />Copia el número de operación o referencia bancaria.</li>
              </ul>
              <div class="datos-bancarios">
                <label>
                  <span>Banco donde verificaste el abono</span>
                  <input v-model="entidadPago" type="text" maxlength="40" autocomplete="off" placeholder="Ej. BCP, BBVA o Interbank" :aria-invalid="intentoConfirmar && !entidadValida" />
                  <small>Es la cuenta de la tienda donde ingresó el dinero.</small>
                  <span v-if="intentoConfirmar && !entidadValida" class="error-campo" role="alert">Indica el banco receptor.</span>
                </label>
                <label>
                  <span>Número de operación</span>
                  <input :value="referenciaPago" type="text" maxlength="40" autocomplete="off" placeholder="Ej. OP-00851427" :aria-invalid="intentoConfirmar && !referenciaValida" @input="limitarReferencia" />
                  <small>Lo encontrarás en el detalle del movimiento recibido.</small>
                  <span v-if="intentoConfirmar && !referenciaValida" class="error-campo" role="alert">Ingresa al menos 4 caracteres.</span>
                </label>
              </div>
            </section>

            <section v-else class="verificacion-otro">
              <Banknote v-if="esEfectivo" :size="22" aria-hidden="true" />
              <WalletCards v-else :size="22" aria-hidden="true" />
              <span>
                <strong>{{ esEfectivo ? 'Cuenta el efectivo recibido' : 'Comprueba el medio de pago acordado' }}</strong>
                <small>{{ esEfectivo ? 'Confirma que recibiste el importe completo antes de continuar.' : 'Verifica que el importe completo haya sido recibido antes de continuar.' }}</small>
              </span>
            </section>

            <label class="confirmacion-check" :class="{ invalida: intentoConfirmar && !ingresoVerificado }">
              <input v-model="ingresoVerificado" type="checkbox" />
              <span><strong>Confirmo que recibí {{ dinero(liq?.total, cliente?.moneda) }}</strong><small>{{ esDigital ? `Verifiqué el ingreso directamente en ${nombreMedio}.` : (esEfectivo ? 'Conté el efectivo y el monto es correcto.' : 'Comprobé que el importe completo fue recibido.') }}</small></span>
            </label>
            <p v-if="intentoConfirmar && !ingresoVerificado" class="error-confirmacion" role="alert">Debes confirmar que el dinero fue recibido.</p>
            <div v-if="error" class="mensaje estado-error" role="alert"><AlertCircle :size="18" /><span>{{ error }}</span></div>
          </div>

          <footer class="modal-acciones">
            <button class="boton-volver" type="button" :disabled="guardando" @click="cerrarConfirmacion">Volver a revisar</button>
            <button class="primario boton-confirmar" type="button" :disabled="guardando" @click="registrar">
              <span v-if="guardando" class="cargador boton"></span>
              {{ guardando ? 'Registrando pago…' : 'Confirmar y registrar pago' }}
            </button>
          </footer>
        </section>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.pagina { display: flex; flex-direction: column; gap: 16px; width: 100%; max-width: 1180px; margin: 0 auto; padding-bottom: 28px; }
.cabecera-pagina { display: flex; align-items: center; justify-content: space-between; gap: 24px; padding: 2px; }
.titulo-pagina { display: flex; align-items: center; gap: 13px; }
.icono-titulo { display: grid; place-items: center; flex: 0 0 48px; height: 48px; border-radius: 14px; color: #087a61; background: var(--exito-suave); }
.sobretitulo { margin-bottom: 2px; color: #697386; font-size: 9px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; }
h1 { color: #172033; font-size: 25px; letter-spacing: -.03em; }
.titulo-pagina > div > p:last-child { margin-top: 3px; color: #64748b; font-size: 11px; }
.pasos-pago { display: flex; align-items: center; gap: 5px; padding: 5px; border: 1px solid #e1e6ef; border-radius: 12px; background: #fff; }
.pasos-pago span { display: inline-flex; align-items: center; gap: 5px; padding: 6px 8px; border-radius: 8px; color: #8a95a6; font-size: 9px; font-weight: 700; }
.pasos-pago i { display: grid; place-items: center; width: 18px; height: 18px; border-radius: 50%; background: #eef1f5; font-size: 9px; font-style: normal; }
.pasos-pago span.activo { color: var(--marca-fuerte); background: var(--marca-suave); }
.pasos-pago span.activo i { color: #fff; background: var(--marca); }
.pasos-pago span.completo { color: #087a61; }
.pasos-pago span.completo i { color: #fff; background: var(--exito); }
.panel-seleccion { gap: 0; padding: 0; overflow: hidden; border-radius: 15px; }
.encabezado-seccion { display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 15px 18px; border-bottom: 1px solid #e8ecf2; background: #fbfcfe; }
.encabezado-seccion > div { display: flex; align-items: center; gap: 10px; }
.icono-seccion { display: grid; place-items: center; flex: 0 0 36px; height: 36px; border-radius: 10px; color: var(--marca); background: var(--marca-suave); }
.encabezado-seccion > div > span:last-child { display: flex; flex-direction: column; }
.encabezado-seccion strong { color: #273248; font-size: 12px; }
.encabezado-seccion small { margin-top: 2px; color: #738096; font-size: 9px; }
.resumen-clientes { padding: 5px 9px; border-radius: 999px; color: #64748b; background: #eef1f5; font-size: 9px; white-space: nowrap; }
.resumen-clientes strong { color: #344054; }
.controles-pago { display: grid; grid-template-columns: minmax(280px, 1.5fr) repeat(2, minmax(170px, .7fr)); gap: 14px; align-items: start; padding: 17px 18px; }
.campo-cliente small { min-height: 14px; color: #738096; font-size: 9px; font-weight: 500; }
.cargando-clientes { display: flex; align-items: center; gap: 9px; padding: 22px; color: #64748b; font-size: 11px; }
.cargador { width: 19px; height: 19px; border: 2px solid var(--lavanda); border-top-color: var(--marca); border-radius: 50%; animation: girar .8s linear infinite; }
@keyframes girar { to { transform: rotate(360deg); } }
.guia-seleccion, .todos-al-dia { display: flex; align-items: center; gap: 9px; margin: 0 18px 17px; padding: 10px 12px; border-radius: 9px; font-size: 10px; line-height: 1.45; }
.guia-seleccion { color: #5e6880; border: 1px solid #e0dcf8; background: #faf9ff; }
.guia-seleccion svg { flex: 0 0 auto; color: var(--marca); }
.todos-al-dia { color: #087a61; border: 1px solid #cce8df; background: #f5fcf9; }
.todos-al-dia > span { display: flex; flex-direction: column; }
.todos-al-dia small { margin-top: 2px; color: #5f786f; }
.mensaje { display: flex; align-items: flex-start; gap: 9px; padding: 11px 13px; border: 1px solid transparent; border-radius: 10px; font-size: 11px; }
.mensaje svg { flex: 0 0 auto; }
.estado-error { color: var(--error); border-color: var(--error-borde); background: var(--error-suave); }
.estado-aviso { color: #9a6511; border-color: #f0dec0; background: var(--alerta-suave); }
.liquidacion-simple { overflow: hidden; border: 1px solid #dce3ec; border-radius: 15px; background: #fff; box-shadow: 0 7px 26px rgb(30 41 59 / .055); }
.cabecera-liquidacion { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 18px 20px; border-bottom: 1px solid #e8ecf2; background: linear-gradient(120deg, #fff, #f8f6ff); }
.cabecera-liquidacion h2 { color: #172033; font-size: 17px; }
.cabecera-liquidacion > div > p:last-child { margin-top: 4px; color: #738096; font-size: 9px; }
.total-liquidacion { display: flex; flex-direction: column; align-items: flex-end; min-width: 180px; padding-left: 20px; border-left: 1px solid #ddd8f8; }
.total-liquidacion small { color: #6d6788; font-size: 9px; font-weight: 700; }
.total-liquidacion strong { margin-top: 3px; color: var(--marca-fuerte); font-size: 25px; letter-spacing: -.035em; }
.resumen-liquidacion { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1px; border-bottom: 1px solid #e8ecf2; background: #e8ecf2; }
.resumen-liquidacion > div { display: flex; align-items: center; gap: 9px; padding: 12px 16px; background: #fbfcfe; }
.resumen-icono { display: grid; place-items: center; flex: 0 0 32px; height: 32px; border-radius: 9px; color: var(--marca); background: var(--marca-suave); }
.resumen-icono.medio { color: #9a6511; background: var(--alerta-suave); }
.resumen-icono.libera { color: #087a61; background: var(--exito-suave); }
.resumen-liquidacion > div > span:last-child { display: flex; flex-direction: column; }
.resumen-liquidacion small { color: #738096; font-size: 8px; }
.resumen-liquidacion strong { margin-top: 2px; color: #344054; font-size: 10px; }
.cuentas-cobradas { margin: 20px; overflow: hidden; border: 1px solid #dce2ea; border-radius: 14px; background: #fff; }
.cuentas-titulo { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 18px; border-bottom: 1px solid #dfe4eb; color: #344054; background: #f7f9fc; }
.cuentas-titulo > span { display: inline-flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 800; letter-spacing: .02em; text-transform: uppercase; }
.cuentas-titulo > span svg { color: var(--marca); }
.cuentas-titulo small { color: #526075; font-size: 13px; font-weight: 600; }
.cuentas-cobradas ul { display: flex; flex-direction: column; margin: 0; padding: 0; list-style: none; }
.cuentas-cobradas li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: start; gap: 15px; padding: 18px; border-bottom: 1px solid #e5e9ef; }
.cuentas-cobradas li:last-child { border-bottom: 0; }
.cuentas-cobradas li.cuenta-vencida { border-left: 4px solid #e54867; padding-left: 14px; background: linear-gradient(90deg, #fff8fa 0, #fff 22%); }
.cuenta-icono { display: grid; place-items: center; width: 44px; height: 44px; border-radius: 12px; color: #3d6488; background: #eaf3fb; }
.cuenta-icono.atrasada { color: var(--error); background: var(--error-suave); }
.cuenta-datos { display: flex; flex-direction: column; min-width: 0; }
.cuenta-identidad { display: flex; align-items: center; flex-wrap: wrap; gap: 9px 12px; }
.cuenta-identidad > strong { color: #1d2939; font-size: 16px; line-height: 1.35; }
.estado-cuenta { display: inline-flex; align-items: center; gap: 5px; width: fit-content; padding: 5px 9px; border-radius: 999px; font-size: 13px; font-weight: 800; line-height: 1.2; }
.estado-cuenta.vencida { color: #b42343; background: #ffe8ed; }
.estado-cuenta.al-dia { color: #087a61; background: #e1f5ef; }
.fecha-vencimiento { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px; margin-top: 8px; color: #526075; font-size: 14px; }
.fecha-vencimiento strong { color: #344054; font-size: 14px; }
.desglose-recargo { display: flex; flex-wrap: wrap; gap: 8px 24px; margin-top: 12px; padding-top: 11px; border-top: 1px dashed #e0e5ec; color: #526075; font-size: 14px; }
.desglose-recargo span { display: inline-flex; flex-wrap: wrap; gap: 5px; }
.desglose-recargo strong { color: #344054; }
.desglose-recargo span:last-child strong { color: #b42343; }
.sin-recargo { margin-top: 10px; color: #087a61; font-size: 14px; font-weight: 600; }
.cuenta-total { display: flex; flex-direction: column; align-items: flex-end; min-width: 135px; padding: 10px 12px; border-radius: 11px; color: #1d2939; background: #f4f1ff; white-space: nowrap; }
.cuenta-total small { color: #5f6b7c; font-size: 12px; font-weight: 700; }
.cuenta-total strong { margin-top: 3px; font-size: 20px; line-height: 1.25; }
.confirmar-pago { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 20px; border-top: 1px solid #e8ecf2; background: #f8fafc; }
.confirmar-pago > span { display: flex; align-items: center; gap: 8px; color: var(--exito); }
.confirmar-pago > span > span { display: flex; flex-direction: column; }
.confirmar-pago strong { color: #344054; font-size: 14px; }
.confirmar-pago small { margin-top: 3px; color: #64748b; font-size: 13px; }
.grande { padding: 11px 16px; font-size: 12px; }
.liquidacion-detallada { gap: 16px; }
.detalle-encabezado { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding-bottom: 12px; border-bottom: 1px solid var(--linea); }
.detalle-encabezado > strong { color: var(--marca-fuerte); font-size: 20px; }
.total { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
.detalle-total { padding-top: 13px; border-top: 1px solid var(--linea); }
.desglose { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
.pago-exitoso { align-items: center; color: #087a61; border-color: #bfe2d8; background: var(--exito-suave); }
.pago-exitoso > span { display: flex; flex-direction: column; }
.pago-exitoso small { margin-top: 2px; color: #5f786f; font-size: 9px; }
.modal-fondo { position: fixed; z-index: 1000; inset: 0; display: grid; place-items: center; padding: 20px; background: rgb(15 23 42 / .58); backdrop-filter: blur(3px); }
.modal-confirmacion { width: min(650px, 100%); max-height: calc(100vh - 40px); overflow: auto; border: 1px solid #d9deea; border-radius: 20px; outline: none; background: #fff; box-shadow: 0 28px 80px rgb(15 23 42 / .28); }
.modal-cabecera { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 13px; padding: 20px 22px; border-bottom: 1px solid #e5e9f0; background: linear-gradient(120deg, #faf9ff, #fff); }
.modal-icono { display: grid; place-items: center; width: 48px; height: 48px; border-radius: 14px; color: var(--marca); background: var(--marca-suave); }
.modal-cabecera > span:nth-child(2) { display: flex; flex-direction: column; }
.modal-cabecera small { color: #667085; font-size: 13px; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; }
.modal-cabecera h2 { margin-top: 3px; color: #172033; font-size: 22px; }
.cerrar-modal { display: grid; place-items: center; width: 40px; height: 40px; border: 1px solid #dde2ea; border-radius: 11px; color: #526075; background: #fff; cursor: pointer; }
.cerrar-modal:hover { color: #273248; background: #f3f5f8; }
.modal-contenido { display: flex; flex-direction: column; gap: 17px; padding: 21px 22px; }
.instruccion-principal { color: #475467; font-size: 16px; line-height: 1.55; }
.instruccion-principal strong { color: #273248; }
.resumen-confirmacion { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 14px 24px; padding: 16px 18px; border: 1px solid #e1ddf6; border-radius: 14px; background: #faf9ff; }
.resumen-confirmacion > span { display: flex; flex-direction: column; }
.resumen-confirmacion small { color: #667085; font-size: 13px; font-weight: 700; }
.resumen-confirmacion strong { margin-top: 3px; color: #273248; font-size: 16px; }
.resumen-confirmacion .importe-confirmacion { align-items: flex-end; }
.resumen-confirmacion .importe-confirmacion strong { color: var(--marca-fuerte); font-size: 24px; }
.verificacion-yape { overflow: hidden; border: 1px solid #d8d1ff; border-radius: 14px; }
.verificacion-yape > header { display: flex; align-items: center; gap: 11px; padding: 14px 16px; color: var(--marca); background: #f3f0ff; }
.verificacion-yape > header > span { display: flex; flex-direction: column; }
.verificacion-yape > header strong { color: #30265f; font-size: 16px; }
.verificacion-yape > header small { margin-top: 2px; color: #625990; font-size: 13px; }
.verificacion-yape ul { display: flex; flex-direction: column; gap: 10px; margin: 0; padding: 15px 18px 6px; list-style: none; }
.verificacion-yape li { display: flex; align-items: flex-start; gap: 9px; color: #475467; font-size: 14px; line-height: 1.45; }
.verificacion-yape li svg { flex: 0 0 auto; margin-top: 2px; color: #087a61; }
.verificacion-yape li strong { color: #273248; }
.verificacion-bancaria { overflow: hidden; border: 1px solid #cfe2e5; border-radius: 14px; }
.verificacion-bancaria > header { display: flex; align-items: center; gap: 11px; padding: 14px 16px; color: #087a78; background: #edf9f8; }
.verificacion-bancaria.transferencia { border-color: #cdddec; }
.verificacion-bancaria.transferencia > header { color: #315f88; background: #eef5fb; }
.verificacion-bancaria > header > span { display: flex; flex-direction: column; }
.verificacion-bancaria > header strong { color: #193d43; font-size: 16px; }
.verificacion-bancaria.transferencia > header strong { color: #253f58; }
.verificacion-bancaria > header small { margin-top: 2px; color: #526b70; font-size: 13px; line-height: 1.4; }
.verificacion-bancaria ul { display: flex; flex-direction: column; gap: 10px; margin: 0; padding: 15px 18px 6px; list-style: none; }
.verificacion-bancaria li { display: flex; align-items: flex-start; gap: 9px; color: #475467; font-size: 14px; line-height: 1.45; }
.verificacion-bancaria li svg { flex: 0 0 auto; margin-top: 2px; color: #087a61; }
.datos-bancarios { display: grid; grid-template-columns: 1fr 1fr; gap: 13px; padding: 12px 18px 17px; }
.datos-bancarios label { display: flex; flex-direction: column; gap: 6px; }
.datos-bancarios label > span:first-child { color: #344054; font-size: 14px; font-weight: 750; }
.datos-bancarios input { width: 100%; min-height: 46px; border: 1px solid #c5d4dd; border-radius: 10px; color: #273248; background: #fff; font-size: 15px; }
.datos-bancarios input:focus { border-color: #168d89; outline: 3px solid rgb(22 141 137 / .13); }
.datos-bancarios input[aria-invalid="true"] { border-color: var(--error); }
.datos-bancarios small { color: #667085; font-size: 12px; line-height: 1.4; }
.campo-codigo { display: flex; flex-direction: column; gap: 6px; padding: 12px 18px 17px; }
.campo-codigo > span:first-child { color: #344054; font-size: 14px; font-weight: 750; }
.campo-codigo input { width: 150px; min-height: 48px; border: 1px solid #c8c2e8; border-radius: 11px; color: #20184e; background: #fff; font-size: 22px; font-weight: 800; letter-spacing: .28em; text-align: center; }
.campo-codigo input:focus { border-color: var(--marca); outline: 3px solid rgb(102 72 255 / .14); }
.campo-codigo input[aria-invalid="true"] { border-color: var(--error); }
.campo-codigo small { color: #667085; font-size: 13px; }
.error-campo, .error-confirmacion { color: #b42343; font-size: 13px; font-weight: 700; }
.verificacion-otro { display: flex; align-items: center; gap: 12px; padding: 15px 16px; border: 1px solid #dce4ed; border-radius: 13px; color: #3d6488; background: #f6f9fc; }
.verificacion-otro > span { display: flex; flex-direction: column; }
.verificacion-otro strong { color: #273248; font-size: 15px; }
.verificacion-otro small { margin-top: 3px; color: #64748b; font-size: 13px; line-height: 1.4; }
.confirmacion-check { display: flex; align-items: flex-start; gap: 12px; padding: 15px 16px; border: 2px solid #cde5dc; border-radius: 13px; background: #f6fcfa; cursor: pointer; }
.confirmacion-check.invalida { border-color: #efb8c4; background: #fff7f9; }
.confirmacion-check input { flex: 0 0 auto; width: 20px; height: 20px; margin-top: 1px; accent-color: var(--exito); }
.confirmacion-check > span { display: flex; flex-direction: column; }
.confirmacion-check strong { color: #1d3f36; font-size: 15px; }
.confirmacion-check small { margin-top: 3px; color: #526b64; font-size: 13px; }
.modal-acciones { display: flex; justify-content: flex-end; gap: 11px; padding: 16px 22px; border-top: 1px solid #e5e9f0; background: #f8fafc; }
.boton-volver, .boton-confirmar { min-height: 46px; padding: 11px 17px; border-radius: 11px; font-size: 14px; font-weight: 750; }
.boton-volver { border: 1px solid #d8dee8; color: #344054; background: #fff; cursor: pointer; }
.boton-confirmar { display: inline-flex; align-items: center; justify-content: center; gap: 9px; }
.cargador.boton { width: 17px; height: 17px; border-color: rgb(255 255 255 / .45); border-top-color: #fff; }
@media (max-width: 780px) {
  .cabecera-pagina { align-items: flex-start; flex-direction: column; }
  .pasos-pago { width: 100%; justify-content: space-between; }
  .controles-pago, .resumen-liquidacion { grid-template-columns: 1fr; }
  .cabecera-liquidacion { align-items: flex-start; flex-direction: column; }
  .total-liquidacion { align-items: flex-start; min-width: 0; padding: 0; border-left: 0; }
  .confirmar-pago { align-items: stretch; flex-direction: column; }
}
@media (max-width: 520px) {
  .icono-titulo { display: none; }
  .pasos-pago span { padding-inline: 5px; }
  .encabezado-seccion { align-items: flex-start; flex-direction: column; }
  .controles-pago { padding: 14px; }
  .cuentas-cobradas { margin-inline: 14px; }
  .cuentas-titulo { align-items: flex-start; flex-direction: column; gap: 4px; }
  .cuentas-cobradas li { grid-template-columns: auto minmax(0, 1fr); }
  .cuenta-total { grid-column: 1 / -1; align-items: flex-start; width: 100%; margin-top: 2px; }
  .modal-fondo { padding: 0; place-items: end center; }
  .modal-confirmacion { max-height: 94vh; border-radius: 20px 20px 0 0; }
  .modal-cabecera, .modal-contenido, .modal-acciones { padding-inline: 16px; }
  .resumen-confirmacion { grid-template-columns: 1fr; }
  .resumen-confirmacion .importe-confirmacion { align-items: flex-start; }
  .datos-bancarios { grid-template-columns: 1fr; }
  .modal-acciones { flex-direction: column-reverse; }
  .boton-volver, .boton-confirmar { width: 100%; }
}
</style>
