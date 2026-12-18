
from app.repositorios.lotes_calculo import (
    crear_lote_calculo,
    guardar_y_finalizar_lote
)


resultados = [
    {
        "proyecto_id": 1,
        "actividad_id": 1,
        "elemento_id": 1,
        "formula_id": None,
        "descripcion": "Muro MUR-001 - área neta",
        "cantidad_calculada": 8.91,
        "cantidad_ajustada": None,
        "cantidad_final": 8.91,
        "unidad_medida_id": 2,
        "parametros_calculo": {
            "area_bruta": 12.00,
            "area_vanos": 3.09,
            "area_neta": 8.91,
            "regla": "REG_MAM_MURO_001_V1"
        },
        "observaciones": "Prueba transacción atómica"
    },
    {
        "proyecto_id": 1,
        "actividad_id": 1,
        "elemento_id": 2,
        "formula_id": None,
        "descripcion": "Muro MUR-002 - área neta",
        "cantidad_calculada": 7.20,
        "cantidad_ajustada": None,
        "cantidad_final": 7.20,
        "unidad_medida_id": 2,
        "parametros_calculo": {
            "area_bruta": 7.20,
            "area_vanos": 0.00,
            "area_neta": 7.20,
            "regla": "REG_MAM_MURO_001_V1"
        },
        "observaciones": "Prueba transacción atómica"
    }
]


def main():

    # Crear lote independiente
    lote = crear_lote_calculo(
        proyecto_id=1,
        version_motor="0.1.0",
        total_elementos=2,
        observaciones="Prueba de transacción atómica"
    )

    lote_id = lote["id"]

    print(f"Lote creado: {lote_id}")
    print(f"Estado inicial: {lote['estado']}")

    # Guardar cantidades y finalizar en una transacción
    resultado = guardar_y_finalizar_lote(
        lote_id=lote_id,
        resultados=resultados
    )

    print("\nTRANSACCION COMPLETADA")
    print("----------------------")
    print(f"Lote: {resultado['id']}")
    print(f"Estado: {resultado['estado']}")
    print(f"Elementos: {resultado['total_elementos']}")
    print(f"Resultados: {resultado['total_resultados']}")


if __name__ == "__main__":
    main()
