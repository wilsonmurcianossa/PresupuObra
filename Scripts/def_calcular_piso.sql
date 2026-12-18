def calcular_piso(largo, ancho, desperdicio):

    area_neta = largo * ancho

    area_compra = (
        area_neta * (1 + desperdicio)
    )

    return area_neta, area_compra


neta, compra = calcular_piso(4.5, 3.2, 0.08)

print("Area neta:", neta)
print("Area para compra:", compra)