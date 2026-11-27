<script setup>
import { onMounted, ref } from 'vue'
import {
  Activity, AlertCircle, AlertTriangle, CalendarClock, CheckCircle2,
  CircleDollarSign, Clock3, LayoutDashboard, Plus, ReceiptText,
  RefreshCw, ShoppingBag, UserRound, UsersRound, WalletCards,
} from 'lucide-vue-next'
import { vendedor } from '../../api'
import Semaforo from '../../components/Semaforo.vue'
import { ACCIONES, dinero, fecha } from '../../formato'
import { mayuscula, mes } from '../../lenguaje'
import { vista } from '../../vista'

const panel = ref(null)
const error = ref('')
const cargando = ref(true)

async function cargar() {
  cargando.value = true
  error.value = ''
  try { panel.value = await vendedor.panel() } catch (e) { error.value = e.message }
  finally { cargando.value = false }
}

onMounted(cargar)

function hora(fechaHora) {
  const d = new Date(fechaHora)
  return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')} · ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function textoCuenta(codigo) {
  return vista.simple ? mayuscula(mes(codigo)) : codigo
}
</script>

<template>
  <main class="pagina-panel" :aria-busy="cargando">
    <header class="cabecera-pagina">
      <div class="titulo-pagina">
        <span class="icono-titulo"><LayoutDashboard :size="25" aria-hidden="true" /></span>
        <div>
          <p class="sobretitulo">Resumen de la tienda</p>
          <h1>Panel</h1>
          <p>Revisa lo que debes cobrar, los próximos vencimientos y la actividad reciente.</p>
        </div>
      </div>
      <div class="acciones-principales">
        <RouterLink class="accion-principal" to="/vendedor/ventas/nueva">
          <Plus :size="19" aria-hidden="true" />Nueva venta
        </RouterLink>
        <RouterLink class="accion-secundaria" to="/vendedor/pagos/nuevo">
          <WalletCards :size="18" aria-hidden="true" />Registrar pago
        </RouterLink>
      </div>
    </header>

    <div v-if="error" class="mensaje-error" role="alert">
      <AlertCircle :size="20" aria-hidden="true" />
      <span><strong>No pudimos cargar el panel</strong>{{ error }}</span>
      <button type="button" @click="cargar"><RefreshCw :size="16" />Reintentar</button>
    </div>

    <section v-if="cargando" class="estado-carga" aria-live="polite">
      <span class="cargador"></span>
      <strong>Preparando el resumen de la tienda…</strong>
      <small>Estamos consultando ventas, cuentas y pagos recientes.</small>
    </section>

    <template v-else-if="panel">
      <section class="resumen-panel" aria-label="Resumen financiero">
        <article class="resumen-card total">
          <span class="resumen-icono"><CircleDollarSign :size="22" aria-hidden="true" /></span>
          <span class="resumen-contenido">
            <small>{{ vista.simple ? 'Te deben en total' : 'Crédito colocado' }}</small>
            <strong>{{ dinero(panel.credito_colocado) }}</strong>
            <em><UsersRound :size="14" />{{ panel.clientes_activos }} clientes activos</em>
          </span>
        </article>

        <article class="resumen-card pendiente">
          <span class="resumen-icono"><CalendarClock :size="22" aria-hidden="true" /></span>
          <span class="resumen-contenido">
            <small>{{ vista.simple ? 'Por cobrar, sin atraso' : 'Por cobrar (al día)' }}</small>
            <strong>{{ dinero(panel.por_cobrar) }}</strong>
            <em>{{ panel.proximos.length }} {{ panel.proximos.length === 1 ? 'cuenta por cobrar' : 'cuentas por cobrar' }}</em>
          </span>
        </article>

        <article class="resumen-card vencido" :class="{ activo: panel.vencidos.length }">
          <span class="resumen-icono"><AlertTriangle :size="22" aria-hidden="true" /></span>
          <span class="resumen-contenido">
            <small>{{ vista.simple ? 'Atrasado, con recargo' : 'Vencido, con mora a hoy' }}</small>
            <strong>{{ dinero(panel.vencido_al_dia) }}</strong>
            <em>{{ panel.vencidos.length }} {{ panel.vencidos.length === 1 ? 'cuenta atrasada' : 'cuentas atrasadas' }}</em>
          </span>
        </article>

        <article class="resumen-card ventas">
          <span class="resumen-icono"><ShoppingBag :size="22" aria-hidden="true" /></span>
          <span class="resumen-contenido">
            <small>Ventas del mes</small>
            <strong>{{ dinero(panel.ventas_mes.capital) }}</strong>
            <em>{{ panel.ventas_mes.cantidad }} {{ panel.ventas_mes.cantidad === 1 ? 'venta registrada' : 'ventas registradas' }}</em>
          </span>
        </article>
      </section>

      <section class="zona-operativa" aria-label="Gestión de cobros">
        <article class="bloque-dashboard bloque-vencidos">
          <header class="cabecera-bloque">
            <div class="cabecera-identidad">
              <span class="icono-seccion peligro"><AlertTriangle :size="20" aria-hidden="true" /></span>
              <span><small>Requiere atención</small><h2>{{ vista.simple ? 'Pagos atrasados' : 'Estados vencidos' }}</h2></span>
            </div>
            <span class="contador peligro">{{ panel.vencidos.length }}</span>
          </header>

          <div v-if="!panel.vencidos.length" class="estado-vacio positivo">
            <span><CheckCircle2 :size="24" /></span>
            <strong>Todo está al día</strong>
            <small>No hay estados de cuenta vencidos.</small>
          </div>

          <div v-else class="tabla-scroll tabla-panel">
            <table>
              <thead><tr><th>Cliente</th><th>{{ vista.simple ? 'Cuenta de' : 'Estado de cuenta' }}</th><th class="num">Atraso</th><th class="num">Debe hoy</th><th><span class="solo-lector">Acción</span></th></tr></thead>
              <tbody>
                <tr v-for="v in panel.vencidos" :key="v.id">
                  <td><RouterLink class="cliente" :to="`/vendedor/clientes/${v.cliente_id}`"><span class="avatar"><UserRound :size="16" /></span><strong>{{ v.cliente }}</strong></RouterLink></td>
                  <td><strong class="dato-principal">{{ textoCuenta(v.codigo) }}</strong><small>Venció {{ fecha(v.fecha_pago) }}</small></td>
                  <td class="num"><span class="dias-atraso">{{ v.dias_mora }} {{ v.dias_mora === 1 ? 'día' : 'días' }}</span></td>
                  <td class="num monto-deuda">{{ dinero(v.total_hoy, v.moneda) }}</td>
                  <td><RouterLink class="accion-cobrar" :to="`/vendedor/pagos/nuevo?cliente=${v.cliente_id}`"><WalletCards :size="15" />Cobrar</RouterLink></td>
                </tr>
              </tbody>
            </table>
          </div>
        </article>

        <article class="bloque-dashboard bloque-proximos">
          <header class="cabecera-bloque">
            <div class="cabecera-identidad">
              <span class="icono-seccion proximo"><Clock3 :size="20" aria-hidden="true" /></span>
              <span><small>Planifica el cobro</small><h2>Próximos vencimientos</h2></span>
            </div>
            <span class="contador proximo">{{ panel.proximos.length }}</span>
          </header>

          <div v-if="!panel.proximos.length" class="estado-vacio">
            <span><CalendarClock :size="24" /></span>
            <strong>Sin vencimientos cercanos</strong>
            <small>No hay cuentas por vencer próximamente.</small>
          </div>

          <div v-else class="lista-proximos">
            <article v-for="p in panel.proximos" :key="p.id" class="proximo-item">
              <span class="fecha-vencimiento"><CalendarClock :size="17" /><small>{{ vista.simple ? 'Paga hasta' : 'Vence' }}</small><strong>{{ fecha(p.fecha_pago) }}</strong></span>
              <span class="detalle-proximo"><RouterLink :to="`/vendedor/clientes/${p.cliente_id}`">{{ p.cliente }}</RouterLink><small>{{ textoCuenta(p.codigo) }}</small></span>
              <strong class="monto-proximo">{{ dinero(p.total, p.moneda) }}</strong>
            </article>
          </div>
        </article>

        <article class="bloque-dashboard bloque-riesgo">
          <header class="cabecera-bloque">
            <div class="cabecera-identidad">
              <span class="icono-seccion riesgo"><UsersRound :size="20" aria-hidden="true" /></span>
              <span><small>Salud de la cartera</small><h2>{{ vista.simple ? 'Comportamiento de pago' : 'Clientes por riesgo' }}</h2></span>
            </div>
            <span class="contador riesgo">{{ panel.clientes.length }}</span>
          </header>

          <div v-if="!panel.clientes.length" class="estado-vacio">
            <span><UsersRound :size="24" /></span>
            <strong>Aún no hay clientes evaluados</strong>
            <small>El comportamiento aparecerá cuando registres operaciones.</small>
          </div>

          <div v-else class="tabla-scroll tabla-panel tabla-riesgo">
            <table>
              <thead><tr><th>Cliente</th><th>{{ vista.simple ? 'Cómo paga' : 'Score' }}</th><th class="num">{{ vista.simple ? 'Disponible' : 'Crédito disponible' }}</th><th class="num">Atrasos</th></tr></thead>
              <tbody>
                <tr v-for="c in panel.clientes" :key="c.id">
                  <td><RouterLink class="nombre-cliente" :to="`/vendedor/clientes/${c.id}`">{{ c.nombre }}</RouterLink></td>
                  <td><Semaforo :score="c.score" detalle /></td>
                  <td class="num monto-disponible">{{ dinero(c.linea.disponible, c.moneda) }}</td>
                  <td class="num"><span class="contador-atrasos" :class="{ tiene: c.estados_vencidos }">{{ c.estados_vencidos }}</span></td>
                </tr>
              </tbody>
            </table>
          </div>
        </article>

        <article class="bloque-dashboard bloque-actividad">
          <header class="cabecera-bloque">
            <div class="cabecera-identidad">
              <span class="icono-seccion actividad"><Activity :size="20" aria-hidden="true" /></span>
              <span><small>Últimos movimientos</small><h2>Actividad reciente</h2></span>
            </div>
            <RouterLink class="ver-actividad" to="/vendedor/actividad">Ver historial completo</RouterLink>
          </header>

          <div v-if="!panel.actividad.length" class="estado-vacio">
            <span><ReceiptText :size="24" /></span>
            <strong>Aún no hay movimientos</strong>
            <small>Las ventas, pagos y cambios recientes aparecerán aquí.</small>
          </div>

          <ol v-else class="lista-actividad">
            <li v-for="a in panel.actividad" :key="a.id">
              <span class="marca-actividad"><ReceiptText :size="16" /></span>
              <span class="actividad-contenido"><strong>{{ ACCIONES[a.accion] || a.accion }}</strong><small>{{ hora(a.fecha_hora) }}</small></span>
              <span v-if="a.automatico" class="etiqueta-automatica">Automático</span>
            </li>
          </ol>
        </article>
      </section>
    </template>
  </main>
</template>

<style scoped>
/* Panel operativo del vendedor: jerarquía visual, lectura rápida y estilos encapsulados. */
.pagina-panel { display: flex; flex-direction: column; gap: 18px; width: 100%; max-width: 1500px; margin: 0 auto; padding-bottom: 32px; }
.cabecera-pagina { display: flex; align-items: center; justify-content: space-between; gap: 24px; }
.titulo-pagina { display: flex; align-items: center; gap: 14px; }
.icono-titulo { display: grid; place-items: center; flex: 0 0 52px; height: 52px; border-radius: 15px; color: var(--marca); background: var(--marca-suave); }
.sobretitulo { color: #667085; font-size: 13px; font-weight: 800; letter-spacing: .09em; text-transform: uppercase; }
.titulo-pagina h1 { margin-top: 2px; color: #172033; font-size: 28px; }
.titulo-pagina > div > p:last-child { margin-top: 4px; color: #64748b; font-size: 15px; }
.acciones-principales { display: flex; align-items: center; gap: 10px; }
.accion-principal, .accion-secundaria { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 44px; padding: 10px 16px; border: 1px solid #d9dee8; border-radius: 11px; color: #273248; background: #fff; font-size: 14px; font-weight: 750; text-decoration: none; }
.accion-principal { color: #fff; border-color: transparent; background: var(--marca-degradado); box-shadow: 0 6px 18px rgb(91 61 245 / .24); }
.accion-secundaria:hover { color: var(--marca-fuerte); border-color: #cfc7ff; background: #faf9ff; }
.mensaje-error { display: flex; align-items: center; gap: 11px; padding: 13px 15px; border: 1px solid #f1bdc8; border-radius: 13px; color: #b42343; background: #fff5f7; font-size: 14px; }
.mensaje-error > span { display: flex; flex: 1; flex-direction: column; }
.mensaje-error button { display: inline-flex; align-items: center; gap: 6px; border-color: #efb8c4; color: #a8324c; background: #fff; }
.estado-carga { display: flex; align-items: center; justify-content: center; flex-direction: column; min-height: 330px; padding: 36px; border: 1px solid #e1e5ec; border-radius: 16px; background: #fff; text-align: center; }
.estado-carga strong { margin-top: 13px; color: #273248; font-size: 17px; }
.estado-carga small { margin-top: 5px; color: #667085; font-size: 14px; }
.cargador { width: 31px; height: 31px; border: 3px solid #ded8ff; border-top-color: var(--marca); border-radius: 50%; animation: girar .8s linear infinite; }
@keyframes girar { to { transform: rotate(360deg); } }
.resumen-panel { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 13px; }
.resumen-card { position: relative; display: flex; align-items: center; gap: 13px; min-width: 0; overflow: hidden; padding: 17px; border: 1px solid #dfe4ec; border-radius: 15px; background: #fff; box-shadow: 0 5px 18px rgb(30 41 59 / .045); }
.resumen-card::after { position: absolute; right: 0; bottom: 0; left: 0; height: 3px; content: ''; background: #d9d3ff; }
.resumen-icono { display: grid; place-items: center; flex: 0 0 44px; height: 44px; border-radius: 12px; color: var(--marca); background: var(--marca-suave); }
.resumen-contenido { display: flex; flex-direction: column; min-width: 0; }
.resumen-contenido > small { color: #667085; font-size: 13px; font-weight: 750; }
.resumen-contenido > strong { margin-top: 2px; color: #172033; font-size: 24px; line-height: 1.2; }
.resumen-contenido > em { display: flex; align-items: center; gap: 5px; overflow: hidden; margin-top: 4px; color: #667085; font-size: 12px; font-style: normal; text-overflow: ellipsis; white-space: nowrap; }
.resumen-card.pendiente::after { background: #efb143; }
.resumen-card.pendiente .resumen-icono { color: #9a6209; background: #fff2d9; }
.resumen-card.vencido::after { background: #d8dce4; }
.resumen-card.vencido .resumen-icono { color: #667085; background: #f0f2f5; }
.resumen-card.vencido.activo { border-color: #f1c2cc; background: linear-gradient(135deg, #fff 45%, #fff7f8 100%); }
.resumen-card.vencido.activo::after { background: #df4665; }
.resumen-card.vencido.activo .resumen-icono { color: #c83252; background: #ffe7ed; }
.resumen-card.ventas::after { background: #28a985; }
.resumen-card.ventas .resumen-icono { color: #087a61; background: #e1f5ef; }
.zona-operativa { display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, .95fr); gap: 16px; align-items: start; }
.bloque-dashboard { overflow: hidden; border: 1px solid #dfe4ec; border-radius: 16px; background: #fff; box-shadow: 0 6px 22px rgb(30 41 59 / .045); }
.bloque-riesgo, .bloque-actividad { grid-column: 1 / -1; }
.cabecera-bloque { display: flex; align-items: center; justify-content: space-between; gap: 14px; min-height: 74px; padding: 14px 17px; border-bottom: 1px solid #e6eaf0; background: #fbfcfd; }
.cabecera-identidad { display: flex; align-items: center; gap: 11px; }
.cabecera-identidad > span:last-child { display: flex; flex-direction: column; }
.cabecera-identidad small { color: #738095; font-size: 11px; font-weight: 800; letter-spacing: .07em; text-transform: uppercase; }
.cabecera-identidad h2 { margin-top: 2px; color: #273248; font-size: 18px; }
.icono-seccion { display: grid; place-items: center; flex: 0 0 42px; height: 42px; border-radius: 12px; }
.icono-seccion.peligro { color: #c83252; background: #ffe8ed; }
.icono-seccion.proximo { color: #95600d; background: #fff1d7; }
.icono-seccion.riesgo { color: #087a61; background: #e2f5ef; }
.icono-seccion.actividad { color: var(--marca); background: var(--marca-suave); }
.contador { display: grid; place-items: center; min-width: 30px; height: 30px; padding: 0 9px; border-radius: 999px; font-size: 12px; font-weight: 850; }
.contador.peligro { color: #b42343; background: #ffe8ed; }
.contador.proximo { color: #8f5a04; background: #fff1d7; }
.contador.riesgo { color: #087a61; background: #e2f5ef; }
.tabla-panel table { min-width: 650px; }
.tabla-panel th { padding: 11px 14px; color: #667085; background: #fff; font-size: 12px; font-weight: 800; letter-spacing: .035em; text-transform: uppercase; }
.tabla-panel td { padding: 13px 14px; border-bottom-color: #e9edf2; color: #344054; font-size: 14px; vertical-align: middle; }
.tabla-panel tbody tr:last-child td { border-bottom: 0; }
.cliente { display: flex; align-items: center; gap: 9px; color: #273248; text-decoration: none; }
.cliente:hover strong, .nombre-cliente:hover { color: var(--marca); text-decoration: underline; }
.avatar { display: grid; place-items: center; flex: 0 0 32px; height: 32px; border-radius: 9px; color: var(--marca); background: var(--marca-suave); }
.dato-principal { display: block; color: #344054; font-size: 14px; }
.dato-principal + small { display: block; margin-top: 3px; color: #7a8699; font-size: 12px; }
.dias-atraso { display: inline-flex; padding: 5px 9px; border-radius: 999px; color: #b42343; background: #ffe8ed; font-size: 12px; font-weight: 800; white-space: nowrap; }
.monto-deuda { color: #172033 !important; font-size: 15px !important; font-weight: 800; white-space: nowrap; }
.accion-cobrar { display: inline-flex; align-items: center; gap: 5px; min-height: 34px; padding: 7px 10px; border: 1px solid #d9d2ff; border-radius: 9px; color: var(--marca-fuerte); background: #f8f7ff; font-size: 12px; font-weight: 800; text-decoration: none; }
.accion-cobrar:hover { border-color: var(--marca); background: var(--marca-suave); }
.lista-proximos { display: flex; flex-direction: column; }
.proximo-item { display: grid; grid-template-columns: 132px minmax(0, 1fr) auto; align-items: center; gap: 13px; min-height: 76px; padding: 12px 16px; border-bottom: 1px solid #e9edf2; }
.proximo-item:last-child { border-bottom: 0; }
.fecha-vencimiento, .detalle-proximo { display: flex; flex-direction: column; }
.fecha-vencimiento { position: relative; padding-left: 29px; }
.fecha-vencimiento > svg { position: absolute; top: 4px; left: 0; color: #a16a13; }
.fecha-vencimiento small, .detalle-proximo small { color: #7a8699; font-size: 12px; }
.fecha-vencimiento strong { margin-top: 2px; color: #344054; font-size: 14px; }
.detalle-proximo a { overflow: hidden; color: #273248; font-size: 14px; font-weight: 750; text-decoration: none; text-overflow: ellipsis; white-space: nowrap; }
.detalle-proximo a:hover { color: var(--marca); text-decoration: underline; }
.detalle-proximo small { margin-top: 3px; }
.monto-proximo { color: #172033; font-size: 15px; white-space: nowrap; }
.tabla-riesgo table { min-width: 780px; }
.nombre-cliente { color: #273248; font-weight: 750; text-decoration: none; }
.monto-disponible { color: #273248 !important; font-weight: 750; white-space: nowrap; }
.contador-atrasos { display: inline-grid; place-items: center; min-width: 26px; height: 26px; padding: 0 7px; border-radius: 999px; color: #667085; background: #eef1f5; font-size: 12px; font-weight: 800; }
.contador-atrasos.tiene { color: #b42343; background: #ffe8ed; }
.tabla-riesgo :deep(.semaforo) { font-size: 13px; }
.ver-actividad { padding: 8px 11px; border: 1px solid #dcd6fb; border-radius: 9px; color: var(--marca-fuerte); background: #fff; font-size: 12px; font-weight: 800; text-decoration: none; }
.ver-actividad:hover { border-color: var(--marca); background: var(--marca-suave); }
.lista-actividad { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); margin: 0; padding: 4px 17px; list-style: none; }
.lista-actividad li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 10px; min-height: 64px; padding: 10px 4px; border-bottom: 1px solid #edf0f4; }
.lista-actividad li:nth-child(odd) { padding-right: 18px; border-right: 1px solid #edf0f4; }
.lista-actividad li:nth-child(even) { padding-left: 18px; }
.lista-actividad li:nth-last-child(-n + 2) { border-bottom: 0; }
.marca-actividad { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 10px; color: var(--marca); background: var(--marca-suave); }
.actividad-contenido { display: flex; flex-direction: column; min-width: 0; }
.actividad-contenido strong { overflow: hidden; color: #344054; font-size: 14px; font-weight: 700; text-overflow: ellipsis; white-space: nowrap; }
.actividad-contenido small { margin-top: 3px; color: #7a8699; font-size: 12px; }
.etiqueta-automatica { padding: 4px 8px; border-radius: 999px; color: #667085; background: #eef1f5; font-size: 11px; font-weight: 750; }
.estado-vacio { display: flex; align-items: center; justify-content: center; flex-direction: column; min-height: 190px; padding: 26px; text-align: center; }
.estado-vacio > span { display: grid; place-items: center; width: 50px; height: 50px; border-radius: 14px; color: #667085; background: #eef1f5; }
.estado-vacio.positivo > span { color: #087a61; background: #e2f5ef; }
.estado-vacio strong { margin-top: 11px; color: #344054; font-size: 16px; }
.estado-vacio small { margin-top: 5px; color: #667085; font-size: 13px; }
.solo-lector { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
@media (max-width: 1120px) {
  .resumen-panel { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .zona-operativa { grid-template-columns: 1fr; }
  .bloque-riesgo, .bloque-actividad { grid-column: auto; }
}
@media (max-width: 700px) {
  .cabecera-pagina { align-items: flex-start; flex-direction: column; }
  .acciones-principales { width: 100%; }
  .accion-principal, .accion-secundaria { flex: 1; }
  .resumen-panel { grid-template-columns: 1fr; }
  .lista-actividad { grid-template-columns: 1fr; }
  .lista-actividad li:nth-child(odd), .lista-actividad li:nth-child(even) { padding-right: 4px; padding-left: 4px; border-right: 0; border-bottom: 1px solid #edf0f4; }
  .lista-actividad li:last-child { border-bottom: 0; }
}
@media (max-width: 480px) {
  .acciones-principales { align-items: stretch; flex-direction: column; }
  .cabecera-bloque { align-items: flex-start; }
  .ver-actividad { text-align: center; }
  .proximo-item { grid-template-columns: 1fr auto; }
  .fecha-vencimiento { grid-column: 1 / -1; }
}
</style>
