
def validar_actividad(actividad):
    """
    Valida la coherencia entre actividad, regla,
    fórmula y unidad de medida.
    """

    if not actividad["actividad_codigo"]:
        raise ValueError("La actividad no tiene código.")

    if not actividad["regla_codigo"]:
        raise ValueError("La actividad no tiene regla de medición activa.")

    tipo_regla = actividad["tipo_regla"]

    # Para reglas especiales, la fórmula genérica
    # no es obligatoria.
    if tipo_regla != "FORMULA":
        return True

    # Las reglas FORMULA necesitan una fórmula activa.
    if actividad["formula_codigo"] is None:
        raise ValueError(
            "La regla FORMULA requiere una fórmula asociada."
        )

    if not actividad["formula_activa"]:
        raise ValueError(
            "La fórmula asociada está inactiva."
        )

    # Validar unidad de la actividad contra unidad de fórmula.
    unidad_actividad = actividad["actividad_unidad_codigo"]
    unidad_formula = actividad["formula_unidad_codigo"]

    if unidad_actividad != unidad_formula:
        raise ValueError(
            f"Unidad incompatible: actividad utiliza "
            f"{unidad_actividad}, pero la fórmula produce "
            f"{unidad_formula}."
        )

    # Validar la magnitud física.
    magnitud_actividad = actividad["actividad_magnitud"]
    magnitud_formula = actividad["formula_magnitud"]

    if magnitud_actividad != magnitud_formula:
        raise ValueError(
            f"Magnitud incompatible: actividad utiliza "
            f"{magnitud_actividad}, pero la fórmula produce "
            f"{magnitud_formula}."
        )

    return True
