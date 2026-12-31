from app.excepciones import ErrorValidacion

def validar_elemento(elemento):
    errores = []

    if elemento.id is None:
        errores.append("El elemento no tiene identificador.")

    if not elemento.tipo_elemento:
        errores.append("No se ha definido el tipo de elemento.")

    if elemento.estado_elemento not in {
        "EXISTENTE",
        "CONSERVAR",
        "DEMOLER",
        "NUEVO",
        "MODIFICAR"
    }:
        errores.append("El estado del elemento no es válido.")

    if elemento.cantidad is None or elemento.cantidad <= 0:
        errores.append("La cantidad debe ser mayor que cero.")

    if errores:
        raise ErrorValidacion(" ".join(errores))
