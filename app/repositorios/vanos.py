
from contextlib import nullcontext

from app.database import obtener_conexion


def consultar_vanos_elemento(
    elemento_id: int,
    conexion=None
):
    """
    Consulta los vanos activos asociados a un elemento.

    Acepta una conexión externa opcional para participar
    en la misma transacción del procesamiento del lote.
    """

    sql = """
        SELECT
            id,
            elemento_id,
            codigo,
            tipo_vano,
            ancho_m,
            altura_m,
            cantidad,
            activo,
            observaciones,
            fecha_creacion
        FROM construccion.vano
        WHERE elemento_id = %s
          AND activo = TRUE
        ORDER BY id
    """

    contexto = (
        obtener_conexion()
        if conexion is None
        else nullcontext(conexion)
    )

    with contexto as conexion_actual:
        with conexion_actual.cursor() as cursor:
            cursor.execute(sql, (elemento_id,))
            vanos = cursor.fetchall()

    return vanos

def consultar_vanos_elementos(
    elementos_ids: list[int],
    conexion=None
):
    """
    Consulta masivamente los vanos activos
    asociados a varios elementos.

    Retorna un diccionario agrupado por elemento_id.
    """

    if not elementos_ids:
        return {}

    sql = """
        SELECT
            id,
            elemento_id,
            codigo,
            tipo_vano,
            ancho_m,
            altura_m,
            cantidad,
            activo,
            observaciones,
            fecha_creacion
        FROM construccion.vano
        WHERE elemento_id = ANY(%s)
          AND activo = TRUE
        ORDER BY elemento_id, id;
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
                (elementos_ids,)
            )

            vanos = cursor.fetchall()

    vanos_por_elemento = {}

    for vano in vanos:

        elemento_id = vano["elemento_id"]

        vanos_por_elemento.setdefault(
            elemento_id,
            []
        ).append(vano)

    return vanos_por_elemento