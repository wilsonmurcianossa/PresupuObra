
import json
import time
from contextlib import nullcontext

import psycopg
from psycopg import IsolationLevel
from psycopg.rows import dict_row

from app.config import obtener_configuracion
import app.repositorios.lotes_calculo as repositorio


BASE_DATOS = "presupuobra_test"


class RollbackBenchmark(Exception):
    pass


def medir(nombre, funcion, metricas):
    inicio = time.perf_counter()

    try:
        return funcion()
    finally:
        metricas[nombre] = (
            metricas.get(nombre, 0.0)
            + time.perf_counter() - inicio
        )


def guardar_y_finalizar_lote_medicion(
    lote_id,
    resultados,
    conexion=None,
    metodo="executemany"
):
    metricas = {}

    medir(
        "validar_duplicados",
        lambda: repositorio.validar_resultados_sin_duplicados(
            resultados
        ),
        metricas
    )

    contexto = (
        repositorio.obtener_conexion()
        if conexion is None
        else nullcontext(conexion)
    )

    with contexto as conexion_actual:

        with conexion_actual.transaction(), conexion_actual.cursor() as cursor:

            def bloquear_lote():
                cursor.execute(
                    """
                    SELECT id, proyecto_id, estado
                    FROM construccion.lote_calculo
                    WHERE id = %s
                    FOR UPDATE;
                    """,
                    (lote_id,)
                )
                return cursor.fetchone()

            lote = medir(
                "bloquear_verificar_lote",
                bloquear_lote,
                metricas
            )

            if lote is None:
                raise ValueError(f"No existe el lote {lote_id}")

            if lote["estado"] != "PROCESANDO":
                raise ValueError("El lote no está PROCESANDO")

            proyecto_id = lote["proyecto_id"]

            if not resultados:
                raise ValueError("No existen resultados")

            def preparar_parametros():
                parametros = []

                for resultado in resultados:
                    if resultado["proyecto_id"] != proyecto_id:
                        raise ValueError(
                            "Resultado de otro proyecto"
                        )

                    parametros.append(
                        (
                            proyecto_id,
                            lote_id,
                            resultado["actividad_id"],
                            resultado["elemento_id"],
                            resultado.get("formula_id"),
                            resultado["descripcion"],
                            resultado["cantidad_calculada"],
                            resultado.get("cantidad_ajustada"),
                            resultado["cantidad_final"],
                            resultado["unidad_medida_id"],
                            json.dumps(
                                resultado["parametros_calculo"]
                            ),
                            resultado.get("observaciones")
                        )
                    )

                return parametros

            parametros_lote = medir(
                "preparar_parametros_json",
                preparar_parametros,
                metricas
            )

            sql_insertar = """
                INSERT INTO construccion.cantidad_obra (
                    proyecto_id,
                    lote_calculo_id,
                    actividad_id,
                    elemento_id,
                    formula_id,
                    descripcion,
                    cantidad_calculada,
                    cantidad_ajustada,
                    cantidad_final,
                    unidad_medida_id,
                    parametros_calculo,
                    observaciones
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s::JSONB, %s
                );
            """

            if metodo == "executemany":

                medir(
                    "executemany_insercion",
                    lambda: cursor.executemany(
                        sql_insertar,
                        parametros_lote
                    ),
                    metricas
                )

            elif metodo == "copy":

                sql_copy = """
                    COPY construccion.cantidad_obra (
                        proyecto_id,
                        lote_calculo_id,
                        actividad_id,
                        elemento_id,
                        formula_id,
                        descripcion,
                        cantidad_calculada,
                        cantidad_ajustada,
                        cantidad_final,
                        unidad_medida_id,
                        parametros_calculo,
                        observaciones
                    )
                    FROM STDIN
                """

                def insertar_copy():
                    with cursor.copy(sql_copy) as copia:
                        for fila in parametros_lote:
                            copia.write_row(fila)

                medir(
                    "copy_insercion",
                    insertar_copy,
                    metricas
                )

            else:
                raise ValueError(
                    f"Método de inserción no soportado: {metodo}"
                )

            def consultar_contadores():
                cursor.execute(
                    """
                    SELECT
                        COUNT(DISTINCT elemento_id) AS total_elementos,
                        COUNT(*) AS total_resultados
                    FROM construccion.cantidad_obra
                    WHERE lote_calculo_id = %s;
                    """,
                    (lote_id,)
                )
                return cursor.fetchone()

            contadores = medir(
                "consulta_contadores",
                consultar_contadores,
                metricas
            )

            def finalizar():
                cursor.execute(
                    """
                    UPDATE construccion.lote_calculo
                    SET
                        total_elementos = %s,
                        total_resultados = %s,
                        estado = 'FINALIZADO',
                        fecha_fin = CURRENT_TIMESTAMP
                    WHERE id = %s
                      AND estado = 'PROCESANDO'
                    RETURNING
                        id,
                        proyecto_id,
                        estado,
                        version_motor,
                        fecha_inicio,
                        fecha_fin,
                        total_elementos,
                        total_resultados;
                    """,
                    (
                        contadores["total_elementos"],
                        contadores["total_resultados"],
                        lote_id
                    )
                )

                return cursor.fetchone()

            lote_finalizado = medir(
                "actualizar_finalizar_lote",
                finalizar,
                metricas
            )

            if lote_finalizado is None:
                raise RuntimeError("No fue posible finalizar el lote")

            return lote_finalizado, metricas


def main():
    config = obtener_configuracion()
    config["dbname"] = BASE_DATOS

    print("\nMEDICION DETALLADA DE PERSISTENCIA")
    print("Base de datos:", BASE_DATOS)
    print("Modo: rollback")
    print("Persistencia permanente: NO")

    # Se necesita una conexión de prueba para comprobar
    # que la base de datos sea la correcta.
    with psycopg.connect(
        **config,
        row_factory=dict_row
    ) as conexion:

        conexion.isolation_level = IsolationLevel.REPEATABLE_READ

        with conexion.cursor() as cursor:
            cursor.execute("SELECT current_database() AS base")
            base = cursor.fetchone()["base"]

        if base != BASE_DATOS:
            raise RuntimeError("Base de datos incorrecta")

        # Esta versión se ejecuta después de integrar
        # el escenario de prueba existente. La función
        # se invoca desde el procesador en el siguiente paso.
        print("Conexión verificada correctamente.")

    print(
        "\nInstrumentación preparada. "
        "Todavía no se ejecutó ninguna inserción."
    )


if __name__ == "__main__":
    main()
