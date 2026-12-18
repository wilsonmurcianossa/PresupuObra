
from decimal import Decimal

import pytest

from app.modelos.elemento import ElementoConstructivo
from app.reglas.muros import calcular_area_neta_muro


def crear_muro(
    largo="5.0",
    altura="2.4",
    cantidad="1"
):
    return ElementoConstructivo(
        id=1,
        tipo_elemento="MURO",
        largo_m=Decimal(largo),
        ancho_m=None,
        altura_m=Decimal(altura),
        espesor_m=None,
        cantidad=Decimal(cantidad),
        estado_elemento="NUEVO"
    )


def test_muro_sin_vanos():
    muro = crear_muro()

    resultado = calcular_area_neta_muro(muro, [])

    assert resultado["area_bruta"] == Decimal("12.0000")
    assert resultado["area_vanos"] == Decimal("0.0000")
    assert resultado["area_neta"] == Decimal("12.0000")


def test_muro_con_puerta_y_ventana():
    muro = crear_muro()

    vanos = [
        {
            "id": 1,
            "codigo": "PUE-001",
            "tipo_vano": "PUERTA",
            "ancho_m": Decimal("0.90"),
            "altura_m": Decimal("2.10"),
            "cantidad": Decimal("1")
        },
        {
            "id": 2,
            "codigo": "VEN-001",
            "tipo_vano": "VENTANA",
            "ancho_m": Decimal("1.20"),
            "altura_m": Decimal("1.00"),
            "cantidad": Decimal("1")
        }
    ]

    resultado = calcular_area_neta_muro(muro, vanos)

    assert resultado["area_bruta"] == Decimal("12.0000")
    assert resultado["area_vanos"] == Decimal("3.0900")
    assert resultado["area_neta"] == Decimal("8.9100")


def test_muro_con_varias_ventanas():
    muro = crear_muro()

    vanos = [
        {
            "id": 1,
            "codigo": "VEN-001",
            "tipo_vano": "VENTANA",
            "ancho_m": Decimal("1.20"),
            "altura_m": Decimal("1.00"),
            "cantidad": Decimal("2")
        }
    ]

    resultado = calcular_area_neta_muro(muro, vanos)

    assert resultado["area_vanos"] == Decimal("2.4000")
    assert resultado["area_neta"] == Decimal("9.6000")


def test_rechazar_vanos_superiores_area_muro():
    muro = crear_muro()

    vanos = [
        {
            "id": 1,
            "codigo": "VEN-001",
            "tipo_vano": "VENTANA",
            "ancho_m": Decimal("5.00"),
            "altura_m": Decimal("2.50"),
            "cantidad": Decimal("1")
        }
    ]

    with pytest.raises(
        ValueError,
        match="supera el área bruta"
    ):
        calcular_area_neta_muro(muro, vanos)


def test_rechazar_dimensiones_invalidas():
    muro = crear_muro(largo="0")

    with pytest.raises(
        ValueError,
        match="mayores que cero"
    ):
        calcular_area_neta_muro(muro, [])
