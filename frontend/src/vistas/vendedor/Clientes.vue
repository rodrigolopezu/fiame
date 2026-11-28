<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  AlertCircle, CalendarClock, Check, Phone, Search, UserPlus,
  UserRound, UsersRound, X,
} from 'lucide-vue-next'
import { vendedor } from '../../api'
import Semaforo from '../../components/Semaforo.vue'
import { dinero, fecha } from '../../formato'
import { vista } from '../../vista'

const clientes = ref([])
const buscar = ref('')
const verBajas = ref(false)
const error = ref('')
const cargando = ref(false)

async function cargar() {
  cargando.value = true
  error.value = ''
  try { clientes.value = await vendedor.clientes() } catch (e) { error.value = e.message }
  finally { cargando.value = false }
}

onMounted(cargar)

const filtrados = computed(() => {
  const q = buscar.value.trim().toLowerCase()
  return clientes.value.filter((c) =>
    (verBajas.value || c.estado === 'ACTIVO') &&
    (!q || c.nombre.toLowerCase().includes(q) || c.numero_documento.includes(q)))
})

function uso(c) {
  const limite = Number(c.linea.limite)
  return limite ? Math.min(100, (Number(c.linea.usado) / limite) * 100) : 0
}

function exceso(c) {
  return Math.max(0, Number(c.linea.usado) - Number(c.linea.limite)).toFixed(2)
}

function iniciales(nombre) {
  return nombre.split(/\s+/).filter(Boolean).slice(0, 2).map((parte) => parte[0]).join('').toUpperCase()
}

function telefonoVisible(telefono) {
  const digitos = String(telefono || '').replace(/\D/g, '')
  return digitos.length === 9 ? `+51 ${digitos.slice(0, 3)} ${digitos.slice(3, 6)} ${digitos.slice(6)}` : (telefono || 'Sin teléfono')
}
</script>

<template>
  <div class="pagina">
    <header class="encabezado-pagina">
      <div class="titulo-pagina">
        <span class="icono-titulo"><UsersRound :size="23" aria-hidden="true" /></span>
        <div>
          <span class="sobrelinea">GESTIÓN DE CLIENTES</span>
          <h1>Clientes</h1>
          <p>Consulta el crédito disponible, las deudas y el comportamiento de pago.</p>
        </div>
      </div>
      <RouterLink to="/vendedor/clientes/nuevo" class="boton-nuevo"><UserPlus :size="18" aria-hidden="true" />Nuevo cliente</RouterLink>
    </header>

    <section class="barra-filtros" aria-label="Filtros de clientes">
      <div class="buscador">
        <Search :size="18" aria-hidden="true" />
        <input v-model="buscar" aria-label="Buscar por nombre o documento" placeholder="Buscar por nombre o documento" />
        <button v-if="buscar" type="button" aria-label="Limpiar búsqueda" @click="buscar = ''"><X :size="15" aria-hidden="true" /></button>
      </div>
      <label class="filtro-bajas">
        <input v-model="verBajas" type="checkbox" />
        <span class="check-visual"><Check :size="13" aria-hidden="true" /></span>
        <span>Mostrar dados de baja</span>
      </label>
      <span v-if="!cargando" class="resultado-filtro">{{ filtrados.length }} {{ filtrados.length === 1 ? 'cliente' : 'clientes' }}</span>
    </section>

    <div v-if="error" class="mensaje-error" role="alert"><AlertCircle :size="19" aria-hidden="true" /><span>{{ error }}</span></div>

    <section class="panel panel-clientes">
      <div class="cabecera-tabla">
        <div><strong>Directorio de clientes</strong><small>Selecciona un nombre para ver su historial completo.</small></div>
        <span>{{ verBajas ? 'Activos y dados de baja' : 'Solo clientes activos' }}</span>
      </div>
      <div v-if="cargando" class="estado-vacio">
        <span class="cargador"></span><strong>Cargando clientes…</strong>
      </div>
      <div v-else-if="!filtrados.length" class="estado-vacio">
        <span class="icono-vacio"><UserRound :size="27" aria-hidden="true" /></span>
        <strong>{{ buscar ? 'No encontramos coincidencias' : 'Todavía no hay clientes' }}</strong>
        <p>{{ buscar ? 'Prueba con otro nombre o número de documento.' : 'Registra al primer cliente para comenzar a vender al crédito.' }}</p>
        <button v-if="buscar" @click="buscar = ''">Limpiar búsqueda</button>
        <RouterLink v-else to="/vendedor/clientes/nuevo" class="accion-vacia"><UserPlus :size="16" />Registrar cliente</RouterLink>
      </div>
      <div class="tabla-scroll">
        <table v-if="!cargando && filtrados.length" class="tabla-clientes">
          <thead>
            <tr><th>Cliente</th><th>Documento</th><th>{{ vista.simple ? 'Crédito' : 'Línea de crédito' }}</th><th class="num">{{ vista.simple ? 'Por pagar' : 'Deuda pendiente' }}</th><th>Próximo pago</th><th>{{ vista.simple ? 'Cómo paga' : 'Score' }}</th></tr>
          </thead>
          <tbody>
            <tr v-for="c in filtrados" :key="c.id" :class="{ 'cliente-baja': c.estado === 'BAJA' }">
              <td data-label="Cliente">
                <span class="identidad-cliente">
                  <span class="avatar">{{ iniciales(c.nombre) }}</span>
                  <span class="datos-cliente">
                    <span class="nombre-cliente"><RouterLink :to="`/vendedor/clientes/${c.id}`">{{ c.nombre }}</RouterLink><span v-if="c.estado === 'BAJA'" class="estado-baja">De baja</span></span>
                    <small><Phone :size="12" aria-hidden="true" />{{ telefonoVisible(c.telefono) }}</small>
                  </span>
                </span>
              </td>
              <td data-label="Documento"><span class="documento"><small>{{ c.tipo_documento }}</small><strong>{{ c.numero_documento }}</strong></span></td>
              <td class="linea" :data-label="vista.simple ? 'Crédito' : 'Línea de crédito'">
                <div class="credito-resumen" :class="{ excedido: Number(exceso(c)) > 0 }"><strong>{{ dinero(c.linea.disponible, c.moneda) }}</strong><small>disponible</small></div>
                <div class="barra" role="progressbar" :aria-label="`Crédito utilizado por ${c.nombre}`" :aria-valuenow="Math.round(uso(c))" aria-valuemin="0" aria-valuemax="100"><div :style="{ width: `${uso(c)}%` }" :class="{ media: uso(c) > 50, alta: uso(c) > 80 }" /></div>
                <span class="detalle-credito" :class="{ excedido: Number(exceso(c)) > 0 }">{{ Number(exceso(c)) > 0 ? `Excede el límite en ${dinero(exceso(c), c.moneda)}` : (vista.simple ? `Le puedes fiar ${dinero(c.linea.disponible, c.moneda)} más` : `${dinero(c.linea.disponible, c.moneda)} de ${dinero(c.linea.limite, c.moneda)}`) }}</span>
              </td>
              <td class="num deuda" :data-label="vista.simple ? 'Por pagar' : 'Deuda pendiente'">
                <strong :class="{ 'con-atraso': c.estados_vencidos }">{{ dinero(c.deuda_pendiente, c.moneda) }}</strong>
                <span v-if="c.estados_vencidos" class="estado-atraso"><AlertCircle :size="12" aria-hidden="true" />{{ c.estados_vencidos }} {{ c.estados_vencidos === 1 ? 'pago atrasado' : 'pagos atrasados' }}</span>
                <small v-else>Sin atrasos</small>
              </td>
              <td data-label="Próximo pago"><span v-if="c.proximo_vencimiento" class="proximo-pago"><CalendarClock :size="15" aria-hidden="true" />{{ fecha(c.proximo_vencimiento) }}</span><span v-else class="sin-fecha">Sin pago programado</span></td>
              <td :data-label="vista.simple ? 'Cómo paga' : 'Score'"><Semaforo :score="c.score" detalle /></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.pagina { display: flex; flex-direction: column; gap: 16px; }
.encabezado-pagina { display: flex; align-items: center; justify-content: space-between; gap: 20px; }
.titulo-pagina { display: flex; align-items: center; gap: 13px; }
.icono-titulo { display: grid; place-items: center; flex: 0 0 48px; width: 48px; height: 48px; border-radius: 14px; color: var(--marca); background: var(--marca-suave); box-shadow: inset 0 0 0 1px var(--lavanda); }
.sobrelinea { color: var(--marca); font-size: 9px; font-weight: 800; letter-spacing: .12em; }
h1 { margin-top: 2px; font-size: 25px; letter-spacing: -.03em; }
.titulo-pagina p { margin-top: 3px; color: var(--suave); font-size: 12px; }
.boton-nuevo, .accion-vacia { display: inline-flex; align-items: center; justify-content: center; gap: 8px; border-radius: 10px; color: #fff; background: var(--marca-degradado); box-shadow: 0 5px 16px rgb(91 61 245 / .24); font-size: 13px; font-weight: 700; text-decoration: none; }
.boton-nuevo { min-height: 42px; padding: 0 17px; }
.boton-nuevo:hover, .accion-vacia:hover { background: var(--marca-degradado-fuerte); }
.barra-filtros { display: flex; align-items: center; gap: 13px; padding: 12px; border: 1px solid var(--borde); border-radius: 14px; background: rgb(255 255 255 / .78); box-shadow: 0 1px 3px rgb(28 26 58 / .03); }
.buscador { position: relative; display: flex; align-items: center; flex: 1; max-width: 430px; color: var(--suave); }
.buscador > svg { position: absolute; left: 12px; pointer-events: none; }
.buscador input { height: 40px; padding: 0 40px 0 38px; border-color: #dcd8ed; background: #fff; }
.buscador input::placeholder { color: #9894ad; }
.buscador button { position: absolute; right: 5px; display: grid; place-items: center; width: 30px; height: 30px; padding: 0; border: 0; color: var(--suave); background: transparent; box-shadow: none; }
.buscador button:hover { color: var(--marca); background: var(--marca-suave); }
.filtro-bajas { display: inline-flex; align-items: center; gap: 8px; cursor: pointer; color: var(--suave); font-size: 12px; font-weight: 600; user-select: none; }
.filtro-bajas input { position: absolute; width: 1px; height: 1px; opacity: 0; }
.check-visual { display: grid; place-items: center; width: 19px; height: 19px; border: 1px solid #cbc7df; border-radius: 6px; color: transparent; background: #fff; transition: .15s ease; }
.filtro-bajas input:checked + .check-visual { color: #fff; border-color: var(--marca); background: var(--marca); }
.filtro-bajas input:focus-visible + .check-visual { outline: 3px solid var(--lavanda); outline-offset: 1px; }
.resultado-filtro { margin-left: auto; padding: 5px 10px; border-radius: 999px; color: var(--marca); background: var(--marca-suave); font-size: 10px; font-weight: 800; white-space: nowrap; }
.mensaje-error { display: flex; align-items: flex-start; gap: 9px; padding: 12px 14px; border: 1px solid var(--error-borde); border-radius: 11px; color: var(--error); background: var(--error-suave); }
.mensaje-error svg { flex: 0 0 auto; }
.panel-clientes { gap: 0; padding: 0; overflow: hidden; border-radius: 16px; }
.cabecera-tabla { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 16px 20px; border-bottom: 1px solid var(--linea); background: linear-gradient(180deg, #fff, #fdfcff); }
.cabecera-tabla > div { display: flex; flex-direction: column; }
.cabecera-tabla strong { font-size: 14px; }
.cabecera-tabla small { margin-top: 3px; color: var(--suave); font-size: 10px; }
.cabecera-tabla > span { padding: 5px 9px; border-radius: 8px; color: var(--suave); background: var(--gris-suave); font-size: 9px; font-weight: 700; text-transform: uppercase; }
.tabla-scroll { padding: 0 18px 12px; }
.tabla-clientes { table-layout: fixed; }
.tabla-clientes th { padding: 11px 10px; font-size: 10px; letter-spacing: .06em; text-transform: uppercase; }
.tabla-clientes th:nth-child(1) { width: 19%; }
.tabla-clientes th:nth-child(2) { width: 13%; }
.tabla-clientes th:nth-child(3) { width: 27%; }
.tabla-clientes th:nth-child(4) { width: 13%; }
.tabla-clientes th:nth-child(5) { width: 14%; }
.tabla-clientes th:nth-child(6) { width: 14%; }
.tabla-clientes td { padding: 13px 10px; vertical-align: middle; transition: background .15s; }
.tabla-clientes tbody tr:last-child td { border-bottom: 0; }
.tabla-clientes tbody tr:hover td { background: #fbfaff; }
.cliente-baja { opacity: .68; }
.identidad-cliente { display: flex; align-items: center; gap: 10px; min-width: 0; }
.avatar { display: grid; place-items: center; flex: 0 0 38px; width: 38px; height: 38px; border-radius: 11px; color: var(--marca); background: var(--marca-suave); font-size: 11px; font-weight: 800; }
.datos-cliente { display: flex; flex-direction: column; min-width: 0; }
.nombre-cliente { display: flex; align-items: center; gap: 6px; min-width: 0; }
.nombre-cliente a { overflow: hidden; color: var(--texto); font-size: 12px; font-weight: 750; text-decoration: none; text-overflow: ellipsis; white-space: nowrap; }
.nombre-cliente a:hover { color: var(--marca); text-decoration: underline; }
.datos-cliente small { display: flex; align-items: center; gap: 4px; margin-top: 4px; overflow: hidden; color: var(--suave); font-size: 9px; text-overflow: ellipsis; white-space: nowrap; }
.estado-baja { flex: 0 0 auto; padding: 2px 6px; border-radius: 999px; color: var(--suave); background: var(--gris-suave); font-size: 8px; font-weight: 800; text-transform: uppercase; }
.documento { display: flex; flex-direction: column; }
.documento small { color: var(--suave); font-size: 8px; font-weight: 800; letter-spacing: .06em; }
.documento strong { margin-top: 3px; font-size: 11px; font-weight: 650; }
.linea { min-width: 220px; }
.credito-resumen { display: flex; align-items: baseline; gap: 5px; }
.credito-resumen strong { font-size: 12px; }
.credito-resumen small { color: var(--suave); font-size: 9px; }
.credito-resumen.excedido strong, .detalle-credito.excedido { color: var(--error); }
.credito-resumen.excedido small { color: #b13b56; }
.barra { height: 7px; overflow: hidden; margin: 6px 0; border-radius: 999px; background: var(--gris-suave); }
.barra div { height: 100%; border-radius: inherit; background: var(--exito); transition: width .25s ease; }
.barra div.media { background: #d69a1c; }
.barra div.alta { background: var(--error); }
.detalle-credito { display: block; overflow: hidden; color: var(--suave); font-size: 9px; text-overflow: ellipsis; white-space: nowrap; }
.detalle-credito.excedido { font-weight: 700; }
.deuda { display: table-cell; }
.deuda > strong { display: block; color: var(--texto); font-size: 12px; }
.deuda > strong.con-atraso { color: var(--error); }
.deuda > small { display: block; margin-top: 4px; color: var(--exito); font-size: 8px; }
.estado-atraso { display: inline-flex; align-items: center; gap: 3px; margin-top: 4px; padding: 3px 6px; border-radius: 999px; color: var(--error); background: var(--error-suave); font-size: 8px; font-weight: 750; white-space: nowrap; }
.proximo-pago { display: inline-flex; align-items: center; gap: 6px; color: var(--texto); font-size: 10px; font-weight: 650; white-space: nowrap; }
.proximo-pago svg { color: var(--marca); }
.sin-fecha { color: var(--suave); font-size: 9px; }
.estado-vacio { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 260px; padding: 34px; text-align: center; }
.icono-vacio { display: grid; place-items: center; width: 54px; height: 54px; margin-bottom: 12px; border-radius: 16px; color: var(--marca); background: var(--marca-suave); }
.estado-vacio p { max-width: 370px; margin: 5px 0 14px; color: var(--suave); font-size: 11px; line-height: 1.5; }
.accion-vacia { padding: 9px 13px; font-size: 11px; }
.cargador { width: 27px; height: 27px; margin-bottom: 11px; border: 3px solid var(--lavanda); border-top-color: var(--marca); border-radius: 50%; animation: girar .8s linear infinite; }
@keyframes girar { to { transform: rotate(360deg); } }
@media (max-width: 900px) {
  .tabla-clientes { min-width: 980px; }
}
@media (max-width: 700px) {
  .encabezado-pagina { align-items: flex-start; }
  .titulo-pagina p { display: none; }
  .boton-nuevo { min-height: 39px; padding: 0 12px; font-size: 11px; }
  .barra-filtros { align-items: stretch; flex-direction: column; }
  .buscador { max-width: none; }
  .resultado-filtro { align-self: flex-end; margin-left: 0; }
  .cabecera-tabla { align-items: flex-start; }
}
@media (max-width: 480px) {
  .icono-titulo { display: none; }
  .boton-nuevo { width: 42px; padding: 0; font-size: 0; }
  .boton-nuevo svg { width: 18px; }
  .cabecera-tabla > span { display: none; }
}
</style>
