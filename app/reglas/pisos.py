
from decimal import Decimal
from app.excepciones import ErrorValidacion


    def calcular_area_piso(elemento):
    if elemento.largo_m is None:
        raise ErrorValidacion("El piso no tiene largo definido.")

    if elemento.ancho_m is None:
        raise ErrorValidacion("El piso no tiene ancho definido.")

    if elemento.largo_m <= 0:
        raise ErrorValidacion("El largo debe ser mayor que cero.")

    if elemento.ancho_m <= 0:
        raise ErrorValidacion("El ancho debe ser mayor que cero.")

    if elemento.cantidad <= 0:
        raise ErrorValidacion("La cantidad debe ser mayor que cero.")

    area = (
        elemento.largo_m
        * elemento.ancho_m
        * elemento.cantidad
    )

    return area.quantize(Decimal("0.0001"))
