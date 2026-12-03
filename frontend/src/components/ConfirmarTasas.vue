<script setup>
// Segunda confirmación antes de guardar tasas que superan el tope del BCRP.
import { onMounted, ref } from 'vue'
import { AlertTriangle, X } from 'lucide-vue-next'
import { TOPES, nombreMoneda, porcentaje } from '../topes'

defineProps({ excesos: { type: Array, required: true } })
const emit = defineEmits(['confirmar', 'cancelar'])
const caja = ref(null)
onMounted(() => caja.value?.focus())
</script>

<template>
  <Teleport to="body">
    <div class="modal-fondo" @mousedown.self="emit('cancelar')">
      <section ref="caja" class="modal-tope" role="alertdialog" aria-modal="true" aria-labelledby="titulo-tope" tabindex="-1" @keydown.esc="emit('cancelar')">
        <header>
          <span class="icono"><AlertTriangle :size="24" /></span>
          <span><small>Tasa por encima del tope</small><h2 id="titulo-tope">¿Estás seguro de guardar estas tasas?</h2></span>
          <button type="button" aria-label="Cerrar" @click="emit('cancelar')"><X :size="20" /></button>
        </header>
        <div class="contenido">
          <p>Estas tasas superan las tasas máximas que fija el BCRP para el periodo {{ TOPES.vigencia }}:</p>
          <ul>
            <li v-for="e in excesos" :key="e.clase">
              <span>Tasa {{ e.clase }}</span>
              <strong>TEA {{ porcentaje(e.tea) }}</strong>
              <small>tope en {{ nombreMoneda(e.moneda) }}: {{ porcentaje(e.tope) }}</small>
            </li>
          </ul>
          <p>Si es la tasa pactada con el cliente, puedes guardarla igual.</p>
        </div>
        <footer>
          <button type="button" @click="emit('cancelar')">Revisar tasas</button>
          <button type="button" class="confirmar" @click="emit('confirmar')">Sí, guardar igual</button>
        </footer>
      </section>
    </div>
  </Teleport>
</template>

<style scoped>
.modal-fondo { position: fixed; z-index: 1000; inset: 0; display: grid; place-items: center; padding: 20px; background: rgb(15 23 42 / .58); backdrop-filter: blur(3px); }
.modal-tope { width: min(540px, 100%); overflow: hidden; border: 1px solid #efe2c8; border-radius: 18px; outline: none; background: #fff; box-shadow: 0 28px 80px rgb(15 23 42 / .28); }
header { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 12px; padding: 19px 21px; border-bottom: 1px solid #f3e6cc; background: #fffaf0; }
.icono { display: grid; place-items: center; width: 46px; height: 46px; border-radius: 13px; color: var(--alerta); background: var(--alerta-suave); }
header > span:nth-child(2) { display: flex; flex-direction: column; }
header small { color: var(--alerta); font-size: 12px; font-weight: 800; letter-spacing: .07em; text-transform: uppercase; }
h2 { margin-top: 3px; color: #2d2416; font-size: 20px; }
header > button { display: grid; place-items: center; width: 38px; height: 38px; padding: 0; border-color: #eadfca; color: #667085; background: #fff; }
.contenido { display: flex; flex-direction: column; gap: 12px; padding: 20px 21px; color: #475467; font-size: 15px; line-height: 1.5; }
ul { display: flex; flex-direction: column; gap: 8px; margin: 0; padding: 0; list-style: none; }
li { display: grid; grid-template-columns: 1fr auto; gap: 2px 12px; padding: 11px 13px; border: 1px solid #f0e2c9; border-radius: 12px; background: #fffaf3; }
li span { color: #273248; font-weight: 600; }
li strong { color: var(--alerta); text-align: right; }
li small { grid-column: 1 / -1; color: #667085; }
footer { display: flex; justify-content: flex-end; gap: 10px; padding: 15px 21px; border-top: 1px solid #e8ebef; background: #fafbfc; }
footer button { min-height: 43px; padding: 9px 15px; font-size: 14px; }
.confirmar { border-color: var(--alerta); color: #fff; background: var(--alerta); }
@media (max-width: 640px) {
  .modal-fondo { padding: 0; place-items: end center; }
  .modal-tope { border-radius: 18px 18px 0 0; }
  footer { flex-direction: column-reverse; }
  footer button { width: 100%; }
}
</style>
