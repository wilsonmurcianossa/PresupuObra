
from statistics import mean, median
from time import perf_counter
from decimal import Decimal

import app.motor.calculador as calculador

from benchmarks.generar_escenarios import (
    generar_todos_los_escenarios
)


REPETICIONES = 5


def crear_cache_actividades():
    """
    Construye actividades sintéticas compatibles
    con las validaciones reales del motor.
    No consulta PostgreSQL.
    """

    actividad_muro = {
        "actividad_id": 1,
        "actividad_codigo": "MAM_MURO_001",
        "regla_id": 1,
        "regla_codigo": "REG_MAM_MURO_001_V1",
        "regla_version": 1,
        "tipo_regla": "MURO",
        "regla_configuracion": {
            "resultado": "AREA_NETA",
            "descontar_vanos": True,
            "incluir_desperdicio": False
        },
        "actividad_unidad_codigo": "M2",
        "actividad_magnitud": "AREA",
        "formula_codigo": None,
        "formula_activa": None,
        "formula_unidad_codigo": None,
        "formula_magnitud": None,
        "formula_parametros": None,
        "formula_expresion": None,
        "formula_id": None,
        "formula_version": None
    }

    actividad_piso = {
        "actividad_id": 2,
        "actividad_codigo": "PIS_AREA_001",
        "regla_id": 2,
        "regla_codigo": "REG_PIS_AREA_001_V1",
        "regla_version": 1,
        "tipo_regla": "FORMULA",
        "regla_configuracion": {
            "resultado": "AREA_GEOMETRICA",
            "incluir_desperdicio": False
        },
        "actividad_unidad_codigo": "M2",
        "actividad_magnitud": "AREA",
        "formula_codigo": "AREA_RECTANGULO",
        "formula_activa": True,
        "formula_unidad_codigo": "M2",
        "formula_magnitud": "AREA",
        "formula_parametros": {
            "parametros": ["LARGO", "ANCHO"]
        },
        "formula_expresion": "LARGO * ANCHO",
        "formula_id": 1,
        "formula_version": 1
    }

    return {
        "MAM_MURO_001": actividad_muro,
        "PIS_AREA_001": actividad_piso
    }


def verificar_resultados(resultados, escenario):
    """
    Comprueba cantidades y número de resultados.
    Utiliza Decimal para evitar comparaciones con float.
    """

    if len(resultados) != escenario["total_elementos"]:
        raise AssertionError(
            "La cantidad de resultados no coincide "
            "con los elementos del escenario."
        )

    resultados_por_id = {
        resultado.elemento_id: resultado
        for resultado in resultados
    }

    area_neta_esperada = Decimal("8.9100")
    area_piso_esperada = Decimal("12.0000")

    for elemento_id in escenario["vanos_por_elemento"]:

        resultado = resultados_por_id[elemento_id]

        if resultado.cantidad_calculada != area_neta_esperada:
            raise AssertionError(
                f"Área neta incorrecta para muro {elemento_id}: "
                f"{resultado.cantidad_calculada}"
            )

    for elemento in escenario["elementos"]:

        resultado = resultados_por_id[elemento.id]

        if elemento.tipo_elemento == "PISO":

            if resultado.cantidad_calculada != area_piso_esperada:
                raise AssertionError(
                    f"Área de piso incorrecta: "
                    f"{resultado.cantidad_calculada}"
                )


def ejecutar_benchmark():

    escenarios = generar_todos_los_escenarios()
    actividades_cache = crear_cache_actividades()

    # Recuperar la función original para restaurarla al terminar.
    consulta_vanos_original = (
        calculador.consultar_vanos_elemento
    )

    resultados_benchmark = []

    try:

        for total, escenario in escenarios.items():

            vanos_por_elemento = (
                escenario["vanos_por_elemento"]
            )

            # Sustituir temporalmente la consulta SQL
            # por una consulta al diccionario local.
            calculador.consultar_vanos_elemento = (
                lambda elemento_id, conexion=None:
                vanos_por_elemento.get(elemento_id, [])
            )

            # Calentamiento: no se incluye en las mediciones.
            calculador.calcular_proyecto_con_actividades(
                escenario["elementos"],
                escenario["actividades_por_elemento"],
                actividades_cache=actividades_cache
            )

            tiempos = []
            ultimo_resultado = None

            for _ in range(REPETICIONES):

                inicio = perf_counter()

                ultimo_resultado = (
                    calculador.calcular_proyecto_con_actividades(
                        escenario["elementos"],
                        escenario["actividades_por_elemento"],
                        actividades_cache=actividades_cache
                    )
                )

                fin = perf_counter()

                tiempos.append(fin - inicio)

            # Verificar que el cálculo sea correcto.
            verificar_resultados(
                ultimo_resultado,
                escenario
            )

            tiempo_promedio = mean(tiempos)
            tiempo_mediano = median(tiempos)

            elementos_por_segundo = (
                total / tiempo_promedio
                if tiempo_promedio > 0
                else 0
            )

            resultados_benchmark.append({
                "elementos": total,
                "promedio": tiempo_promedio,
                "mediana": tiempo_mediano,
                "rendimiento": elementos_por_segundo
            })

    finally:

        # Restaurar siempre la función original.
        calculador.consultar_vanos_elemento = (
            consulta_vanos_original
        )

    print("\nBENCHMARK PRESUPUOBRA - CÁLCULO EN MEMORIA")
    print("=" * 65)
    print(f"Repeticiones por escenario: {REPETICIONES}")

    print(
        f"\n{'Elementos':>12}"
        f"{'Promedio (s)':>16}"
        f"{'Mediana (s)':>16}"
        f"{'Elem./seg.':>16}"
    )

    print("-" * 65)

    for resultado in resultados_benchmark:

        print(
            f"{resultado['elementos']:>12,}"
            f"{resultado['promedio']:>16.6f}"
            f"{resultado['mediana']:>16.6f}"
            f"{resultado['rendimiento']:>16,.2f}"
        )

    print("\nVerificación matemática: CORRECTA")
    print("Consultas a PostgreSQL: NINGUNA")
    print("Benchmark finalizado correctamente.")


if __name__ == "__main__":
    ejecutar_benchmark()
