<script setup>
// Marco de las pantallas de administración (dueño y superadmin): misma barra que la del vendedor.
import { computed, ref } from 'vue'
import { KeyRound, LogOut, ShieldCheck, Store } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import { cerrar, sesion } from '../sesion'
import CambiarClave from './CambiarClave.vue'
import Logo from './Logo.vue'

defineProps({ titulo: { type: String, required: true }, subtitulo: { type: String, default: '' } })
const router = useRouter()
const cambiandoClave = ref(false)
const etiquetaRol = computed(() => sesion.rol === 'SUPERADMIN' ? 'Superadministrador' : 'Cuenta de dueño')

function salir() {
  cerrar()
  router.replace('/login')
}
</script>

<template>
  <div class="marco">
    <header class="barra">
      <div class="izquierda">
        <Logo :tamano="30" />
        <span class="separador" aria-hidden="true"></span>
        <span class="tienda"><Store :size="15" aria-hidden="true" />{{ sesion.tienda || 'Administración general' }}</span>
      </div>
      <div class="acciones-cuenta">
        <div class="identidad-cuenta">
          <span class="icono-cuenta"><ShieldCheck :size="16" aria-hidden="true" /></span>
          <span class="datos-cuenta"><small>{{ etiquetaRol }}</small><strong>{{ sesion.usuario }}</strong></span>
        </div>
        <button class="accion-cuenta" title="Cambiar contraseña" @click="cambiandoClave = true">
          <KeyRound :size="16" aria-hidden="true" /><span>Cambiar contraseña</span>
        </button>
        <button class="accion-cuenta salir" title="Cerrar sesión" @click="salir">
          <LogOut :size="16" aria-hidden="true" /><span>Cerrar sesión</span>
        </button>
      </div>
    </header>
    <main class="contenido">
      <slot name="encabezado">
        <div class="encabezado-pagina">
          <h1>{{ titulo }}</h1>
          <p v-if="subtitulo" class="suave">{{ subtitulo }}</p>
        </div>
      </slot>
      <slot />
    </main>
    <CambiarClave v-model="cambiandoClave" />
  </div>
</template>

<style scoped>
.marco { min-height: 100vh; display: flex; flex-direction: column; }
.barra {
  display: flex; justify-content: space-between; align-items: center; gap: 18px;
  min-height: 64px; padding: 10px 22px; background: rgb(255 255 255 / 0.94); backdrop-filter: blur(12px); border-bottom: 1px solid var(--borde);
  position: sticky; top: 0; z-index: 20;
}
.izquierda { display: flex; align-items: center; gap: 12px; min-width: 0; }
.separador { width: 1px; height: 24px; background: var(--borde); }
.tienda { display: flex; align-items: center; gap: 6px; color: var(--suave); font-size: 12px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.acciones-cuenta { display: flex; align-items: center; gap: 8px; }
.identidad-cuenta { display: flex; align-items: center; gap: 8px; margin-right: 4px; padding-right: 12px; border-right: 1px solid var(--borde); }
.icono-cuenta { display: grid; place-items: center; width: 32px; height: 32px; border-radius: 10px; color: var(--marca); background: var(--marca-suave); }
.datos-cuenta { display: flex; flex-direction: column; line-height: 1.15; }
.datos-cuenta small { color: var(--suave); font-size: 9px; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; }
.datos-cuenta strong { max-width: 130px; margin-top: 3px; overflow: hidden; color: var(--texto); font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.accion-cuenta { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 36px; font-size: 12px; }
.accion-cuenta.salir:hover { color: var(--error); border-color: var(--error-borde); background: var(--error-suave); }
.contenido { padding: 28px 20px 40px; max-width: 1250px; width: 100%; margin: 0 auto; flex: 1; display: flex; flex-direction: column; gap: 16px; }
.encabezado-pagina { display: flex; flex-direction: column; gap: 2px; }
h1 { font-size: 24px; }
@media (max-width: 700px) {
  .barra { min-height: 58px; padding: 8px 12px; }
  .contenido { padding: 14px 12px; }
  .separador, .tienda, .identidad-cuenta { display: none; }
  .accion-cuenta { width: 38px; padding: 0; }
  .accion-cuenta span { display: none; }
}
</style>
