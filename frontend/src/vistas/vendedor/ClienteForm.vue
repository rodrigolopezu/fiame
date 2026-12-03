<script setup>
// Alta y edición de un cliente. Las condiciones de crédito se precargan con los
// valores por defecto de la tienda.
import { computed, onMounted, ref, watch } from 'vue'
import { AlertTriangle, CheckCircle2, CreditCard, UserRound } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import { api, vendedor } from '../../api'
import Ayuda from '../../components/Ayuda.vue'
import CampoTasa from '../../components/CampoTasa.vue'
import ConfirmarTasas from '../../components/ConfirmarTasas.vue'
import { dinero, tasa as fTasa } from '../../formato'
import { tasaSimple } from '../../lenguaje'
import { excesoTope } from '../../topes'
import { vista } from '../../vista'

const props = defineProps({ id: { type: String, default: null } })
const router = useRouter()
const editando = computed(() => !!props.id)
const datos = ref(null)
const puedeCambiarCiclo = ref(true)
const teas = ref({ compensatoria: null, moratoria: null })
const error = ref('')
const guardando = ref(false)
const documentoTocado = ref(false)
const avisoDocumento = ref('')
const telefonoTocado = ref(false)
const avisoTelefono = ref('')
const creditoUsado = ref('0.00')
const excesosPorConfirmar = ref(null)

const excesoNuevoLimite = computed(() => Math.max(
  0, Number(creditoUsado.value || 0) - Number(datos.value?.limite_credito || 0),
).toFixed(2))
const limiteMenorAUsado = computed(() => editando.value && Number(excesoNuevoLimite.value) > 0)

const REGLAS_DOCUMENTO = Object.freeze({
  DNI: {
    inputmode: 'numeric', maxlength: 8, pattern: '[0-9]{8}', placeholder: '12345678',
    ayuda: 'DNI: exactamente 8 números. No puede repetirse en la tienda.',
  },
  RUC: {
    inputmode: 'numeric', maxlength: 11, pattern: '[0-9]{11}', placeholder: '20123456789',
    ayuda: 'RUC: exactamente 11 números. No admite letras.',
  },
  CE: {
    inputmode: 'text', maxlength: 12,
    pattern: '[A-Z0-9][A-Z0-9-]{1,10}[A-Z0-9]', placeholder: 'N-12345678',
    ayuda: 'Carné de extranjería: de 3 a 12 letras, números o guion; sin guion al inicio ni al final.',
  },
})

const reglaDocumento = computed(() => REGLAS_DOCUMENTO[datos.value?.tipo_documento] || REGLAS_DOCUMENTO.DNI)
const errorDocumento = computed(() => {
  if (!datos.value) return ''
  const numero = datos.value.numero_documento
  if (!numero) return 'Ingresa el número de documento.'
  if (datos.value.tipo_documento === 'DNI' && !/^[0-9]{8}$/.test(numero)) {
    return 'El DNI debe tener exactamente 8 números.'
  }
  if (datos.value.tipo_documento === 'RUC' && !/^[0-9]{11}$/.test(numero)) {
    return 'El RUC debe tener exactamente 11 números.'
  }
  if (datos.value.tipo_documento === 'CE'
      && (numero.length < 3 || numero.length > 12 || !/^[A-Z0-9](?:[A-Z0-9-]*[A-Z0-9])$/.test(numero))) {
    return 'El carné de extranjería debe tener de 3 a 12 letras, números o guion, sin guion al inicio ni al final.'
  }
  return ''
})
const documentoValido = computed(() => Boolean(datos.value?.numero_documento) && !errorDocumento.value)
const mensajeDocumento = computed(() => avisoDocumento.value || (documentoTocado.value ? errorDocumento.value : ''))
const estadoDocumento = computed(() => {
  if (avisoDocumento.value) return 'advertencia'
  if (documentoTocado.value && errorDocumento.value) return 'error'
  if (documentoValido.value) return 'valido'
  return ''
})

const errorTelefono = computed(() => {
  const telefono = datos.value?.telefono || ''
  if (!telefono) return ''
  if (!/^[0-9]+$/.test(telefono) || telefono.length !== 9) {
    return 'El celular debe tener exactamente 9 números.'
  }
  if (!telefono.startsWith('9')) return 'El celular peruano debe comenzar con 9.'
  return ''
})
const telefonoValido = computed(() => Boolean(datos.value?.telefono) && !errorTelefono.value)
const mensajeTelefono = computed(() => avisoTelefono.value || (telefonoTocado.value ? errorTelefono.value : ''))
const estadoTelefono = computed(() => {
  if (avisoTelefono.value) return 'advertencia'
  if (telefonoTocado.value && errorTelefono.value) return 'error'
  if (telefonoValido.value) return 'valido'
  return ''
})

function tasaEntrada(t) {
  return { tipo: t.tipo, periodo: t.periodo, valor: String(t.valor), capitalizacion: t.capitalizacion }
}

function normalizarDocumento(tipo, valor) {
  const texto = String(valor || '')
  if (tipo === 'CE') return texto.toUpperCase().replace(/\s/g, '').replace(/[^A-Z0-9-]/g, '')
  return texto.replace(/\D/g, '')
}

function actualizarDocumento(evento) {
  const tipo = datos.value.tipo_documento
  const original = evento.target.value
  const sinEspacios = original.replace(/\s/g, '')
  const tieneCaracterInvalido = tipo === 'CE'
    ? /[^A-Za-z0-9-]/.test(sinEspacios)
    : /[^0-9]/.test(sinEspacios)
  avisoDocumento.value = tieneCaracterInvalido
    ? (tipo === 'CE'
        ? 'El carné solo admite letras, números y guion. El carácter ingresado se descartó.'
        : `El ${tipo} solo admite números. El carácter ingresado se descartó.`)
    : ''
  const normalizado = normalizarDocumento(tipo, original)
  evento.target.value = normalizado
  datos.value.numero_documento = normalizado
}

function formatearTelefono(valor) {
  const digitos = String(valor || '').replace(/\D/g, '')
  return [digitos.slice(0, 3), digitos.slice(3, 6), digitos.slice(6)]
    .filter(Boolean)
    .join(' ')
}

function actualizarTelefono(evento) {
  const original = evento.target.value
  const tieneCaracterInvalido = /[^0-9\s]/.test(original)
  const todosLosDigitos = original.replace(/\D/g, '')
  const excedeLongitud = todosLosDigitos.length > 9
  const telefono = todosLosDigitos.slice(0, 9)
  avisoTelefono.value = tieneCaracterInvalido
    ? 'El teléfono solo admite números y espacios. El carácter ingresado se descartó.'
    : (excedeLongitud ? 'El celular peruano solo puede tener 9 números.' : '')
  evento.target.value = formatearTelefono(telefono)
  datos.value.telefono = telefono
}

onMounted(async () => {
  try {
    if (editando.value) {
      const c = await vendedor.cliente(props.id)
      puedeCambiarCiclo.value = c.puede_cambiar_ciclo
      creditoUsado.value = c.linea.usado
      datos.value = {
        nombres: c.nombres, apellidos: c.apellidos, tipo_documento: c.tipo_documento,
        numero_documento: c.numero_documento, telefono: c.telefono || '', email: c.email || '',
        direccion: c.direccion || '', moneda: c.moneda, limite_credito: c.limite_credito, max_meses: c.max_meses,
        dia_corte: c.dia_corte, dia_pago: c.dia_pago,
        tasa_compensatoria: tasaEntrada(c.tasa_compensatoria), tasa_moratoria: tasaEntrada(c.tasa_moratoria),
      }
    } else {
      const { configuracion: cfg } = await vendedor.tienda()
      datos.value = {
        nombres: '', apellidos: '', tipo_documento: 'DNI', numero_documento: '', telefono: '', email: '',
        direccion: '', moneda: cfg.moneda, limite_credito: cfg.limite_credito, max_meses: cfg.max_meses,
        dia_corte: cfg.dia_corte, dia_pago: cfg.dia_pago,
        tasa_compensatoria: tasaEntrada(cfg.tasa_compensatoria), tasa_moratoria: tasaEntrada(cfg.tasa_moratoria),
      }
    }
  } catch (e) {
    error.value = e.message
  }
})

// TEA equivalente que se le informará al cliente (R14), calculada por el backend.
let temporizador
watch(() => datos.value && [datos.value.tasa_compensatoria, datos.value.tasa_moratoria], () => {
  clearTimeout(temporizador)
  temporizador = setTimeout(async () => {
    for (const clave of ['compensatoria', 'moratoria']) {
      try {
        const r = await api.tasa({ tasa: datos.value[`tasa_${clave}`] })
        teas.value[clave] = r.tea
      } catch { teas.value[clave] = null }
    }
  }, 300)
}, { deep: true })

watch(() => datos.value?.tipo_documento, (tipo, anterior) => {
  if (!datos.value || !tipo || tipo === anterior) return
  avisoDocumento.value = ''
  documentoTocado.value = Boolean(datos.value.numero_documento)
})

async function guardar(confirmado = false) {
  documentoTocado.value = true
  telefonoTocado.value = true
  if (errorDocumento.value || errorTelefono.value) return
  const excesos = ['compensatoria', 'moratoria']
    .map((clase) => excesoTope(datos.value[`tasa_${clase}`], datos.value.moneda, clase))
    .filter(Boolean)
  if (excesos.length && !confirmado) {
    excesosPorConfirmar.value = excesos
    return
  }
  excesosPorConfirmar.value = null
  guardando.value = true
  error.value = ''
  try {
    const c = editando.value ? await vendedor.editarCliente(props.id, datos.value) : await vendedor.crearCliente(datos.value)
    router.push(`/vendedor/clientes/${c.id}`)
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
      <div>
        <p class="sobretitulo">Clientes</p>
        <h1>{{ editando ? 'Editar cliente' : 'Nuevo cliente' }}</h1>
        <p class="descripcion-pagina">Completa la identidad, el contacto y las condiciones de crédito del cliente.</p>
      </div>
    </header>
    <p v-if="error" class="aviso" role="alert">{{ error }}</p>
    <form v-if="datos" class="formulario" autocomplete="off" @submit.prevent="guardar()">
      <section class="panel seccion-formulario seccion-personal">
        <header class="encabezado-seccion">
          <span class="icono-seccion icono-personal"><UserRound :size="20" aria-hidden="true" /></span>
          <div>
            <h2>Datos personales</h2>
            <p>Información de identidad y contacto.</p>
          </div>
        </header>
        <div class="grilla-personal">
          <label class="campo campo-nombres"><span>Nombres</span><input v-model="datos.nombres" autocomplete="given-name" required /></label>
          <label class="campo campo-apellidos"><span>Apellidos</span><input v-model="datos.apellidos" autocomplete="family-name" required /></label>
          <label class="campo campo-tipo-documento">
            <span>Tipo de documento</span>
            <select v-model="datos.tipo_documento">
              <option>DNI</option>
              <option value="CE">Carné de extranjería</option>
              <option>RUC</option>
            </select>
          </label>
          <label class="campo campo-documento">
            <span>N.° de documento <Ayuda :texto="reglaDocumento.ayuda" /></span>
            <span class="control-documento" :class="estadoDocumento">
              <input
                :value="datos.numero_documento"
                :inputmode="reglaDocumento.inputmode"
                :maxlength="reglaDocumento.maxlength"
                :pattern="reglaDocumento.pattern"
                :placeholder="reglaDocumento.placeholder"
                :aria-invalid="estadoDocumento === 'error'"
                :aria-describedby="mensajeDocumento ? 'documento-mensaje' : undefined"
                autocomplete="off"
                required
                @input="actualizarDocumento"
                @blur="documentoTocado = true"
                @invalid="documentoTocado = true"
              />
              <CheckCircle2 v-if="estadoDocumento === 'valido'" class="icono-estado valido" :size="18" aria-hidden="true" />
              <AlertTriangle v-else-if="estadoDocumento === 'error' || estadoDocumento === 'advertencia'" class="icono-estado" :class="estadoDocumento" :size="18" aria-hidden="true" />
            </span>
            <small
              v-if="mensajeDocumento"
              id="documento-mensaje"
              class="mensaje-campo"
              :class="estadoDocumento"
              aria-live="polite"
            >{{ mensajeDocumento }}</small>
          </label>
          <label class="campo campo-telefono">
            <span>Teléfono <Ayuda texto="Celular peruano: 9 números y comienza con 9. Se usará para compartir por WhatsApp el código de su estado de cuenta." /></span>
            <span class="control-telefono" :class="estadoTelefono">
              <span class="prefijo-telefono" aria-label="Código de país Perú, más 51">+51</span>
              <input
                :value="formatearTelefono(datos.telefono)"
                inputmode="tel"
                maxlength="11"
                placeholder="987 654 321"
                :aria-invalid="estadoTelefono === 'error'"
                :aria-describedby="mensajeTelefono ? 'telefono-mensaje' : undefined"
                autocomplete="tel-national"
                @input="actualizarTelefono"
                @blur="telefonoTocado = true"
              />
              <CheckCircle2 v-if="estadoTelefono === 'valido'" class="icono-estado valido" :size="18" aria-hidden="true" />
              <AlertTriangle v-else-if="estadoTelefono === 'error' || estadoTelefono === 'advertencia'" class="icono-estado" :class="estadoTelefono" :size="18" aria-hidden="true" />
            </span>
            <small
              v-if="mensajeTelefono"
              id="telefono-mensaje"
              class="mensaje-campo"
              :class="estadoTelefono"
              aria-live="polite"
            >{{ mensajeTelefono }}</small>
          </label>
          <label class="campo campo-correo"><span>Correo</span><input v-model="datos.email" type="email" autocomplete="email" /></label>
          <label class="campo campo-direccion"><span>Dirección</span><input v-model="datos.direccion" autocomplete="street-address" /></label>
        </div>
      </section>

      <section class="panel seccion-formulario seccion-credito">
        <header class="encabezado-seccion">
          <span class="icono-seccion icono-credito"><CreditCard :size="20" aria-hidden="true" /></span>
          <div>
            <h2>Condiciones de crédito</h2>
            <p>Define el límite, las fechas y las tasas que se aplicarán a las ventas nuevas.</p>
          </div>
        </header>
        <p v-if="!puedeCambiarCiclo" class="aviso info chico">El cliente tiene deuda pendiente: la moneda y los días de corte y pago no se pueden cambiar hasta que la cancele.</p>
        <div class="grilla grilla-credito">
          <label class="campo">
            <span>Moneda <Ayuda texto="Moneda en la que el cliente debe. Los productos en otra moneda se convierten con el tipo de cambio de la venta." /></span>
            <select v-model="datos.moneda" name="client_currency" autocomplete="off" :disabled="!puedeCambiarCiclo"><option value="PEN">Soles (PEN)</option><option value="USD">Dólares (USD)</option></select>
          </label>
          <label class="campo">
            <span>Límite de crédito <Ayuda texto="Deuda máxima permitida. Cada venta consume su precio de lista y se libera al pagar." /></span>
            <input v-model="datos.limite_credito" name="client_credit_limit" inputmode="decimal" autocomplete="off" required :class="{ 'limite-advertencia': limiteMenorAUsado }" />
            <small v-if="limiteMenorAUsado" class="mensaje-limite"><AlertTriangle :size="13" />La deuda actual supera este límite en {{ dinero(excesoNuevoLimite, datos.moneda) }}. El disponible quedará en {{ dinero('0.00', datos.moneda) }}.</small>
          </label>
          <label class="campo">
            <span>Máximo de cuotas <Ayuda texto="Número máximo de cuotas que se le puede dar (1 a 36)." /></span>
            <input v-model.number="datos.max_meses" name="maximum_installments" type="number" min="1" max="36" autocomplete="off" required />
          </label>
          <label class="campo">
            <span>Día de corte <Ayuda texto="Día del mes en que se cierra su ciclo (1 a 28)." /></span>
            <input v-model.number="datos.dia_corte" name="statement_cutoff_day" type="number" min="1" max="28" autocomplete="off" :disabled="!puedeCambiarCiclo" required />
          </label>
          <label class="campo">
            <span>Día de pago <Ayuda texto="Día del mes en que vence su estado de cuenta (1 a 28): la primera fecha con ese día después del corte." /></span>
            <input v-model.number="datos.dia_pago" name="statement_due_day" type="number" min="1" max="28" autocomplete="off" :disabled="!puedeCambiarCiclo" required />
          </label>
        </div>
        <div class="tasas-grid">
          <div class="tasa-bloque">
            <CampoTasa v-model="datos.tasa_compensatoria" :moneda="datos.moneda" clase="compensatoria" :titulo="vista.simple ? 'Interés por el crédito' : 'Tasa compensatoria'" />
            <p class="chico resumen-tasa">
              <template v-if="vista.simple">Equivale a <strong>{{ teas.compensatoria ? `${tasaSimple(teas.compensatoria)} al año` : '—' }}</strong>; así se le informa al cliente.</template>
              <template v-else>TEA equivalente informada al cliente: <strong>{{ teas.compensatoria ? fTasa(teas.compensatoria) : '—' }}</strong></template>
            </p>
          </div>
          <div class="tasa-bloque tasa-mora">
            <CampoTasa v-model="datos.tasa_moratoria" :moneda="datos.moneda" clase="moratoria" :titulo="vista.simple ? 'Recargo por atraso' : 'Tasa moratoria'" />
            <p class="chico resumen-tasa">
              <template v-if="vista.simple">Equivale a <strong>{{ teas.moratoria ? `${tasaSimple(teas.moratoria)} al año` : '—' }}</strong>.</template>
              <template v-else>TEA moratoria equivalente: <strong>{{ teas.moratoria ? fTasa(teas.moratoria) : '—' }}</strong></template>
            </p>
          </div>
        </div>
        <p v-if="editando" class="chico suave">Si cambias las tasas, solo aplican a las ventas nuevas: las anteriores conservan las condiciones con que se hicieron.</p>
      </section>

      <footer class="acciones-formulario">
        <p class="chico suave">Revisa los datos antes de continuar. Podrás actualizar la información del cliente más adelante.</p>
        <div class="fila">
          <button type="button" @click="router.back()">Cancelar</button>
          <button class="primario" :disabled="guardando">{{ guardando ? 'Guardando…' : (editando ? 'Guardar cambios' : 'Crear cliente') }}</button>
        </div>
      </footer>
    </form>
    <ConfirmarTasas v-if="excesosPorConfirmar" :excesos="excesosPorConfirmar" @confirmar="guardar(true)" @cancelar="excesosPorConfirmar = null" />
  </div>
</template>

<style scoped>
.pagina { display: flex; flex-direction: column; gap: 18px; width: 100%; max-width: 1180px; margin: 0 auto; padding-bottom: 24px; }
.formulario { display: flex; flex-direction: column; gap: 18px; }
.cabecera-pagina { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; padding: 2px 2px 0; }
.sobretitulo { color: #64748b; font-size: 11px; font-weight: 750; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 3px; }
h1 { font-size: 26px; color: #172033; }
.descripcion-pagina { color: #64748b; font-size: 13px; margin-top: 5px; }
.seccion-formulario { gap: 18px; padding: 20px; border-color: #e1e6ef; box-shadow: 0 8px 28px rgb(30 41 59 / 0.055); }
.seccion-personal { background: linear-gradient(180deg, #fff 0%, #fbfdff 100%); }
.seccion-credito { background: linear-gradient(180deg, #fff 0%, #fffdf9 100%); }
.encabezado-seccion { display: flex; align-items: center; gap: 11px; padding-bottom: 14px; border-bottom: 1px solid #e8ecf2; }
.encabezado-seccion h2 { color: #172033; font-size: 17px; }
.encabezado-seccion p { color: #64748b; font-size: 12px; margin-top: 2px; }
.icono-seccion { display: grid; place-items: center; flex: 0 0 38px; height: 38px; border-radius: 11px; }
.icono-personal { color: #2563a8; background: #eaf3fb; }
.icono-credito { color: #087a61; background: #e7f6f1; }
.grilla-personal { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 14px; align-items: start; }
.campo-nombres, .campo-apellidos { grid-column: span 3; }
.campo-tipo-documento { grid-column: span 2; }
.campo-documento { grid-column: span 4; }
.campo-telefono, .campo-correo, .campo-direccion { grid-column: span 4; }
.grilla-credito { grid-template-columns: repeat(5, minmax(140px, 1fr)); gap: 14px; }
.control-documento { position: relative; display: block; }
.control-documento input { padding-right: 36px; }
.control-documento.valido input { border-color: #5bbca1; background: #fbfffd; }
.control-documento.error input { border-color: var(--error); background: #fffafb; }
.control-documento.advertencia input { border-color: #dda94e; background: #fffdf7; }
.control-telefono { position: relative; display: flex; align-items: center; height: 36px; overflow: hidden; border: 1px solid var(--borde); border-radius: 9px; background: #fff; transition: border-color 0.15s, box-shadow 0.15s; }
.control-telefono:focus-within { border-color: var(--marca); box-shadow: 0 0 0 3px var(--marca-suave); }
.prefijo-telefono { display: grid; place-items: center; align-self: stretch; flex: 0 0 48px; color: #526075; font-size: 12px; font-weight: 700; border-right: 1px solid #e1e6ef; background: #f3f6f9; }
.control-telefono input { flex: 1; min-width: 0; height: 100%; padding-right: 36px; border: 0; border-radius: 0; background: transparent; box-shadow: none; }
.control-telefono input:focus { box-shadow: none; }
.control-telefono.valido { border-color: #5bbca1; background: #fbfffd; }
.control-telefono.error { border-color: var(--error); background: #fffafb; }
.control-telefono.advertencia { border-color: #dda94e; background: #fffdf7; }
.icono-estado { position: absolute; right: 10px; top: 50%; transform: translateY(-50%); pointer-events: none; }
.icono-estado.valido { color: var(--exito); }
.icono-estado.error { color: var(--error); }
.icono-estado.advertencia { color: var(--alerta); }
.mensaje-campo { display: block; min-height: 16px; font-size: 11px; font-weight: 600; line-height: 1.35; }
.mensaje-campo.error { color: var(--error); }
.mensaje-campo.advertencia { color: var(--alerta); }
.campo input.limite-advertencia { border-color: #dda94e; background: #fffdf7; }
.mensaje-limite { display: flex; align-items: flex-start; gap: 4px; margin-top: 3px; color: var(--alerta); font-size: 9px; font-weight: 650; line-height: 1.35; }
.mensaje-limite svg { flex: 0 0 auto; margin-top: 1px; }
.tasas-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.tasa-bloque { display: flex; flex-direction: column; gap: 10px; min-width: 0; padding: 14px; border: 1px solid #e1e7ee; border-radius: 12px; background: #f8fafc; }
.tasa-mora { background: #fffaf3; border-color: #f0e2c9; }
.tasa-bloque :deep(.tasa) { border: 0; padding: 0; }
.resumen-tasa { color: #526075; padding-top: 9px; border-top: 1px solid #e3e8ef; }
.acciones-formulario { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 16px; border: 1px solid #dde3ec; border-radius: 12px; background: #f8fafc; }
.acciones-formulario .primario { min-width: 138px; }
@media (max-width: 920px) {
  .campo-nombres, .campo-apellidos, .campo-tipo-documento, .campo-documento,
  .campo-telefono, .campo-correo, .campo-direccion { grid-column: span 6; }
  .grilla-credito { grid-template-columns: repeat(2, minmax(150px, 1fr)); }
  .tasas-grid { grid-template-columns: 1fr; }
}
@media (max-width: 600px) {
  .pagina { gap: 14px; }
  h1 { font-size: 23px; }
  .descripcion-pagina { max-width: 38ch; }
  .seccion-formulario { padding: 16px; }
  .grilla-personal { gap: 12px; }
  .campo-nombres, .campo-apellidos, .campo-tipo-documento, .campo-documento,
  .campo-telefono, .campo-correo, .campo-direccion { grid-column: 1 / -1; }
  .grilla-credito { grid-template-columns: 1fr; }
  .acciones-formulario { align-items: stretch; flex-direction: column; }
  .acciones-formulario .fila { justify-content: flex-end; }
}
</style>
