<script setup>
// Catálogo de productos y servicios de la tienda (sin inventario: fuera de alcance).
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import {
  AlertCircle, Banknote, CalendarClock, CheckCircle2, CreditCard,
  Edit3, ImagePlus, PackageOpen, PackageSearch, Plus,
  Power, PowerOff, RefreshCw, Search, Store, Tag, Trash2, X,
} from 'lucide-vue-next'
import { vendedor } from '../../api'
import Ayuda from '../../components/Ayuda.vue'
import { dinero } from '../../formato'

const productos = ref([])
const editando = ref(null)
const error = ref('')
const verInactivos = ref(false)
const busqueda = ref('')
const cargando = ref(true)
const guardando = ref(false)
const actualizando = ref(null)
const archivoImagen = ref(null)
const vistaPreviaImagen = ref('')
const errorImagen = ref('')
const subiendoImagen = ref(false)
const IMAGENES = ['arroz', 'aceite', 'azucar', 'leche', 'atun', 'fideos', 'detergente', 'papel', 'gaseosa', 'huevos', 'licuadora', 'parlante']
const MAX_IMAGEN = 2 * 1024 * 1024
const FORMATOS_IMAGEN = ['image/jpeg', 'image/png', 'image/webp']

async function cargar() {
  cargando.value = true
  error.value = ''
  try { productos.value = await vendedor.productos() } catch (e) { error.value = e.message }
  finally { cargando.value = false }
}
onMounted(cargar)

function normalizar(texto) {
  return String(texto || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
}

function esIcono(url) {
  return String(url || '').toLowerCase().endsWith('.svg')
}

const visibles = computed(() => {
  const texto = normalizar(busqueda.value.trim())
  return productos.value.filter((p) => {
    const visiblePorEstado = verInactivos.value || p.activo
    const contenido = normalizar([p.nombre, p.marca, p.proveedor, p.descripcion, p.unidad_medida].join(' '))
    return visiblePorEstado && (!texto || contenido.includes(texto))
  })
})

const activos = computed(() => productos.value.filter((p) => p.activo).length)
const inactivos = computed(() => productos.value.length - activos.value)
const imagenMostrada = computed(() => vistaPreviaImagen.value || editando.value?.imagen_url || '/productos/arroz.svg')

function limpiarSeleccionImagen() {
  if (vistaPreviaImagen.value) URL.revokeObjectURL(vistaPreviaImagen.value)
  vistaPreviaImagen.value = ''
  archivoImagen.value = null
  errorImagen.value = ''
}

onBeforeUnmount(limpiarSeleccionImagen)

function nuevo() {
  limpiarSeleccionImagen()
  editando.value = {
    nombre: '', descripcion: '', marca: '', proveedor: '', unidad_medida: 'unidad', imagen_url: '/productos/arroz.svg',
    moneda: 'PEN', precio_contado: '', precio_lista: '', permite_pago_unico: true, permite_cuotas: false, activo: true,
  }
}

function editarProducto(producto) {
  limpiarSeleccionImagen()
  editando.value = { ...producto }
}

function cancelarEdicion() {
  if (guardando.value) return
  limpiarSeleccionImagen()
  editando.value = null
}

function seleccionarImagen(evento) {
  const archivo = evento.target.files?.[0]
  evento.target.value = ''
  errorImagen.value = ''
  if (!archivo) return
  if (!FORMATOS_IMAGEN.includes(archivo.type)) {
    errorImagen.value = 'Elige una imagen JPG, PNG o WebP.'
    return
  }
  if (archivo.size > MAX_IMAGEN) {
    errorImagen.value = 'La imagen no puede superar los 2 MB.'
    return
  }
  limpiarSeleccionImagen()
  archivoImagen.value = archivo
  vistaPreviaImagen.value = URL.createObjectURL(archivo)
}

function quitarImagen() {
  limpiarSeleccionImagen()
  editando.value.imagen_url = null
}

function usarIcono(evento) {
  const icono = evento.target.value
  if (!icono) return
  limpiarSeleccionImagen()
  editando.value.imagen_url = `/productos/${icono}.svg`
}

function archivoEnBase64(archivo) {
  return new Promise((resolve, reject) => {
    const lector = new FileReader()
    lector.onload = () => resolve(String(lector.result).split(',')[1])
    lector.onerror = () => reject(new Error('No pudimos leer la imagen seleccionada'))
    lector.readAsDataURL(archivo)
  })
}

async function guardar() {
  if (guardando.value) return
  guardando.value = true
  error.value = ''
  try {
    if (archivoImagen.value) {
      subiendoImagen.value = true
      const contenido_base64 = await archivoEnBase64(archivoImagen.value)
      const resultado = await vendedor.subirImagenProducto({ nombre: archivoImagen.value.name, contenido_base64 })
      editando.value.imagen_url = resultado.url
      limpiarSeleccionImagen()
    }
    const { id, ...datos } = editando.value
    for (const campo of ['descripcion', 'marca', 'proveedor', 'imagen_url']) datos[campo] = datos[campo] || null
    if (id) await vendedor.editarProducto(id, datos)
    else await vendedor.crearProducto(datos)
    editando.value = null
    await cargar()
  } catch (e) { error.value = e.message }
  finally { guardando.value = false; subiendoImagen.value = false }
}

async function alternar(p) {
  if (actualizando.value) return
  actualizando.value = p.id
  error.value = ''
  const { id, ...datos } = p
  try { await vendedor.editarProducto(id, { ...datos, activo: !p.activo }); await cargar() } catch (e) { error.value = e.message }
  finally { actualizando.value = null }
}
</script>

<template>
  <main class="pagina-catalogo" :aria-busy="cargando">
    <header class="cabecera-pagina">
      <div class="titulo-pagina">
        <span class="icono-titulo"><PackageSearch :size="25" aria-hidden="true" /></span>
        <div>
          <p class="sobretitulo">Productos y servicios</p>
          <h1>Catálogo</h1>
          <p>Administra los productos disponibles y las modalidades de crédito que acepta cada uno.</p>
        </div>
      </div>
      <button class="boton-nuevo" type="button" @click="nuevo"><Plus :size="19" aria-hidden="true" />Nuevo producto</button>
    </header>

    <section class="barra-catalogo" aria-label="Herramientas del catálogo">
      <div class="buscador">
        <Search :size="19" aria-hidden="true" />
        <input v-model="busqueda" type="search" placeholder="Buscar por producto, marca o proveedor" aria-label="Buscar productos" />
        <button v-if="busqueda" type="button" aria-label="Limpiar búsqueda" @click="busqueda = ''"><X :size="17" /></button>
      </div>
      <label class="filtro-inactivos">
        <input v-model="verInactivos" type="checkbox" />
        <span class="check-visual"><CheckCircle2 :size="15" /></span>
        <span>Mostrar inactivos</span>
      </label>
      <div class="resumen-catalogo" aria-label="Resumen de productos">
        <span><strong>{{ activos }}</strong> activos</span>
        <span v-if="inactivos"><strong>{{ inactivos }}</strong> inactivos</span>
      </div>
    </section>

    <aside class="nota-catalogo">
      <span><Tag :size="18" aria-hidden="true" /></span>
      <p><strong>Precio de venta:</strong> las compras al crédito utilizan el precio de lista. Este catálogo no administra inventario ni stock.</p>
    </aside>

    <div v-if="error" class="mensaje-error" role="alert">
      <AlertCircle :size="20" aria-hidden="true" />
      <span><strong>Revisa la operación</strong>{{ error }}</span>
      <button v-if="!editando" type="button" @click="cargar"><RefreshCw :size="16" />Reintentar</button>
    </div>

    <form v-if="editando" class="editor-producto" @submit.prevent="guardar">
      <header class="cabecera-editor">
        <span class="icono-editor"><Edit3 :size="21" /></span>
        <span><small>{{ editando.id ? 'ACTUALIZAR INFORMACIÓN' : 'AGREGAR AL CATÁLOGO' }}</small><h2>{{ editando.id ? 'Editar producto' : 'Nuevo producto' }}</h2></span>
        <button type="button" aria-label="Cerrar formulario" :disabled="guardando" @click="cancelarEdicion"><X :size="19" /></button>
      </header>

      <div class="contenido-editor">
        <div class="grilla-editor">
          <label class="campo nombre"><span>Nombre</span><input v-model="editando.nombre" required /></label>
          <label class="campo"><span>Marca</span><input v-model="editando.marca" /></label>
          <label class="campo"><span>Proveedor</span><input v-model="editando.proveedor" /></label>
          <label class="campo"><span>Unidad de medida <Ayuda texto="Ej.: unidad, bolsa, kg, litro, paquete, servicio." /></span><input v-model="editando.unidad_medida" required /></label>
          <label class="campo"><span>Moneda</span><select v-model="editando.moneda"><option>PEN</option><option>USD</option></select></label>
          <label class="campo"><span>Precio al contado</span><input v-model="editando.precio_contado" required inputmode="decimal" /></label>
          <label class="campo"><span>Precio de lista (crédito) <Ayuda texto="Precio que se cobra en la venta al crédito. No puede ser menor que el precio al contado." /></span><input v-model="editando.precio_lista" required inputmode="decimal" /></label>
          <label class="campo descripcion"><span>Descripción</span><input v-model="editando.descripcion" /></label>
          <div class="campo imagen-campo">
            <span class="rotulo-imagen">Imagen del producto <Ayuda texto="Puedes cargar una fotografía JPG, PNG o WebP, usar una URL o elegir uno de los íconos incluidos." /></span>
            <div class="selector-imagen">
              <figure class="vista-imagen"><img :src="imagenMostrada" :class="{ 'es-icono': esIcono(imagenMostrada) }" alt="Vista previa de la imagen del producto" /></figure>
              <div class="carga-imagen">
                <input id="archivo-producto" class="archivo-oculto" type="file" accept="image/jpeg,image/png,image/webp" @change="seleccionarImagen" />
                <div class="acciones-imagen">
                  <label class="seleccionar-archivo" for="archivo-producto"><ImagePlus :size="17" />Seleccionar imagen</label>
                  <button v-if="archivoImagen || editando.imagen_url" type="button" class="quitar-imagen" @click="quitarImagen"><Trash2 :size="16" />Quitar</button>
                </div>
                <p class="requisitos-imagen">JPG, PNG o WebP · máximo 2 MB. La imagen se ajustará sin deformarse.</p>
                <p v-if="archivoImagen" class="archivo-seleccionado"><CheckCircle2 :size="15" />{{ archivoImagen.name }}</p>
                <p v-if="errorImagen" class="error-imagen" role="alert"><AlertCircle :size="15" />{{ errorImagen }}</p>
              </div>
              <div class="alternativas-imagen">
                <span>O usa una alternativa</span>
                <input v-model="editando.imagen_url" :disabled="Boolean(archivoImagen)" placeholder="Pega una URL pública de imagen" />
                <select aria-label="Elegir ícono incluido" :disabled="Boolean(archivoImagen)" @change="usarIcono">
                  <option value="" selected disabled>Elegir ícono incluido…</option>
                  <option v-for="i in IMAGENES" :key="i" :value="i">{{ i }}</option>
                </select>
              </div>
            </div>
          </div>
        </div>

        <fieldset class="opciones-producto">
          <legend>Disponibilidad y modalidades</legend>
          <label><input v-model="editando.permite_pago_unico" type="checkbox" /><CalendarClock :size="18" /><span><strong>Fin de mes</strong><small>Permite un pago único</small></span></label>
          <label><input v-model="editando.permite_cuotas" type="checkbox" /><CreditCard :size="18" /><span><strong>Cuotas</strong><small>Permite pagos mensuales</small></span></label>
          <label><input v-model="editando.activo" type="checkbox" /><Power :size="18" /><span><strong>Producto activo</strong><small>Disponible para nuevas ventas</small></span></label>
        </fieldset>
      </div>

      <footer class="acciones-editor">
        <button type="button" :disabled="guardando" @click="cancelarEdicion">Cancelar</button>
        <button class="guardar-producto" type="submit" :disabled="guardando">{{ subiendoImagen ? 'Subiendo imagen…' : (guardando ? 'Guardando…' : 'Guardar producto') }}</button>
      </footer>
    </form>

    <section class="seccion-productos" aria-labelledby="titulo-productos">
      <header class="cabecera-listado">
        <div><PackageOpen :size="20" aria-hidden="true" /><span><strong id="titulo-productos">Productos del catálogo</strong><small>{{ visibles.length }} {{ visibles.length === 1 ? 'producto visible' : 'productos visibles' }}</small></span></div>
        <small>El precio de lista es el que se aplicará en una venta al crédito.</small>
      </header>

      <div v-if="cargando" class="estado-listado">
        <span class="cargador"></span>
        <strong>Cargando productos…</strong>
        <small>Estamos preparando el catálogo de la tienda.</small>
      </div>

      <div v-else-if="!visibles.length" class="estado-listado vacio">
        <span class="icono-vacio"><PackageSearch :size="26" /></span>
        <strong>{{ productos.length ? 'No encontramos productos con esa búsqueda' : 'Aún no hay productos registrados' }}</strong>
        <small>{{ productos.length ? 'Prueba con otro nombre, marca o proveedor.' : 'Agrega el primer producto para comenzar a vender.' }}</small>
        <button v-if="productos.length" type="button" @click="busqueda = ''">Limpiar búsqueda</button>
        <button v-else class="boton-nuevo-vacio" type="button" @click="nuevo"><Plus :size="17" />Agregar primer producto</button>
      </div>

      <div v-else class="catalogo">
        <article v-for="p in visibles" :key="p.id" class="tarjeta-producto" :class="{ inactivo: !p.activo }">
          <div class="imagen-producto">
            <img :src="p.imagen_url || '/productos/arroz.svg'" :class="{ 'es-icono': esIcono(p.imagen_url || '/productos/arroz.svg') }" :alt="`Imagen de ${p.nombre}`" />
            <span class="estado-producto" :class="p.activo ? 'activo' : 'inactivo'">
              <CheckCircle2 v-if="p.activo" :size="14" />
              <PowerOff v-else :size="14" />
              {{ p.activo ? 'Activo' : 'Inactivo' }}
            </span>
          </div>

          <div class="contenido-producto">
            <div class="identidad-producto">
              <h3>{{ p.nombre }}</h3>
              <p v-if="p.descripcion">{{ p.descripcion }}</p>
              <div class="metadatos">
                <span v-if="p.marca"><Tag :size="14" />{{ p.marca }}</span>
                <span><PackageOpen :size="14" />{{ p.unidad_medida }}</span>
                <span v-if="p.proveedor"><Store :size="14" />{{ p.proveedor }}</span>
              </div>
            </div>

            <div class="precios-producto">
              <span class="precio credito"><CreditCard :size="18" /><span><small>Precio a crédito</small><strong>{{ dinero(p.precio_lista, p.moneda) }}</strong></span></span>
              <span class="precio contado"><Banknote :size="18" /><span><small>Precio al contado</small><strong>{{ dinero(p.precio_contado, p.moneda) }}</strong></span></span>
            </div>

            <div class="modalidades" aria-label="Modalidades aceptadas">
              <span v-if="p.permite_pago_unico" class="modalidad fin-mes"><CalendarClock :size="15" />Fin de mes</span>
              <span v-if="p.permite_cuotas" class="modalidad cuotas"><CreditCard :size="15" />Cuotas</span>
              <span v-if="!p.permite_pago_unico && !p.permite_cuotas" class="modalidad sin-modalidad"><AlertCircle :size="15" />Sin modalidad</span>
            </div>
          </div>

          <footer class="acciones-producto">
            <button type="button" @click="editarProducto(p)"><Edit3 :size="16" />Editar</button>
            <button type="button" :class="p.activo ? 'desactivar' : 'activar'" :disabled="actualizando === p.id" @click="alternar(p)">
              <PowerOff v-if="p.activo" :size="16" /><Power v-else :size="16" />
              {{ actualizando === p.id ? 'Actualizando…' : (p.activo ? 'Desactivar' : 'Activar') }}
            </button>
          </footer>
        </article>
      </div>
    </section>
  </main>
</template>

<style scoped>
/* Catálogo accesible: tarjetas legibles, jerarquía clara y acciones inequívocas. */
.pagina-catalogo { display: flex; flex-direction: column; gap: 18px; width: 100%; max-width: 1500px; margin: 0 auto; padding-bottom: 32px; }
.cabecera-pagina { display: flex; align-items: center; justify-content: space-between; gap: 24px; }
.titulo-pagina { display: flex; align-items: center; gap: 14px; }
.icono-titulo { display: grid; place-items: center; flex: 0 0 52px; height: 52px; border-radius: 15px; color: var(--marca); background: var(--marca-suave); }
.sobretitulo { color: #667085; font-size: 13px; font-weight: 800; letter-spacing: .09em; text-transform: uppercase; }
.titulo-pagina h1 { margin-top: 2px; color: #172033; font-size: 28px; }
.titulo-pagina > div > p:last-child { margin-top: 4px; color: #64748b; font-size: 15px; }
.boton-nuevo, .boton-nuevo-vacio { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 44px; padding: 10px 17px; color: #fff; border-color: transparent; background: var(--marca-degradado); box-shadow: 0 6px 18px rgb(91 61 245 / .24); font-size: 14px; font-weight: 750; }
.barra-catalogo { display: grid; grid-template-columns: minmax(300px, 1fr) auto auto; align-items: center; gap: 14px; padding: 14px 15px; border: 1px solid #dfe4ec; border-radius: 14px; background: #fff; box-shadow: 0 4px 16px rgb(30 41 59 / .035); }
.buscador { position: relative; display: flex; align-items: center; }
.buscador > svg { position: absolute; left: 13px; color: #667085; pointer-events: none; }
.buscador input { min-height: 44px; padding-right: 42px; padding-left: 42px; border-color: #d8dee8; font-size: 14px; }
.buscador button { position: absolute; right: 6px; display: grid; place-items: center; width: 32px; height: 32px; padding: 0; color: #667085; border: 0; background: transparent; }
.filtro-inactivos { position: relative; display: flex; align-items: center; gap: 8px; min-height: 42px; padding: 0 11px; border: 1px solid #dfe4ec; border-radius: 10px; color: #475467; font-size: 13px; font-weight: 700; cursor: pointer; }
.filtro-inactivos input { position: absolute; width: 1px; height: 1px; opacity: 0; }
.check-visual { display: grid; place-items: center; width: 21px; height: 21px; border: 1px solid #cfd5df; border-radius: 6px; color: transparent; background: #fff; }
.filtro-inactivos input:checked + .check-visual { color: #fff; border-color: var(--marca); background: var(--marca); }
.filtro-inactivos input:focus-visible + .check-visual { outline: 3px solid var(--lavanda); outline-offset: 2px; }
.resumen-catalogo { display: flex; align-items: center; gap: 7px; }
.resumen-catalogo span { padding: 7px 10px; border-radius: 999px; color: #526075; background: #f1f3f7; font-size: 12px; white-space: nowrap; }
.resumen-catalogo strong { color: #273248; }
.nota-catalogo { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border: 1px solid #ddd7fb; border-radius: 12px; color: #51487b; background: #f8f7ff; font-size: 14px; }
.nota-catalogo > span { display: grid; place-items: center; flex: 0 0 34px; height: 34px; border-radius: 10px; color: var(--marca); background: var(--marca-suave); }
.nota-catalogo strong { color: #352b6b; }
.mensaje-error { display: flex; align-items: center; gap: 11px; padding: 13px 15px; border: 1px solid #f1bdc8; border-radius: 13px; color: #b42343; background: #fff5f7; font-size: 14px; }
.mensaje-error > span { display: flex; flex: 1; flex-direction: column; }
.mensaje-error button { display: inline-flex; align-items: center; gap: 6px; border-color: #efb8c4; color: #a8324c; background: #fff; }
.editor-producto, .seccion-productos { overflow: hidden; border: 1px solid #dfe4ec; border-radius: 16px; background: #fff; box-shadow: 0 6px 22px rgb(30 41 59 / .045); }
.cabecera-editor, .cabecera-listado { display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 14px 17px; border-bottom: 1px solid #e5e9ef; background: #fafbfc; }
.cabecera-editor { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; }
.icono-editor { display: grid; place-items: center; width: 42px; height: 42px; border-radius: 12px; color: var(--marca); background: var(--marca-suave); }
.cabecera-editor > span:nth-child(2) { display: flex; flex-direction: column; }
.cabecera-editor small { color: var(--marca); font-size: 11px; font-weight: 800; letter-spacing: .07em; }
.cabecera-editor h2 { margin-top: 2px; color: #273248; font-size: 18px; }
.cabecera-editor > button { display: grid; place-items: center; width: 36px; height: 36px; padding: 0; color: #667085; background: #fff; }
.contenido-editor { display: flex; flex-direction: column; gap: 17px; padding: 18px; }
.grilla-editor { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 13px; }
.grilla-editor .campo { gap: 6px; color: #526075; font-size: 13px; font-weight: 700; }
.grilla-editor input, .grilla-editor select { height: 42px; font-size: 14px; }
.grilla-editor .nombre, .grilla-editor .descripcion { grid-column: span 2; }
.grilla-editor .imagen-campo { grid-column: 1 / -1; }
.rotulo-imagen { display: flex; align-items: center; gap: 5px; color: #526075; font-size: 13px; font-weight: 700; }
.selector-imagen { display: grid; grid-template-columns: 170px minmax(230px, 1fr) minmax(250px, 1fr); align-items: stretch; gap: 14px; padding: 13px; border: 1px solid #e1e5ec; border-radius: 12px; background: #fafbfc; }
.vista-imagen { display: grid; place-items: center; width: 170px; height: 132px; margin: 0; overflow: hidden; border: 1px solid #dce1e8; border-radius: 11px; background: linear-gradient(145deg, #faf9ff, #f0f2f6); }
.vista-imagen img { width: 100%; height: 100%; padding: 8px; object-fit: contain; background: #fff; }
.vista-imagen img.es-icono { padding: 14px; }
.carga-imagen, .alternativas-imagen { display: flex; justify-content: center; flex-direction: column; min-width: 0; }
.archivo-oculto { position: absolute; width: 1px !important; height: 1px !important; overflow: hidden; padding: 0 !important; border: 0 !important; clip: rect(0 0 0 0); white-space: nowrap; }
.acciones-imagen { display: flex; flex-wrap: wrap; gap: 8px; }
.seleccionar-archivo, .quitar-imagen { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 40px; padding: 8px 12px; border: 1px solid #d7d0ff; border-radius: 9px; font-size: 13px; font-weight: 750; cursor: pointer; }
.seleccionar-archivo { color: var(--marca-fuerte); background: #f8f7ff; }
.seleccionar-archivo:hover { border-color: var(--marca); background: var(--marca-suave); }
.archivo-oculto:focus-visible + .acciones-imagen .seleccionar-archivo { outline: 3px solid var(--lavanda); outline-offset: 2px; }
.quitar-imagen { height: auto !important; color: #a8324c; border-color: #efc5ce; background: #fff; }
.requisitos-imagen { margin-top: 8px; color: #667085; font-size: 12px; line-height: 1.45; }
.archivo-seleccionado, .error-imagen { display: flex; align-items: center; gap: 5px; overflow: hidden; margin-top: 7px; font-size: 12px; font-weight: 700; text-overflow: ellipsis; white-space: nowrap; }
.archivo-seleccionado { color: #087a61; }
.error-imagen { color: #b42343; }
.alternativas-imagen { gap: 7px; padding-left: 14px; border-left: 1px solid #e1e5ec; }
.alternativas-imagen > span { color: #667085; font-size: 12px; font-weight: 800; text-transform: uppercase; }
.alternativas-imagen input, .alternativas-imagen select { height: 40px; }
.opciones-producto { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin: 0; padding: 13px; border: 1px solid #e1e5ec; border-radius: 12px; }
.opciones-producto legend { padding: 0 7px; color: #475467; font-size: 13px; font-weight: 800; }
.opciones-producto label { position: relative; display: flex; align-items: center; gap: 10px; min-height: 58px; padding: 10px 12px; border: 1px solid #e2e6ec; border-radius: 10px; color: #667085; cursor: pointer; }
.opciones-producto label:has(input:checked) { color: var(--marca); border-color: #d7d0ff; background: #faf9ff; }
.opciones-producto input { width: 17px; height: 17px; flex: 0 0 auto; }
.opciones-producto label > span { display: flex; flex-direction: column; }
.opciones-producto strong { color: #344054; font-size: 14px; }
.opciones-producto small { margin-top: 2px; color: #7a8699; font-size: 12px; }
.acciones-editor { display: flex; justify-content: flex-end; gap: 9px; padding: 14px 18px; border-top: 1px solid #e5e9ef; background: #fafbfc; }
.acciones-editor button { min-height: 42px; padding: 9px 16px; font-size: 14px; }
.guardar-producto { color: #fff; border-color: transparent; background: var(--marca-degradado); }
.cabecera-listado > div { display: flex; align-items: center; gap: 10px; color: var(--marca); }
.cabecera-listado > div > span { display: flex; flex-direction: column; }
.cabecera-listado strong { color: #273248; font-size: 15px; }
.cabecera-listado small { margin-top: 2px; color: #667085; font-size: 12px; }
.catalogo { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 16px; padding: 17px; background: #f9fafc; }
.tarjeta-producto { display: flex; min-width: 0; overflow: hidden; flex-direction: column; border: 1px solid #dfe4ec; border-radius: 15px; background: #fff; box-shadow: 0 4px 15px rgb(30 41 59 / .045); transition: border-color .18s, box-shadow .18s, transform .18s; }
.tarjeta-producto:hover { border-color: #cec6f9; box-shadow: 0 10px 26px rgb(54 41 120 / .1); transform: translateY(-2px); }
.tarjeta-producto.inactivo { border-style: dashed; background: #fbfbfc; }
.imagen-producto { position: relative; display: grid; place-items: center; min-height: 200px; overflow: hidden; border-bottom: 1px solid #e8ebf0; background: linear-gradient(145deg, #faf9ff 0%, #f3f5f8 100%); }
.imagen-producto img { width: 100%; height: 200px; padding: 12px; object-fit: contain; background: #fff; }
.imagen-producto img.es-icono { padding: 22px; background: transparent; }
.tarjeta-producto.inactivo .imagen-producto img { filter: grayscale(.75); opacity: .72; }
.estado-producto { position: absolute; top: 11px; right: 11px; display: inline-flex; align-items: center; gap: 5px; padding: 6px 9px; border-radius: 999px; font-size: 11px; font-weight: 800; box-shadow: 0 2px 7px rgb(30 41 59 / .08); }
.estado-producto.activo { color: #087a61; background: #e1f5ef; }
.estado-producto.inactivo { color: #5f6b7c; background: #eef1f5; }
.contenido-producto { display: flex; flex: 1; flex-direction: column; gap: 14px; padding: 16px; }
.identidad-producto h3 { color: #172033; font-size: 17px; line-height: 1.35; }
.identidad-producto > p { display: -webkit-box; overflow: hidden; margin-top: 5px; color: #667085; font-size: 13px; line-height: 1.45; -webkit-box-orient: vertical; -webkit-line-clamp: 2; }
.metadatos { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 9px; }
.metadatos span { display: inline-flex; align-items: center; gap: 5px; padding: 5px 7px; border-radius: 7px; color: #59667a; background: #f1f3f6; font-size: 12px; font-weight: 650; }
.metadatos svg { color: #7b8798; }
.precios-producto { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); overflow: hidden; border: 1px solid #e1e5ec; border-radius: 11px; }
.precio { display: flex; align-items: center; gap: 8px; min-width: 0; padding: 11px; }
.precio + .precio { border-left: 1px solid #e1e5ec; }
.precio > svg { flex: 0 0 auto; }
.precio > span { display: flex; min-width: 0; flex-direction: column; }
.precio small { color: #667085; font-size: 11px; font-weight: 700; }
.precio strong { overflow: hidden; margin-top: 2px; color: #172033; font-size: 16px; font-variant-numeric: tabular-nums; text-overflow: ellipsis; white-space: nowrap; }
.precio.credito { color: var(--marca); background: #faf9ff; }
.precio.credito strong { color: var(--marca-fuerte); }
.precio.contado { color: #087a61; }
.modalidades { display: flex; flex-wrap: wrap; gap: 7px; margin-top: auto; }
.modalidad { display: inline-flex; align-items: center; gap: 6px; padding: 6px 9px; border-radius: 8px; font-size: 12px; font-weight: 800; }
.modalidad.fin-mes { color: #895808; background: #fff1d7; }
.modalidad.cuotas { color: #4935b2; background: #eeeaff; }
.modalidad.sin-modalidad { color: #b42343; background: #ffe8ed; }
.acciones-producto { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; padding: 12px 16px; border-top: 1px solid #e8ebf0; background: #fafbfc; }
.acciones-producto button { display: inline-flex; align-items: center; justify-content: center; gap: 6px; min-height: 38px; padding: 8px 10px; color: #475467; background: #fff; font-size: 13px; }
.acciones-producto button:first-child { color: var(--marca-fuerte); border-color: #d9d3fa; }
.acciones-producto .desactivar { color: #a8324c; border-color: #efc5ce; }
.acciones-producto .activar { color: #087a61; border-color: #bfe3d8; }
.acciones-producto button:disabled { color: #7a8699; border-color: #dfe4ec; }
.estado-listado { display: flex; align-items: center; justify-content: center; min-height: 300px; padding: 36px; flex-direction: column; text-align: center; }
.estado-listado strong { margin-top: 12px; color: #273248; font-size: 17px; }
.estado-listado small { max-width: 470px; margin-top: 6px; color: #667085; font-size: 14px; line-height: 1.5; }
.estado-listado button { display: inline-flex; align-items: center; gap: 6px; margin-top: 15px; }
.cargador { width: 30px; height: 30px; border: 3px solid #ded8ff; border-top-color: var(--marca); border-radius: 50%; animation: girar .8s linear infinite; }
.icono-vacio { display: grid; place-items: center; width: 54px; height: 54px; border-radius: 16px; color: var(--marca); background: var(--marca-suave); }
@keyframes girar { to { transform: rotate(360deg); } }
@media (max-width: 1000px) {
  .barra-catalogo { grid-template-columns: minmax(260px, 1fr) auto; }
  .resumen-catalogo { grid-column: 1 / -1; }
  .grilla-editor { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .selector-imagen { grid-template-columns: 150px minmax(220px, 1fr); }
  .vista-imagen { width: 150px; }
  .alternativas-imagen { grid-column: 1 / -1; padding-top: 12px; padding-left: 0; border-top: 1px solid #e1e5ec; border-left: 0; }
}
@media (max-width: 700px) {
  .cabecera-pagina { align-items: flex-start; flex-direction: column; }
  .boton-nuevo { width: 100%; }
  .barra-catalogo { grid-template-columns: 1fr; }
  .resumen-catalogo { grid-column: auto; }
  .cabecera-listado { align-items: flex-start; flex-direction: column; }
  .cabecera-listado > small { display: none; }
  .grilla-editor { grid-template-columns: 1fr; }
  .grilla-editor .nombre, .grilla-editor .descripcion, .grilla-editor .imagen-campo { grid-column: auto; }
  .selector-imagen { grid-template-columns: 1fr; }
  .vista-imagen { width: 100%; height: 190px; }
  .alternativas-imagen { grid-column: auto; }
  .opciones-producto { grid-template-columns: 1fr; }
}
@media (max-width: 420px) {
  .catalogo { grid-template-columns: 1fr; padding: 12px; }
  .precios-producto { grid-template-columns: 1fr; }
  .precio + .precio { border-top: 1px solid #e1e5ec; border-left: 0; }
  .acciones-producto { grid-template-columns: 1fr; }
}
</style>
