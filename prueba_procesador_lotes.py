
from app.motor.procesador_lotes import (
    procesar_lote_calculo
)


def main():

    actividades = {
        1: "MAM_MURO_001",
        2: "MAM_MURO_001"
    }

    resultado = procesar_lote_calculo(
        proyecto_id=1,
        actividades_por_elemento=actividades,
        version_motor="0.1.0"
    )

    lote = resultado["lote"]

    print("\nPROCESAMIENTO COMPLETADO")
    print("------------------------")
    print(f"Lote: {lote['id']}")
    print(f"Proyecto: {lote['proyecto_id']}")
    print(f"Estado: {lote['estado']}")
    print(f"Elementos: {lote['total_elementos']}")
    print(f"Resultados: {lote['total_resultados']}")
    print(
        "Resultados calculados:",
        resultado["total_resultados_calculados"]
    )


if __name__ == "__main__":
    main()
