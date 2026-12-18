
from app.repositorios.elementos import consultar_elementos_proyecto
from app.repositorios.vanos import consultar_vanos_elemento
from app.reglas.muros import calcular_area_neta_muro


if __name__ == "__main__":

    proyecto_id = 1
    elemento_id = 1

    # Consultar elementos del proyecto.
    elementos = consultar_elementos_proyecto(proyecto_id)

    # Encontrar el muro de prueba.
    elemento = next(
        (
            e for e in elementos
            if e.id == elemento_id
        ),
        None
    )

    if elemento is None:
        raise ValueError(
            f"No se encontró el elemento {elemento_id}."
        )

    # Consultar puertas y ventanas.
    vanos = consultar_vanos_elemento(elemento_id)

    # Ejecutar la regla especial.
    resultado = calcular_area_neta_muro(
        elemento,
        vanos
    )

    print("\n==============================================")
    print("PRESUPUOBRA - REGLA ESPECIAL DE MUROS")
    print("==============================================")

    print("Elemento:", elemento.id)
    print("Tipo:", elemento.tipo_elemento)

    print("\nDIMENSIONES DEL MURO")
    print("Largo:", elemento.largo_m, "m")
    print("Altura:", elemento.altura_m, "m")
    print("Cantidad:", elemento.cantidad)

    print("\nDETALLE DE VANOS")

    for vano in resultado["detalle_vanos"]:
        print(
            vano["codigo"],
            vano["tipo"],
            "Área:",
            vano["area_total_m2"],
            "m2"
        )

    print("\nRESULTADOS")
    print("----------------------------------------------")
    print("Área bruta:", resultado["area_bruta"], "m2")
    print("Área vanos:", resultado["area_vanos"], "m2")
    print("Área neta:", resultado["area_neta"], "m2")
    print("----------------------------------------------")
