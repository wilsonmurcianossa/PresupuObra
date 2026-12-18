
from app.repositorios.elementos import consultar_elementos_proyecto
from app.motor.calculador import calcular_proyecto


def main():

    print("=" * 55)
    print("PRESUPUOBRA - MOTOR DE CANTIDADES")
    print("=" * 55)

    proyecto_id = int(
        input("Ingrese el ID del proyecto: ")
    )

    try:
        elementos = consultar_elementos_proyecto(proyecto_id)

        if not elementos:
            print("El proyecto no tiene elementos registrados.")
            return

        resultados = calcular_proyecto(elementos)

        print("\nRESULTADOS DEL CALCULO")
        print("-" * 55)

        for resultado in resultados:
            print(f"Elemento: {resultado.elemento_id}")
            print(f"Actividad: {resultado.actividad_codigo}")
            print(f"Cantidad: {resultado.cantidad_final}")
            print(f"Unidad: {resultado.unidad}")
            print("-" * 55)

        print(f"Total de elementos calculados: {len(resultados)}")

    except ValueError as error:
        print(f"Error de validación o cálculo: {error}")

    except Exception as error:
        print(f"Error durante la ejecución: {error}")


if __name__ == "__main__":
    main()
