
from decimal import Decimal

from app.repositorios.formulas import consultar_formula_activa
from app.motor.evaluador import evaluar_formula
from app.motor.validador_formula import validar_parametros_formula


casos = [
    {
        "codigo": "AREA_MURO",
        "parametros": {
            "LARGO": Decimal("5"),
            "ALTURA": Decimal("2.40")
        }
    },
    {
        "codigo": "AREA_RECTANGULO",
        "parametros": {
            "LARGO": Decimal("5"),
            "ANCHO": Decimal("3")
        }
    },
    {
        "codigo": "PERIMETRO_RECTANGULO",
        "parametros": {
            "LARGO": Decimal("5"),
            "ANCHO": Decimal("3")
        }
    },
    {
        "codigo": "VOLUMEN_PRISMA",
        "parametros": {
            "LARGO": Decimal("5"),
            "ANCHO": Decimal("3"),
            "ALTURA": Decimal("2.40")
        }
    }
]


for caso in casos:

    formula = consultar_formula_activa(caso["codigo"])

    parametros = validar_parametros_formula(
        formula,
        caso["parametros"]
    )

    resultado = evaluar_formula(
        formula["expresion"],
        parametros
    )

    print(
        f"{formula['codigo']}: "
        f"{resultado} {formula['unidad_simbolo']}"
    )
