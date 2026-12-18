
import json
from contextlib import nullcontext
from app.database import obtener_conexion


def crear_lote_calculo(
    proyecto_id: int,
    version_motor: str,
    total_elementos: int,
    observaciones: str | None = None,
    conexion=None
) -> dict:
    """
    Crea un nuevo lote de cálculo en estado PROCESANDO.

    Retorna los datos del lote creado.
    """

    sql = """
        INSERT INTO construccion.lote_calculo (
            proyecto_id,
            estado,
            version_motor,
            total_elementos,
            total_resultados,
            observaciones
        )
        VALUES (
            %s,
            'PROCESANDO',
            %s,
            %s,
            0,
            %s
        )
        RETURNING
            id,
            proyecto_id,
            estado,
            version_motor,
            fecha_inicio,
            total_elementos,
            total_resultados;
    """

    contexto = (
        obtener_conexion()
        if conexion is None
        else nullcontext(conexion)
    )

    with contexto as conexion_actual:

        with conexion_actual.cursor() as cursor:

            cursor.execute(
                sql,
                (
                    proyecto_id,
                    version_motor,
                    total_elementos,
                    observaciones
                )
            )

            lote = cursor.fetchone()

            return lote


def marcar_lote_error(
    lote_id: int,
    error_detalle: str,
    conexion=None
) -> dict:
    """
    Marca un lote como ERROR y conserva el detalle del fallo.
    Permite utilizar una conexión externa.
    """

    sql = """
        UPDATE construccion.lote_calculo
        SET
            estado = 'ERROR',
            fecha_fin = CURRENT_TIMESTAMP,
            error_detalle = %s,
            observaciones = 'Ejecución fallida. Consultar error_detalle.'
        WHERE id = %s
          AND estado = 'PROCESANDO'
        RETURNING
            id,
            proyecto_id,
            estado,
            fecha_fin,
            error_detalle;
    """

    contexto = (
        obtener_conexion()
        if conexion is None
        else nullcontext(conexion)
    )

    with contexto as conexion_actual:
        with conexion_actual.cursor() as cursor:
            cursor.execute(
                sql,
                (error_detalle[:10000], lote_id)
            )

            lote = cursor.fetchone()

            if lote is None:
                raise ValueError(
                    f"No fue posible marcar el lote {lote_id} "
                    "como ERROR. Puede no existir o no estar PROCESANDO."
                )

            return lote


def validar_resultados_sin_duplicados(resultados):
    """
    Impide repetir la combinación elemento_id + actividad_id
    dentro de un mismo lote.

    Los resultados sin elemento asociado (elemento_id=None)
    se permiten para actividades de alcance general.
    """

    combinaciones = set()

    for resultado in resultados:

        elemento_id = resultado.get("elemento_id")
        actividad_id = resultado.get("actividad_id")

        # Los resultados sin elemento asociado no participan
        # en esta validación.
        if elemento_id is None or actividad_id is None:
            continue

        combinacion = (elemento_id, actividad_id)

        if combinacion in combinaciones:
            raise ValueError(
                "Resultado duplicado: "
                f"elemento_id={elemento_id}, "
                f"actividad_id={actividad_id}."
            )

        combinaciones.add(combinacion)


def guardar_y_finalizar_lote(
    lote_id: int,
    resultados: list[dict],
    conexion=None
) -> dict:
    """
    Guarda todos los resultados y finaliza el lote
    dentro de una única transacción PostgreSQL.
    """

    validar_resultados_sin_duplicados(resultados)

    contexto = (
    obtener_conexion()
    if conexion is None
    else nullcontext(conexion)
)

    with contexto as conexion_actual:

        with conexion_actual.transaction(), conexion_actual.cursor() as cursor:

            # 1. Bloquear y verificar el lote
            cursor.execute(
                """
                SELECT id, proyecto_id, estado
                FROM construccion.lote_calculo
                WHERE id = %s
                FOR UPDATE;
                """,
                (lote_id,)
            )

            lote = cursor.fetchone()

            if lote is None:
                raise ValueError(
                    f"No existe el lote {lote_id}."
                )

            if lote["estado"] != "PROCESANDO":
                raise ValueError(
                    f"El lote {lote_id} no está PROCESANDO."
                )

            proyecto_id = lote["proyecto_id"]

            if not resultados:
                raise ValueError(
                    "No existen resultados para guardar."
                )

            # 2. Preparar INSERT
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
                )
                RETURNING id;
            """

            # 3. Insertar todos los resultados
            for resultado in resultados:

                if resultado["proyecto_id"] != proyecto_id:
                    raise ValueError(
                        "El resultado pertenece a otro proyecto."
                    )

                cursor.execute(
                    sql_insertar,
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

                registro = cursor.fetchone()

                if registro is None:
                    raise RuntimeError(
                        "No fue posible insertar una cantidad."
                    )

            # 4. Calcular contadores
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

            contadores = cursor.fetchone()

            # 5. Finalizar el lote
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

            lote_finalizado = cursor.fetchone()

            if lote_finalizado is None:
                raise RuntimeError(
                    "No fue posible finalizar el lote."
                )

            # El COMMIT automático ocurre al salir correctamente
            # del contexto de conexión.

            return lote_finalizado
