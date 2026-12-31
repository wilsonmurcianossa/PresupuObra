
from decimal import Decimal
from app.excepciones import ErrorValidacion


def calcular_area_muro(elemento):
    if elemento.largo_m is None:
        raise ErrorValidacion("El muro no tiene largo definido.")

    if elemento.altura_m is None:
        raise ErrorValidacion("El muro no tiene altura definida.")

    if elemento.largo_m <= 0:
        raise ErrorValidacion("El largo del muro debe ser mayor que cero.")

    if elemento.altura_m <= 0:
        raise ErrorValidacion("La altura del muro debe ser mayor que cero.")

    if elemento.cantidad <= 0:
        raise ErrorValidacion("La cantidad de muros debe ser mayor que cero.")

    area = (
        elemento.largo_m
        * elemento.altura_m
        * elemento.cantidad
    )

    return area.quantize(Decimal("0.0001"))


from decimal import Decimal, InvalidOperation


def calcular_area_neta_muro(elemento, vanos):
    """
    Calcula área bruta, descuentos por vanos y área neta.

    Supuesto:
    Si el elemento tiene cantidad > 1, representa muros
    geométricamente idénticos con los mismos vanos.
    """

    try:
        largo = Decimal(str(elemento.largo_m))
        altura = Decimal(str(elemento.altura_m))
        multiplicidad = Decimal(str(elemento.cantidad))

    except (InvalidOperation, TypeError, ValueError) as error:
        raise ErrorValidacion(
            "Las dimensiones del muro no son válidas."
        ) from error

    # Validar dimensiones.
    if not largo.is_finite() or not altura.is_finite():
        raise ErrorValidacion(
            "Las dimensiones deben ser valores finitos."
        )

    if not multiplicidad.is_finite():
        raise ErrorValidacion(
            "La cantidad de muros debe ser finita."
        )

    if largo <= 0 or altura <= 0 or multiplicidad <= 0:
        raise ErrorValidacion(
            "El largo, la altura y la cantidad deben ser mayores que cero."
        )

    # Área bruta de un muro.
    area_bruta_unitaria = largo * altura

    # Sumar áreas de todos los vanos de un muro.
    area_vanos_unitaria = Decimal("0")

    detalle_vanos = []

    for vano in vanos:

        ancho = Decimal(str(vano["ancho_m"]))
        alto = Decimal(str(vano["altura_m"]))
        cantidad_vanos = Decimal(str(vano["cantidad"]))

        if (
            not ancho.is_finite()
            or not alto.is_finite()
            or not cantidad_vanos.is_finite()
        ):
            raise ErrorValidacion(
                f"Dimensiones no finitas en el vano {vano['codigo']}."
            )

        if ancho <= 0 or alto <= 0 or cantidad_vanos <= 0:
            raise ErrorValidacion(
                f"Dimensiones o cantidad inválidas en el vano {vano['codigo']}."
            )

        area_unitaria = ancho * alto
        area_total_vano = area_unitaria * cantidad_vanos

        area_vanos_unitaria += area_total_vano

        detalle_vanos.append({
            "vano_id": vano["id"],
            "codigo": vano["codigo"],
            "tipo": vano["tipo_vano"],
            "ancho_m": str(ancho),
            "altura_m": str(alto),
            "cantidad": str(cantidad_vanos),
            "area_total_m2": str(area_total_vano)
        })

    # Validar que los vanos no superen el área de un muro.
    if area_vanos_unitaria > area_bruta_unitaria:
        raise ErrorValidacion(
            "El área de los vanos supera el área bruta del muro."
        )

    # Multiplicar por la cantidad de muros idénticos.
    area_bruta_total = area_bruta_unitaria * multiplicidad
    area_vanos_total = area_vanos_unitaria * multiplicidad
    area_neta_total = area_bruta_total - area_vanos_total

    # Redondear los resultados a cuatro decimales.
    precision = Decimal("0.0001")

    area_bruta_total = area_bruta_total.quantize(precision)
    area_vanos_total = area_vanos_total.quantize(precision)
    area_neta_total = area_neta_total.quantize(precision)

    return {
        "area_bruta": area_bruta_total,
        "area_vanos": area_vanos_total,
        "area_neta": area_neta_total,
        "cantidad_muros": multiplicidad,
        "detalle_vanos": detalle_vanos
    }
