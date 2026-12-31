from app.excepciones import ErrorFormula

def validar_parametros_formula(formula, parametros_recibidos):

    configuracion = formula["parametros"]

    parametros_requeridos = configuracion.get(
        "parametros", []
    )

    # Normalizar los nombres a mayúsculas
    parametros_recibidos = {
        str(nombre).upper(): valor
        for nombre, valor in parametros_recibidos.items()
    }

    faltantes = [
        nombre
        for nombre in parametros_requeridos
        if nombre.upper() not in parametros_recibidos
    ]

    if faltantes:
        raise ErrorFormula(
            "Faltan parámetros para la fórmula "
            f"{formula['codigo']}: {faltantes}"
        )

    return parametros_recibidos
