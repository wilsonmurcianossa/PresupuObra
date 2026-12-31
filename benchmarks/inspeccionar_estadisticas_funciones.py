
import psycopg

from psycopg.rows import dict_row
from app.config import obtener_configuracion


def main():

    config = obtener_configuracion()
    config["dbname"] = "presupuobra_test"

    with psycopg.connect(
        **config,
        row_factory=dict_row
    ) as conexion:

        consultas = {
            "CONFIGURACION DE ESTADISTICAS": """
                SHOW track_functions;
            """,

            "VERSION POSTGRESQL": """
                SELECT version();
            """,

            "ESTADISTICAS DE LA FUNCION": """
                SELECT
                    schemaname,
                    funcname,
                    calls,
                    total_time,
                    self_time
                FROM pg_stat_user_functions
                WHERE schemaname = 'construccion'
                  AND funcname = 'fn_proteger_cantidad_obra';
            """
        }

        for titulo, sql in consultas.items():

            print("\n" + "=" * 65)
            print(titulo)
            print("=" * 65)

            with conexion.cursor() as cursor:

                cursor.execute(sql)

                for fila in cursor.fetchall():
                    print(dict(fila))


if __name__ == "__main__":
    main()
