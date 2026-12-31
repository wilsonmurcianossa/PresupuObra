
import psycopg
from psycopg.rows import dict_row

from app.config import obtener_configuracion


def ejecutar_diagnostico():

    config = obtener_configuracion()

    # Protección: conexión explícita a la base de pruebas.
    config["dbname"] = "presupuobra_test"

    with psycopg.connect(
        **config,
        row_factory=dict_row,
        connect_timeout=10
    ) as conexion:

        with conexion.cursor() as cursor:

            print("\nDIAGNÓSTICO POSTGRESQL")
            print("======================")
            print("Base de datos:", config["dbname"])

            # 1. Cantidad de empresas activas.
            cursor.execute("""
                SELECT COUNT(*) AS empresas_activas
                FROM seguridad.empresa
                WHERE activo = TRUE;
            """)

            print("\nEMPRESAS ACTIVAS")
            print(dict(cursor.fetchone()))

            # 2. Tipos de obra.
            cursor.execute("""
                SELECT id, codigo, nombre, activo
                FROM proyectos.tipo_obra
                ORDER BY id;
            """)

            print("\nTIPOS DE OBRA")

            for fila in cursor.fetchall():
                print(dict(fila))

            # 3. Estructura de proyecto.
            cursor.execute("""
                SELECT
                    column_name,
                    data_type,
                    is_nullable,
                    column_default
                FROM information_schema.columns
                WHERE table_schema = 'proyectos'
                  AND table_name = 'proyecto'
                ORDER BY ordinal_position;
            """)

            print("\nCOLUMNAS DE PROYECTOS.PROYECTO")

            for fila in cursor.fetchall():
                print(dict(fila))

            # 4. Cantidad de proyectos por estado.
            cursor.execute("""
                SELECT estado, COUNT(*) AS total
                FROM proyectos.proyecto
                GROUP BY estado
                ORDER BY estado;
            """)

            print("\nPROYECTOS POR ESTADO")

            for fila in cursor.fetchall():
                print(dict(fila))

    print("\nDiagnóstico finalizado.")
    print("No se realizaron inserciones ni modificaciones.")


if __name__ == "__main__":
    ejecutar_diagnostico()
