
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
