
class ElementoConstructivo:

    def __init__(self, descripcion, cantidad, estado):

        self.descripcion = descripcion
        self.cantidad = cantidad
        self.estado = estado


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


muro = Muro("Muro sala", 1, "NUEVO", 5, 2.5)

piso = Piso("Piso sala", 1, "NUEVO", 5, 4)

print("Area muro:", muro.calcular_area())

print("Area piso:", piso.calcular_area())
