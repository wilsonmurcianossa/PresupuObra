
from modelos.elemento import ElementoConstructivo


class Piso(ElementoConstructivo):

    def __init__(
        self,
        descripcion,
        cantidad,
        estado,
        largo,
        ancho
    ):

        super().__init__(descripcion, cantidad, estado)

        self.largo = largo
        self.ancho = ancho

    def calcular_area(self):

        return self.largo * self.ancho * self.cantidad
