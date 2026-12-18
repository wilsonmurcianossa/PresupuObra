
from modelos.muro import Muro
from modelos.piso import Piso


# Crear muros
muro1 = Muro("Muro sala", 1, "NUEVO", 5.0, 2.5)

muro2 = Muro("Muro comedor", 1, "NUEVO", 4.0, 2.5)

muro3 = Muro("Muro habitacion", 2, "NUEVO", 3.0, 2.5)


# Crear pisos
piso1 = Piso("Piso sala", 1, "NUEVO", 5.0, 4.0)

piso2 = Piso("Piso habitacion", 2, "NUEVO", 3.0, 3.0)


# Calcular cantidades
total_muros = (
    muro1.calcular_area()
    + muro2.calcular_area()
    + muro3.calcular_area()
)

total_pisos = (
    piso1.calcular_area()
    + piso2.calcular_area()
)


# Mostrar resultados
print("==============================")
print("PRESUPUOBRA")
print("RESUMEN DE CANTIDADES")
print("==============================")

print("Area total de muros:", total_muros, "m2")

print("Area total de pisos:", total_pisos, "m2")

print("==============================")
