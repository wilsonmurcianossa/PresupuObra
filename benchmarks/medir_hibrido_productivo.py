
import time
from decimal import Decimal

from app.database import obtener_conexion
from app.repositorios.lotes_calculo import (
    crear_lote_calculo,
    guardar_y_finalizar_lote,
)

import os
from app.config import obtener_configuracion

import psycopg
from psycopg.rows import dict_row

TAMANO_LOTE = [10, 100, 1000, 10000]
RONDAS = 3
PROYECTO_ID = 2


class RevertirBenchmark(Exception):
    """Fuerza el rollback de cada medición."""


def obtener_ids_validos(conexion):
    with conexion.cursor() as cursor:
        cursor.execute(
            """
            SELECT id
            FROM catalogos.actividad
            WHERE activo = TRUE
            ORDER BY id
            LIMIT 1;
            """
        )
        actividad = cursor.fetchone()

        cursor.execute(
            """
            SELECT id
            FROM catalogos.unidad_medida
            WHERE activo = TRUE
            ORDER BY id
            LIMIT 1;
            """
        )
        unidad = cursor.fetchone()

        cursor.execute(
            """
            SELECT id
            FROM proyectos.proyecto
            WHERE id = %s;
            """,
            (PROYECTO_ID,),
        )
        proyecto = cursor.fetchone()

        with conexion.cursor() as cursor:
            cursor.execute("SELECT current_database();")
            base_datos = cursor.fetchone()

            cursor.execute(
                "SELECT COUNT(*) AS total FROM catalogos.actividad;"
            )
            total_actividades = cursor.fetchone()["total"]

            cursor.execute(
                "SELECT COUNT(*) AS total FROM catalogos.unidad_medida;"
            )
            total_unidades = cursor.fetchone()["total"]

            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM proyectos.proyecto
                WHERE id = %s;
                """,
                (PROYECTO_ID,),
            )
            total_proyectos = cursor.fetchone()["total"]

        print("\nDIAGNÓSTICO DE REGISTROS")
        print("Base de datos:", base_datos["current_database"])
        print("Actividad encontrada:", actividad)
        print("Unidad encontrada:", unidad)
        print("Proyecto encontrado:", proyecto)
        print("Total actividades:", total_actividades)
        print("Total unidades:", total_unidades)
        print("Total proyecto ID 3:", total_proyectos)

        if not actividad or not unidad or not proyecto:
            raise RuntimeError(
                "Faltan registros base. Revisar diagnóstico anterior."
            )

    return actividad["id"], unidad["id"]


def construir_resultados(total, proyecto_id, actividad_id, unidad_id):
    resultados = []

    for numero in range(total):
        resultados.append({
            "proyecto_id": proyecto_id,
            "elemento_id": None,
            "actividad_id": actividad_id,
            "formula_id": None,
            "descripcion": f"Benchmark híbrido {numero + 1}",
            "cantidad_calculada": Decimal("10.50"),
            "cantidad_ajustada": None,
            "cantidad_final": Decimal("10.50"),
            "unidad_medida_id": unidad_id,
            "parametros_calculo": {
                "numero": numero + 1,
                "origen": "BENCHMARK_HIBRIDO",
            },
            "observaciones": None,
        })

    return resultados


def medir(conexion, total, actividad_id, unidad_id, ronda):
    resultados = construir_resultados(
        total,
        PROYECTO_ID,
        actividad_id,
        unidad_id,
    )

    inicio = time.perf_counter()

    try:
        with conexion.transaction():
            lote = crear_lote_calculo(
                proyecto_id=PROYECTO_ID,
                version_motor=f"BENCH-HIBRIDO-{total}-{ronda}",
                total_elementos=0,
                observaciones="Benchmark productivo con rollback",
                conexion=conexion,
            )

            lote_finalizado = guardar_y_finalizar_lote(
                lote_id=lote["id"],
                resultados=resultados,
                conexion=conexion,
            )

            if lote_finalizado["total_resultados"] != total:
                raise RuntimeError("Cantidad de resultados incorrecta.")

            tiempo = time.perf_counter() - inicio

            # No conservar el lote ni sus cantidades.
            raise RevertirBenchmark()

    except RevertirBenchmark:
        pass

    return tiempo

def main():
    # Configuración independiente para la base de pruebas.
    os.environ["DB_NAME"] = "presupuobra_test"

    configuracion = obtener_configuracion()

    conexion = psycopg.connect(
        **configuracion,
        row_factory=dict_row,
        connect_timeout=10
    )

    try:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT current_database() AS nombre;")
            base_actual = cursor.fetchone()["nombre"]

        # Protección absoluta: impedir ejecución en otra base.
        if base_actual != "presupuobra_test":
            raise RuntimeError(
                f"Base incorrecta: {base_actual}. "
                "Se esperaba presupuobra_test."
            )

        actividad_id, unidad_id = obtener_ids_validos(conexion)

        print("\nBENCHMARK HÍBRIDO PRODUCTIVO")
        print("Base de datos:", base_actual)
        print("Proyecto:", PROYECTO_ID)
        print("Umbral COPY:", 1000)
        print("Cada medición termina con ROLLBACK.\n")

        for total in TAMANO_LOTE:
            tiempos = []

            for ronda in range(1, RONDAS + 1):
                tiempo = medir(
                    conexion,
                    total,
                    actividad_id,
                    unidad_id,
                    ronda,
                )

                tiempos.append(tiempo)

                print(
                    f"Elementos: {total:>5} | "
                    f"Ronda: {ronda} | "
                    f"Tiempo: {tiempo:.4f} segundos"
                )

            tiempos_ordenados = sorted(tiempos)
            mediana = tiempos_ordenados[len(tiempos_ordenados) // 2]

            rendimiento = total / mediana

            print(
                f"MEDIANA {total:>5}: {mediana:.4f} segundos | "
                f"{rendimiento:,.2f} resultados/segundo\n"
            )

    finally:
        conexion.rollback()
        conexion.close()

if __name__ == "__main__":
    main()
