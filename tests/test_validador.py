import pytest
from decimal import Decimal
from types import SimpleNamespace

from app.motor.validador import validar_elemento
from app.excepciones import ErrorValidacion


def crear_elemento(
    id=1,
    tipo_elemento="MURO",
    estado_elemento="NUEVO",
    cantidad=Decimal("1")
):
    return SimpleNamespace(
        id=id,
        tipo_elemento=tipo_elemento,
        estado_elemento=estado_elemento,
        cantidad=cantidad
    )


def test_elemento_valido():
    elemento = crear_elemento()

    assert validar_elemento(elemento) is None


def test_rechazar_identificador_none():
    elemento = crear_elemento(id=None)

    with pytest.raises(ErrorValidacion, match="no tiene identificador"):
        validar_elemento(elemento)


def test_rechazar_tipo_vacio():
    elemento = crear_elemento(tipo_elemento="")

    with pytest.raises(ErrorValidacion, match="tipo de elemento"):
        validar_elemento(elemento)


@pytest.mark.parametrize(
    "estado",
    [
        "EXISTENTE",
        "CONSERVAR",
        "DEMOLER",
        "NUEVO",
        "MODIFICAR"
    ]
)
def test_aceptar_estados_validos(estado):
    elemento = crear_elemento(estado_elemento=estado)

    assert validar_elemento(elemento) is None


@pytest.mark.parametrize(
    "estado",
    [
        "INVALIDO",
        "nuevo",
        "",
        None
    ]
)
def test_rechazar_estados_invalidos(estado):
    elemento = crear_elemento(estado_elemento=estado)

    with pytest.raises(ErrorValidacion, match="estado del elemento"):
        validar_elemento(elemento)


@pytest.mark.parametrize(
    "cantidad",
    [
        Decimal("0"),
        Decimal("-1")
    ]
)
def test_rechazar_cantidad_no_positiva(cantidad):
    elemento = crear_elemento(cantidad=cantidad)

    with pytest.raises(ErrorValidacion, match="mayor que cero"):
        validar_elemento(elemento)


def test_rechazar_cantidad_none():
    elemento = crear_elemento(cantidad=None)

    with pytest.raises(ErrorValidacion, match="mayor que cero"):
        validar_elemento(elemento)


def test_acumular_varios_errores():
    elemento = crear_elemento(
        id=None,
        tipo_elemento="",
        estado_elemento="INVALIDO",
        cantidad=Decimal("0")
    )

    with pytest.raises(ErrorValidacion) as captura:
        validar_elemento(elemento)

    mensaje = str(captura.value)

    assert "no tiene identificador" in mensaje
    assert "tipo de elemento" in mensaje
    assert "estado del elemento" in mensaje
    assert "mayor que cero" in mensaje