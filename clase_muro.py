
class Muro:

    def __init__(self, largo, altura, espesor):

        self.largo = largo
        self.altura = altura
        self.espesor = espesor

    def calcular_area(self):

        area = self.largo * self.altura

        return area

    def calcular_volumen(self):

        volumen = (
            self.largo *
            self.altura *
            self.espesor
        )

        return volumen


# Crear un objeto muro

muro1 = Muro(5.0, 2.5, 0.12)

print("Area:", muro1.calcular_area())

print("Volumen:", muro1.calcular_volumen())
