from app.excepciones import ErrorActividad

def validar_actividad(actividad):
    """
    Valida la coherencia entre actividad, regla,
    fórmula y unidad de medida.
    """

    if not actividad["actividad_codigo"]:
        raise ErrorActividad("La actividad no tiene código.")

    if not actividad["regla_codigo"]:
        raise ErrorActividad(
            "La actividad no tiene regla de medición activa."
        )

    tipo_regla = actividad["tipo_regla"]

    # Compatibilidad con registros antiguos de reglas especiales.
    if tipo_regla == "ESPECIAL":
        return True

    # Validar reglas especiales de muro.
    if tipo_regla == "MURO":

        configuracion = actividad["regla_configuracion"]

        if not isinstance(configuracion, dict):
            raise ErrorActividad(
                "La configuración de la regla MURO no es válida."
            )

        resultado = configuracion.get(
            "resultado",
            "AREA_NETA"
        )

        if resultado not in {"AREA_BRUTA", "AREA_NETA"}:
            raise ErrorActividad(
                f"Resultado no permitido para MURO: {resultado}"
            )

        descontar_vanos = configuracion.get(
            "descontar_vanos",
            False
        )

        incluir_desperdicio = configuracion.get(
            "incluir_desperdicio",
            False
        )

        if not isinstance(descontar_vanos, bool):
            raise ErrorActividad(
                "descontar_vanos debe ser booleano."
            )

        if not isinstance(incluir_desperdicio, bool):
            raise ErrorActividad(
                "incluir_desperdicio debe ser booleano."
            )

        return True

    # Validar reglas basadas en fórmulas.
    if tipo_regla == "FORMULA":

        if actividad["formula_codigo"] is None:
            raise ErrorActividad(
                "La regla FORMULA requiere una fórmula asociada."
            )

        if not actividad["formula_activa"]:
            raise ErrorActividad(
                "La fórmula asociada está inactiva."
            )

        unidad_actividad = actividad["actividad_unidad_codigo"]
        unidad_formula = actividad["formula_unidad_codigo"]

        if unidad_actividad != unidad_formula:
            raise ErrorActividad(
                f"Unidad incompatible: actividad utiliza "
                f"{unidad_actividad}, pero la fórmula produce "
                f"{unidad_formula}."
            )

        magnitud_actividad = actividad["actividad_magnitud"]
        magnitud_formula = actividad["formula_magnitud"]

        if magnitud_actividad != magnitud_formula:
            raise ErrorActividad(
                f"Magnitud incompatible: actividad utiliza "
                f"{magnitud_actividad}, pero la fórmula produce "
                f"{magnitud_formula}."
            )

        return True

    raise ErrorActividad(
        f"Tipo de regla no reconocido: {tipo_regla}"
    )
