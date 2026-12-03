// Tasas máximas fijadas por el BCRP (Circular 0008-2021-BCRP), como TEA en %.
// Compensatoria: tope de créditos de consumo, vigente desde el 2 de noviembre de 2026.
// Moratoria: 15 % del tope compensatorio.
// El BCRP las actualiza cada semestre (mayo y noviembre).
// Son solo un aviso: el vendedor puede registrar una tasa mayor si lo confirma.
export const TOPES = Object.freeze({
  vigencia: 'noviembre 2026 – abril 2027',
  PEN: { compensatoria: 114.68, moratoria: 17.2 },
  USD: { compensatoria: 103.14, moratoria: 15.47 },
})

const DIAS = {
  ANUAL: 360, SEMESTRAL: 180, CUATRIMESTRAL: 120, TRIMESTRAL: 90,
  BIMESTRAL: 60, MENSUAL: 30, QUINCENAL: 15, DIARIA: 1,
}

/** TEA aproximada en %, solo para comparar con el tope; el valor exacto lo calcula el backend. */
export function teaAproximada(t) {
  const v = Number(String(t?.valor ?? '').replace(',', '.')) / 100
  const p = DIAS[t?.periodo]
  if (!Number.isFinite(v) || v <= 0 || !p) return null
  if (t.tipo === 'NOMINAL') {
    const c = DIAS[t.capitalizacion || 'DIARIA']
    if (!c || c > p) return null
    return ((1 + v / (p / c)) ** (360 / c) - 1) * 100
  }
  return ((1 + v) ** (360 / p) - 1) * 100
}

/** Si la tasa supera el tope del BCRP, devuelve su TEA y el tope; si no, null. */
export function excesoTope(t, moneda, clase) {
  const tope = TOPES[moneda]?.[clase]
  const tea = teaAproximada(t)
  if (tope === undefined || tea === null || tea <= tope) return null
  return { tea, tope, moneda, clase }
}

export function porcentaje(valor) {
  return `${Number(valor.toFixed(2))} %`
}

export function nombreMoneda(moneda) {
  return moneda === 'USD' ? 'dólares' : 'soles'
}
