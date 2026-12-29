
import pytest

from app.repositorios.actividades import consultar_actividad_activa


def test_consultar_actividad_muro(conexion_test):
    actividad = consultar_actividad_activa(
        "MAM_MURO_001",
        conexion=conexion_test
    )

    assert actividad["actividad_codigo"] == "MAM_MURO_001"
    assert actividad["actividad_nombre"] == (
        "Levantamiento de muro en mampostería"
    )
    assert actividad["actividad_unidad_codigo"] == "M2"
    assert actividad["actividad_magnitud"] == "AREA"

    assert actividad["regla_codigo"] == "REG_MAM_MURO_001_V1"
    assert actividad["tipo_regla"] == "MURO"

    assert actividad["formula_id"] is None


def test_consultar_actividad_piso(conexion_test):
    actividad = consultar_actividad_activa(
        "PIS_AREA_001",
        conexion=conexion_test
    )

    assert actividad["actividad_codigo"] == "PIS_AREA_001"
    assert actividad["actividad_unidad_codigo"] == "M2"

    assert actividad["regla_codigo"] == "REG_PIS_AREA_001_V1"
    assert actividad["tipo_regla"] == "FORMULA"

    assert actividad["formula_codigo"] == "AREA_RECTANGULO"
    assert actividad["formula_expresion"] == "LARGO * ANCHO"
    assert actividad["formula_version"] == 1


def test_consultar_actividad_codigo_minusculas(conexion_test):
    actividad = consultar_actividad_activa(
        "mam_muro_001",
        conexion=conexion_test
    )

    assert actividad["actividad_codigo"] == "MAM_MURO_001"


def test_consultar_actividad_inexistente(conexion_test):
    with pytest.raises(ValueError, match="No existe una actividad activa"):
        consultar_actividad_activa(
            "ACTIVIDAD_INEXISTENTE",
            conexion=conexion_test
        )


def test_consultar_actividad_inactiva(conexion_test):
    codigo = "MAM_MURO_001"

    with conexion_test.cursor() as cursor:
        cursor.execute(
            """
            UPDATE catalogos.actividad
            SET activo = FALSE
            WHERE codigo = %s
            """,
            (codigo,)
        )

        assert cursor.rowcount == 1

    with pytest.raises(ValueError, match="No existe una actividad activa"):
        consultar_actividad_activa(
            codigo,
            conexion=conexion_test
        )


def test_reutilizar_conexion_existente(conexion_test):
    actividad = consultar_actividad_activa(
        "PIS_AREA_001",
        conexion=conexion_test
    )

    assert actividad is not None
    assert conexion_test.closed == 0
