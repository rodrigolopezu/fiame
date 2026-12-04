<script setup>
import { computed } from 'vue'
import { CalendarClock, FileText, ShoppingBag } from 'lucide-vue-next'
import { dinero, fecha, teaTexto } from '../formato'
import {
  diaMes, diaYFecha, estadoSimple, fraseAtraso, frasePago, mayuscula, mes,
} from '../lenguaje'
import { usarSimple } from '../vista'
import Potencia from './Potencia.vue'
import Termino from './Termino.vue'

const props = defineProps({
  ec: { type: Object, required: true },
  modo: { type: String, default: null }, // fuerza 'simple' o 'detallada'
  perspectiva: { type: String, default: 'vendedor' }, // 'vendedor' | 'cliente'
  nombre: { type: String, default: null }, // nombre del cliente para la vista simple del vendedor
})
const simple = usarSimple(props)
const clase = { PENDIENTE: 'info', VENCIDO: 'error', PAGADO: '' }
const nombreCliente = () => props.nombre || props.ec.cliente

// El compensatorio por mora corre sobre el capital desde la compra hasta hoy (las cuotas, desde
// el vencimiento). Si todas las líneas tienen los mismos días, se muestra la fórmula completa.
const hayCuotas = computed(() => props.ec.lineas.some((l) => l.cuota))
const diasCompensatorio = computed(() => {
  const deuda = props.ec.deuda_al_dia
  if (!deuda) return null
  const dias = new Set(props.ec.lineas.map((l) => (l.cuota ? 0 : l.dias)))
  return dias.size === 1 ? [...dias][0] + deuda.dias_mora : null
})
</script>

<template>
  <!-- Vista simple: lo que hay que pagar, en palabras de todos los días -->
  <article v-if="simple" class="estado-cuenta-simple" :class="`estado-${ec.estado.toLowerCase()}`">
    <header class="ec-cabecera">
      <div class="ec-identidad">
        <span class="ec-icono"><FileText :size="20" /></span>
        <div>
          <p class="ec-sobretitulo">Estado de cuenta · {{ mayuscula(mes(ec.fecha_corte)) }}</p>
          <h3>Compras del {{ diaMes(ec.periodo_desde) }} al {{ diaMes(ec.fecha_corte) }}<span v-if="ec.cliente"> · {{ ec.cliente }}</span></h3>
        </div>
      </div>
      <span class="ec-acciones">
        <slot name="acciones" />
        <span v-if="Number(ec.total_a_pagar) > 0" class="estado-pago" :class="clase[ec.estado]">{{ estadoSimple(ec.estado) }}</span>
      </span>
    </header>

    <div v-if="Number(ec.total_a_pagar) > 0" class="ec-principal">
      <div class="ec-monto">
        <span>{{ ec.estado === 'PAGADO' ? 'Total del estado' : ec.estado === 'VENCIDO' ? 'Total originalmente facturado' : 'Total por pagar' }}</span>
        <strong>{{ dinero(ec.total_a_pagar, ec.moneda) }}</strong>
        <small>{{ ec.lineas.length }} {{ ec.lineas.length === 1 ? 'movimiento incluido' : 'movimientos incluidos' }}</small>
      </div>
      <div class="ec-vencimiento" :class="{ atrasado: ec.estado === 'VENCIDO' }">
        <span class="vencimiento-icono"><CalendarClock :size="19" /></span>
        <div><span>{{ ec.estado === 'PENDIENTE' ? 'Fecha límite' : 'Fecha de vencimiento' }}</span><strong>{{ diaYFecha(ec.fecha_pago) }}</strong></div>
      </div>
    </div>

    <div v-else class="ec-sin-movimientos">
      <span class="vencimiento-icono"><FileText :size="19" /></span>
      <div><strong>Sin consumos en este corte</strong><p>No se generó ningún monto por pagar.</p></div>
    </div>

    <section v-if="ec.lineas.length" class="ec-movimientos">
      <div class="movimientos-titulo"><span>Detalle del periodo</span><small>{{ ec.lineas.length }} {{ ec.lineas.length === 1 ? 'concepto' : 'conceptos' }}</small></div>
      <ul class="lista">
        <li v-for="(l, n) in ec.lineas" :key="n">
          <span class="movimiento-icono"><ShoppingBag :size="16" /></span>
          <span class="movimiento-datos"><strong>{{ l.descripcion }}</strong><small>{{ l.cuota ? `Cuota ${l.cuota.replace('/', ' de ')}` : `Compra del ${diaMes(l.fecha)}` }}</small></span>
          <strong class="movimiento-monto">{{ dinero(l.total, ec.moneda) }}</strong>
        </li>
      </ul>
    </section>

    <div v-if="ec.lineas.length" class="ec-desglose">
      <div><span>Productos y capital</span><strong>{{ dinero(ec.total_capital, ec.moneda) }}</strong></div>
      <div><span>Interés del crédito</span><strong>{{ dinero(ec.total_interes, ec.moneda) }}</strong></div>
      <div class="desglose-total"><span>Total facturado</span><strong>{{ dinero(ec.total_a_pagar, ec.moneda) }}</strong></div>
    </div>

    <p v-if="ec.deuda_al_dia" class="aviso ec-aviso">
      {{ fraseAtraso(ec.deuda_al_dia.dias_mora, ec.deuda_al_dia.recargo, ec.deuda_al_dia.total_a_pagar, ec.moneda, perspectiva, nombreCliente()) }}
    </p>
    <p v-if="ec.pago && Number(ec.total_a_pagar) > 0" :class="ec.pago.dias_mora ? 'aviso alerta ec-aviso' : 'pago-confirmado'">
      {{ frasePago(ec.pago, ec.moneda, perspectiva, nombreCliente()) }}
    </p>
    <p v-for="v in ec.vencidos_anteriores" :key="v.codigo" class="ec-anterior">
      Además, el pago de {{ mes(v.codigo) }} ({{ dinero(v.exigible, ec.moneda) }}) seguía pendiente al cierre de este mes.
    </p>
  </article>

  <!-- Vista detallada: todas las cifras y términos financieros -->
  <article v-else class="panel" :class="{ vencido: ec.estado === 'VENCIDO' }">
    <div class="entre">
      <div>
        <h3>{{ ec.codigo }}<span v-if="ec.cliente" class="suave"> · {{ ec.cliente }}</span></h3>
        <p class="suave chico">
          Periodo {{ fecha(ec.periodo_desde) }} – {{ fecha(ec.fecha_corte) }} (<Termino clave="corte">corte</Termino>) · pagar hasta el <strong>{{ fecha(ec.fecha_pago) }}</strong>
        </p>
      </div>
      <span class="fila">
        <slot name="acciones" />
        <span v-if="ec.pagado_con" class="suave chico">Pago {{ ec.pagado_con }}</span>
        <span class="etiqueta" :class="clase[ec.estado]">{{ ec.estado.toLowerCase() }}</span>
      </span>
    </div>

    <p class="chico suave">
      <Termino clave="compensatorio">Compensatoria</Termino> {{ ec.tasa_compensatoria }} (<Termino clave="tea">TEA</Termino> {{ teaTexto(ec.tea_compensatoria) }}) ·
      <Termino clave="moratorio">Moratoria</Termino> {{ ec.tasa_moratoria }} (TEA {{ teaTexto(ec.tea_moratoria) }})
    </p>

    <div class="tabla-scroll">
      <table>
        <thead>
          <tr>
            <th>Fecha</th><th>Concepto</th>
            <th class="num"><Termino clave="capital">Capital</Termino></th><th class="num">Días</th>
            <th class="num">Cálculo del interés</th>
            <th class="num"><Termino clave="compensatorio">Interés</Termino></th><th class="num">Total</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!ec.lineas.length"><td colspan="7" class="suave">Sin compras ni cuotas en el periodo.</td></tr>
          <tr v-for="(l, n) in ec.lineas" :key="n">
            <td>{{ fecha(l.fecha) }}</td>
            <td>{{ l.descripcion }}<span v-if="l.cuota" class="suave"> · cuota {{ l.cuota }}</span> <span class="suave chico">(venta {{ l.venta }})</span></td>
            <td class="num">{{ dinero(l.capital, ec.moneda) }}</td>
            <td class="num">{{ l.dias ?? '—' }}</td>
            <td class="num"><Potencia :tea="ec.tea_compensatoria" :dias="l.cuota ? 30 : l.dias" menos-uno /></td>
            <td class="num">{{ dinero(l.interes, ec.moneda) }}</td>
            <td class="num">{{ dinero(l.total, ec.moneda) }}</td>
          </tr>
        </tbody>
        <tfoot>
          <tr>
            <td colspan="2"><Termino clave="exigible">Total a pagar</Termino></td>
            <td class="num">{{ dinero(ec.total_capital, ec.moneda) }}</td>
            <td></td><td></td>
            <td class="num">{{ dinero(ec.total_interes, ec.moneda) }}</td>
            <td class="num">{{ dinero(ec.total_a_pagar, ec.moneda) }}</td>
          </tr>
        </tfoot>
      </table>
    </div>
    <p class="chico suave">
      Interés de una compra = capital × [(1 + TEA)<sup>días/360</sup> − 1]. Interés de una cuota: el de su cronograma, con (1 + TEA)<sup>30/360</sup>.
    </p>

    <div v-if="ec.deuda_al_dia" class="aviso">
      <strong>Vencido: {{ ec.deuda_al_dia.dias_mora }} días de atraso al {{ fecha(ec.deuda_al_dia.fecha) }}.</strong>
      Intereses por mora: <Termino clave="compensatorioMora">compensatorio</Termino> {{ dinero(ec.deuda_al_dia.interes_compensatorio, ec.moneda) }}
      <template v-if="diasCompensatorio !== null">(capital × [<Potencia :tea="ec.tea_compensatoria" :dias="diasCompensatorio" menos-uno />]<template v-if="!hayCuotas"> − {{ dinero(ec.total_interes, ec.moneda) }} ya cobrados</template>)</template>
      <template v-else>(sobre el capital, desde la compra hasta hoy, menos el interés ya cobrado)</template> +
      <Termino clave="moratorio">moratorio</Termino> {{ dinero(ec.deuda_al_dia.interes_moratorio, ec.moneda) }}
      (capital × [<Potencia :tea="ec.tea_moratoria" :dias="ec.deuda_al_dia.dias_mora" menos-uno />]).
      Debe hoy <strong>{{ dinero(ec.deuda_al_dia.total_a_pagar, ec.moneda) }}</strong>.
    </div>

    <div v-if="ec.pago && Number(ec.total_a_pagar) > 0" class="aviso" :class="ec.pago.dias_mora ? 'alerta' : 'info'">
      <strong>Pagado el {{ fecha(ec.pago.fecha) }} (pago {{ ec.pago.numero }}){{ ec.pago.dias_mora ? ` con ${ec.pago.dias_mora} ${ec.pago.dias_mora === 1 ? 'día' : 'días'} de atraso` : ' a tiempo' }}.</strong>
      <template v-if="ec.pago.dias_mora">
        Intereses por mora: <Termino clave="compensatorioMora">compensatorio</Termino> {{ dinero(ec.pago.interes_compensatorio_mora, ec.moneda) }}
        + <Termino clave="moratorio">moratorio</Termino> {{ dinero(ec.pago.interes_moratorio, ec.moneda) }}
        = {{ dinero(ec.pago.recargo_mora, ec.moneda) }}.
        Total pagado <strong>{{ dinero(ec.pago.total, ec.moneda) }}</strong> ({{ dinero(ec.pago.exigible, ec.moneda) }} exigible + mora).
      </template>
      <template v-else>Total pagado <strong>{{ dinero(ec.pago.total, ec.moneda) }}</strong>.</template>
    </div>

    <div class="pie chico suave">
      <span><Termino clave="linea">Línea</Termino> al corte: límite {{ dinero(ec.linea.limite, ec.moneda) }} · usado {{ dinero(ec.linea.usado, ec.moneda) }} · disponible {{ dinero(ec.linea.disponible, ec.moneda) }}</span>
      <span v-for="v in ec.vencidos_anteriores" :key="v.codigo">
        Informativo: {{ v.codigo }} vencido el {{ fecha(v.fecha_pago) }} ({{ dinero(v.exigible, ec.moneda) }}, {{ v.dias_atraso }} días de atraso al corte)
      </span>
    </div>
  </article>
</template>

<style scoped>
.vencido { border-color: var(--error-borde); }
.pie { display: flex; flex-direction: column; gap: 2px; }
.frase { font-size: 16px; margin-top: 2px; }
.estado-cuenta-simple { position: relative; overflow: hidden; border: 1px solid #e1e6ef; border-radius: 14px; background: #fff; box-shadow: 0 5px 20px rgb(30 41 59 / 0.045); }
.estado-cuenta-simple::before { content: ''; position: absolute; inset: 0 auto 0 0; width: 3px; background: #8b7ff0; }
.estado-cuenta-simple.estado-vencido { border-color: #f1c8d1; }
.estado-cuenta-simple.estado-vencido::before { background: var(--error); }
.estado-cuenta-simple.estado-pagado::before { background: var(--exito); }
.ec-cabecera { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 16px; border-bottom: 1px solid #e8ecf2; background: #fbfcfe; }
.ec-identidad { display: flex; align-items: center; gap: 10px; min-width: 0; }
.ec-icono { display: grid; place-items: center; flex: 0 0 36px; height: 36px; border-radius: 10px; color: #6656a8; background: #f0edfb; }
.ec-sobretitulo { color: #665f85; font-size: 9px; font-weight: 800; letter-spacing: 0.07em; text-transform: uppercase; }
.ec-identidad h3 { margin-top: 2px; color: #273248; font-size: 13px; }
.ec-acciones { display: flex; align-items: center; justify-content: flex-end; gap: 8px; flex-wrap: wrap; }
.estado-pago { display: inline-flex; align-items: center; padding: 4px 9px; border-radius: 999px; color: var(--marca); background: var(--marca-suave); font-size: 10px; font-weight: 750; }
.estado-pago.error { color: var(--error); background: var(--error-suave); }
.estado-pago:not(.info):not(.error) { color: var(--exito); background: var(--exito-suave); }
.ec-principal { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 18px; padding: 18px 20px; }
.ec-monto { display: flex; flex-direction: column; }
.ec-monto > span, .ec-vencimiento span, .ec-desglose span { color: #738096; font-size: 10px; font-weight: 650; }
.ec-monto > strong { margin-top: 3px; color: #172033; font-size: 27px; line-height: 1.1; letter-spacing: -0.035em; font-variant-numeric: tabular-nums; }
.ec-monto small { margin-top: 5px; color: #7a8699; font-size: 10px; }
.ec-vencimiento { display: flex; align-items: center; gap: 10px; min-width: 185px; padding: 11px 13px; border: 1px solid #e1e7ee; border-radius: 11px; background: #f8fafc; }
.ec-vencimiento.atrasado { border-color: #f1c8d1; background: #fffafb; }
.vencimiento-icono { display: grid; place-items: center; flex: 0 0 34px; height: 34px; border-radius: 9px; color: #6656a8; background: #ece9fb; }
.ec-vencimiento.atrasado .vencimiento-icono { color: var(--error); background: var(--error-suave); }
.ec-vencimiento div { display: flex; flex-direction: column; }
.ec-vencimiento strong { margin-top: 2px; color: #273248; font-size: 12px; text-transform: capitalize; }
.ec-sin-movimientos { display: flex; align-items: center; gap: 11px; padding: 18px 20px; }
.ec-sin-movimientos strong { color: #3b465a; font-size: 12px; }
.ec-sin-movimientos p { margin-top: 2px; color: #7a8699; font-size: 10px; }
.ec-movimientos { margin: 0 20px; border: 1px solid #e6eaf0; border-radius: 11px; overflow: hidden; }
.movimientos-titulo { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 9px 12px; color: #526075; background: #f8fafc; border-bottom: 1px solid #e6eaf0; font-size: 10px; font-weight: 750; text-transform: uppercase; }
.movimientos-titulo small { color: #8a95a6; font-size: 9px; font-weight: 650; text-transform: none; }
.lista { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; }
.lista li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 10px; padding: 10px 12px; border-bottom: 1px solid #edf0f4; font-variant-numeric: tabular-nums; }
.lista li:last-child { border-bottom: none; }
.movimiento-icono { display: grid; place-items: center; width: 30px; height: 30px; border-radius: 8px; color: #4d6f91; background: #edf4fa; }
.movimiento-datos { display: flex; flex-direction: column; min-width: 0; }
.movimiento-datos strong { overflow: hidden; color: #344054; font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
.movimiento-datos small { margin-top: 2px; color: #7a8699; font-size: 9px; }
.movimiento-monto { color: #273248; font-size: 12px; white-space: nowrap; }
.ec-desglose { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1px; margin: 14px 20px 18px; overflow: hidden; border: 1px solid #e6eaf0; border-radius: 10px; background: #e6eaf0; }
.ec-desglose > div { display: flex; flex-direction: column; padding: 10px 12px; background: #fff; }
.ec-desglose strong { margin-top: 3px; color: #344054; font-size: 12px; font-variant-numeric: tabular-nums; }
.ec-desglose .desglose-total { background: #f7f5ff; }
.ec-desglose .desglose-total strong { color: var(--marca-fuerte); }
.ec-aviso { margin: 0 20px 18px; font-size: 11px; }
.pago-confirmado { margin: 0 20px 18px; padding: 9px 11px; border-radius: 9px; color: #087a61; background: #e7f6f1; font-size: 10px; }
.ec-anterior { margin: 0 20px 12px; color: #7a8699; font-size: 10px; }
@media (max-width: 620px) {
  .ec-cabecera { align-items: flex-start; flex-direction: column; }
  .ec-acciones { width: 100%; justify-content: space-between; }
  .ec-principal { grid-template-columns: 1fr; padding: 16px; }
  .ec-vencimiento { min-width: 0; }
  .ec-movimientos { margin-inline: 16px; }
  .ec-desglose { grid-template-columns: 1fr; margin-inline: 16px; }
  .ec-aviso, .pago-confirmado, .ec-anterior { margin-inline: 16px; }
}
</style>
