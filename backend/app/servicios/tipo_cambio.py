"""Tipo de cambio de referencia (soles por dólar).

Se consulta a una API pública y se guarda en la tabla `tipo_cambio`. Si no hay conexión,
se usa el último valor guardado. Las ventas usan este valor oficial; solo si nunca se pudo
obtener uno, el vendedor lo ingresa.
"""
import json
import urllib.request
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import modelos as m

URL = "https://api.apis.net.pe/v1/tipo-cambio-sunat?fecha={fecha}"


def _consultar(fecha: date) -> tuple[Decimal, Decimal] | None:
    try:
        with urllib.request.urlopen(URL.format(fecha=fecha.isoformat()), timeout=3) as r:
            datos = json.load(r)
        return Decimal(str(datos["compra"])).quantize(Decimal("0.001")), Decimal(str(datos["venta"])).quantize(Decimal("0.001"))
    except Exception:
        return None


def referencia(s: Session, fecha: date) -> m.TipoCambio | None:
    guardado = s.get(m.TipoCambio, fecha)
    if guardado:
        return guardado
    consultado = _consultar(fecha)
    if consultado:
        fila = m.TipoCambio(fecha=fecha, compra=consultado[0], venta=consultado[1], fuente="SUNAT (apis.net.pe)")
        s.add(fila)
        s.commit()
        return fila
    return s.scalar(select(m.TipoCambio).order_by(m.TipoCambio.fecha.desc()).limit(1))


def para_cliente(s: Session, fecha: date, moneda_cliente: str) -> Decimal | None:
    """Tipo de cambio que se aplica a una venta en otra moneda.

    Cliente en dólares (la tienda recibirá dólares): compra. Cliente en soles: venta.
    """
    tc = referencia(s, fecha)
    if tc is None:
        return None
    return tc.compra if moneda_cliente == "USD" else tc.venta
