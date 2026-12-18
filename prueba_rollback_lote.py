
from app.repositorios.lotes_calculo import (
    crear_lote_calculo,
    guardar_y_finalizar_lote,
    marcar_lote_error
)


resultados = [
    {
        "proyecto_id": 1,
        "actividad_id": 1,
        "elemento_id": 1,
        "formula_id": None,
        "descripcion": "Muro 1 - prueba rollback",
        "cantidad_calculada": 8.91,
        "cantidad_ajustada": None,
        "cantidad_final": 8.91,
        "unidad_medida_id": 2,
        "parametros_calculo": {
            "area_neta": 8.91
        },
        "observaciones": "Prueba de rollback"
    },
    {
        "proyecto_id": 1,
        "actividad_id": 999999,
        "elemento_id": 2,
        "formula_id": None,
        "descripcion": "Muro 2 - error intencional",
        "cantidad_calculada": 7.20,
        "cantidad_ajustada": None,
        "cantidad_final": 7.20,
        "unidad_medida_id": 2,
        "parametros_calculo": {
            "area_neta": 7.20
        },
        "observaciones": "Prueba de rollback"
    }
]


def main():

    # 1. Crear lote
    lote = crear_lote_calculo(
        proyecto_id=1,
        version_motor="0.1.0",
        total_elementos=2,
        observaciones="Prueba controlada de rollback"
    )

    lote_id = lote["id"]

    print(f"Lote creado: {lote_id}")

    # 2. Intentar guardar resultados
    try:

        guardar_y_finalizar_lote(
            lote_id=lote_id,
            resultados=resultados
        )

    except Exception as error:

        print("\nERROR DURANTE LA TRANSACCION")
        print("-----------------------------")
        print(error)

        # 3. Registrar el error en otra transacción
        lote_error = marcar_lote_error(
            lote_id=lote_id,
            error_detalle=str(error)
        )

        print("\nLOTE MARCADO COMO ERROR")
        print("-----------------------")
        print(f"ID: {lote_error['id']}")
        print(f"Estado: {lote_error['estado']}")

    print("\nPRUEBA TERMINADA")


if __name__ == "__main__":
    main()
