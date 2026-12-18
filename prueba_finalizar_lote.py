
from app.repositorios.lotes_calculo import (
    finalizar_lote_calculo
)


def main():

    lote = finalizar_lote_calculo(3)

    print("\nLOTE FINALIZADO CORRECTAMENTE")
    print("-----------------------------")
    print(f"ID: {lote['id']}")
    print(f"Proyecto: {lote['proyecto_id']}")
    print(f"Estado: {lote['estado']}")
    print(f"Versión: {lote['version_motor']}")
    print(f"Elementos: {lote['total_elementos']}")
    print(f"Resultados: {lote['total_resultados']}")
    print(f"Fecha finalización: {lote['fecha_fin']}")


if __name__ == "__main__":
    main()
