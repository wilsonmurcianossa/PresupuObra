
from app.repositorios.lotes_calculo import crear_lote_calculo


def main():

    lote = crear_lote_calculo(
        proyecto_id=1,
        version_motor="0.1.0",
        total_elementos=2,
        observaciones="Prueba de creación desde Python - Clase 10"
    )

    print("\nLOTE CREADO CORRECTAMENTE")
    print("-------------------------")
    print(f"ID: {lote['id']}")
    print(f"Proyecto: {lote['proyecto_id']}")
    print(f"Estado: {lote['estado']}")
    print(f"Versión: {lote['version_motor']}")
    print(f"Elementos: {lote['total_elementos']}")
    print(f"Resultados: {lote['total_resultados']}")


if __name__ == "__main__":
    main()
