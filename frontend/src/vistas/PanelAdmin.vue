<script setup>
// Panel del dueño de la tienda: registra a su equipo de vendedores y consulta los clientes.
import { computed, onMounted, ref } from 'vue'
import {
  AlertCircle, CheckCircle2, Eye, EyeOff, Info, KeyRound, Power,
  PowerOff, ShieldCheck, UserPlus, UsersRound,
} from 'lucide-vue-next'
import { admin } from '../api'
import MarcoCuenta from '../components/MarcoCuenta.vue'
import { sesion } from '../sesion'
import ClientesAdmin from './ClientesAdmin.vue'

const vendedores = ref([])
const usuario = ref('')
const clave = ref('')
const error = ref('')
const mensaje = ref('')
const cargando = ref(false)
const guardando = ref(false)
const restableciendo = ref(null)
const claveNueva = ref('')
const mostrarClave = ref(false)
const mostrarClaveNueva = ref(false)

const vendedoresActivos = computed(() => vendedores.value.filter((v) => v.activo).length)
const claveLista = computed(() => clave.value.length >= 12)
const usuarioNormalizado = computed(() => usuario.value.trim().normalize('NFC'))
const errorUsuario = computed(() => {
  if (!usuarioNormalizado.value) return ''
  if (![...usuarioNormalizado.value].every((caracter) => /[\p{L}\p{N}_.-]/u.test(caracter))) {
    return 'Usa letras, números, punto, guion o guion bajo.'
  }
  if (usuarioNormalizado.value.length < 3) return 'Debe tener al menos 3 caracteres.'
  return ''
})
const usuarioListo = computed(() => usuarioNormalizado.value.length >= 3 && !errorUsuario.value)

const fechaCorta = (iso) => (iso ? new Date(iso).toLocaleDateString('es-PE') : '—')

async function cargar() {
  cargando.value = true
  try { vendedores.value = await admin.vendedores() }
  catch (e) { error.value = e.message }
  finally { cargando.value = false }
}

async function crear() {
  error.value = ''; mensaje.value = ''; guardando.value = true
  try {
    const nuevo = await admin.crearVendedor({ usuario: usuarioNormalizado.value, clave: clave.value })
    mensaje.value = `Vendedor ${nuevo.usuario} registrado. Entrégale su usuario y su contraseña inicial.`
    usuario.value = ''; clave.value = ''
    await cargar()
  } catch (e) { error.value = e.message }
  finally { guardando.value = false }
}

async function alternar(v) {
  error.value = ''; mensaje.value = ''
  try {
    await admin.cambiarEstadoVendedor(v.id, !v.activo)
    mensaje.value = `${v.usuario} ahora está ${v.activo ? 'inactivo y ya no puede ingresar' : 'activo'}.`
    await cargar()
  } catch (e) { error.value = e.message }
}

function abrirRestablecer(v) {
  restableciendo.value = restableciendo.value === v.id ? null : v.id
  claveNueva.value = ''
  mostrarClaveNueva.value = false
}

async function restablecer(v) {
  error.value = ''; mensaje.value = ''
  try {
    await admin.restablecerClave(v.id, claveNueva.value)
    mensaje.value = `Se cambió la contraseña de ${v.usuario}. Entrégale la nueva.`
    restableciendo.value = null
  } catch (e) { error.value = e.message }
}

onMounted(cargar)
</script>

<template>
  <MarcoCuenta titulo="Administración de la tienda" :subtitulo="`${sesion.tienda} · ${sesion.usuario}`">
    <template #encabezado>
      <section class="hero-admin">
        <div class="hero-contenido">
          <span class="sobrelinea"><ShieldCheck :size="14" aria-hidden="true" />Panel del dueño</span>
          <h1>Administración de la tienda</h1>
          <p>Organiza a tu equipo y consulta los clientes de <strong>{{ sesion.tienda }}</strong> desde un solo lugar.</p>
        </div>
        <div class="resumen-equipo" aria-label="Resumen del equipo">
          <div><span>{{ vendedoresActivos }}</span><small>vendedores activos</small></div>
          <div><span>{{ vendedores.length }}</span><small>cuentas registradas</small></div>
        </div>
      </section>
    </template>

    <aside class="guia-rol">
      <span class="icono-guia"><Info :size="20" aria-hidden="true" /></span>
      <div>
        <strong>Esta cuenta administra; no registra ventas</strong>
        <p>Crea una cuenta de vendedor y entra con ella para vender o cobrar. El equipo comparte los clientes y cada operación conserva el nombre de quien la registró.</p>
      </div>
    </aside>

    <div v-if="error" class="mensaje estado-error" role="alert"><AlertCircle :size="19" aria-hidden="true" /><span>{{ error }}</span></div>
    <div v-if="mensaje" class="mensaje estado-exito" role="status"><CheckCircle2 :size="19" aria-hidden="true" /><span>{{ mensaje }}</span></div>

    <section class="panel panel-registro">
      <div class="introduccion-seccion">
        <span class="icono-seccion violeta"><UserPlus :size="21" aria-hidden="true" /></span>
        <div>
          <span class="paso">NUEVA CUENTA</span>
          <h2>Registrar vendedor</h2>
          <p>Crea un acceso individual para identificar correctamente sus ventas y pagos.</p>
        </div>
      </div>
      <form class="formulario" @submit.prevent="crear">
        <label class="campo campo-usuario">
          <span>Usuario</span>
          <input v-model="usuario" required minlength="3" maxlength="60" autocomplete="off" placeholder="Ej.: José o caja1" :class="{ 'entrada-invalida': errorUsuario }" :aria-invalid="Boolean(errorUsuario)" />
          <small v-if="errorUsuario" class="incorrecto"><AlertCircle :size="13" aria-hidden="true" />{{ errorUsuario }}</small>
          <small v-else :class="{ correcto: usuarioListo }"><CheckCircle2 v-if="usuarioListo" :size="13" aria-hidden="true" />Se permiten tildes y ñ.</small>
        </label>
        <label class="campo campo-clave">
          <span>Contraseña inicial</span>
          <span class="control-clave">
            <input v-model="clave" :type="mostrarClave ? 'text' : 'password'" required minlength="12" maxlength="128" autocomplete="new-password" placeholder="Mínimo 12 caracteres" />
            <button type="button" class="ver-clave" :aria-label="mostrarClave ? 'Ocultar contraseña' : 'Mostrar contraseña'" @click="mostrarClave = !mostrarClave">
              <EyeOff v-if="mostrarClave" :size="17" aria-hidden="true" />
              <Eye v-else :size="17" aria-hidden="true" />
            </button>
          </span>
          <small :class="{ correcto: claveLista }"><CheckCircle2 :size="13" aria-hidden="true" />{{ claveLista ? 'Longitud segura alcanzada' : 'Debe tener al menos 12 caracteres' }}</small>
        </label>
        <button class="primario boton-registrar" :disabled="guardando || !usuarioListo || !claveLista">
          <UserPlus :size="17" aria-hidden="true" />{{ guardando ? 'Registrando…' : 'Registrar vendedor' }}
        </button>
      </form>
    </section>

    <section class="panel panel-listado">
      <header class="cabecera-seccion">
        <div class="introduccion-seccion">
          <span class="icono-seccion menta"><UsersRound :size="21" aria-hidden="true" /></span>
          <div>
            <span class="paso">EQUIPO</span>
            <h2>Vendedores de mi tienda</h2>
            <p>Administra quién puede ingresar y recupera su acceso cuando sea necesario.</p>
          </div>
        </div>
        <span v-if="!cargando" class="contador">{{ vendedores.length }} {{ vendedores.length === 1 ? 'cuenta' : 'cuentas' }}</span>
      </header>
      <div v-if="cargando" class="estado-vacio"><span class="cargador"></span><strong>Cargando equipo…</strong></div>
      <div v-else-if="!vendedores.length" class="estado-vacio">
        <span class="icono-vacio"><UsersRound :size="25" aria-hidden="true" /></span>
        <strong>Todavía no hay vendedores</strong>
        <p>Registra la primera cuenta en el formulario superior.</p>
      </div>
      <div v-else class="tabla-scroll">
        <table class="tabla-equipo">
          <thead><tr><th>Vendedor</th><th>Estado</th><th>Registrado</th><th class="acciones-titulo">Acciones</th></tr></thead>
          <tbody>
            <template v-for="v in vendedores" :key="v.id">
              <tr>
                <td>
                  <span class="vendedor">
                    <span class="avatar-vendedor">{{ v.usuario.slice(0, 1).toUpperCase() }}</span>
                    <span><strong>{{ v.usuario }}</strong><small>Cuenta de vendedor</small></span>
                  </span>
                </td>
                <td><span class="estado-cuenta" :class="{ inactivo: !v.activo }"><i></i>{{ v.activo ? 'Activo' : 'Inactivo' }}</span></td>
                <td class="suave">{{ fechaCorta(v.creado_en) }}</td>
                <td>
                  <span class="acciones-tabla">
                    <button class="accion-tabla" @click="abrirRestablecer(v)"><KeyRound :size="15" aria-hidden="true" />Restablecer clave</button>
                    <button class="accion-tabla" :class="v.activo ? 'peligro' : 'activar'" @click="alternar(v)">
                      <PowerOff v-if="v.activo" :size="15" aria-hidden="true" />
                      <Power v-else :size="15" aria-hidden="true" />
                      {{ v.activo ? 'Desactivar' : 'Activar' }}
                    </button>
                  </span>
                </td>
              </tr>
              <tr v-if="restableciendo === v.id" class="fila-restablecer">
                <td colspan="4">
                  <form class="restablecer" @submit.prevent="restablecer(v)">
                    <span class="restablecer-texto"><KeyRound :size="18" aria-hidden="true" /><span><strong>Nueva contraseña para {{ v.usuario }}</strong><small>Debe tener al menos 12 caracteres.</small></span></span>
                    <span class="control-clave clave-restablecer">
                      <input v-model="claveNueva" :type="mostrarClaveNueva ? 'text' : 'password'" minlength="12" maxlength="128" required autocomplete="new-password" placeholder="Escribe la nueva contraseña" />
                      <button type="button" class="ver-clave" :aria-label="mostrarClaveNueva ? 'Ocultar contraseña' : 'Mostrar contraseña'" @click="mostrarClaveNueva = !mostrarClaveNueva">
                        <EyeOff v-if="mostrarClaveNueva" :size="17" aria-hidden="true" /><Eye v-else :size="17" aria-hidden="true" />
                      </button>
                    </span>
                    <span class="acciones-restablecer"><button class="primario">Guardar contraseña</button><button type="button" @click="restableciendo = null">Cancelar</button></span>
                  </form>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
    </section>

    <ClientesAdmin />
  </MarcoCuenta>
</template>

<style scoped>
.hero-admin {
  position: relative; display: flex; align-items: center; justify-content: space-between; gap: 28px; overflow: hidden;
  min-height: 154px; padding: 28px 30px; border: 1px solid #ddd5ff; border-radius: 20px;
  color: #fff; background: linear-gradient(120deg, #25175f 0%, #4b2dd8 58%, #6848f7 100%); box-shadow: 0 15px 35px rgb(69 39 217 / .16);
}
.hero-admin::after { content: ''; position: absolute; right: -75px; top: -125px; width: 310px; height: 310px; border: 1px solid rgb(255 255 255 / .13); border-radius: 50%; box-shadow: 0 0 0 42px rgb(255 255 255 / .04), 0 0 0 84px rgb(255 255 255 / .025); }
.hero-contenido { position: relative; z-index: 1; max-width: 650px; }
.sobrelinea { display: inline-flex; align-items: center; gap: 6px; margin-bottom: 9px; color: #d9d1ff; font-size: 10px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }
.hero-admin h1 { font-size: clamp(25px, 3vw, 32px); letter-spacing: -.035em; }
.hero-admin p { max-width: 610px; margin-top: 7px; color: rgb(255 255 255 / .77); line-height: 1.55; }
.hero-admin p strong { color: #fff; }
.resumen-equipo { position: relative; z-index: 1; display: grid; grid-template-columns: repeat(2, minmax(112px, 1fr)); min-width: 270px; overflow: hidden; border: 1px solid rgb(255 255 255 / .16); border-radius: 14px; background: rgb(255 255 255 / .1); backdrop-filter: blur(8px); }
.resumen-equipo div { display: flex; flex-direction: column; padding: 18px; }
.resumen-equipo div + div { border-left: 1px solid rgb(255 255 255 / .14); }
.resumen-equipo span { font-size: 26px; font-weight: 800; line-height: 1; }
.resumen-equipo small { margin-top: 7px; color: rgb(255 255 255 / .7); font-size: 10px; line-height: 1.3; text-transform: uppercase; }
.guia-rol { display: flex; gap: 12px; align-items: flex-start; padding: 14px 16px; border: 1px solid #dbe7fb; border-radius: 13px; background: #f5f8ff; color: #2c4778; }
.icono-guia { display: grid; place-items: center; flex: 0 0 36px; width: 36px; height: 36px; border-radius: 10px; color: #3568bf; background: #e5edfc; }
.guia-rol strong { display: block; color: #20395f; font-size: 13px; }
.guia-rol p { margin-top: 3px; color: #5d7192; font-size: 12px; line-height: 1.5; }
.mensaje { display: flex; align-items: flex-start; gap: 9px; padding: 12px 14px; border: 1px solid transparent; border-radius: 11px; font-size: 13px; line-height: 1.45; }
.mensaje svg { flex: 0 0 auto; margin-top: 1px; }
.estado-error { color: var(--error); border-color: var(--error-borde); background: var(--error-suave); }
.estado-exito { color: #08795d; border-color: #bfeadd; background: var(--exito-suave); }
.panel { padding: 0; overflow: hidden; border-radius: 16px; }
.panel-registro { display: grid; grid-template-columns: minmax(250px, .72fr) minmax(520px, 1.8fr); gap: 0; }
.introduccion-seccion { display: flex; align-items: flex-start; gap: 12px; }
.panel-registro > .introduccion-seccion { padding: 23px; border-right: 1px solid var(--linea); background: var(--panel-suave); }
.icono-seccion { display: grid; place-items: center; flex: 0 0 42px; width: 42px; height: 42px; border-radius: 12px; }
.icono-seccion.violeta { color: var(--marca); background: var(--marca-suave); }
.icono-seccion.menta { color: #078568; background: var(--exito-suave); }
.paso { color: var(--marca); font-size: 9px; font-weight: 800; letter-spacing: .12em; }
.introduccion-seccion h2 { margin-top: 3px; font-size: 17px; }
.introduccion-seccion p { max-width: 470px; margin-top: 4px; color: var(--suave); font-size: 12px; line-height: 1.45; }
.formulario { display: grid; grid-template-columns: minmax(170px, .8fr) minmax(250px, 1.2fr) auto; gap: 14px; align-items: end; padding: 22px; }
.campo small { display: flex; align-items: center; gap: 4px; min-height: 16px; color: var(--suave); font-size: 10px; font-weight: 400; }
.campo small.correcto { color: var(--exito); }
.campo small.incorrecto { color: var(--error); }
.campo input.entrada-invalida { border-color: var(--error); background: #fffafb; }
.control-clave { position: relative; display: block; }
.control-clave input { padding-right: 40px; }
.ver-clave { position: absolute; top: 50%; right: 5px; display: grid; place-items: center; width: 30px; height: 30px; padding: 0; border: 0; transform: translateY(-50%); color: var(--suave); background: transparent; box-shadow: none; }
.ver-clave:hover { color: var(--marca); background: var(--marca-suave); }
.boton-registrar { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 36px; margin-bottom: 20px; white-space: nowrap; }
.cabecera-seccion { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 20px 22px; border-bottom: 1px solid var(--linea); }
.contador { flex: 0 0 auto; padding: 5px 10px; border-radius: 999px; color: var(--marca); background: var(--marca-suave); font-size: 10px; font-weight: 800; }
.panel-listado .tabla-scroll { padding: 0 14px 12px; }
.tabla-equipo th { padding: 11px 10px; font-size: 10px; letter-spacing: .06em; text-transform: uppercase; }
.tabla-equipo td { padding: 12px 10px; vertical-align: middle; }
.tabla-equipo tbody tr:last-child td { border-bottom: none; }
.acciones-titulo { text-align: right; }
.vendedor { display: flex; align-items: center; gap: 10px; }
.avatar-vendedor { display: grid; place-items: center; flex: 0 0 34px; width: 34px; height: 34px; border-radius: 10px; color: var(--marca); background: var(--marca-suave); font-size: 12px; font-weight: 800; }
.vendedor > span:last-child { display: flex; flex-direction: column; }
.vendedor strong { font-size: 13px; }
.vendedor small { margin-top: 2px; color: var(--suave); font-size: 10px; }
.estado-cuenta { display: inline-flex; align-items: center; gap: 6px; padding: 4px 9px; border-radius: 999px; color: #08795d; background: var(--exito-suave); font-size: 10px; font-weight: 800; }
.estado-cuenta i { width: 6px; height: 6px; border-radius: 50%; background: var(--exito); }
.estado-cuenta.inactivo { color: var(--suave); background: var(--gris-suave); }
.estado-cuenta.inactivo i { background: #9995ad; }
.acciones-tabla { display: flex; justify-content: flex-end; gap: 6px; }
.accion-tabla { display: inline-flex; align-items: center; gap: 6px; padding: 6px 9px; color: var(--marca); font-size: 10px; background: #fff; }
.accion-tabla.peligro { color: #b33c57; }
.accion-tabla.peligro:hover { border-color: var(--error-borde); background: var(--error-suave); }
.accion-tabla.activar { color: var(--exito); }
.accion-tabla.activar:hover { border-color: #bfeadd; background: var(--exito-suave); }
.fila-restablecer td { padding: 0 10px 12px; background: #fff; }
.restablecer { display: grid; grid-template-columns: minmax(210px, 1fr) minmax(220px, 1fr) auto; gap: 12px; align-items: center; padding: 14px; border: 1px solid var(--lavanda-fuerte); border-radius: 12px; background: var(--panel-suave); }
.restablecer-texto { display: flex; align-items: center; gap: 9px; color: var(--marca); }
.restablecer-texto > span { display: flex; flex-direction: column; }
.restablecer-texto strong { color: var(--texto); font-size: 11px; }
.restablecer-texto small { margin-top: 2px; color: var(--suave); font-size: 9px; }
.acciones-restablecer { display: flex; gap: 6px; }
.acciones-restablecer button { white-space: nowrap; font-size: 10px; }
.estado-vacio { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 150px; padding: 28px; text-align: center; }
.estado-vacio p { margin-top: 4px; color: var(--suave); font-size: 12px; }
.icono-vacio { display: grid; place-items: center; width: 48px; height: 48px; margin-bottom: 10px; border-radius: 14px; color: var(--marca); background: var(--marca-suave); }
.cargador { width: 24px; height: 24px; margin-bottom: 10px; border: 3px solid var(--lavanda); border-top-color: var(--marca); border-radius: 50%; animation: girar .8s linear infinite; }
@keyframes girar { to { transform: rotate(360deg); } }
@media (max-width: 920px) {
  .hero-admin { align-items: flex-start; }
  .resumen-equipo { min-width: 230px; }
  .panel-registro { grid-template-columns: 1fr; }
  .panel-registro > .introduccion-seccion { border-right: 0; border-bottom: 1px solid var(--linea); }
  .formulario { grid-template-columns: 1fr 1fr; }
  .boton-registrar { grid-column: 1 / -1; margin: 0; }
  .restablecer { grid-template-columns: 1fr 1fr; }
  .acciones-restablecer { grid-column: 1 / -1; justify-content: flex-end; }
}
@media (max-width: 700px) {
  .hero-admin { flex-direction: column; min-height: auto; padding: 22px; }
  .resumen-equipo { width: 100%; min-width: 0; }
  .formulario { grid-template-columns: 1fr; }
  .cabecera-seccion { align-items: flex-start; }
  .restablecer { grid-template-columns: 1fr; }
  .acciones-restablecer { grid-column: auto; justify-content: stretch; }
  .acciones-restablecer button { flex: 1; }
}
</style>
