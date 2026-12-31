from app.config import obtener_configuracion


def diagnosticar_formulas():

    configuracion = obtener_configuracion()
    configuracion["dbname"] = "presupuobra_test"

    sql = """
        SELECT
            a.codigo AS actividad,
            a.formula_id,
            f.codigo AS formula,
            f.activa AS formula_activa,

            ua.codigo AS unidad_actividad,
            ua.tipo_magnitud AS magnitud_actividad,
            ua.activo AS unidad_actividad_activa,

            uf.codigo AS unidad_formula,
            uf.tipo_magnitud AS magnitud_formula,
            uf.activo AS unidad_formula_activa

        FROM catalogos.actividad a

        LEFT JOIN catalogos.formula_calculo f
            ON f.id = a.formula_id

        INNER JOIN catalogos.unidad_medida ua
            ON ua.id = a.unidad_medida_id

        LEFT JOIN catalogos.unidad_medida uf
            ON uf.id = f.unidad_resultado_id

        ORDER BY a.codigo
    """

    import psycopg
    from psycopg.rows import dict_row

    conexion = psycopg.connect(
        **configuracion,
        row_factory=dict_row,
        connect_timeout=10
    )

    try:
        with conexion.cursor() as cursor:
            cursor.execute(sql)

            resultados = cursor.fetchall()

            print("\nDIAGNOSTICO DE FORMULAS Y UNIDADES")
            print("=" * 100)

            for fila in resultados:
                print(fila)

            print("=" * 100)

    finally:
        conexion.close()


if __name__ == "__main__":
    diagnosticar_formulas()
