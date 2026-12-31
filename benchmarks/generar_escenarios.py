
from decimal import Decimal

from app.modelos.elemento import ElementoConstructivo
from app.motor.validador import validar_elemento


TAMANOS_ESCENARIO = (10, 100, 1000, 10000)


def generar_vanos(elemento_id):
    """
    Genera dos vanos de prueba para un muro:
    una puerta y una ventana.
    """

    return [
        {
            "id": elemento_id * 10 + 1,
            "elemento_id": elemento_id,
            "codigo": "PUE-001",
            "tipo_vano": "PUERTA",
            "ancho_m": Decimal("0.90"),
            "altura_m": Decimal("2.10"),
            "cantidad": Decimal("1")
        },
        {
            "id": elemento_id * 10 + 2,
            "elemento_id": elemento_id,
            "codigo": "VEN-001",
            "tipo_vano": "VENTANA",
            "ancho_m": Decimal("1.20"),
            "altura_m": Decimal("1.00"),
            "cantidad": Decimal("1")
        }
    ]


def generar_escenario(total_elementos, id_inicial=1):
    """
    Genera un escenario reproducible de muros y pisos.

    Distribución:
    - 50 % muros.
    - 50 % pisos.
    - La mitad de los muros tiene vanos.

    No consulta ni modifica PostgreSQL.
    """

    if total_elementos <= 0:
        raise ValueError("El total de elementos debe ser positivo.")

    if total_elementos % 2 != 0:
        raise ValueError(
            "El total debe ser par para mantener "
            "la distribución 50 % muros y 50 % pisos."
        )

    elementos = []
    actividades_por_elemento = {}
    vanos_por_elemento = {}

    for posicion in range(total_elementos):

        elemento_id = id_inicial + posicion

        if posicion % 2 == 0:

            # Elemento de tipo muro.
            elemento = ElementoConstructivo(
                id=elemento_id,
                tipo_elemento="MURO",
                largo_m=Decimal("5.00"),
                ancho_m=None,
                altura_m=Decimal("2.40"),
                espesor_m=Decimal("0.12"),
                cantidad=Decimal("1"),
                estado_elemento="NUEVO",
                snapshot={
                    "origen": "BENCHMARK",
                    "tipo": "MURO"
                }
            )

            actividades_por_elemento[elemento_id] = (
                "MAM_MURO_001"
            )

            # La mitad de los muros tiene vanos.
            numero_muro = posicion // 2

            if numero_muro % 2 == 0:
                vanos_por_elemento[elemento_id] = (
                    generar_vanos(elemento_id)
                )

        else:

            # Elemento de tipo piso.
            elemento = ElementoConstructivo(
                id=elemento_id,
                tipo_elemento="PISO",
                largo_m=Decimal("4.00"),
                ancho_m=Decimal("3.00"),
                altura_m=None,
                espesor_m=Decimal("0.10"),
                cantidad=Decimal("1"),
                estado_elemento="NUEVO",
                snapshot={
                    "origen": "BENCHMARK",
                    "tipo": "PISO"
                }
            )

            actividades_por_elemento[elemento_id] = (
                "PIS_AREA_001"
            )

        validar_elemento(elemento)
        elementos.append(elemento)

    return {
        "total_elementos": total_elementos,
        "elementos": elementos,
        "actividades_por_elemento": actividades_por_elemento,
        "vanos_por_elemento": vanos_por_elemento
    }


def generar_todos_los_escenarios():
    """
    Genera los cuatro tamaños definidos para el benchmark.
    """

    escenarios = {}

    for total in TAMANOS_ESCENARIO:
        escenarios[total] = generar_escenario(total)

    return escenarios


if __name__ == "__main__":

    escenarios = generar_todos_los_escenarios()

    print("\nGENERACIÓN DE ESCENARIOS BENCHMARK")
    print("----------------------------------")

    for total, escenario in escenarios.items():

        elementos = escenario["elementos"]

        muros = sum(
            1 for elemento in elementos
            if elemento.tipo_elemento == "MURO"
        )

        pisos = sum(
            1 for elemento in elementos
            if elemento.tipo_elemento == "PISO"
        )

        muros_con_vanos = len(
            escenario["vanos_por_elemento"]
        )

        print(f"\nEscenario: {total:,} elementos")
        print(f"Muros: {muros:,}")
        print(f"Pisos: {pisos:,}")
        print(f"Muros con vanos: {muros_con_vanos:,}")
        print(
            "Asignaciones de actividades:",
            len(escenario["actividades_por_elemento"])
        )

    print("\nGeneración finalizada correctamente.")
