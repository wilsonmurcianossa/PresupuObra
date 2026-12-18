
from app.database import obtener_conexion


def consultar_formula_activa(codigo: str):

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

    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:

            cursor.execute(sql, (codigo,))
            formula = cursor.fetchone()

    if formula is None:
        raise ValueError(
            f"No existe una fórmula activa para el código: {codigo}"
        )

    return formula
