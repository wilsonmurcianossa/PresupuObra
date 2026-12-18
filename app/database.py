
import psycopg

from psycopg.rows import dict_row

from app.config import obtener_configuracion


def obtener_conexion():

    configuracion = obtener_configuracion()

    conexion = psycopg.connect(
        **configuracion,
        row_factory=dict_row,
        connect_timeout=10
    )

    return conexion
