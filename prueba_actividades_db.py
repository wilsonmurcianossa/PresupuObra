
from app.repositorios.actividades import consultar_actividad_activa


def mostrar_actividad(codigo):

    actividad = consultar_actividad_activa(codigo)

    print("\n==============================================")
    print("ACTIVIDAD CONSTRUCTIVA")
    print("==============================================")

    print("ID:", actividad["actividad_id"])
    print("Código:", actividad["actividad_codigo"])
    print("Nombre:", actividad["actividad_nombre"])

    print("\nUNIDAD DE MEDIDA")
    print("Código:", actividad["actividad_unidad_codigo"])
    print("Magnitud:", actividad["actividad_magnitud"])

    print("\nREGLA DE MEDICIÓN")
    print("Código:", actividad["regla_codigo"])
    print("Tipo:", actividad["tipo_regla"])
    print("Versión:", actividad["regla_version"])
    print("Configuración:", actividad["regla_configuracion"])

    print("\nFÓRMULA")

    if actividad["formula_codigo"] is not None:
        print("Código:", actividad["formula_codigo"])
        print("Expresión:", actividad["formula_expresion"])
        print("Versión:", actividad["formula_version"])
    else:
        print("Esta actividad no tiene fórmula genérica.")


if __name__ == "__main__":

    mostrar_actividad("MAM_MURO_001")

    mostrar_actividad("PIS_AREA_001")
