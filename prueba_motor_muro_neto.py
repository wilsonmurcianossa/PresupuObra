
from app.repositorios.elementos import consultar_elementos_proyecto
from app.motor.calculador import calcular_proyecto_con_actividades


if __name__ == "__main__":

    proyecto_id = 1

    print("\n==============================================")
    print("PRESUPUOBRA - MOTOR DE MUROS CON VANOS")
    print("==============================================")

    elementos = consultar_elementos_proyecto(proyecto_id)

    actividades = {
        1: "MAM_MURO_001",
        2: "MAM_MURO_001"
    }

    resultados = calcular_proyecto_con_actividades(
        elementos,
        actividades
    )

    for resultado in resultados:

        print("\n----------------------------------------------")
        print("Elemento:", resultado.elemento_id)
        print("Actividad:", resultado.actividad_codigo)
        print("Cantidad:", resultado.cantidad_calculada)
        print("Unidad:", resultado.unidad)

        print("Área bruta:",
              resultado.parametros.get("area_bruta_m2"))

        print("Área de vanos:",
              resultado.parametros.get("area_vanos_m2"))

        print("Área neta:",
              resultado.parametros.get("area_neta_m2"))

        print("Observaciones:", resultado.observaciones)

    print("\nTotal de elementos calculados:", len(resultados))
