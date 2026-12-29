
import pytest

from app.repositorios.formulas import consultar_formula_activa


def test_consultar_formula_area_rectangulo(conexion_test):

    formula = consultar_formula_activa(
        "AREA_RECTANGULO",
        conexion=conexion_test
    )

    assert formula["codigo"] == "AREA_RECTANGULO"
    assert formula["expresion"] == "LARGO * ANCHO"
    assert formula["version"] == 1
    assert formula["activa"] is True

    assert formula["unidad_codigo"] == "M2"
    assert formula["tipo_magnitud"] == "AREA"


def test_consultar_formula_codigo_minusculas(conexion_test):

    formula = consultar_formula_activa(
        "area_rectangulo",
        conexion=conexion_test
    )

    assert formula["codigo"] == "AREA_RECTANGULO"


def test_consultar_formula_inexistente(conexion_test):

    with pytest.raises(
        ValueError,
        match="No existe una fórmula activa"
    ):
        consultar_formula_activa(
            "FORMULA_INEXISTENTE",
            conexion=conexion_test
        )


def test_reutilizar_conexion_existente(conexion_test):

    formula = consultar_formula_activa(
        "AREA_RECTANGULO",
        conexion=conexion_test
    )

    assert formula is not None
    assert conexion_test.closed == 0


def test_formula_inactiva_no_se_consulta(conexion_test):

    with conexion_test.cursor() as cursor:
        cursor.execute(
            """
            UPDATE catalogos.formula_calculo
            SET activa = FALSE
            WHERE codigo = %s
            """,
            ("AREA_RECTANGULO",)
        )

        assert cursor.rowcount == 1

    with pytest.raises(
        ValueError,
        match="No existe una fórmula activa"
    ):
        consultar_formula_activa(
            "AREA_RECTANGULO",
            conexion=conexion_test
        )
