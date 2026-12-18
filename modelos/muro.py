
from modelos.elemento import ElementoConstructivo


class Muro(ElementoConstructivo):

    def __init__(
        self,
        descripcion,
        cantidad,
        estado,
        largo,
        altura
    ):

        super().__init__(descripcion, cantidad, estado)

        self.largo = largo
        self.altura = altura

    def calcular_area(self):

        return self.largo * self.altura * self.cantidad
