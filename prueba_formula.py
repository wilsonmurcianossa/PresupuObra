
from decimal import Decimal

from app.motor.evaluador import evaluar_formula


formula = "largo * altura * cantidad"

muros = [
    {
        "largo": Decimal("5"),
        "altura": Decimal("2.40"),
        "cantidad": Decimal("1")
    },
    {
        "largo": Decimal("3"),
        "altura": Decimal("2.40"),
        "cantidad": Decimal("1")
    },
    {
        "largo": Decimal("4"),
        "altura": Decimal("2.40"),
        "cantidad": Decimal("2")
    }
]

total = Decimal("0")

for numero, parametros in enumerate(muros, start=1):

    resultado = evaluar_formula(formula, parametros)

    print(f"Muro {numero}: {resultado} m2")

    total += resultado

print("-" * 35)
print(f"AREA TOTAL: {total} m2")
