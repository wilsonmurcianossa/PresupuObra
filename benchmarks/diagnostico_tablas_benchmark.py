
import psycopg
from psycopg.rows import dict_row

from app.config import obtener_configuracion


def main():
    config = obtener_configuracion()
    config["dbname"] = "presupuobra_test"

    with psycopg.connect(
        **config,
        row_factory=dict_row,
        connect_timeout=10
    ) as conexion:

        with conexion.cursor() as cursor:

            cursor.execute("SELECT current_database() AS base")
            base = cursor.fetchone()["base"]

            if base != "presupuobra_test":
                raise RuntimeError(
                    f"Base de datos incorrecta: {base}"
                )

            print("\nDIAGNOSTICO DE TABLAS PARA BENCHMARK")
            print("Base de datos:", base)

            tablas = [
                "piso",
                "elemento",
                "vano",
            ]

            for tabla in tablas:
                print(f"\n{'=' * 60}")
                print(f"TABLA: construccion.{tabla}")
                print("=" * 60)

                cursor.execute(
                    """
                    SELECT
                        column_name,
                        data_type,
                        is_nullable,
                        column_default,
                        is_identity,
                        identity_generation
                    FROM information_schema.columns
                    WHERE table_schema = 'construccion'
                      AND table_name = %s
                    ORDER BY ordinal_position
                    """,
                    (tabla,)
                )

                for fila in cursor.fetchall():
                    print(dict(fila))

                print("\nRESTRICCIONES:")

                cursor.execute(
                    """
                    SELECT
                        con.conname AS nombre,
                        con.contype AS tipo,
                        pg_get_constraintdef(con.oid) AS definicion
                    FROM pg_constraint con
                    JOIN pg_class rel
                      ON rel.oid = con.conrelid
                    JOIN pg_namespace ns
                      ON ns.oid = rel.relnamespace
                    WHERE ns.nspname = 'construccion'
                      AND rel.relname = %s
                    ORDER BY con.conname
                    """,
                    (tabla,)
                )

                for fila in cursor.fetchall():
                    print(dict(fila))

    print("\nDiagnostico finalizado.")
    print("No se realizaron inserciones ni modificaciones.")


if __name__ == "__main__":
    main()
