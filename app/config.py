
import os
from dotenv import load_dotenv

# Leer las variables del archivo .env
load_dotenv()


def obtener_configuracion():

    configuracion = {
        "host": os.getenv("DB_HOST"),
        "port": os.getenv("DB_PORT"),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD")
    }

    # Verificar que no falten datos
    faltantes = [
        nombre
        for nombre, valor in configuracion.items()
        if not valor
    ]

    if faltantes:
        raise ValueError(
            "Faltan variables de configuracion: "
            + ", ".join(faltantes)
        )

    configuracion["port"] = int(configuracion["port"])

    return configuracion
