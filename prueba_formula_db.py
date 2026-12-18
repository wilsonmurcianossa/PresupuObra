
from decimal import Decimal

from app.repositorios.formulas import consultar_formula_activa
from app.motor.evaluador import evaluar_formula
from app.motor.validador_formula import validar_parametros_formula


def main():

    print("=" * 55)
    print("PRESUPUOBRA - FORMULAS DESDE POSTGRESQL")
    print("=" * 55)

    # 1. Consultar fórmula almacenada
    formula = consultar_formula_activa("AREA_MURO")

    print("\nFORMULA RECUPERADA")
    print(f"Codigo: {formula['codigo']}")
    print(f"Nombre: {formula['nombre']}")
    print(f"Expresion: {formula['expresion']}")
    print(f"Version: {formula['version']}")

    # 2. Consultar unidad
    print("\nUNIDAD DE RESULTADO")
    print(f"Codigo: {formula['unidad_codigo']}")
    print(f"Nombre: {formula['unidad_nombre']}")
    print(f"Simbolo: {formula['unidad_simbolo']}")

    # 3. Preparar parámetros del muro
    parametros = {
        "LARGO": Decimal("5"),
        "ALTURA": Decimal("2.40")
    }

    # 4. Validar parámetros requeridos
    parametros = validar_parametros_formula(
        formula,
        parametros
    )

    # 5. Evaluar fórmula
    area = evaluar_formula(
        formula["expresion"],
        parametros
    )

    print("\nRESULTADO")
    print(f"Area calculada: {area} {formula['unidad_simbolo']}")

    # 6. Incorporar cantidad del elemento
    cantidad_elementos = Decimal("1")

    cantidad_total = (
        area * cantidad_elementos
    )

    print(
        f"Cantidad total: {cantidad_total} "
        f"{formula['unidad_codigo']}"
    )


if __name__ == "__main__":
    main()
