
import json
import statistics
import time

from pathlib import Path

import psycopg
from psycopg import IsolationLevel
from psycopg.rows import dict_row

from app.config import obtener_configuracion
from app.motor.procesador_lotes import procesar_lote_calculo


BASE_DATOS_ESPERADA = "presupuobra_test"

RUTA_MANIFIESTO = (
    Path(__file__).resolve().parent
    / "resultados"
    / "escenarios_postgresql.json"
)

RUTA_RESULTADOS = (
    Path(__file__).resolve().parent
    / "resultados"
    / "benchmark_postgresql.json"
)


def cargar_manifiesto():
    if not RUTA_MANIFIESTO.exists():
        raise FileNotFoundError(
            f"No existe el manifiesto: {RUTA_MANIFIESTO}"
        )

    with RUTA_MANIFIESTO.open(
        "r",
        encoding="utf-8"
    ) as archivo:
        manifiesto = json.load(archivo)

    if manifiesto.get("base_datos") != BASE_DATOS_ESPERADA:
        raise RuntimeError(
            "El manifiesto no corresponde a presupuobra_test."
        )

    return manifiesto


def procesar_escenario(cantidad, escenario):
    config = obtener_configuracion()

    # Sobrescribir expresamente la base de datos.
    config["dbname"] = BASE_DATOS_ESPERADA

    proyecto_id = escenario["proyecto_id"]

    # JSON almacena las claves de diccionario como cadenas.
    # El motor requiere identificadores enteros.
    actividades = {
        int(elemento_id): codigo
        for elemento_id, codigo
        in escenario["actividades_por_elemento"].items()
    }

    if len(actividades) != cantidad:
        raise RuntimeError(
            f"Asignaciones incorrectas en escenario {cantidad}: "
            f"{len(actividades)}"
        )

    inicio = time.perf_counter()

    with psycopg.connect(
        **config,
        row_factory=dict_row,
        connect_timeout=10
    ) as conexion:

        # Verificación de seguridad antes de procesar.
        conexion.isolation_level = IsolationLevel.REPEATABLE_READ

        with conexion.cursor() as cursor:
            cursor.execute(
                "SELECT current_database() AS base"
            )

            base = cursor.fetchone()["base"]

        if base != BASE_DATOS_ESPERADA:
            raise RuntimeError(
                f"Conexión a base incorrecta: {base}"
            )

        # El procesador recibirá la conexión externa.
        # No utilizará la conexión predeterminada de .env.
        with conexion.transaction():

            resultado = procesar_lote_calculo(
                proyecto_id=proyecto_id,
                actividades_por_elemento=actividades,
                version_motor="BENCHMARK-0.1.0",
                conexion=conexion
            )

    # El tiempo incluye el procesamiento y el COMMIT.
    duracion = time.perf_counter() - inicio

    total_resultados = resultado[
        "total_resultados_calculados"
    ]

    lote = resultado["lote"]

    if total_resultados != cantidad:
        raise RuntimeError(
            f"Resultados inesperados para escenario {cantidad}: "
            f"{total_resultados}"
        )

    return {
        "elementos": cantidad,
        "proyecto_id": proyecto_id,
        "lote_id": lote["id"],
        "estado_lote": lote["estado"],
        "resultados": total_resultados,
        "tiempo_segundos": round(duracion, 6),
        "elementos_por_segundo": round(
            cantidad / duracion,
            2
        )
    }


def main():
    manifiesto = cargar_manifiesto()

    print("\nBENCHMARK PRESUPUOBRA - POSTGRESQL")
    print("==================================")
    print(f"Base de datos: {BASE_DATOS_ESPERADA}")
    print("Procesamiento: motor real + PostgreSQL")
    print("Conexión: explícita y REPEATABLE READ")
    print("Repeticiones: 1 por escenario")
    print("\nIniciando mediciones...\n")

    resultados = []

    for cantidad_texto, escenario in manifiesto[
        "escenarios"
    ].items():

        cantidad = int(cantidad_texto)

        print(
            f"Procesando escenario de {cantidad:,} elementos..."
        )

        medicion = procesar_escenario(
            cantidad,
            escenario
        )

        resultados.append(medicion)

        print(f"  Proyecto: {medicion['proyecto_id']}")
        print(f"  Lote: {medicion['lote_id']}")
        print(f"  Estado: {medicion['estado_lote']}")
        print(f"  Resultados: {medicion['resultados']}")
        print(
            f"  Tiempo: {medicion['tiempo_segundos']:.6f} segundos"
        )
        print(
            f"  Rendimiento: "
            f"{medicion['elementos_por_segundo']:,.2f} elementos/s"
        )
        print()

    salida = {
        "base_datos": BASE_DATOS_ESPERADA,
        "tipo_benchmark": "motor_real_postgresql",
        "repeticiones": 1,
        "resultados": resultados
    }

    RUTA_RESULTADOS.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with RUTA_RESULTADOS.open(
        "w",
        encoding="utf-8"
    ) as archivo:
        json.dump(
            salida,
            archivo,
            ensure_ascii=False,
            indent=2
        )

    print("==================================")
    print("BENCHMARK FINALIZADO")
    print("==================================")
    print(f"Resultados guardados en: {RUTA_RESULTADOS}")


if __name__ == "__main__":
    main()
