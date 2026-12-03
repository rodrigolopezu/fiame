<script setup>
// Tipo, periodo, valor y capitalización de una tasa (sección 1.1 de la especificación).
import { computed } from 'vue'
import { AlertTriangle } from 'lucide-vue-next'
import { PERIODOS } from '../formato'
import { excesoTope, nombreMoneda, porcentaje } from '../topes'
import Ayuda from './Ayuda.vue'

const tasa = defineModel({ type: Object, required: true })
const props = defineProps({
  titulo: { type: String, default: 'Tasa' },
  // Con moneda y clase ('compensatoria' o 'moratoria') avisa si supera el tope del BCRP.
  moneda: { type: String, default: null },
  clase: { type: String, default: null },
})
const exceso = computed(() => props.moneda && props.clase ? excesoTope(tasa.value, props.moneda, props.clase) : null)

function cambiarTipo(tipo) {
  tasa.value = { ...tasa.value, tipo, capitalizacion: tipo === 'NOMINAL' ? tasa.value.capitalizacion || 'DIARIA' : null }
}
</script>

<template>
  <fieldset class="tasa">
    <legend>{{ titulo }}</legend>
    <div class="grilla">
      <label class="campo">
        <span>Tipo <Ayuda texto="Efectiva: ya incluye la capitalización. Nominal: requiere indicar cada cuánto capitaliza." /></span>
        <select :value="tasa.tipo" autocomplete="off" @change="cambiarTipo($event.target.value)">
          <option value="EFECTIVA">Efectiva</option>
          <option value="NOMINAL">Nominal</option>
        </select>
      </label>
      <label class="campo">
        <span>Periodo <Ayuda texto="Periodo en que está expresada la tasa. Ej.: anual para una TEA o TNA." /></span>
        <select v-model="tasa.periodo" autocomplete="off">
          <option v-for="[valor, nombre] in PERIODOS" :key="valor" :value="valor">{{ nombre }}</option>
        </select>
      </label>
      <label class="campo">
        <span>Valor (%) <Ayuda texto="Valor de la tasa en porcentaje, hasta 7 decimales. Ej.: 24 para una TEA de 24 %." /></span>
        <input v-model="tasa.valor" inputmode="decimal" autocomplete="off" placeholder="24" />
      </label>
      <label v-if="tasa.tipo === 'NOMINAL'" class="campo">
        <span>Capitalización <Ayuda texto="Cada cuánto se capitalizan los intereses. No puede ser mayor que el periodo de la tasa. Por defecto, diaria." /></span>
        <select v-model="tasa.capitalizacion" autocomplete="off">
          <option v-for="[valor, nombre] in PERIODOS" :key="valor" :value="valor">{{ nombre }}</option>
        </select>
      </label>
    </div>
    <p v-if="exceso" class="aviso-tope" role="status">
      <AlertTriangle :size="15" aria-hidden="true" />
      <span>
        Equivale a una TEA de <strong>{{ porcentaje(exceso.tea) }}</strong>, por encima de la tasa máxima
        {{ exceso.clase }} del BCRP en {{ nombreMoneda(exceso.moneda) }} ({{ porcentaje(exceso.tope) }}).
        Puedes registrarla, pero se te pedirá confirmarla al guardar.
      </span>
    </p>
  </fieldset>
</template>

<style scoped>
.tasa { border: 1px solid var(--borde); border-radius: 6px; padding: 8px 10px 10px; margin: 0; }
legend { font-size: 12px; font-weight: 600; padding: 0 4px; }
.aviso-tope { display: flex; align-items: flex-start; gap: 8px; margin-top: 10px; padding: 9px 11px; border: 1px solid #f3d9a8; border-radius: var(--radio-chico); color: var(--alerta); background: var(--alerta-suave); font-size: 12.5px; line-height: 1.45; }
.aviso-tope svg { flex: none; margin-top: 1px; }
</style>
