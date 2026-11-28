"""Validación y normalización de documentos y teléfonos de clientes."""

import pytest
from pydantic import ValidationError

from app.rutas_vendedor import ClienteEntrada
from app.validaciones import validar_documento_tienda, validar_telefono


BASE_CLIENTE = {
    "nombres": "María",
    "apellidos": "Quispe Flores",
    "tipo_documento": "DNI",
    "numero_documento": "12345678",
    "telefono": None,
    "email": None,
    "direccion": None,
    "moneda": "PEN",
    "limite_credito": "500.00",
    "max_meses": 6,
    "dia_corte": 20,
    "dia_pago": 26,
    "tasa_compensatoria": {"tipo": "EFECTIVA", "periodo": "ANUAL", "valor": "24"},
    "tasa_moratoria": {"tipo": "EFECTIVA", "periodo": "ANUAL", "valor": "36"},
}


def cliente(tipo: str, numero: str) -> ClienteEntrada:
    return ClienteEntrada.model_validate({
        **BASE_CLIENTE,
        "tipo_documento": tipo,
        "numero_documento": numero,
    })


def cliente_con_telefono(telefono: str | None) -> ClienteEntrada:
    return ClienteEntrada.model_validate({**BASE_CLIENTE, "telefono": telefono})


@pytest.mark.parametrize(
    "tipo, numero, esperado",
    [
        ("DNI", " 1234 5678 ", "12345678"),
        ("RUC", "20 123 456 789", "20123456789"),
        ("CE", " n-123 45678 ", "N-12345678"),
        ("CE", "001234567", "001234567"),
    ],
)
def test_documentos_validos_se_normalizan(tipo, numero, esperado):
    assert cliente(tipo, numero).numero_documento == esperado


@pytest.mark.parametrize(
    "numero",
    ["1234567", "123456789", "1234A678", "1234-678", "１２３４５６７８"],
)
def test_dni_requiere_ocho_digitos_ascii(numero):
    with pytest.raises(ValidationError) as error:
        cliente("DNI", numero)
    assert "El DNI debe tener exactamente 8 dígitos" in str(error.value)


@pytest.mark.parametrize(
    "numero",
    ["2012345678", "201234567890", "20A23456789", "20-23456789"],
)
def test_ruc_requiere_once_digitos(numero):
    with pytest.raises(ValidationError) as error:
        cliente("RUC", numero)
    assert "El RUC debe tener exactamente 11 dígitos" in str(error.value)


@pytest.mark.parametrize(
    "numero",
    ["AB", "ABCDEFGHIJKLM", "-ABC", "ABC-", "AB_C", "ABC!"],
)
def test_ce_rechaza_longitud_o_caracteres_invalidos(numero):
    with pytest.raises(ValidationError) as error:
        cliente("CE", numero)
    assert "El carné de extranjería debe tener entre 3 y 12 caracteres" in str(error.value)


@pytest.mark.parametrize(
    "telefono, esperado",
    [
        (None, None),
        ("", ""),
        ("987654321", "987654321"),
        (" 987 654 321 ", "987654321"),
    ],
)
def test_telefono_peruano_valido_se_normaliza(telefono, esperado):
    assert cliente_con_telefono(telefono).telefono == esperado


@pytest.mark.parametrize(
    "telefono",
    [
        "123456789",
        "98765432",
        "9876543210",
        "98765A321",
        "+51987654321",
        "987-654-321",
    ],
)
def test_telefono_requiere_nueve_digitos_y_empezar_con_nueve(telefono):
    with pytest.raises(ValidationError) as error:
        cliente_con_telefono(telefono)
    assert "El teléfono debe tener exactamente 9 dígitos y comenzar con 9" in str(error.value)


@pytest.mark.parametrize("cambio", [{"nombres": "   "}, {"apellidos": "1234"}, {"email": "abc"}])
def test_rechaza_nombres_sin_letras_y_correo_invalido(cambio):
    with pytest.raises(ValidationError):
        ClienteEntrada.model_validate({**BASE_CLIENTE, **cambio})


@pytest.mark.parametrize("telefono", ["9876543210", "98765432100abc", "123456789"])
def test_telefono_de_tienda_sigue_la_misma_regla(telefono):
    with pytest.raises(ValueError):
        validar_telefono(telefono)


@pytest.mark.parametrize("documento", ["abc", "1234567", "123456789", "123456789012"])
def test_documento_de_tienda_es_dni_o_ruc(documento):
    with pytest.raises(ValueError):
        validar_documento_tienda(documento)
