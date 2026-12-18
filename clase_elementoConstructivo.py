
class ElementoConstructivo:

    def __init__(
        self,
        tipo_elemento,
        descripcion,
        largo,
        altura,
        espesor,
        cantidad,
        estado
    ):

        if largo <= 0:
            raise ValueError("El largo debe ser mayor que cero")

        if altura <= 0:
            raise ValueError("La altura debe ser mayor que cero")

        if espesor <= 0:
            raise ValueError("El espesor debe ser mayor que cero")

        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero")



        self.tipo_elemento = tipo_elemento
        self.descripcion = descripcion
        self.largo = largo
        self.altura = altura
        self.espesor = espesor
        self.cantidad = cantidad
        self.estado = estado

    def calcular_area(self):

        return self.largo * self.altura * self.cantidad

    def calcular_volumen(self):

        return (
            self.largo *
            self.altura *
            self.espesor *
            self.cantidad
        )

    def mostrar_informacion(self):

        print("Tipo:", self.tipo_elemento)
        print("Descripcion:", self.descripcion)
        print("Largo:", self.largo)
        print("Altura:", self.altura)
        print("Espesor:", self.espesor)
        print("Cantidad:", self.cantidad)
        print("Estado:", self.estado)

try:

    largo = float(input("Ingrese el largo del muro: "))

    altura = float(input("Ingrese la altura del muro: "))

    muro = ElementoConstructivo(
        "MURO",
        "Muro sala principal",
        largo,
        altura,
        0.12,
        1,
        "NUEVO"
    )

    muro.mostrar_informacion()

    print("Area:", muro.calcular_area())
    print("Volumen:", muro.calcular_volumen())

except ValueError as error:

    print("No se pudo calcular:", error)
