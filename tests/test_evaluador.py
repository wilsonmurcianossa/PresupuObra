
import pytest

from decimal import Decimal
from app.motor.evaluador import evaluar_formula, ErrorFormula


def test_formula_muro():

    expresion = "largo * altura * cantidad"

    parametros = {
        "largo": Decimal("5"),
        "altura": Decimal("2.40"),
        "cantidad": Decimal("1")
    }

    resultado = evaluar_formula(expresion, parametros)

    assert resultado == Decimal("12.0000")


def test_formula_suma_y_multiplicacion():

    expresion = "(largo * altura) + adicional"

    parametros = {
        "largo": Decimal("5"),
        "altura": Decimal("2.40"),
        "adicional": Decimal("3")
    }

    resultado = evaluar_formula(expresion, parametros)

    assert resultado == Decimal("15.0000")


def test_formula_con_variable_inexistente():

    expresion = "largo * altura"

    parametros = {
        "largo": Decimal("5")
    }

    with pytest.raises(ErrorFormula):
        evaluar_formula(expresion, parametros)


def test_division_por_cero():

    expresion = "largo / cantidad"

    parametros = {
        "largo": Decimal("5"),
        "cantidad": Decimal("0")
    }

    with pytest.raises(ErrorFormula):
        evaluar_formula(expresion, parametros)


def test_rechazar_llamada_a_funcion():

    expresion = "abs(largo)"

    parametros = {
        "largo": Decimal("-5")
    }

    with pytest.raises(ErrorFormula):
        evaluar_formula(expresion, parametros)


def test_rechazar_potencia():

    expresion = "largo ** 2"

    parametros = {
        "largo": Decimal("5")
    }

    with pytest.raises(ErrorFormula):
        evaluar_formula(expresion, parametros)

# --------------------------------------------------
# PRUEBAS ADICIONALES DE VALIDACIÓN Y SEGURIDAD
# --------------------------------------------------

def test_rechazar_formula_vacia():
    with pytest.raises(ErrorFormula):
        evaluar_formula("", {})


def test_rechazar_formula_con_espacios():
    with pytest.raises(ErrorFormula):
        evaluar_formula("   ", {})


def test_rechazar_formula_demasiado_larga():
    expresion = "1" * 501

    with pytest.raises(ErrorFormula):
        evaluar_formula(expresion, {})


def test_rechazar_formula_demasiado_compleja():
    expresion = "+".join(["1"] * 60)

    with pytest.raises(ErrorFormula):
        evaluar_formula(expresion, {})


def test_rechazar_numero_entero_demasiado_grande():
    expresion = "1234567890123456789"

    with pytest.raises(ErrorFormula):
        evaluar_formula(expresion, {})


def test_rechazar_booleano_como_constante():
    with pytest.raises(ErrorFormula):
        evaluar_formula("True", {})


def test_rechazar_constante_no_numerica():
    with pytest.raises(ErrorFormula):
        evaluar_formula("'texto'", {})


def test_rechazar_parametro_booleano():
    parametros = {"cantidad": True}

    with pytest.raises(ErrorFormula):
        evaluar_formula("cantidad", parametros)


def test_rechazar_parametro_no_numerico():
    parametros = {"cantidad": "texto"}

    with pytest.raises(ErrorFormula):
        evaluar_formula("cantidad", parametros)


def test_rechazar_parametro_infinito():
    parametros = {"cantidad": Decimal("Infinity")}

    with pytest.raises(ErrorFormula):
        evaluar_formula("cantidad", parametros)


def test_rechazar_parametro_nan():
    parametros = {"cantidad": Decimal("NaN")}

    with pytest.raises(ErrorFormula):
        evaluar_formula("cantidad", parametros)


def test_formula_resta():
    resultado = evaluar_formula(
        "largo - descuento",
        {
            "largo": Decimal("10"),
            "descuento": Decimal("2")
        }
    )

    assert resultado == Decimal("8.0000")


def test_formula_division():
    resultado = evaluar_formula(
        "area / cantidad",
        {
            "area": Decimal("12"),
            "cantidad": Decimal("3")
        }
    )

    assert resultado == Decimal("4.0000")


def test_formula_numero_negativo():
    resultado = evaluar_formula("-5", {})

    assert resultado == Decimal("-5.0000")


def test_formula_numero_positivo():
    resultado = evaluar_formula("+5", {})

    assert resultado == Decimal("5.0000")


def test_rechazar_operador_unario_no_permitido():
    with pytest.raises(ErrorFormula):
        evaluar_formula("~5", {})


def test_rechazar_sintaxis_invalida():
    with pytest.raises(ErrorFormula):
        evaluar_formula("largo +", {"largo": Decimal("5")})

def test_rechazar_constante_decimal_no_valida():
    # El literal 1e9999 se convierte en infinito como float.
    # Decimal("inf") es válido, por lo que esta prueba
    # verifica el tratamiento del resultado no finito.
    with pytest.raises(ErrorFormula):
        evaluar_formula("1e9999 + 1", {})


def test_error_aritmetico_en_operacion():
    # Provoca un desbordamiento de Decimal durante
    # la multiplicación.
    parametros = {
        "valor": Decimal("1e999999"),
        "factor": Decimal("1e999999")
    }

    with pytest.raises(ErrorFormula):
        evaluar_formula("valor * factor", parametros)


def test_rechazar_resultado_no_finito():
    # Un literal float infinito debe ser rechazado
    # antes de poder producir un resultado válido.
    with pytest.raises(ErrorFormula):
        evaluar_formula("1e9999", {})
