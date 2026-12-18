
from app.repositorios.lotes_calculo import (
    guardar_cantidades_lote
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
        "observaciones": "Descontando puerta y ventana"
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
        "observaciones": "Muro sin vanos"
    }
]


def main():

    total = guardar_cantidades_lote(
        lote_id=3,
        resultados=resultados
    )

    print("RESULTADOS GUARDADOS")
    print("--------------------")
    print(f"Lote: 3")
    print(f"Cantidad de resultados: {total}")


if __name__ == "__main__":
    main()
