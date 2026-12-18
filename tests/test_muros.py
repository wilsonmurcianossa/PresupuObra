
from decimal import Decimal

from app.modelos.elemento import ElementoConstructivo
from app.reglas.muros import calcular_area_muro


def test_calcular_area_muro():

    muro = ElementoConstructivo(
        id=1,
        tipo_elemento="MURO",
        largo_m=Decimal("5"),
        ancho_m=None,
        altura_m=Decimal("2.40"),
        espesor_m=Decimal("0.12"),
        cantidad=Decimal("1"),
        estado_elemento="NUEVO"
    )

    resultado = calcular_area_muro(muro)

    assert resultado == Decimal("12.0000")


def test_muro_con_dos_unidades():

    muro = ElementoConstructivo(
        id=2,
        tipo_elemento="MURO",
        largo_m=Decimal("5"),
        ancho_m=None,
        altura_m=Decimal("2.40"),
        espesor_m=Decimal("0.12"),
        cantidad=Decimal("2"),
        estado_elemento="NUEVO"
    )

    resultado = calcular_area_muro(muro)

    assert resultado == Decimal("24.0000")
