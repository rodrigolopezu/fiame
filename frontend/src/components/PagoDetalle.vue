<script setup>
import { Ban, CheckCircle2, ReceiptText, RotateCcw, ShieldCheck, WalletCards } from 'lucide-vue-next'
import { dinero, fecha, MEDIOS } from '../formato'
import { diaYFecha, mes } from '../lenguaje'
import { usarSimple } from '../vista'
import Potencia from './Potencia.vue'
import Termino from './Termino.vue'

const props = defineProps({
  pago: { type: Object, required: true },
  moneda: { type: String, required: true },
  modo: { type: String, default: null }, // fuerza 'simple' o 'detallada'
})
const simple = usarSimple(props)
const medio = (m) => Object.fromEntries(MEDIOS)[m] || m
</script>

<template>
  <!-- Vista simple: qué se pagó y qué cubre -->
  <article v-if="simple" class="pago-simple" :class="{ anulado: pago.estado === 'ANULADO' }">
    <header class="pago-cabecera">
      <div class="pago-identidad">
        <span class="pago-icono"><ReceiptText :size="20" aria-hidden="true" /></span>
        <div>
          <p>Pago {{ pago.numero }} · {{ diaYFecha(pago.fecha) }}<span v-if="pago.cliente"> · {{ pago.cliente }}</span></p>
          <h3>Pago recibido</h3>
          <small v-if="pago.registrado_por">Registrado por {{ pago.registrado_por }}</small>
        </div>
      </div>
      <span class="pago-acciones">
        <slot name="acciones" />
        <span class="medio-pago"><WalletCards :size="13" aria-hidden="true" />{{ medio(pago.medio) }}</span>
        <span v-if="pago.referencia" class="referencia-pago"><ShieldCheck :size="13" aria-hidden="true" />{{ pago.entidad ? `${pago.entidad} · Ref. ${pago.referencia}` : `Código ${pago.referencia}` }}</span>
        <span class="estado-pago" :class="{ anulado: pago.estado === 'ANULADO' }"><Ban v-if="pago.estado === 'ANULADO'" :size="13" /><CheckCircle2 v-else :size="13" />{{ pago.estado === 'ANULADO' ? 'Anulado' : 'Confirmado' }}</span>
      </span>
    </header>
    <section class="pago-resumen">
      <div><span>Total recibido</span><strong>{{ dinero(pago.total, moneda) }}</strong><small>{{ pago.detalle.length }} {{ pago.detalle.length === 1 ? 'estado de cuenta cubierto' : 'estados de cuenta cubiertos' }}</small></div>
      <div class="linea-liberada"><span class="liberada-icono"><RotateCcw :size="17" /></span><span><small>Crédito que se libera</small><strong>{{ dinero(pago.linea_liberada, moneda) }}</strong></span></div>
    </section>
    <section class="detalle-pago-simple">
      <div class="detalle-titulo"><span>Aplicación del pago</span><small>Del estado más antiguo al más reciente</small></div>
      <ul>
        <li v-for="d in pago.detalle" :key="d.estado_cuenta">
          <span class="cuenta-icono"><ReceiptText :size="15" /></span>
          <span class="cuenta-datos"><strong>Cuenta de {{ mes(d.estado_cuenta) }}</strong><small v-if="d.dias_mora">Incluye {{ dinero(d.recargo_mora, moneda) }} por {{ d.dias_mora }} {{ d.dias_mora === 1 ? 'día' : 'días' }} de atraso</small><small v-else>Pagada sin recargo por atraso</small></span>
          <strong class="cuenta-monto">{{ dinero(d.total, moneda) }}</strong>
        </li>
      </ul>
    </section>
    <p v-if="pago.estado === 'ANULADO'" class="pago-anulado"><Ban :size="15" />Anulado: {{ pago.motivo_anulacion }}</p>
  </article>

  <!-- Vista detallada: desglose completo -->
  <article v-else class="panel" :class="{ anulado: pago.estado === 'ANULADO' }">
    <div class="entre">
      <h3>Pago {{ pago.numero }} · {{ fecha(pago.fecha) }}<span v-if="pago.cliente" class="suave"> · {{ pago.cliente }}</span><span v-if="pago.registrado_por" class="suave chico"> · registrado por {{ pago.registrado_por }}</span></h3>
      <span class="fila">
        <slot name="acciones" />
        <span v-if="pago.estado === 'ANULADO'" class="etiqueta error">anulado</span>
        <span class="etiqueta neutra">{{ pago.medio.toLowerCase() }}</span>
        <span v-if="pago.referencia" class="etiqueta neutra">{{ pago.entidad ? `${pago.entidad} · ref. ${pago.referencia}` : `código ${pago.referencia}` }}</span>
        <strong>{{ dinero(pago.total, moneda) }}</strong>
      </span>
    </div>
    <div class="tabla-scroll">
      <table>
        <thead>
          <tr>
            <th>Estado de cuenta</th><th class="num"><Termino clave="exigible">Exigible</Termino></th><th class="num">Días mora</th>
            <th class="num"><Termino clave="compensatorioMora">Comp. por mora</Termino></th><th class="num"><Termino clave="moratorio">Moratorio</Termino></th>
            <th class="num">Mora</th><th class="num">Interés</th><th class="num">Capital</th><th class="num">Total</th>
            <th class="num"><Termino clave="liberaLinea">Libera línea</Termino></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="d in pago.detalle" :key="d.estado_cuenta">
            <td>{{ d.estado_cuenta }} <span class="suave chico">vencía {{ fecha(d.fecha_pago_pactada) }}</span></td>
            <td class="num">{{ dinero(d.exigible, moneda) }}</td>
            <td class="num">{{ d.dias_mora }}</td>
            <td class="num">{{ dinero(d.interes_compensatorio_mora, moneda) }}<br /><span class="suave chico" v-if="d.dias_mora">× [<Potencia :tea="d.tea_compensatoria" :dias="d.dias_mora" menos-uno />]</span></td>
            <td class="num">{{ dinero(d.interes_moratorio, moneda) }}<br /><span class="suave chico" v-if="d.dias_mora">× [<Potencia :tea="d.tea_moratoria" :dias="d.dias_mora" menos-uno />]</span></td>
            <td class="num">{{ dinero(d.mora, moneda) }}</td>
            <td class="num">{{ dinero(d.interes, moneda) }}</td>
            <td class="num">{{ dinero(d.capital, moneda) }}</td>
            <td class="num"><strong>{{ dinero(d.total, moneda) }}</strong></td>
            <td class="num">{{ dinero(d.libera_linea, moneda) }}</td>
          </tr>
        </tbody>
        <tfoot v-if="pago.detalle.length > 1">
          <tr>
            <td colspan="5">Total</td>
            <td class="num">{{ dinero(pago.total_mora, moneda) }}</td>
            <td class="num">{{ dinero(pago.total_interes, moneda) }}</td>
            <td class="num">{{ dinero(pago.total_capital, moneda) }}</td>
            <td class="num">{{ dinero(pago.total, moneda) }}</td>
            <td class="num">{{ dinero(pago.linea_liberada, moneda) }}</td>
          </tr>
        </tfoot>
      </table>
    </div>
    <p v-if="pago.estado === 'ANULADO'" class="aviso">Anulado: {{ pago.motivo_anulacion }}</p>
    <p class="chico suave">
      <Termino clave="imputacion">Desglose según el orden de imputación del Anexo A</Termino>: mora {{ dinero(pago.total_mora, moneda) }} →
      interés compensatorio {{ dinero(pago.total_interes, moneda) }} → capital {{ dinero(pago.total_capital, moneda) }}.
    </p>
  </article>
</template>

<style scoped>
.anulado { opacity: 0.7; }
.frase { font-size: 16px; margin-top: 2px; }
.lista { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; }
.lista li { display: flex; justify-content: space-between; gap: 12px; padding: 7px 0; border-bottom: 1px solid var(--linea); font-variant-numeric: tabular-nums; }
.lista li:last-child { border-bottom: none; }
.pago-simple { position: relative; overflow: hidden; border: 1px solid #dce8e4; border-radius: 14px; background: #fff; box-shadow: 0 5px 20px rgb(30 41 59 / .045); }
.pago-simple::before { content: ''; position: absolute; inset: 0 auto 0 0; width: 3px; background: var(--exito); }
.pago-simple.anulado::before { background: var(--error); }
.pago-cabecera { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 16px; border-bottom: 1px solid #e8ecf2; background: #fbfcfe; }
.pago-identidad { display: flex; align-items: center; gap: 11px; min-width: 0; }
.pago-icono { display: grid; place-items: center; flex: 0 0 38px; height: 38px; border-radius: 11px; color: #087a61; background: var(--exito-suave); }
.pago-identidad p { color: #547168; font-size: 9px; font-weight: 800; letter-spacing: .045em; text-transform: uppercase; }
.pago-identidad h3 { margin-top: 3px; color: #273248; font-size: 14px; }
.pago-identidad small { display: block; margin-top: 3px; color: #7a8699; font-size: 9px; }
.pago-acciones { display: flex; align-items: center; justify-content: flex-end; gap: 7px; flex-wrap: wrap; }
.pago-acciones :deep(button.enlace) { padding: 5px 8px; border: 1px solid #efccd4; border-radius: 8px; color: #a8324c; background: #fffafb; font-size: 9px; }
.medio-pago, .referencia-pago, .estado-pago { display: inline-flex; align-items: center; gap: 5px; padding: 5px 9px; border-radius: 999px; font-size: 12px; font-weight: 750; }
.medio-pago { color: #526075; background: #eef1f5; }
.referencia-pago { color: #4f3cb3; background: #f0edff; }
.estado-pago { color: #087a61; background: var(--exito-suave); }
.estado-pago.anulado { color: var(--error); background: var(--error-suave); opacity: 1; }
.pago-resumen { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 18px; padding: 18px 20px; }
.pago-resumen > div:first-child { display: flex; flex-direction: column; }
.pago-resumen > div:first-child > span { color: #738096; font-size: 9px; font-weight: 700; }
.pago-resumen > div:first-child > strong { margin-top: 3px; color: #172033; font-size: 25px; letter-spacing: -.035em; }
.pago-resumen > div:first-child > small { margin-top: 4px; color: #7a8699; font-size: 9px; }
.linea-liberada { display: flex; align-items: center; gap: 9px; min-width: 185px; padding: 10px 12px; border: 1px solid #cfe8e0; border-radius: 10px; background: #f4fbf8; }
.liberada-icono { display: grid; place-items: center; flex: 0 0 32px; height: 32px; border-radius: 9px; color: #087a61; background: #dff5ed; }
.linea-liberada > span:last-child { display: flex; flex-direction: column; }
.linea-liberada small { color: #5f786f; font-size: 8px; }
.linea-liberada strong { margin-top: 2px; color: #075f4b; font-size: 12px; }
.detalle-pago-simple { margin: 0 20px 18px; overflow: hidden; border: 1px solid #e6eaf0; border-radius: 11px; }
.detalle-titulo { display: flex; justify-content: space-between; gap: 12px; padding: 9px 12px; border-bottom: 1px solid #e6eaf0; color: #526075; background: #f8fafc; font-size: 9px; font-weight: 800; letter-spacing: .04em; text-transform: uppercase; }
.detalle-titulo small { color: #8a95a6; font-size: 9px; font-weight: 600; letter-spacing: 0; text-transform: none; }
.detalle-pago-simple ul { display: flex; flex-direction: column; margin: 0; padding: 0; list-style: none; }
.detalle-pago-simple li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 10px; padding: 10px 12px; border-bottom: 1px solid #edf0f4; }
.detalle-pago-simple li:last-child { border-bottom: 0; }
.cuenta-icono { display: grid; place-items: center; width: 29px; height: 29px; border-radius: 8px; color: #4d6f91; background: #edf4fa; }
.cuenta-datos { display: flex; flex-direction: column; min-width: 0; }
.cuenta-datos strong { color: #344054; font-size: 11px; }
.cuenta-datos small { margin-top: 2px; color: #7a8699; font-size: 9px; }
.cuenta-monto { color: #273248; font-size: 12px; white-space: nowrap; }
.pago-anulado { display: flex; align-items: center; gap: 6px; margin: 0 20px 18px; padding: 9px 11px; border-radius: 9px; color: var(--error); background: var(--error-suave); font-size: 10px; }
@media (max-width: 650px) {
  .pago-cabecera { align-items: flex-start; flex-direction: column; }
  .pago-acciones { justify-content: flex-start; width: 100%; }
  .pago-resumen { grid-template-columns: 1fr; padding: 16px; }
  .linea-liberada { min-width: 0; }
  .detalle-pago-simple, .pago-anulado { margin-inline: 16px; }
}
</style>
