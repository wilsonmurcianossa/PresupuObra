try:

    largo = float(input("Ingrese el largo del muro: "))

    altura = float(input("Ingrese la altura del muro: "))

    muro = Muro(largo, altura, 0.12, 1)

    print("Area del muro:", muro.calcular_area())

except ValueError as error:

    print("No se pudo calcular:", error)