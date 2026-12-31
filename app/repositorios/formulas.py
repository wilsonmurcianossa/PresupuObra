
from contextlib import nullcontext

from app.database import obtener_conexion
from app.excepciones import ErrorFormula


def consultar_formula_activa(
    codigo: str,
    conexion=None
):
    """
    Consulta una fórmula activa y su unidad de resultado
    vigente desde PostgreSQL.

    Si recibe una conexión externa, la reutiliza sin cerrarla.
    Si no recibe conexión, obtiene una conexión propia.
    """

    sql = """
        SELECT
            f.id,
            f.codigo,
            f.nombre,
            f.descripcion,
            f.expresion,
            f.parametros,
            f.version,
            f.activa,

            u.id AS unidad_id,
            u.codigo AS unidad_codigo,
            u.nombre AS unidad_nombre,
            u.simbolo AS unidad_simbolo,
            u.tipo_magnitud

        FROM catalogos.formula_calculo f

        INNER JOIN catalogos.unidad_medida u
            ON u.id = f.unidad_resultado_id

        WHERE UPPER(f.codigo) = UPPER(%s)
          AND f.activa = TRUE
          AND u.activo = TRUE
    """

    contexto = (
        obtener_conexion()
        if conexion is None
        else nullcontext(conexion)
    )

    with contexto as conexion_actual:
        with conexion_actual.cursor() as cursor:
            cursor.execute(sql, (codigo,))
            formula = cursor.fetchone()

    if formula is None:
        raise ErrorFormula(
            f"No existe una fórmula activa para el código: {codigo}"
        )

    return formula
