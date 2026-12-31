import psycopg
from app.config import obtener_configuracion


def diagnosticar_indices():

    configuracion = obtener_configuracion()
    configuracion["dbname"] = "presupuobra_test"

    sql = """
        SELECT
            tablename,
            indexname,
            indexdef
        FROM pg_indexes
        WHERE schemaname = 'catalogos'
          AND tablename IN (
              'actividad',
              'regla_medicion',
              'formula_calculo',
              'unidad_medida'
          )
        ORDER BY tablename, indexname
    """

    conexion = psycopg.connect(
        **configuracion,
        connect_timeout=10
    )

    try:
        with conexion.cursor() as cursor:
            cursor.execute(sql)

            resultados = cursor.fetchall()

            print("\nINDICES DE LAS TABLAS DE CATALOGOS")
            print("=" * 100)

            for fila in resultados:
                print(fila)

            print("=" * 100)
            print(f"Total de indices: {len(resultados)}")

    finally:
        conexion.close()


if __name__ == "__main__":
    diagnosticar_indices()
