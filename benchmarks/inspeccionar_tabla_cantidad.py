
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
            "RESTRICCIONES": """
                SELECT
                    conname,
                    contype,
                    pg_get_constraintdef(oid) AS definicion
                FROM pg_constraint
                WHERE conrelid =
                    'construccion.cantidad_obra'::regclass
                ORDER BY conname;
            """,

            "TAMANO DE TABLA E INDICES": """
                SELECT
                    pg_size_pretty(
                        pg_relation_size(
                            'construccion.cantidad_obra'
                        )
                    ) AS tamano_tabla,
                    pg_size_pretty(
                        pg_indexes_size(
                            'construccion.cantidad_obra'
                        )
                    ) AS tamano_indices,
                    pg_size_pretty(
                        pg_total_relation_size(
                            'construccion.cantidad_obra'
                        )
                    ) AS tamano_total;
            """,

            "ESTADISTICAS DE TABLA": """
                SELECT
                    n_live_tup,
                    n_dead_tup,
                    n_tup_ins,
                    n_tup_upd,
                    n_tup_del
                FROM pg_stat_user_tables
                WHERE schemaname = 'construccion'
                  AND relname = 'cantidad_obra';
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
