
import psycopg

from app.config import obtener_configuracion


def main():
    cfg = obtener_configuracion()
    cfg["dbname"] = "presupuobra_test"

    tablas = [
        "proyectos.proyecto",
        "construccion.plano",
        "construccion.piso",
        "construccion.espacio",
        "construccion.elemento",
        "construccion.vano",
        "construccion.lote_calculo",
        "construccion.cantidad_obra",
    ]

    consulta = """
        SELECT
            table_schema,
            table_name,
            column_name,
            column_default,
            is_identity,
            identity_generation,
            pg_get_serial_sequence(
                table_schema || '.' || table_name,
                column_name
            ) AS secuencia
        FROM information_schema.columns
        WHERE column_name = 'id'
          AND table_schema || '.' || table_name = ANY(%s)
        ORDER BY table_schema, table_name
    """

    with psycopg.connect(
        **cfg,
        connect_timeout=10
    ) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(consulta, (tablas,))

            print("\nGENERACIÓN DE IDENTIFICADORES:\n")

            for registro in cursor.fetchall():
                print(registro)


if __name__ == "__main__":
    main()
