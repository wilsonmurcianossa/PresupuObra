
import json
import time

from pathlib import Path

import psycopg
from psycopg import IsolationLevel
from psycopg.rows import dict_row

from app.config import obtener_configuracion

import app.motor.procesador_lotes as procesador
import app.motor.calculador as calculador

from benchmarks.medir_persistencia_detallada import (
    guardar_y_finalizar_lote_medicion
)

BASE_DATOS = "presupuobra_test"

RUTA_MANIFIESTO = (
    Path(__file__).resolve().parent
    / "resultados"
    / "escenarios_postgresql.json"
)


class RollbackBenchmark(Exception):
    """Provoca rollback deliberado de los datos del diagnóstico."""


def cargar_manifiesto():
    with RUTA_MANIFIESTO.open(
        "r",
        encoding="utf-8"
    ) as archivo:
        return json.load(archivo)


def crear_metricas():
    nombres = [
        "consultar_elementos",
        "consultar_actividad",
        "consultar_vanos",
        "consultar_vanos_masivo",
        "crear_lote",
        "calcular_proyecto",
        "guardar_finalizar_lote",
        "validar_duplicados",
        "bloquear_verificar_lote",
        "preparar_parametros_json",
        "executemany_insercion",
        "copy_insercion",
        "consulta_contadores",
        "actualizar_finalizar_lote",
        "validar_asignaciones",
        "validar_entrada",
        "validar_actividades",
        "validar_resultados",
    ]

    return {
        nombre: {
            "llamadas": 0,
            "tiempo_segundos": 0.0,
            "elementos_con_vanos": 0,
            "vanos_recuperados": 0
        }
        for nombre in nombres
    }


def instrumentar(modulo, nombre_funcion, clave, metricas, restauraciones):

    original = getattr(modulo, nombre_funcion)

    def wrapper(*args, **kwargs):

        inicio = time.perf_counter()

        metricas[clave]["llamadas"] += 1

        try:
            resultado = original(*args, **kwargs)

            if clave == "consultar_vanos_masivo":

                metricas[clave]["elementos_con_vanos"] += len(
                    resultado
                )

                metricas[clave]["vanos_recuperados"] += sum(
                    len(vanos)
                    for vanos in resultado.values()
                )

            return resultado

        finally:
            duracion = time.perf_counter() - inicio

            metricas[clave]["tiempo_segundos"] += duracion

    setattr(modulo, nombre_funcion, wrapper)

    restauraciones.append(
        (modulo, nombre_funcion, original)
    )

def instalar_instrumentacion(metricas):

    restauraciones = []

    funciones_procesador = [
        ("consultar_elementos_proyecto", "consultar_elementos"),
        ("consultar_actividad_activa", "consultar_actividad"),
        ("crear_lote_calculo", "crear_lote"),
        ("calcular_proyecto_con_actividades", "calcular_proyecto"),
        ("validar_asignaciones_actividades", "validar_asignaciones"),
        ("validar_entrada_presupuesto", "validar_entrada"),
        ("validar_actividades_presupuesto", "validar_actividades"),
        ("validar_resultados_presupuesto", "validar_resultados"),
    ]

    for nombre, clave in funciones_procesador:
        instrumentar(
            procesador,
            nombre,
            clave,
            metricas,
            restauraciones
        )

    instrumentar(
        calculador,
        "consultar_vanos_elemento",
        "consultar_vanos",
        metricas,
        restauraciones
    )

    instrumentar(
        procesador,
        "consultar_vanos_elementos",
        "consultar_vanos_masivo",
        metricas,
        restauraciones
    )

    return restauraciones


def restaurar_instrumentacion(restauraciones):

    for modulo, nombre, original in reversed(restauraciones):
        setattr(modulo, nombre, original)


def ejecutar_diagnostico(cantidad, escenario, metodo="executemany"):

    config = obtener_configuracion()
    config["dbname"] = BASE_DATOS

    actividades = {
        int(elemento_id): codigo
        for elemento_id, codigo
        in escenario["actividades_por_elemento"].items()
    }

    metricas = crear_metricas()
    restauraciones = instalar_instrumentacion(metricas)

    original_guardar = procesador.guardar_y_finalizar_lote

    def guardar_con_metodo(*args, **kwargs):
        inicio = time.perf_counter()

        metricas["guardar_finalizar_lote"]["llamadas"] += 1

        try:
            lote, fases = guardar_y_finalizar_lote_medicion(
                *args,
                metodo=metodo,
                **kwargs
            )

            for nombre, duracion in fases.items():
                metricas[nombre]["llamadas"] += 1
                metricas[nombre]["tiempo_segundos"] += duracion

            return lote

        finally:
            metricas["guardar_finalizar_lote"][
                "tiempo_segundos"
            ] += time.perf_counter() - inicio

    procesador.guardar_y_finalizar_lote = guardar_con_metodo

    proyecto_id = escenario["proyecto_id"]

    inicio_total = time.perf_counter()

    try:

        with psycopg.connect(
            **config,
            row_factory=dict_row,
            connect_timeout=10
        ) as conexion:

            conexion.isolation_level = IsolationLevel.REPEATABLE_READ

            with conexion.cursor() as cursor:
                cursor.execute(
                    "SELECT current_database() AS base"
                )

                base = cursor.fetchone()["base"]

            if base != BASE_DATOS:
                raise RuntimeError(
                    f"Base incorrecta: {base}"
                )

            try:

                # Se ejecuta el procesador real.
                # El rollback evita conservar otro lote
                # o duplicar cantidades en PostgreSQL.
                with conexion.transaction():

                    resultado = procesador.procesar_lote_calculo(
                        proyecto_id=proyecto_id,
                        actividades_por_elemento=actividades,
                        version_motor="DIAGNOSTICO-SQL",
                        conexion=conexion
                    )

                    raise RollbackBenchmark()

            except RollbackBenchmark:
                pass

        tiempo_total = time.perf_counter() - inicio_total

    finally:
        procesador.guardar_y_finalizar_lote = original_guardar
        restaurar_instrumentacion(restauraciones)

    return {
        "elementos": cantidad,
        "proyecto_id": proyecto_id,
        "tiempo_total_segundos": round(tiempo_total, 6),
        "metricas": {
            nombre: {
                "llamadas": dato["llamadas"],
                "tiempo_segundos": round(
                    dato["tiempo_segundos"],
                    6
                ),
                "elementos_con_vanos": dato["elementos_con_vanos"],
                "vanos_recuperados": dato["vanos_recuperados"]
            }
            for nombre, dato in metricas.items()
        },
        "resultado_calculado": (
            resultado["total_resultados_calculados"]
        )
    }


def ejecutar_comparacion():
    manifiesto = cargar_manifiesto()

    resultados = []

    ordenes = [
        ("copy", "executemany"),
        ("executemany", "copy"),
        ("copy", "executemany"),
    ]

    for numero_ronda, metodos in enumerate(ordenes, start=1):

        print("\n" + "=" * 70)
        print(f"RONDA {numero_ronda}")
        print("=" * 70)

        for metodo in metodos:

            print(f"\nMÉTODO: {metodo.upper()}")

            for cantidad_texto, escenario in manifiesto[
                "escenarios"
            ].items():

                cantidad = int(cantidad_texto)

                resultado = ejecutar_diagnostico(
                    cantidad,
                    escenario,
                    metodo
                )

                resultado["metodo"] = metodo
                resultado["ronda"] = numero_ronda

                resultados.append(resultado)

                metricas = resultado["metricas"]

                clave = (
                    "executemany_insercion"
                    if metodo == "executemany"
                    else "copy_insercion"
                )

                tiempo_insercion = metricas[clave][
                    "tiempo_segundos"
                ]

                print(
                    f"{cantidad:>6,} elementos | "
                    f"Total: "
                    f"{resultado['tiempo_total_segundos']:.4f} s | "
                    f"Inserción: "
                    f"{tiempo_insercion:.4f} s"
                )

    ruta = (
        Path(__file__).resolve().parent
        / "resultados"
        / "comparacion_insercion_3_rondas.json"
    )

    with ruta.open("w", encoding="utf-8") as archivo:
        json.dump(
            {
                "base_datos": BASE_DATOS,
                "modo": "rollback",
                "rondas": 3,
                "resultados": resultados
            },
            archivo,
            ensure_ascii=False,
            indent=2
        )

    print("\n" + "=" * 70)
    print("COMPARACIÓN DE TRES RONDAS FINALIZADA")
    print("=" * 70)
    print("Pruebas ejecutadas:", len(resultados))
    print("Archivo generado:", ruta)


def main():

    manifiesto = cargar_manifiesto()

    print("\nDIAGNOSTICO DE RENDIMIENTO SQL")
    print("==============================")
    print(f"Base de datos: {BASE_DATOS}")
    print("Modo: transacciones con rollback")
    print("Persistencia permanente: NO")
    print("\nIniciando mediciones...\n")

    resultados = []

    for cantidad_texto, escenario in manifiesto[
        "escenarios"
    ].items():

        cantidad = int(cantidad_texto)

        print(f"Escenario: {cantidad:,} elementos")

        resultado = ejecutar_diagnostico(
            cantidad,
            escenario
        )

        resultados.append(resultado)

        print(
            f"Tiempo total: "
            f"{resultado['tiempo_total_segundos']:.6f} segundos"
        )

        print(
            f"Resultados calculados: "
            f"{resultado['resultado_calculado']}"
        )

        print("\nOperaciones:")

        for nombre, dato in resultado["metricas"].items():

            print(
                f"  {nombre:28} "
                f"Llamadas: {dato['llamadas']:>6} "
                f"Tiempo: {dato['tiempo_segundos']:.6f} s"
            )

        print()

    salida = {
        "base_datos": BASE_DATOS,
        "modo": "diagnostico_con_rollback",
        "resultados": resultados
    }

    ruta_salida = (
        Path(__file__).resolve().parent
        / "resultados"
        / "diagnostico_rendimiento_sql.json"
    )

    with ruta_salida.open(
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            salida,
            archivo,
            ensure_ascii=False,
            indent=2
        )

    print("==============================")
    print("DIAGNOSTICO FINALIZADO")
    print("==============================")
    print("Los cambios de cada escenario fueron revertidos.")
    print(f"Archivo generado: {ruta_salida}")


if __name__ == "__main__":
    ejecutar_comparacion()
