
from decimal import Decimal

import pytest

from app.modelos.elemento import ElementoConstructivo
from app.motor import calculador


def crear_elemento(
    id=1,
    tipo="MURO",
    largo="5.0",
    ancho=None,
    altura="2.4",
    cantidad="1"
):
    return ElementoConstructivo(
        id=id,
        tipo_elemento=tipo,
        largo_m=Decimal(largo) if largo is not None else None,
        ancho_m=Decimal(ancho) if ancho is not None else None,
        altura_m=Decimal(altura) if altura is not None else None,
        espesor_m=None,
        cantidad=Decimal(cantidad),
        estado_elemento="NUEVO"
    )


def crear_actividad_muro():
    return {
        "actividad_id": 1,
        "actividad_codigo": "MAM_MURO_001",
        "actividad_unidad_codigo": "M2",
        "regla_id": 10,
        "regla_codigo": "REG_MAM_MURO_001_V1",
        "regla_version": 1,
        "tipo_regla": "MURO",
        "regla_configuracion": {
            "resultado": "AREA_NETA",
            "descontar_vanos": False,
            "incluir_desperdicio": False
        }
    }


def crear_actividad_formula():
    return {
        "actividad_id": 2,
        "actividad_codigo": "PIS_AREA_001",
        "actividad_unidad_codigo": "M2",
        "actividad_magnitud": "AREA",
        "regla_id": 20,
        "regla_codigo": "REG_PIS_AREA_001_V1",
        "regla_version": 1,
        "tipo_regla": "FORMULA",
        "regla_configuracion": {
            "resultado": "AREA_GEOMETRICA"
        },
        "formula_id": 30,
        "formula_codigo": "AREA_RECTANGULO",
        "formula_version": 1,
        "formula_activa": True,
        "formula_unidad_codigo": "M2",
        "formula_magnitud": "AREA",
        "formula_parametros": {
            "parametros": ["LARGO", "ANCHO"]
        },
        "formula_expresion": "LARGO * ANCHO"
    }


def test_calcular_elemento_muro_con_actividad_suministrada(monkeypatch):
    elemento = crear_elemento()
    actividad = crear_actividad_muro()

    def consulta_no_permitida(*args, **kwargs):
        pytest.fail("No debería consultar nuevamente la actividad.")

    monkeypatch.setattr(
        calculador,
        "consultar_actividad_activa",
        consulta_no_permitida
    )

    resultado = calculador.calcular_elemento_con_actividad(
        elemento,
        "MAM_MURO_001",
        actividad=actividad
    )

    assert resultado.elemento_id == 1
    assert resultado.actividad_codigo == "MAM_MURO_001"
    assert resultado.cantidad_calculada == Decimal("12.0000")
    assert resultado.cantidad_final == Decimal("12.0000")
    assert resultado.unidad == "M2"
    assert resultado.parametros["regla_codigo"] == "REG_MAM_MURO_001_V1"


def test_calcular_elemento_muro_consultando_actividad(monkeypatch):
    elemento = crear_elemento()
    actividad = crear_actividad_muro()

    monkeypatch.setattr(
        calculador,
        "consultar_actividad_activa",
        lambda codigo, conexion=None: actividad
    )

    resultado = calculador.calcular_elemento_con_actividad(
        elemento,
        "MAM_MURO_001"
    )

    assert resultado.cantidad_calculada == Decimal("12.0000")
    assert resultado.actividad_codigo == "MAM_MURO_001"


def test_calcular_elemento_piso_con_formula(monkeypatch):
    elemento = crear_elemento(
        id=2,
        tipo="PISO",
        largo="5.0",
        ancho="3.0",
        altura=None
    )

    actividad = crear_actividad_formula()

    monkeypatch.setattr(
        calculador,
        "consultar_actividad_activa",
        lambda codigo, conexion=None: actividad
    )

    resultado = calculador.calcular_elemento_con_actividad(
        elemento,
        "PIS_AREA_001",
        actividad=actividad
    )

    assert resultado.cantidad_calculada == Decimal("15.0000")
    assert resultado.cantidad_final == Decimal("15.0000")
    assert resultado.unidad == "M2"
    assert resultado.parametros["formula_codigo"] == "AREA_RECTANGULO"


def test_rechazar_regla_muro_aplicada_a_piso(monkeypatch):
    elemento = crear_elemento(
        tipo="PISO",
        largo="5.0",
        ancho="3.0",
        altura=None
    )

    actividad = crear_actividad_muro()

    monkeypatch.setattr(
        calculador,
        "consultar_actividad_activa",
        lambda codigo, conexion=None: actividad
    )

    with pytest.raises(ValueError, match="solamente puede aplicarse"):
        calculador.calcular_elemento_con_actividad(
            elemento,
            "MAM_MURO_001",
            actividad=actividad
        )


def test_calcular_proyecto_reutilizando_cache(monkeypatch):
    elementos = [
        crear_elemento(id=1),
        crear_elemento(id=2, largo="4.0")
    ]

    actividad = crear_actividad_muro()

    def consulta_no_permitida(*args, **kwargs):
        pytest.fail("El proyecto debería utilizar la caché.")

    monkeypatch.setattr(
        calculador,
        "consultar_actividad_activa",
        consulta_no_permitida
    )

    resultados = calculador.calcular_proyecto_con_actividades(
        elementos,
        {
            1: "MAM_MURO_001",
            2: "MAM_MURO_001"
        },
        actividades_cache={
            "MAM_MURO_001": actividad
        }
    )

    assert len(resultados) == 2
    assert resultados[0].cantidad_calculada == Decimal("12.0000")
    assert resultados[1].cantidad_calculada == Decimal("9.6000")


def test_rechazar_elemento_sin_actividad_asignada():
    elemento = crear_elemento()

    with pytest.raises(ValueError, match="no tiene una actividad asignada"):
        calculador.calcular_proyecto_con_actividades(
            [elemento],
            {}
        )
