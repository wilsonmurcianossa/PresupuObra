
import psycopg
from app.config import obtener_configuracion


def diagnosticar_reglas():

    # Conectar exclusivamente a la base de pruebas.
    configuracion = obtener_configuracion()
    configuracion["dbname"] = "presupuobra_test"

    sql = """
        SELECT
            a.codigo AS actividad,
            a.nombre AS nombre_actividad,

            a.formula_id,
            f.codigo AS formula,
            f.activa AS formula_activa,

            r.id AS regla_id,
            r.codigo AS regla,
            r.tipo_regla,
            r.configuracion,
            r.version,
            r.activa AS regla_activa

        FROM catalogos.actividad a

        INNER JOIN catalogos.regla_medicion r
            ON r.actividad_id = a.id

        LEFT JOIN catalogos.formula_calculo f
            ON f.id = a.formula_id

        ORDER BY
            a.codigo,
            r.version;
    """

    conexion = psycopg.connect(
        **configuracion,
        connect_timeout=10
    )

    try:
        with conexion.cursor() as cursor:

            cursor.execute(sql)
            resultados = cursor.fetchall()

            print("\nDIAGNOSTICO DETALLADO DE REGLAS")
            print("=" * 110)

            for fila in resultados:

                print("\nActividad:", fila[0])
                print("Nombre:", fila[1])
                print("Formula ID:", fila[2])
                print("Formula:", fila[3])
                print("Formula activa:", fila[4])
                print("Regla ID:", fila[5])
                print("Regla:", fila[6])
                print("Tipo de regla:", fila[7])
                print("Configuracion:", fila[8])
                print("Version:", fila[9])
                print("Regla activa:", fila[10])

                print("-" * 110)

            print("\nTOTAL DE REGISTROS:", len(resultados))

    finally:
        conexion.close()


if __name__ == "__main__":
    diagnosticar_reglas()
