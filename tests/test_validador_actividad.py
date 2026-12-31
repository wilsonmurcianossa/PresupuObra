
import pytest

from app.excepciones import ErrorActividad
from app.motor.validador_actividad import validar_actividad


def crear_actividad(**cambios):
    actividad = {
        "actividad_codigo": "MAM_MURO_001",
        "regla_codigo": "REG_MAM_MURO_001",
        "tipo_regla": "FORMULA",
        "formula_codigo": "AREA_MURO",
        "formula_activa": True,
        "actividad_unidad_codigo": "M2",
        "formula_unidad_codigo": "M2",
        "actividad_magnitud": "AREA",
        "formula_magnitud": "AREA",
        "regla_configuracion": {},
    }

    actividad.update(cambios)
    return actividad


# --------------------------------------------------
# PRUEBAS GENERALES
# --------------------------------------------------

def test_actividad_formula_valida():
    assert validar_actividad(crear_actividad()) is True


def test_actividad_sin_codigo():
    with pytest.raises(ErrorActividad, match="no tiene código"):
        validar_actividad(crear_actividad(actividad_codigo=""))


def test_actividad_sin_regla():
    with pytest.raises(ErrorActividad, match="regla de medición activa"):
        validar_actividad(crear_actividad(regla_codigo=""))


# --------------------------------------------------
# PRUEBAS REGLA ESPECIAL
# --------------------------------------------------

def test_regla_especial_valida():
    actividad = crear_actividad(tipo_regla="ESPECIAL")
    assert validar_actividad(actividad) is True


# --------------------------------------------------
# PRUEBAS REGLA MURO
# --------------------------------------------------

@pytest.mark.parametrize(
    "configuracion",
    [
        {},
        {"resultado": "AREA_BRUTA"},
        {"resultado": "AREA_NETA"},
        {"descontar_vanos": True},
        {"descontar_vanos": False},
        {"incluir_desperdicio": True},
        {"incluir_desperdicio": False},
    ],
)
def test_regla_muro_configuracion_valida(configuracion):
    actividad = crear_actividad(
        tipo_regla="MURO",
        regla_configuracion=configuracion,
    )
    assert validar_actividad(actividad) is True


@pytest.mark.parametrize(
    "configuracion",
    [
        None,
        [],
        "AREA_NETA",
    ],
)
def test_regla_muro_configuracion_no_es_diccionario(configuracion):
    actividad = crear_actividad(
        tipo_regla="MURO",
        regla_configuracion=configuracion,
    )

    with pytest.raises(ErrorActividad, match="configuración"):
        validar_actividad(actividad)


def test_regla_muro_resultado_no_permitido():
    actividad = crear_actividad(
        tipo_regla="MURO",
        regla_configuracion={"resultado": "VOLUMEN"},
    )

    with pytest.raises(ErrorActividad, match="Resultado no permitido"):
        validar_actividad(actividad)


@pytest.mark.parametrize(
    "valor",
    ["SI", 1, None, [], {}],
)
def test_regla_muro_descontar_vanos_no_booleano(valor):
    actividad = crear_actividad(
        tipo_regla="MURO",
        regla_configuracion={"descontar_vanos": valor},
    )

    with pytest.raises(ErrorActividad, match="descontar_vanos"):
        validar_actividad(actividad)


@pytest.mark.parametrize(
    "valor",
    ["SI", 1, None, [], {}],
)
def test_regla_muro_incluir_desperdicio_no_booleano(valor):
    actividad = crear_actividad(
        tipo_regla="MURO",
        regla_configuracion={"incluir_desperdicio": valor},
    )

    with pytest.raises(ErrorActividad, match="incluir_desperdicio"):
        validar_actividad(actividad)


# --------------------------------------------------
# PRUEBAS REGLA FORMULA
# --------------------------------------------------

def test_formula_sin_codigo():
    actividad = crear_actividad(formula_codigo=None)

    with pytest.raises(ErrorActividad, match="requiere una fórmula"):
        validar_actividad(actividad)


def test_formula_inactiva():
    actividad = crear_actividad(formula_activa=False)

    with pytest.raises(ErrorActividad, match="está inactiva"):
        validar_actividad(actividad)


def test_formula_unidad_incompatible():
    actividad = crear_actividad(formula_unidad_codigo="M3")

    with pytest.raises(ErrorActividad, match="Unidad incompatible"):
        validar_actividad(actividad)


def test_formula_magnitud_incompatible():
    actividad = crear_actividad(formula_magnitud="VOLUMEN")

    with pytest.raises(ErrorActividad, match="Magnitud incompatible"):
        validar_actividad(actividad)


# --------------------------------------------------
# PRUEBAS TIPO DE REGLA
# --------------------------------------------------

def test_tipo_regla_desconocido():
    actividad = crear_actividad(tipo_regla="DESCONOCIDO")

    with pytest.raises(ErrorActividad, match="Tipo de regla no reconocido"):
        validar_actividad(actividad)
