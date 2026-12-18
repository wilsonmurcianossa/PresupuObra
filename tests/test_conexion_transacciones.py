def test_conexion_a_base_transacciones(conexion_transacciones_test):
    with conexion_transacciones_test.cursor() as cursor:
        cursor.execute("SELECT current_database() AS nombre")
        resultado = cursor.fetchone()

    assert resultado["nombre"] == "presupuobra_transacciones_test"
