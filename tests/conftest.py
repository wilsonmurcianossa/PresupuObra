
import pytest

from psycopg import IsolationLevel
from app.database import obtener_conexion


@pytest.fixture
def conexion_test(monkeypatch):
    """
    Proporciona una conexión exclusiva a presupuobra_test.

    Cada prueba termina con ROLLBACK para evitar
    dejar modificaciones permanentes.
    """

    # Seleccionar la base de pruebas sin modificar .env.
    monkeypatch.setenv("DB_NAME", "presupuobra_test")

    conexion = obtener_conexion()

    # Configurar aislamiento antes de iniciar la transacción.
    conexion.isolation_level = IsolationLevel.REPEATABLE_READ

    try:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT current_database() AS nombre")
            base_actual = cursor.fetchone()["nombre"]

        # Protección: nunca permitir escrituras en otra base.
        if base_actual != "presupuobra_test":
            raise RuntimeError(
                f"Base de datos incorrecta: {base_actual}. "
                "Se esperaba presupuobra_test."
            )

        yield conexion

    finally:
        conexion.rollback()
        conexion.close()


@pytest.fixture
def conexion_transacciones_test(monkeypatch):
    """
    Proporciona una conexión exclusiva a
    presupuobra_transacciones_test.

    Cada prueba termina con ROLLBACK para evitar
    dejar modificaciones permanentes.
    """

    # Seleccionar la base temporal de pruebas.
    monkeypatch.setenv(
        "DB_NAME",
        "presupuobra_transacciones_test"
    )

    conexion = obtener_conexion()

    # Configurar aislamiento antes de iniciar la transacción.
    conexion.isolation_level = IsolationLevel.REPEATABLE_READ

    try:
        with conexion.cursor() as cursor:
            cursor.execute(
                "SELECT current_database() AS nombre"
            )
            base_actual = cursor.fetchone()["nombre"]

        # Protección: impedir escrituras en otra base.
        if base_actual != "presupuobra_transacciones_test":
            raise RuntimeError(
                f"Base de datos incorrecta: {base_actual}. "
                "Se esperaba presupuobra_transacciones_test."
            )

        yield conexion

    finally:
        conexion.rollback()
        conexion.close()
