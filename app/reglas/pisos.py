
from decimal import Decimal


def calcular_area_piso(elemento):
    if elemento.largo_m is None:
        raise ValueError("El piso no tiene largo definido.")

    if elemento.ancho_m is None:
        raise ValueError("El piso no tiene ancho definido.")

    if elemento.largo_m <= 0:
        raise ValueError("El largo debe ser mayor que cero.")

    if elemento.ancho_m <= 0:
        raise ValueError("El ancho debe ser mayor que cero.")

    if elemento.cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que cero.")

    area = (
        elemento.largo_m
        * elemento.ancho_m
        * elemento.cantidad
    )

    return area.quantize(Decimal("0.0001"))
