
import psycopg

from psycopg.rows import dict_row
from app.config import obtener_configuracion


BASE_DATOS = "presupuobra_test"


def main():

    config = obtener_configuracion()
    config["dbname"] = BASE_DATOS

    with psycopg.connect(
        **config,
        row_factory=dict_row,
        connect_timeout=10
    ) as conexion:

        print("\nBASE DE DATOS:", BASE_DATOS)

        consultas = {
            "INDICES DE cantidad_obra": """
                SELECT
                    indexname,
                    indexdef
                FROM pg_indexes
                WHERE schemaname = 'construccion'
                  AND tablename = 'cantidad_obra'
                ORDER BY indexname;
            """,

            "TRIGGERS DE cantidad_obra": """
                SELECT
                    trigger_name,
                    event_manipulation,
                    action_timing,
                    action_statement
                FROM information_schema.triggers
                WHERE event_object_schema = 'construccion'
                  AND event_object_table = 'cantidad_obra'
                ORDER BY trigger_name, event_manipulation;
            """,

            "INDICES DE lote_calculo": """
                SELECT
                    indexname,
                    indexdef
                FROM pg_indexes
                WHERE schemaname = 'construccion'
                  AND tablename = 'lote_calculo'
                ORDER BY indexname;
            """,

            "FUNCION DEL TRIGGER": """
                SELECT pg_get_functiondef(
                    'construccion.fn_proteger_cantidad_obra()'::regprocedure
                ) AS definicion;
            """,

            "PLAN DE EJECUCION DEL CONTEO": """
                EXPLAIN (ANALYZE, BUFFERS)
                SELECT
                    COUNT(DISTINCT elemento_id) AS total_elementos,
                    COUNT(*) AS total_resultados
                FROM construccion.cantidad_obra
                WHERE lote_calculo_id = 622;
            """
        }

        for titulo, sql in consultas.items():

            print("\n" + "=" * 65)
            print(titulo)
            print("=" * 65)

            with conexion.cursor() as cursor:

                cursor.execute(sql)
                registros = cursor.fetchall()

                if not registros:
                    print("No se encontraron registros.")
                    continue

                for registro in registros:
                    print(dict(registro))

    print("\nDIAGNOSTICO FINALIZADO")


if __name__ == "__main__":
    main()
