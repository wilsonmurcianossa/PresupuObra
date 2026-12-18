
from modelos.muro import Muro
from modelos.piso import Piso


muro = Muro(
    "Muro principal",
    1,
    "NUEVO",
    5.0,
    2.5
)

piso = Piso(
    "Piso sala",
    1,
    "NUEVO",
    5.0,
    4.0
)


print("AREA DEL MURO:", muro.calcular_area())

print("AREA DEL PISO:", piso.calcular_area())
