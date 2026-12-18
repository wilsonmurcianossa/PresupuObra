
from app.repositorios.actividades import consultar_actividad_activa
from app.motor.validador_actividad import validar_actividad


def probar_actividad(codigo):

    print("\n======================================")
    print("VALIDACIÓN:", codigo)
    print("======================================")

    actividad = consultar_actividad_activa(codigo)

    try:
        validar_actividad(actividad)
        print("RESULTADO: ACTIVIDAD VÁLIDA")
        print("Unidad:", actividad["actividad_unidad_codigo"])
        print("Regla:", actividad["tipo_regla"])

    except ValueError as error:
        print("RESULTADO: ERROR DE VALIDACIÓN")
        print(error)


if __name__ == "__main__":

    probar_actividad("MAM_MURO_001")
    probar_actividad("PIS_AREA_001")
