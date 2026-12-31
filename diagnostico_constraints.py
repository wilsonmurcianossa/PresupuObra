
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
            conrelid::regclass AS tabla,
            conname AS restriccion,
            pg_get_constraintdef(oid) AS definicion
        FROM pg_constraint
        WHERE contype IN ('c', 'u')
          AND conrelid::regclass::text = ANY(%s)
        ORDER BY conrelid::regclass::text, conname
    """

    with psycopg.connect(
        **cfg,
        connect_timeout=10
    ) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(consulta, (tablas,))

            print("\nRESTRICCIONES CHECK Y UNIQUE:\n")

            for registro in cursor.fetchall():
                print(registro)


if __name__ == "__main__":
    main()
