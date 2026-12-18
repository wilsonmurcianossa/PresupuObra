
from app.repositorios.lotes_calculo import (
    crear_lote_calculo,
    marcar_lote_error
)


def main():

    # 1. Crear un lote de prueba
    lote = crear_lote_calculo(
        proyecto_id=1,
        version_motor="0.1.0",
        total_elementos=2,
        observaciones="Prueba controlada de manejo de errores"
    )

    lote_id = lote["id"]

    print("\nLOTE DE PRUEBA CREADO")
    print("---------------------")
    print(f"ID: {lote_id}")
    print(f"Estado: {lote['estado']}")

    # 2. Simular un error del motor
    detalle_error = (
        "ERROR SIMULADO: fallo durante el cálculo "
        "de cantidades de obra."
    )

    # 3. Registrar el error
    lote_error = marcar_lote_error(
        lote_id=lote_id,
        error_detalle=detalle_error
    )

    print("\nLOTE MARCADO COMO ERROR")
    print("-----------------------")
    print(f"ID: {lote_error['id']}")
    print(f"Estado: {lote_error['estado']}")
    print(f"Fecha fin: {lote_error['fecha_fin']}")
    print(f"Detalle: {lote_error['error_detalle']}")


if __name__ == "__main__":
    main()
