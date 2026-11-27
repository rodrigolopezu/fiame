<script setup>
// Lista de solo lectura de los clientes de la tienda, para el dueño.
import { computed, onMounted, ref } from 'vue'
import { AlertCircle, RefreshCw, Search, UserRound, UsersRound, X } from 'lucide-vue-next'
import { adminClientes } from '../api'

const clientes = ref([])
const busqueda = ref('')
const cargando = ref(false)
const error = ref('')
const filtrados = computed(() => clientes.value.filter((c) =>
  `${c.nombres} ${c.apellidos} ${c.numero_documento}`.toLowerCase().includes(busqueda.value.toLowerCase())))

function dinero(valor, moneda) {
  return new Intl.NumberFormat('es-PE', {
    style: 'currency', currency: moneda || 'PEN', minimumFractionDigits: 2,
  }).format(Number(valor || 0))
}

async function cargar() {
  cargando.value = true; error.value = ''
  try { clientes.value = await adminClientes.listar() }
  catch (e) { error.value = e.message }
  finally { cargando.value = false }
}
onMounted(cargar)
</script>

<template>
  <section class="panel panel-clientes">
    <header class="cabecera-clientes">
      <div class="titulo-clientes">
        <span class="icono-seccion"><UsersRound :size="21" aria-hidden="true" /></span>
        <div>
          <span class="sobrelinea">CARTERA</span>
          <h2>Clientes de mi tienda</h2>
          <p>Consulta sus datos principales y el crédito que tienen asignado.</p>
        </div>
      </div>
      <div class="herramientas-clientes">
        <label class="buscador">
          <Search :size="17" aria-hidden="true" />
          <input v-model="busqueda" aria-label="Buscar clientes" placeholder="Buscar por nombre o documento" />
          <button v-if="busqueda" type="button" aria-label="Limpiar búsqueda" @click="busqueda = ''"><X :size="15" aria-hidden="true" /></button>
        </label>
        <button class="actualizar" :disabled="cargando" @click="cargar"><RefreshCw :size="16" :class="{ girando: cargando }" aria-hidden="true" /><span>Actualizar</span></button>
      </div>
    </header>
    <div v-if="error" class="mensaje-error" role="alert"><AlertCircle :size="18" aria-hidden="true" />{{ error }}</div>
    <div v-if="cargando" class="estado-vacio"><span class="cargador"></span><strong>Cargando clientes…</strong></div>
    <div v-else-if="!filtrados.length" class="estado-vacio">
      <span class="icono-vacio"><UserRound :size="25" aria-hidden="true" /></span>
      <strong>{{ busqueda ? 'No encontramos coincidencias' : 'Aún no hay clientes registrados' }}</strong>
      <p>{{ busqueda ? 'Prueba con otro nombre o número de documento.' : 'Los clientes creados por tus vendedores aparecerán aquí.' }}</p>
      <button v-if="busqueda" class="limpiar" @click="busqueda = ''">Limpiar búsqueda</button>
    </div>
    <div v-else class="tabla-scroll">
      <div class="resultado"><span>{{ filtrados.length }} {{ filtrados.length === 1 ? 'cliente' : 'clientes' }}</span><small v-if="busqueda">Resultado de “{{ busqueda }}”</small></div>
      <table class="tabla-clientes">
        <thead><tr><th>Cliente</th><th>Documento</th><th>Estado</th><th class="num">Límite de crédito</th></tr></thead>
        <tbody>
          <tr v-for="c in filtrados" :key="c.id">
            <td><span class="cliente"><span class="avatar-cliente">{{ c.nombres.slice(0, 1).toUpperCase() }}{{ c.apellidos.slice(0, 1).toUpperCase() }}</span><span><strong>{{ c.nombres }} {{ c.apellidos }}</strong><small>Cliente de la tienda</small></span></span></td>
            <td><span class="documento"><small>{{ c.tipo_documento }}</small><strong>{{ c.numero_documento }}</strong></span></td>
            <td><span class="estado-cliente" :class="{ inactivo: c.estado !== 'ACTIVO' }"><i></i>{{ c.estado === 'ACTIVO' ? 'Activo' : 'De baja' }}</span></td>
            <td class="num limite">{{ dinero(c.limite_credito, c.moneda) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.panel-clientes { gap: 0; padding: 0; overflow: hidden; border-radius: 16px; }
.cabecera-clientes { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 20px 22px; border-bottom: 1px solid var(--linea); }
.titulo-clientes { display: flex; align-items: flex-start; gap: 12px; }
.icono-seccion { display: grid; place-items: center; flex: 0 0 42px; width: 42px; height: 42px; border-radius: 12px; color: #a46500; background: var(--alerta-suave); }
.sobrelinea { color: #a46500; font-size: 9px; font-weight: 800; letter-spacing: .12em; }
.titulo-clientes h2 { margin-top: 3px; font-size: 17px; }
.titulo-clientes p { margin-top: 4px; color: var(--suave); font-size: 12px; }
.herramientas-clientes { display: flex; align-items: center; gap: 8px; }
.buscador { position: relative; display: flex; align-items: center; min-width: 285px; color: var(--suave); }
.buscador > svg { position: absolute; left: 11px; pointer-events: none; }
.buscador input { height: 38px; padding: 0 38px 0 36px; background: var(--panel-suave); }
.buscador button { position: absolute; right: 4px; display: grid; place-items: center; width: 30px; height: 30px; padding: 0; border: 0; color: var(--suave); background: transparent; box-shadow: none; }
.actualizar { display: inline-flex; align-items: center; gap: 7px; height: 38px; }
.actualizar .girando { animation: girar .8s linear infinite; }
.mensaje-error { display: flex; align-items: center; gap: 8px; margin: 14px 16px 0; padding: 11px 13px; border: 1px solid var(--error-borde); border-radius: 10px; color: var(--error); background: var(--error-suave); }
.panel-clientes > .tabla-scroll { padding: 0 14px 12px; }
.resultado { display: flex; justify-content: space-between; gap: 10px; padding: 11px 10px 2px; }
.resultado span { color: var(--texto); font-size: 10px; font-weight: 800; text-transform: uppercase; }
.resultado small { color: var(--suave); font-size: 10px; }
.tabla-clientes th { padding: 10px; font-size: 10px; letter-spacing: .06em; text-transform: uppercase; }
.tabla-clientes td { padding: 12px 10px; vertical-align: middle; }
.tabla-clientes tbody tr:last-child td { border-bottom: 0; }
.tabla-clientes tbody tr { transition: background .15s; }
.tabla-clientes tbody tr:hover { background: var(--panel-suave); }
.cliente { display: flex; align-items: center; gap: 10px; }
.avatar-cliente { display: grid; place-items: center; flex: 0 0 34px; width: 34px; height: 34px; border-radius: 10px; color: #855300; background: var(--alerta-suave); font-size: 10px; font-weight: 800; }
.cliente > span:last-child { display: flex; flex-direction: column; }
.cliente strong { font-size: 12px; }
.cliente small { margin-top: 2px; color: var(--suave); font-size: 9px; }
.documento { display: flex; flex-direction: column; }
.documento small { color: var(--suave); font-size: 9px; font-weight: 700; }
.documento strong { margin-top: 2px; font-size: 11px; font-weight: 600; }
.estado-cliente { display: inline-flex; align-items: center; gap: 6px; padding: 4px 9px; border-radius: 999px; color: #08795d; background: var(--exito-suave); font-size: 10px; font-weight: 800; }
.estado-cliente i { width: 6px; height: 6px; border-radius: 50%; background: var(--exito); }
.estado-cliente.inactivo { color: var(--suave); background: var(--gris-suave); }
.estado-cliente.inactivo i { background: #9995ad; }
.limite { color: var(--texto); font-weight: 700; }
.estado-vacio { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 170px; padding: 30px; text-align: center; }
.estado-vacio p { max-width: 390px; margin-top: 4px; color: var(--suave); font-size: 12px; }
.icono-vacio { display: grid; place-items: center; width: 48px; height: 48px; margin-bottom: 10px; border-radius: 14px; color: #a46500; background: var(--alerta-suave); }
.limpiar { margin-top: 12px; }
.cargador { width: 24px; height: 24px; margin-bottom: 10px; border: 3px solid var(--lavanda); border-top-color: var(--marca); border-radius: 50%; animation: girar .8s linear infinite; }
@keyframes girar { to { transform: rotate(360deg); } }
@media (max-width: 820px) {
  .cabecera-clientes { align-items: flex-start; flex-direction: column; }
  .herramientas-clientes { width: 100%; }
  .buscador { flex: 1; min-width: 0; }
}
@media (max-width: 520px) {
  .herramientas-clientes { align-items: stretch; flex-direction: column; }
  .actualizar { justify-content: center; }
}
</style>
