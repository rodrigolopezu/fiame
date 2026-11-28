"""Reglas de formato de los datos de contacto e identidad, comunes a clientes y tiendas."""
import re


def validar_telefono(telefono: str | None) -> str | None:
    """Celular peruano opcional: 9 dígitos que comienzan con 9. Se ignoran los espacios."""
    telefono = "".join((telefono or "").split())
    if telefono and not re.fullmatch(r"9[0-9]{8}", telefono):
        raise ValueError("El teléfono debe tener exactamente 9 dígitos y comenzar con 9")
    return telefono or None


def validar_documento_tienda(documento: str | None) -> str | None:
    """DNI (8 dígitos) o RUC (11 dígitos) opcional de una tienda."""
    documento = "".join((documento or "").split())
    if documento and not re.fullmatch(r"[0-9]{8}|[0-9]{11}", documento):
        raise ValueError("El documento debe ser un DNI de 8 dígitos o un RUC de 11 dígitos")
    return documento or None
