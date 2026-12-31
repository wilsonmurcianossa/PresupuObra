
from contextlib import nullcontext

from app.database import obtener_conexion
from app.excepciones import ErrorActividad


def consultar_actividad_activa(
    codigo: str,
    conexion=None
):
    """
    Consulta una actividad activa y su regla de medición
    vigente desde PostgreSQL.
    """

    sql = """
        SELECT
            a.id AS actividad_id,
            a.codigo AS actividad_codigo,
            a.nombre AS actividad_nombre,
            a.tipo_actividad,

            ua.id AS actividad_unidad_id,
            ua.codigo AS actividad_unidad_codigo,
            ua.tipo_magnitud AS actividad_magnitud,

            f.id AS formula_id,
            f.codigo AS formula_codigo,
            f.expresion AS formula_expresion,
            f.parametros AS formula_parametros,
            f.version AS formula_version,
            f.activa AS formula_activa,

            uf.id AS formula_unidad_id,
            uf.codigo AS formula_unidad_codigo,
            uf.tipo_magnitud AS formula_magnitud,

            r.id AS regla_id,
            r.codigo AS regla_codigo,
            r.nombre AS regla_nombre,
            r.tipo_regla,
            r.configuracion AS regla_configuracion,
            r.version AS regla_version

        FROM catalogos.actividad a

        INNER JOIN catalogos.unidad_medida ua
            ON ua.id = a.unidad_medida_id

        INNER JOIN catalogos.regla_medicion r
            ON r.actividad_id = a.id

        LEFT JOIN catalogos.formula_calculo f
            ON f.id = a.formula_id

        LEFT JOIN catalogos.unidad_medida uf
            ON uf.id = f.unidad_resultado_id

        WHERE UPPER(a.codigo) = UPPER(%s)
          AND a.activo = TRUE
          AND ua.activo = TRUE
          AND r.activa = TRUE
    """

    contexto = (
        obtener_conexion()
        if conexion is None
        else nullcontext(conexion)
    )

    with contexto as conexion_actual:
        with conexion_actual.cursor() as cursor:
            cursor.execute(sql, (codigo,))
            actividad = cursor.fetchone()

    if actividad is None:
        raise ErrorActividad(
            f"No existe una actividad activa con código: {codigo}"
        )

    return actividad
