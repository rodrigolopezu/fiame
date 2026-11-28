<script setup>
import { Ban, CalendarClock, CheckCircle2, Clock3, Package, ShoppingBag, WalletCards } from 'lucide-vue-next'
import { dinero, fecha, teaTexto } from '../formato'
import { diaMes, diaYFecha } from '../lenguaje'
import { usarSimple } from '../vista'
import Potencia from './Potencia.vue'
import Termino from './Termino.vue'

const props = defineProps({
  venta: { type: Object, required: true },
  modo: { type: String, default: null }, // fuerza 'simple' o 'detallada'
})
const simple = usarSimple(props)
const clase = { VIGENTE: 'info', PAGADA: '', ANULADA: 'neutra' }
const ESTADO_SIMPLE = { VIGENTE: 'Por pagar', PAGADA: 'Pagada', ANULADA: 'Anulada' }
</script>

<template>
  <!-- Vista simple: qué se compró y cómo se paga -->
  <article v-if="simple" class="venta-simple" :class="`venta-${venta.estado.toLowerCase()}`">
    <header class="venta-cabecera">
      <div class="venta-identidad">
        <span class="venta-icono"><ShoppingBag :size="20" aria-hidden="true" /></span>
        <div>
          <p class="venta-sobretitulo">{{ venta.numero ? `Venta ${venta.numero} · ` : '' }}{{ diaYFecha(venta.fecha) }}<span v-if="venta.cliente"> · {{ venta.cliente }}</span></p>
          <h3>{{ venta.items.map((i) => i.descripcion).join(', ') }}</h3>
          <small v-if="venta.registrado_por">Registrada por {{ venta.registrado_por }}</small>
        </div>
      </div>
      <span class="venta-acciones">
        <slot name="acciones" />
        <span class="modalidad-venta"><WalletCards :size="13" aria-hidden="true" />{{ venta.modalidad === 'CUOTAS' ? `${venta.numero_cuotas} cuotas` : 'Fin de mes' }}</span>
        <span class="estado-venta" :class="clase[venta.estado]">
          <Clock3 v-if="venta.estado === 'VIGENTE'" :size="13" aria-hidden="true" />
          <CheckCircle2 v-else-if="venta.estado === 'PAGADA'" :size="13" aria-hidden="true" />
          <Ban v-else :size="13" aria-hidden="true" />
          {{ ESTADO_SIMPLE[venta.estado] }}
        </span>
      </span>
    </header>

    <section class="productos-venta">
      <div class="productos-titulo"><span>Productos de la venta</span><small>{{ venta.items.length }} {{ venta.items.length === 1 ? 'producto' : 'productos' }}</small></div>
      <ul class="lista-productos">
        <li v-for="(i, n) in venta.items" :key="n">
          <span class="producto-icono"><Package :size="15" aria-hidden="true" /></span>
          <span class="producto-datos"><strong>{{ i.descripcion }}</strong><small>{{ Number(i.cantidad) }} {{ Number(i.cantidad) === 1 ? 'unidad' : 'unidades' }}<template v-if="i.moneda !== venta.moneda"> · {{ dinero(i.precio_lista, i.moneda) }} c/u · TC {{ venta.tipo_cambio }}</template></small></span>
          <strong class="producto-monto">{{ dinero(i.subtotal, venta.moneda) }}</strong>
        </li>
      </ul>
    </section>

    <section class="resumen-pago-venta">
      <div class="pago-principal">
        <span class="pago-icono"><WalletCards :size="19" aria-hidden="true" /></span>
        <div>
          <small>{{ venta.modalidad === 'FIN_DE_MES' ? 'Pago único' : `Plan de ${venta.numero_cuotas} cuotas` }}</small>
          <strong>{{ venta.modalidad === 'FIN_DE_MES' ? dinero(venta.total, venta.moneda) : `${dinero(venta.cuotas[0].cuota, venta.moneda)} por cuota` }}</strong>
          <p>{{ venta.modalidad === 'FIN_DE_MES' ? `Incluye ${dinero(venta.interes, venta.moneda)} de interés por ${venta.dias} días de crédito.` : `Incluye ${dinero(venta.interes, venta.moneda)} de interés por ${venta.dias} días de gracia, distribuido en las cuotas.` }}</p>
        </div>
      </div>
      <div class="fecha-pago-venta">
        <span class="fecha-icono"><CalendarClock :size="18" aria-hidden="true" /></span>
        <div><small>{{ venta.modalidad === 'FIN_DE_MES' ? 'Paga hasta' : 'Primera cuota' }}</small><strong>{{ diaYFecha(venta.modalidad === 'FIN_DE_MES' ? venta.fecha_pago : venta.cuotas[0].fecha_vencimiento) }}</strong></div>
      </div>
    </section>

    <div v-if="venta.modalidad === 'CUOTAS'" class="cronograma-simple">
      <div class="cronograma-titulo"><span>Cronograma de cuotas</span><small>La línea se libera con cada pago</small></div>
      <div class="tabla-scroll">
        <table>
          <thead><tr><th>Cuota</th><th>Vence</th><th class="num">Monto</th><th>Estado</th></tr></thead>
          <tbody>
            <tr v-for="c in venta.cuotas" :key="c.numero">
              <td>{{ c.numero }} de {{ venta.numero_cuotas }}</td>
              <td>{{ diaYFecha(c.fecha_vencimiento) }}</td>
              <td class="num"><strong>{{ dinero(c.cuota, venta.moneda) }}</strong></td>
              <td><span class="etiqueta" :class="c.estado === 'PAGADA' ? '' : 'neutra'">{{ c.estado === 'PAGADA' ? 'Pagada' : 'Pendiente' }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="nota-gracia">El periodo de gracia termina el {{ diaMes(venta.fecha_pago) }}; desde allí comienzan los vencimientos mensuales.</p>
    </div>
  </article>

  <!-- Vista detallada: cálculo completo -->
  <article v-else class="panel">
    <div class="entre">
      <h3>Venta {{ venta.numero || '' }} · {{ fecha(venta.fecha) }}<span v-if="venta.cliente" class="suave"> · {{ venta.cliente }}</span><span v-if="venta.registrado_por" class="suave chico"> · registrada por {{ venta.registrado_por }}</span></h3>
      <span class="fila">
        <slot name="acciones" />
        <span class="etiqueta neutra">{{ venta.modalidad === 'CUOTAS' ? `${venta.numero_cuotas} cuotas` : 'Fin de mes' }}</span>
        <span class="etiqueta" :class="clase[venta.estado]">{{ venta.estado.toLowerCase() }}</span>
      </span>
    </div>

    <div class="tabla-scroll">
      <table>
        <thead><tr><th>Producto</th><th class="num">Cant.</th><th class="num">Precio lista</th><th class="num">Subtotal</th></tr></thead>
        <tbody>
          <tr v-for="(i, n) in venta.items" :key="n">
            <td>{{ i.descripcion }}</td>
            <td class="num">{{ i.cantidad }}</td>
            <td class="num">{{ dinero(i.precio_lista, i.moneda) }}</td>
            <td class="num">{{ dinero(i.subtotal, venta.moneda) }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <dl class="datos">
      <div><dt><Termino clave="capital">Capital</Termino> (consume línea)</dt><dd>{{ dinero(venta.capital, venta.moneda) }}</dd></div>
      <div v-if="venta.tipo_cambio"><dt><Termino clave="tipoCambio">Tipo de cambio</Termino></dt><dd>{{ venta.tipo_cambio }}</dd></div>
      <div><dt>Tasa pactada</dt><dd>{{ venta.tasa_compensatoria }}</dd></div>
      <div><dt><Termino clave="tea">TEA</Termino> aplicada</dt><dd>{{ teaTexto(venta.tea_compensatoria) }}</dd></div>
      <div><dt><Termino clave="corte">Corte</Termino> / pago del ciclo</dt><dd>{{ fecha(venta.fecha_corte) }} · {{ fecha(venta.fecha_pago) }}</dd></div>
      <div><dt><template v-if="venta.modalidad === 'CUOTAS'"><Termino clave="gracia">Días de gracia</Termino></template><template v-else>Días hasta el pago</template></dt><dd>{{ venta.dias }}</dd></div>
      <div><dt>{{ venta.modalidad === 'CUOTAS' ? 'Interés de la gracia' : 'Interés compensatorio' }}</dt><dd>{{ dinero(venta.interes, venta.moneda) }}</dd></div>
      <div><dt><template v-if="venta.modalidad === 'CUOTAS'"><Termino clave="capitalizado">Capital capitalizado</Termino></template><template v-else>Total a pagar</template></dt><dd><strong>{{ dinero(venta.total, venta.moneda) }}</strong></dd></div>
      <div v-if="venta.estado_cuenta"><dt>Cobrada en</dt><dd>{{ venta.estado_cuenta }}</dd></div>
    </dl>

    <div class="formulas">
      <template v-if="venta.modalidad === 'FIN_DE_MES'">
        <p>
          <strong>Interés</strong> = capital × [(1 + TEA)<sup>días/360</sup> − 1]
          = {{ dinero(venta.capital, venta.moneda) }} × [<Potencia :tea="venta.tea_compensatoria" :dias="venta.dias" menos-uno />]
          = <strong>{{ dinero(venta.interes, venta.moneda) }}</strong>
        </p>
      </template>
      <template v-else>
        <p>
          <strong>Capital capitalizado</strong> = capital × (1 + TEA)<sup>días de gracia/360</sup>
          = {{ dinero(venta.capital, venta.moneda) }} × <Potencia :tea="venta.tea_compensatoria" :dias="venta.dias" />
          = <strong>{{ dinero(venta.total, venta.moneda) }}</strong>
        </p>
        <p>
          <strong>Cuota</strong> = capitalizado × i × (1 + i)<sup>n</sup> / [(1 + i)<sup>n</sup> − 1],
          con i = (1 + TEA)<sup>30/360</sup> − 1 = <Potencia :tea="venta.tea_compensatoria" :dias="30" menos-uno /> y n = {{ venta.numero_cuotas }}
        </p>
      </template>
    </div>

    <div v-if="venta.cuotas.length" class="tabla-scroll">
      <h4>Cronograma · <Termino clave="frances">método francés vencido ordinario</Termino></h4>
      <table>
        <thead>
          <tr>
            <th>N.°</th><th>Vence</th><th class="num"><Termino clave="saldo">Saldo inicial</Termino></th><th class="num">Interés</th><th class="num">Cuota</th>
            <th class="num"><Termino clave="amortizacion">Amortización</Termino></th><th class="num">Saldo final</th>
            <th class="num"><Termino clave="liberaLinea">Libera línea</Termino></th><th>Estado</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="c in venta.cuotas" :key="c.numero">
            <td>{{ c.numero }}</td>
            <td>{{ fecha(c.fecha_vencimiento) }}</td>
            <td class="num">{{ dinero(c.saldo_inicial, venta.moneda) }}</td>
            <td class="num">{{ dinero(c.interes, venta.moneda) }}</td>
            <td class="num"><strong>{{ dinero(c.cuota, venta.moneda) }}</strong></td>
            <td class="num">{{ dinero(c.amortizacion, venta.moneda) }}</td>
            <td class="num">{{ dinero(c.saldo_final, venta.moneda) }}</td>
            <td class="num">{{ dinero(c.libera_linea, venta.moneda) }}</td>
            <td><span class="etiqueta" :class="c.estado === 'PAGADA' ? '' : 'neutra'">{{ c.estado.toLowerCase() }}</span> <span class="suave chico">{{ c.estado_cuenta }}</span></td>
          </tr>
        </tbody>
      </table>
    </div>
  </article>
</template>

<style scoped>
.datos { margin: 0; display: grid; gap: 10px 18px; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); }
dt { font-size: 13px; color: var(--suave); }
dd { margin: 0; font-variant-numeric: tabular-nums; }
.formulas { display: flex; flex-direction: column; gap: 6px; padding: 13px 15px; background: var(--panel-suave); border: 1px solid var(--linea); border-radius: var(--radio-chico); font-size: 14px; line-height: 1.5; }
.formulas sup { font-size: 0.75em; line-height: 0; }
.venta-simple { position: relative; overflow: hidden; border: 1px solid #e1e6ef; border-radius: 14px; background: #fff; box-shadow: 0 5px 20px rgb(30 41 59 / .045); }
.venta-simple::before { content: ''; position: absolute; inset: 0 auto 0 0; width: 3px; background: var(--marca); }
.venta-simple.venta-pagada::before { background: var(--exito); }
.venta-simple.venta-anulada { opacity: .72; }
.venta-simple.venta-anulada::before { background: #98a2b3; }
.venta-cabecera { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 16px 18px; border-bottom: 1px solid #e8ecf2; background: #fbfcfe; }
.venta-identidad { display: flex; align-items: center; gap: 11px; min-width: 0; }
.venta-icono { display: grid; place-items: center; flex: 0 0 42px; height: 42px; border-radius: 12px; color: var(--marca); background: var(--marca-suave); }
.venta-pagada .venta-icono { color: #087a61; background: var(--exito-suave); }
.venta-anulada .venta-icono { color: #64748b; background: #eef1f5; }
.venta-identidad > div { min-width: 0; }
.venta-sobretitulo { color: #665f85; font-size: 12px; font-weight: 800; letter-spacing: .045em; text-transform: uppercase; }
.venta-identidad h3 { margin-top: 4px; overflow: hidden; color: #273248; font-size: 16px; text-overflow: ellipsis; white-space: nowrap; }
.venta-identidad small { display: block; margin-top: 4px; color: #667085; font-size: 12px; }
.venta-acciones { display: flex; align-items: center; justify-content: flex-end; gap: 7px; flex-wrap: wrap; }
.venta-acciones :deep(button.enlace) { padding: 6px 9px; border: 1px solid #efccd4; border-radius: 8px; color: #a8324c; background: #fffafb; font-size: 12px; }
.modalidad-venta, .estado-venta { display: inline-flex; align-items: center; gap: 5px; padding: 6px 10px; border-radius: 999px; font-size: 12px; font-weight: 750; white-space: nowrap; }
.modalidad-venta { color: #526075; background: #eef1f5; }
.estado-venta { color: var(--marca); background: var(--marca-suave); }
.estado-venta:not(.info):not(.neutra) { color: #087a61; background: var(--exito-suave); }
.estado-venta.neutra { color: #64748b; background: #eef1f5; }
.productos-venta { margin: 16px 18px 0; overflow: hidden; border: 1px solid #e6eaf0; border-radius: 12px; }
.productos-titulo, .cronograma-titulo { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 11px 14px; color: #526075; border-bottom: 1px solid #e6eaf0; background: #f8fafc; font-size: 13px; font-weight: 800; letter-spacing: .035em; text-transform: uppercase; }
.productos-titulo small, .cronograma-titulo small { color: #667085; font-size: 12px; font-weight: 600; letter-spacing: 0; text-transform: none; }
.lista-productos { display: flex; flex-direction: column; margin: 0; padding: 0; list-style: none; }
.lista-productos li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 12px; padding: 12px 14px; border-bottom: 1px solid #edf0f4; }
.lista-productos li:last-child { border-bottom: 0; }
.producto-icono { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 9px; color: #4d6f91; background: #edf4fa; }
.producto-datos { display: flex; flex-direction: column; min-width: 0; }
.producto-datos strong { overflow: hidden; color: #344054; font-size: 14px; text-overflow: ellipsis; white-space: nowrap; }
.producto-datos small { margin-top: 3px; color: #667085; font-size: 12px; }
.producto-monto { color: #273248; font-size: 15px; font-variant-numeric: tabular-nums; white-space: nowrap; }
.resumen-pago-venta { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 18px; margin: 16px 18px 18px; padding: 15px 16px; border: 1px solid #ddd8fa; border-radius: 12px; background: linear-gradient(120deg, #faf9ff, #f6f3ff); }
.pago-principal { display: flex; align-items: center; gap: 10px; min-width: 0; }
.pago-icono, .fecha-icono { display: grid; place-items: center; flex: 0 0 35px; height: 35px; border-radius: 10px; color: var(--marca); background: #ebe7ff; }
.pago-principal > div, .fecha-pago-venta > div { display: flex; flex-direction: column; min-width: 0; }
.pago-principal small, .fecha-pago-venta small { color: #667085; font-size: 12px; font-weight: 700; }
.pago-principal strong { margin-top: 3px; color: #282143; font-size: 17px; }
.pago-principal p { margin-top: 4px; color: #625c7d; font-size: 13px; line-height: 1.45; }
.fecha-pago-venta { display: flex; align-items: center; gap: 9px; min-width: 175px; padding-left: 16px; border-left: 1px solid #ddd8fa; }
.fecha-pago-venta strong { margin-top: 3px; color: #282143; font-size: 14px; text-transform: capitalize; }
.cronograma-simple { margin: 0 18px 18px; overflow: hidden; border: 1px solid #e6eaf0; border-radius: 12px; }
.cronograma-simple .tabla-scroll { padding: 0 10px; }
.cronograma-simple th { padding-top: 10px; font-size: 12px; }
.cronograma-simple td { font-size: 13px; }
.nota-gracia { padding: 10px 12px; border-top: 1px solid #e8ecf2; color: #667085; background: #fbfcfe; font-size: 12px; line-height: 1.45; }
@media (max-width: 650px) {
  .venta-cabecera { align-items: flex-start; flex-direction: column; }
  .venta-acciones { justify-content: flex-start; width: 100%; }
  .venta-identidad h3 { white-space: normal; }
  .resumen-pago-venta { grid-template-columns: 1fr; }
  .fecha-pago-venta { min-width: 0; padding: 11px 0 0; border-top: 1px solid #ddd8fa; border-left: 0; }
  .productos-venta, .resumen-pago-venta, .cronograma-simple { margin-inline: 12px; }
}
</style>
