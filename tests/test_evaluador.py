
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
