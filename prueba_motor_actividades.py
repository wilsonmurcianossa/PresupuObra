
from app.repositorios.elementos import consultar_elementos_proyecto
from app.motor.calculador import calcular_proyecto_con_actividades


if __name__ == "__main__":

    proyecto_id = 1

    print("\n==============================================")
    print("PRESUPUOBRA - MOTOR CON CATÁLOGO DE ACTIVIDADES")
    print("==============================================")

    elementos = consultar_elementos_proyecto(proyecto_id)

    # Asignación provisional para nuestro proyecto de prueba.
    # Ambos elementos son muros.
    actividades = {
        1: "MAM_MURO_001",
        2: "MAM_MURO_001"
    }

    resultados = calcular_proyecto_con_actividades(
        elementos,
        actividades
    )

    print("\nRESULTADOS DEL CÁLCULO")
    print("----------------------------------------------")

    for resultado in resultados:

        print("Elemento:", resultado.elemento_id)
        print("Actividad:", resultado.actividad_codigo)
        print("Cantidad:", resultado.cantidad_calculada)
        print("Unidad:", resultado.unidad)
        print("Observaciones:", resultado.observaciones)
        print("----------------------------------------------")

    print("Total de elementos calculados:", len(resultados))
