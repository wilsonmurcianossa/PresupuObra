
import pytest
import psycopg
from app.motor.procesador_lotes import procesar_lote_calculo
from decimal import Decimal
from app.modelos.resultado_cantidad import ResultadoCantidad
from app.database import obtener_conexion

def test_conexion_a_base_de_pruebas(conexion_test):

    with conexion_test.cursor() as cursor:
        cursor.execute("""
            SELECT
                current_database() AS base_datos,
                current_user AS usuario
        """)

        resultado = cursor.fetchone()

    assert resultado["base_datos"] == "presupuobra_test"
    assert resultado["usuario"] == "postgres"


def test_rollback_revierte_insercion_de_lote(conexion_test):

    version_prueba = "TEST-ROLLBACK-C10"

    # Ejecutar una transacción que deliberadamente falla.
    with pytest.raises(RuntimeError, match="Fallo simulado"):

        with conexion_test.transaction():

            with conexion_test.cursor() as cursor:

                cursor.execute("""
                    INSERT INTO construccion.lote_calculo (
                        proyecto_id,
                        version_motor,
                        observaciones
                    )
                    VALUES (%s, %s, %s)
                    RETURNING id;
                """, (
                    1,
                    version_prueba,
                    "Prueba de rollback Clase 10"
                ))

                lote = cursor.fetchone()

                assert lote["id"] is not None

                # Provocar un error controlado.
                raise RuntimeError("Fallo simulado")

    # Comprobar que PostgreSQL revirtió la inserción.
    with conexion_test.cursor() as cursor:

        cursor.execute("""
            SELECT COUNT(*) AS cantidad
            FROM construccion.lote_calculo
            WHERE version_motor = %s;
        """, (version_prueba,))

        resultado = cursor.fetchone()

    assert resultado["cantidad"] == 0


def test_clave_foranea_rechaza_proyecto_inexistente(conexion_test):

    with pytest.raises(psycopg.errors.ForeignKeyViolation):

        # La transacción anidada permite recuperar la conexión
        # después del error de integridad.
        with conexion_test.transaction():

            with conexion_test.cursor() as cursor:

                cursor.execute("""
                    INSERT INTO construccion.lote_calculo (
                        proyecto_id,
                        version_motor,
                        observaciones
                    )
                    VALUES (
                        999999999,
                        'TEST-FK-C10',
                        'Prueba de clave foránea'
                    );
                """)


def test_indice_unico_rechaza_cantidad_duplicada(conexion_test):

    # 1. Crear lote temporal dentro de la transacción de prueba.
    with conexion_test.cursor() as cursor:

        cursor.execute("""
            INSERT INTO construccion.lote_calculo (
                proyecto_id,
                version_motor,
                observaciones
            )
            VALUES (
                1,
                'TEST-UNIQUE-C10',
                'Prueba de índice único'
            )
            RETURNING id;
        """)

        lote_id = cursor.fetchone()["id"]

    # 2. Insertar el primer resultado.
    with conexion_test.cursor() as cursor:

        cursor.execute("""
            INSERT INTO construccion.cantidad_obra (
                proyecto_id,
                lote_calculo_id,
                actividad_id,
                elemento_id,
                descripcion,
                cantidad_calculada,
                cantidad_final,
                unidad_medida_id,
                parametros_calculo
            )
            VALUES (
                1, %s, 1, 1,
                'Prueba de duplicado',
                1, 1, 2, '{}'::JSONB
            );
        """, (lote_id,))

    # 3. Intentar insertar la misma combinación.
    with pytest.raises(psycopg.errors.UniqueViolation):

        with conexion_test.transaction():

            with conexion_test.cursor() as cursor:

                cursor.execute("""
                    INSERT INTO construccion.cantidad_obra (
                        proyecto_id,
                        lote_calculo_id,
                        actividad_id,
                        elemento_id,
                        descripcion,
                        cantidad_calculada,
                        cantidad_final,
                        unidad_medida_id,
                        parametros_calculo
                    )
                    VALUES (
                        1, %s, 1, 1,
                        'Prueba de duplicado',
                        1, 1, 2, '{}'::JSONB
                    );
                """, (lote_id,))

    # 4. Confirmar que el primer registro sigue existiendo.
    with conexion_test.cursor() as cursor:

        cursor.execute("""
            SELECT COUNT(*) AS cantidad
            FROM construccion.cantidad_obra
            WHERE lote_calculo_id = %s;
        """, (lote_id,))

        resultado = cursor.fetchone()

    assert resultado["cantidad"] == 1


def crear_lote_finalizado_con_cantidad(conexion_test):
    """
    Crea un lote temporal FINALIZADO con una cantidad asociada.
    Todos los cambios quedan dentro de la transacción de prueba.
    """

    with conexion_test.cursor() as cursor:

        # Crear lote en estado PROCESANDO.
        cursor.execute("""
            INSERT INTO construccion.lote_calculo (
                proyecto_id,
                version_motor,
                observaciones
            )
            VALUES (
                1,
                'TEST-TRIGGER-C10',
                'Prueba de inmutabilidad'
            )
            RETURNING id;
        """)

        lote_id = cursor.fetchone()["id"]

        # Insertar cantidad mientras el lote está PROCESANDO.
        cursor.execute("""
            INSERT INTO construccion.cantidad_obra (
                proyecto_id,
                lote_calculo_id,
                actividad_id,
                elemento_id,
                descripcion,
                cantidad_calculada,
                cantidad_final,
                unidad_medida_id,
                parametros_calculo
            )
            VALUES (
                1, %s, 1, 1,
                'Cantidad de prueba',
                12, 12, 2, '{}'::JSONB
            )
            RETURNING id;
        """, (lote_id,))

        cantidad_id = cursor.fetchone()["id"]

        # Finalizar el lote.
        cursor.execute("""
            UPDATE construccion.lote_calculo
            SET
                estado = 'FINALIZADO',
                fecha_fin = CURRENT_TIMESTAMP,
                total_elementos = 1,
                total_resultados = 1
            WHERE id = %s;
        """, (lote_id,))

    return lote_id, cantidad_id


def test_trigger_impide_actualizar_lote_finalizado(conexion_test):

    lote_id, cantidad_id = crear_lote_finalizado_con_cantidad(
        conexion_test
    )

    with pytest.raises(psycopg.Error):

        with conexion_test.transaction():

            with conexion_test.cursor() as cursor:
                cursor.execute("""
                    UPDATE construccion.lote_calculo
                    SET observaciones = 'Intento de modificación'
                    WHERE id = %s;
                """, (lote_id,))

    # Comprobar que el lote conserva su información.
    with conexion_test.cursor() as cursor:
        cursor.execute("""
            SELECT estado, observaciones
            FROM construccion.lote_calculo
            WHERE id = %s;
        """, (lote_id,))

        lote = cursor.fetchone()

    assert lote["estado"] == "FINALIZADO"
    assert lote["observaciones"] == "Prueba de inmutabilidad"


def test_trigger_impide_eliminar_lote_finalizado(conexion_test):

    lote_id, cantidad_id = crear_lote_finalizado_con_cantidad(
        conexion_test
    )

    with pytest.raises(psycopg.Error):

        with conexion_test.transaction():

            with conexion_test.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM construccion.lote_calculo
                    WHERE id = %s;
                """, (lote_id,))

    # El lote debe continuar existiendo.
    with conexion_test.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) AS cantidad
            FROM construccion.lote_calculo
            WHERE id = %s
              AND estado = 'FINALIZADO';
        """, (lote_id,))

        resultado = cursor.fetchone()

    assert resultado["cantidad"] == 1


def test_trigger_impide_actualizar_cantidad_finalizada(conexion_test):

    lote_id, cantidad_id = crear_lote_finalizado_con_cantidad(
        conexion_test
    )

    with pytest.raises(psycopg.Error):

        with conexion_test.transaction():

            with conexion_test.cursor() as cursor:
                cursor.execute("""
                    UPDATE construccion.cantidad_obra
                    SET descripcion = 'Intento de modificación'
                    WHERE id = %s;
                """, (cantidad_id,))

    # La descripción debe conservar su valor original.
    with conexion_test.cursor() as cursor:
        cursor.execute("""
            SELECT descripcion
            FROM construccion.cantidad_obra
            WHERE id = %s;
        """, (cantidad_id,))

        cantidad = cursor.fetchone()

    assert cantidad["descripcion"] == "Cantidad de prueba"


def test_trigger_impide_eliminar_cantidad_finalizada(conexion_test):

    lote_id, cantidad_id = crear_lote_finalizado_con_cantidad(
        conexion_test
    )

    with pytest.raises(psycopg.Error):

        with conexion_test.transaction():

            with conexion_test.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM construccion.cantidad_obra
                    WHERE id = %s;
                """, (cantidad_id,))

    # La cantidad debe continuar existiendo.
    with conexion_test.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) AS cantidad
            FROM construccion.cantidad_obra
            WHERE id = %s;
        """, (cantidad_id,))

        resultado = cursor.fetchone()

    assert resultado["cantidad"] == 1


def test_trigger_impide_insertar_cantidad_en_lote_finalizado(conexion_test):

    lote_id, cantidad_id = crear_lote_finalizado_con_cantidad(
        conexion_test
    )

    with pytest.raises(psycopg.Error) as error:

        with conexion_test.transaction():

            with conexion_test.cursor() as cursor:

                cursor.execute("""
                    INSERT INTO construccion.cantidad_obra (
                        proyecto_id,
                        lote_calculo_id,
                        actividad_id,
                        elemento_id,
                        descripcion,
                        cantidad_calculada,
                        cantidad_final,
                        unidad_medida_id,
                        parametros_calculo
                    )
                    VALUES (
                        1, %s, 1, 2,
                        'Intento de inserción',
                        5, 5, 2, '{}'::JSONB
                    );
                """, (lote_id,))

    # El trigger debe generar SQLSTATE 55000.
    assert error.value.sqlstate == "55000"

    # Comprobar que continúa existiendo solamente la cantidad original.
    with conexion_test.cursor() as cursor:

        cursor.execute("""
            SELECT COUNT(*) AS cantidad
            FROM construccion.cantidad_obra
            WHERE lote_calculo_id = %s;
        """, (lote_id,))

        resultado = cursor.fetchone()

    assert resultado["cantidad"] == 1

from app.repositorios.lotes_calculo import (
    crear_lote_calculo,
    guardar_y_finalizar_lote,
)


def test_repositorio_crea_y_finaliza_lote(conexion_test):
    # Crear lote usando la conexión controlada por pytest
    lote = crear_lote_calculo(
        proyecto_id=1,
        version_motor="1.0.0",
        total_elementos=1,
        observaciones="Prueba de integración del repositorio",
        conexion=conexion_test,
    )

    lote_id = lote["id"]

    resultados = [
        {
            "proyecto_id": 1,
            "elemento_id": 1,
            "actividad_id": 1,
            "descripcion": "Levantamiento de muro",
            "cantidad_calculada": 8.91,
            "cantidad_ajustada": None,
            "cantidad_final": 8.91,
            "unidad_medida_id": 2,
            "parametros_calculo": {},
            "observaciones": "Resultado de prueba",
        }
    ]

    # Guardar cantidades y finalizar el lote
    lote_finalizado = guardar_y_finalizar_lote(
        lote_id=lote_id,
        resultados=resultados,
        conexion=conexion_test,
    )

    assert lote_finalizado["estado"] == "FINALIZADO"

    # Verificar que el lote quedó almacenado
    with conexion_test.cursor() as cursor:
        cursor.execute(
            """
            SELECT estado
            FROM construccion.lote_calculo
            WHERE id = %s
            """,
            (lote_id,),
        )
        fila = cursor.fetchone()

    assert fila["estado"] == "FINALIZADO"

import psycopg


def test_repositorio_revierte_todos_los_resultados_si_falla_un_insert(
    conexion_test
):
    # Crear lote fuera de la transacción anidada
    lote = crear_lote_calculo(
        proyecto_id=1,
        version_motor="1.0.0",
        total_elementos=1,
        observaciones="Prueba de rollback atómico",
        conexion=conexion_test,
    )

    lote_id = lote["id"]

    resultados = [
        {
            "proyecto_id": 1,
            "elemento_id": 1,
            "actividad_id": 1,
            "descripcion": "Resultado válido",
            "cantidad_calculada": 8.91,
            "cantidad_ajustada": None,
            "cantidad_final": 8.91,
            "unidad_medida_id": 2,
            "parametros_calculo": {},
            "observaciones": "Primer resultado",
        },
        {
            "proyecto_id": 1,
            "elemento_id": 1,
            "actividad_id": 999999,
            "descripcion": "Resultado inválido",
            "cantidad_calculada": 5.00,
            "cantidad_ajustada": None,
            "cantidad_final": 5.00,
            "unidad_medida_id": 2,
            "parametros_calculo": {},
            "observaciones": "Debe provocar error de clave foránea",
        },
    ]

    # La segunda inserción debe fallar.
    # El savepoint revierte también la primera inserción.
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        with conexion_test.transaction():
            guardar_y_finalizar_lote(
                lote_id=lote_id,
                resultados=resultados,
                conexion=conexion_test,
            )

    # Verificar que no quedó ninguna cantidad del lote
    with conexion_test.cursor() as cursor:
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM construccion.cantidad_obra
            WHERE lote_calculo_id = %s
            """,
            (lote_id,),
        )
        cantidades = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT estado
            FROM construccion.lote_calculo
            WHERE id = %s
            """,
            (lote_id,),
        )
        estado = cursor.fetchone()["estado"]

    assert cantidades == 0
    assert estado == "PROCESANDO"


def test_datos_disponibles_para_procesamiento_integral(conexion_test):
    with conexion_test.cursor() as cursor:

        cursor.execute(
            """
            SELECT
                p.id AS proyecto_id,
                p.nombre AS proyecto,
                e.id AS elemento_id,
                e.codigo AS elemento_codigo,
                e.tipo_elemento
            FROM proyectos.proyecto p
            INNER JOIN construccion.piso pi
                ON pi.proyecto_id = p.id
            INNER JOIN construccion.elemento e
                ON e.piso_id = pi.id
            WHERE p.id = 1
            ORDER BY e.id
            """
        )

        elementos = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                id AS actividad_id,
                codigo,
                nombre,
                activo
            FROM catalogos.actividad
            WHERE activo = TRUE
            ORDER BY id
            """
        )

        actividades = cursor.fetchall()

    assert elementos, "El proyecto de prueba no tiene elementos."
    assert actividades, "No existen actividades activas."

    print("\nELEMENTOS DEL PROYECTO:")
    for elemento in elementos:
        print(elemento)

    print("\nACTIVIDADES ACTIVAS:")
    for actividad in actividades:
        print(actividad)


def test_procesamiento_integral_real_postgresql(conexion_test):

    # Asignar la actividad de mampostería a los dos muros
    actividades = {
        1: "MAM_MURO_001",
        2: "MAM_MURO_001",
    }

    # Ejecutar el procesador completo
    resultado = procesar_lote_calculo(
        proyecto_id=1,
        actividades_por_elemento=actividades,
        version_motor="1.0.0",
        conexion=conexion_test,
    )

    lote = resultado["lote"]
    lote_id = lote["id"]

    # Verificar finalización
    assert lote["estado"] == "FINALIZADO"
    assert resultado["total_resultados_calculados"] == 2

    # Consultar las cantidades realmente persistidas
    with conexion_test.cursor() as cursor:
        cursor.execute(
            """
            SELECT
            elemento_id,
            cantidad_calculada,
            cantidad_final,
            unidad_medida_id,
            parametros_calculo
            FROM construccion.cantidad_obra
            WHERE lote_calculo_id = %s
            ORDER BY elemento_id
            """,
            (lote_id,),
        )

        cantidades = cursor.fetchall()

    assert len(cantidades) == 2

    # Verificar las cantidades de los dos muros
    assert float(cantidades[0]["cantidad_final"]) == 8.91
    assert float(cantidades[1]["cantidad_final"]) == 7.20

    assert cantidades[0]["elemento_id"] == 1
    assert cantidades[1]["elemento_id"] == 2

    # Verificar trazabilidad geométrica del primer muro.
    parametros_muro_1 = cantidades[0]["parametros_calculo"]

    assert parametros_muro_1["largo_m"] == "5.000"
    assert parametros_muro_1["altura_m"] == "2.400"
    assert parametros_muro_1["cantidad_muros"] == "1.000"

    assert parametros_muro_1["area_bruta_m2"] == "12.0000"
    assert parametros_muro_1["area_vanos_m2"] == "3.0900"
    assert parametros_muro_1["area_neta_m2"] == "8.9100"

    assert len(parametros_muro_1["detalle_vanos"]) == 2

    # Verificar fotografía histórica del muro 1
    snapshot_muro_1 = parametros_muro_1["snapshot"]

    assert snapshot_muro_1["proyecto"]["nombre"] == "Vivienda de prueba"
    assert snapshot_muro_1["elemento"]["codigo"] == "MUR-001"
    assert snapshot_muro_1["piso"]["numero_piso"] == 1
    assert snapshot_muro_1["plano"] is None
    assert snapshot_muro_1["espacio"] is None

    assert len(snapshot_muro_1["vanos"]) == 2
    assert snapshot_muro_1["vanos"][0]["codigo"] == "PUE-001"
    assert snapshot_muro_1["vanos"][1]["codigo"] == "VEN-001"

    # Verificar trazabilidad geométrica del segundo muro.
    parametros_muro_2 = cantidades[1]["parametros_calculo"]

    assert parametros_muro_2["largo_m"] == "3.000"
    assert parametros_muro_2["altura_m"] == "2.400"
    assert parametros_muro_2["area_bruta_m2"] == "7.2000"
    assert parametros_muro_2["area_vanos_m2"] == "0.0000"
    assert parametros_muro_2["area_neta_m2"] == "7.2000"

    # Verificar fotografía histórica del muro 2
    snapshot_muro_2 = parametros_muro_2["snapshot"]

    assert snapshot_muro_2["proyecto"]["nombre"] == "Vivienda de prueba"
    assert snapshot_muro_2["elemento"]["codigo"] == "MUR-002"
    assert snapshot_muro_2["piso"]["numero_piso"] == 1
    assert snapshot_muro_2["vanos"] == []

    print("\nRESULTADO DEL PROCESAMIENTO INTEGRAL:")
    print("Lote:", lote_id)
    print("Estado:", lote["estado"])
    print("Resultados:", resultado["total_resultados_calculados"])

    for cantidad in cantidades:
        print(cantidad)


def test_procesamiento_integral_marca_error_si_falla_persistencia(
    conexion_test,
    monkeypatch
):
    version_prueba = "TEST-ERROR-INTEGRAL-1"

    # Simular dos resultados:
    # el primero tiene un elemento válido;
    # el segundo utiliza un elemento inexistente.
    def calcular_con_error(
        elementos,
        actividades_por_elemento,
        conexion=None,
        actividades_cache=None,
        vanos_por_elemento=None
    ):
        return [
            ResultadoCantidad(
                elemento_id=1,
                actividad_codigo="MAM_MURO_001",
                cantidad_calculada=Decimal("8.91"),
                cantidad_ajustada=None,
                cantidad_final=Decimal("8.91"),
                unidad="M2",
                parametros={},
                observaciones="Resultado válido de prueba"
            ),
            ResultadoCantidad(
                elemento_id=999999999,
                actividad_codigo="MAM_MURO_001",
                cantidad_calculada=Decimal("5.00"),
                cantidad_ajustada=None,
                cantidad_final=Decimal("5.00"),
                unidad="M2",
                parametros={},
                observaciones="Debe provocar error de clave foránea"
            )
        ]

    # Sustituir temporalmente el calculador.
    monkeypatch.setattr(
        "app.motor.procesador_lotes.calcular_proyecto_con_actividades",
        calcular_con_error
    )

    actividades = {
        1: "MAM_MURO_001",
        2: "MAM_MURO_001"
    }

    # El segundo resultado debe provocar un error real de PostgreSQL.
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        procesar_lote_calculo(
            proyecto_id=1,
            actividades_por_elemento=actividades,
            version_motor=version_prueba,
            conexion=conexion_test
        )

    # Recuperar el lote creado por el procesador.
    with conexion_test.cursor() as cursor:
        cursor.execute("""
            SELECT id, estado, error_detalle
            FROM construccion.lote_calculo
            WHERE version_motor = %s
            ORDER BY id DESC
            LIMIT 1;
        """, (version_prueba,))

        lote = cursor.fetchone()

    assert lote is not None
    assert lote["estado"] == "ERROR"
    assert lote["error_detalle"] is not None

    # Comprobar que el SAVEPOINT revirtió también
    # la primera cantidad, que era válida.
    with conexion_test.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM construccion.cantidad_obra
            WHERE lote_calculo_id = %s;
        """, (lote["id"],))

        cantidades = cursor.fetchone()["total"]

    assert cantidades == 0

    print("\nRESULTADO DEL PROCESAMIENTO CON ERROR:")
    print("Lote:", lote["id"])
    print("Estado:", lote["estado"])
    print("Detalle:", lote["error_detalle"])
    print("Cantidades persistidas:", cantidades)


def test_repeatable_read_conserva_snapshot_ante_actualizacion_concurrente(
    conexion_test
):
    """
    Comprueba que una transacción REPEATABLE READ
    conserva su fotografía de datos aunque otra conexión
    actualice y confirme el mismo registro.
    """

    conexion_a = conexion_test
    conexion_b = obtener_conexion()

    try:
        # 1. Conexión A: consultar el ancho original.
        with conexion_a.cursor() as cursor:
            cursor.execute("""
                SELECT ancho_m
                FROM construccion.vano
                WHERE id = 1
            """)
            ancho_original = cursor.fetchone()["ancho_m"]

        ancho_nuevo = ancho_original + Decimal("0.050")

        # 2. Conexión B: modificar y confirmar el ancho.
        with conexion_b.transaction():
            with conexion_b.cursor() as cursor:
                cursor.execute("""
                    UPDATE construccion.vano
                    SET ancho_m = %s
                    WHERE id = 1
                """, (ancho_nuevo,))

        # 3. Conexión A: volver a consultar el mismo registro.
        with conexion_a.cursor() as cursor:
            cursor.execute("""
                SELECT ancho_m
                FROM construccion.vano
                WHERE id = 1
            """)
            ancho_leido_por_a = cursor.fetchone()["ancho_m"]

        # 4. Conexión B: comprobar el valor confirmado.
        with conexion_b.cursor() as cursor:
            cursor.execute("""
                SELECT ancho_m
                FROM construccion.vano
                WHERE id = 1
            """)
            ancho_leido_por_b = cursor.fetchone()["ancho_m"]

        assert ancho_leido_por_a == ancho_original
        assert ancho_leido_por_b == ancho_nuevo

        print("\nPRUEBA DE CONCURRENCIA:")
        print(f"Ancho original: {ancho_original}")
        print(f"Ancho confirmado por B: {ancho_leido_por_b}")
        print(f"Ancho observado por A: {ancho_leido_por_a}")

    finally:
        # Cerrar la transacción de lectura de la conexión B,
        # si quedó abierta después de consultar el valor.
        if not conexion_b.closed:
            conexion_b.rollback()

            try:
                # Restaurar el dato original y confirmar el cambio.
                with conexion_b.transaction():
                    with conexion_b.cursor() as cursor:
                        cursor.execute("""
                            UPDATE construccion.vano
                            SET ancho_m = %s
                            WHERE id = 1
                        """, (ancho_original,))

            finally:
                conexion_b.close()


def test_procesamiento_conexion_propia_persiste_error(
    monkeypatch
):
    """
    Comprueba que un lote ERROR queda confirmado en PostgreSQL
    cuando el procesador utiliza su propia conexión.
    """

    monkeypatch.setenv(
        "DB_NAME",
        "presupuobra_transacciones_test"
    )

    version_prueba = "TEST-ERROR-PERSISTENTE-1"

    def calcular_con_error(
        elementos,
        actividades_por_elemento,
        conexion=None,
        actividades_cache=None,
        vanos_por_elemento=None
    ):
        return [
            ResultadoCantidad(
                elemento_id=1,
                actividad_codigo="MAM_MURO_001",
                cantidad_calculada=Decimal("8.91"),
                cantidad_ajustada=None,
                cantidad_final=Decimal("8.91"),
                unidad="M2",
                parametros={},
                observaciones="Resultado valido de prueba"
            ),
            ResultadoCantidad(
                elemento_id=999999999,
                actividad_codigo="MAM_MURO_001",
                cantidad_calculada=Decimal("5.00"),
                cantidad_ajustada=None,
                cantidad_final=Decimal("5.00"),
                unidad="M2",
                parametros={},
                observaciones="Debe provocar error de clave foranea"
            )
        ]

    monkeypatch.setattr(
        "app.motor.procesador_lotes.calcular_proyecto_con_actividades",
        calcular_con_error
    )

    actividades = {
        1: "MAM_MURO_001",
        2: "MAM_MURO_001"
    }

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        procesar_lote_calculo(
            proyecto_id=1,
            actividades_por_elemento=actividades,
            version_motor=version_prueba
        )

    # Abrir una conexión independiente para verificar
    # que el resultado sobrevivió al cierre del procesador.
    conexion_verificacion = obtener_conexion()

    try:
        with conexion_verificacion.cursor() as cursor:
            cursor.execute("""
                SELECT id, estado, error_detalle
                FROM construccion.lote_calculo
                WHERE version_motor = %s
                ORDER BY id DESC
                LIMIT 1;
            """, (version_prueba,))

            lote = cursor.fetchone()

        assert lote is not None
        assert lote["estado"] == "ERROR"
        assert lote["error_detalle"] is not None

        with conexion_verificacion.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM construccion.cantidad_obra
                WHERE lote_calculo_id = %s;
            """, (lote["id"],))

            cantidades = cursor.fetchone()["total"]

        assert cantidades == 0

        print("\nRESULTADO DE PERSISTENCIA DEL ERROR:")
        print("Base de datos: presupuobra_transacciones_test")
        print("Lote:", lote["id"])
        print("Estado:", lote["estado"])
        print("Detalle:", lote["error_detalle"])
        print("Cantidades persistidas:", cantidades)

    finally:
        conexion_verificacion.rollback()
        conexion_verificacion.close()


def test_procesamiento_conexion_propia_persiste_finalizado(
    monkeypatch
):
    """
    Comprueba que el procesamiento exitoso queda confirmado
    cuando el motor utiliza su propia conexión.
    """

    monkeypatch.setenv(
        "DB_NAME",
        "presupuobra_transacciones_test"
    )

    version_prueba = "TEST-EXITO-CONEXION-PROPIA-1"

    actividades = {
        1: "MAM_MURO_001",
        2: "MAM_MURO_001"
    }

    # Procesar sin entregar una conexión externa.
    resultado = procesar_lote_calculo(
        proyecto_id=1,
        actividades_por_elemento=actividades,
        version_motor=version_prueba
    )

    lote = resultado["lote"]
    lote_id = lote["id"]

    assert lote["estado"] == "FINALIZADO"
    assert resultado["total_resultados_calculados"] == 2

    # Verificar desde una conexión independiente.
    conexion_verificacion = obtener_conexion()

    try:
        with conexion_verificacion.cursor() as cursor:
            cursor.execute("""
                SELECT id, estado, total_elementos, total_resultados
                FROM construccion.lote_calculo
                WHERE id = %s;
            """, (lote_id,))

            lote_guardado = cursor.fetchone()

        assert lote_guardado is not None
        assert lote_guardado["estado"] == "FINALIZADO"
        assert lote_guardado["total_elementos"] == 2
        assert lote_guardado["total_resultados"] == 2

        with conexion_verificacion.cursor() as cursor:
            cursor.execute("""
                SELECT elemento_id, cantidad_final
                FROM construccion.cantidad_obra
                WHERE lote_calculo_id = %s
                ORDER BY elemento_id;
            """, (lote_id,))

            cantidades = cursor.fetchall()

        assert len(cantidades) == 2

        assert cantidades[0]["elemento_id"] == 1
        assert float(cantidades[0]["cantidad_final"]) == 8.91

        assert cantidades[1]["elemento_id"] == 2
        assert float(cantidades[1]["cantidad_final"]) == 7.20

        print("\nRESULTADO DEL PROCESAMIENTO EXITOSO:")
        print("Base de datos: presupuobra_transacciones_test")
        print("Lote:", lote_id)
        print("Estado:", lote_guardado["estado"])
        print("Resultados:", lote_guardado["total_resultados"])
        print("Cantidades:", cantidades)

    finally:
        conexion_verificacion.rollback()
        conexion_verificacion.close()


def test_serialization_failure_registra_lote_error(
    monkeypatch
):
    """
    Provoca un conflicto real entre dos transacciones
    REPEATABLE READ y verifica que el lote quede en ERROR.
    """

    import app.motor.procesador_lotes as modulo_procesador

    monkeypatch.setenv(
        "DB_NAME",
        "presupuobra_transacciones_test"
    )

    version_prueba = "TEST-SERIALIZATION-FAILURE-1"

    actividades = {
        1: "MAM_MURO_001",
        2: "MAM_MURO_001"
    }

    calculador_original = (
        modulo_procesador.calcular_proyecto_con_actividades
    )

    def calcular_y_generar_conflicto(
        elementos,
        actividades_por_elemento,
        conexion=None,
        actividades_cache=None,
        vanos_por_elemento=None
    ):
        # Ejecutar primero el cálculo real.
        resultados = calculador_original(
            elementos,
            actividades_por_elemento,
            conexion=conexion,
            actividades_cache=actividades_cache,
            vanos_por_elemento=vanos_por_elemento
        )

        # La conexión A ya tiene su snapshot REPEATABLE READ.
        # La conexión B modifica y confirma el mismo lote.
        conexion_b = obtener_conexion()

        try:
            with conexion_b.transaction():
                with conexion_b.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE construccion.lote_calculo
                        SET observaciones = COALESCE(
                            observaciones, ''
                        ) || ' | Actualización concurrente de prueba'
                        WHERE id = (
                            SELECT id
                            FROM construccion.lote_calculo
                            WHERE version_motor = %s
                              AND estado = 'PROCESANDO'
                            ORDER BY id DESC
                            LIMIT 1
                        )
                        RETURNING id;
                        """,
                        (version_prueba,)
                    )

                    lote_actualizado = cursor.fetchone()

                    assert lote_actualizado is not None, (
                        "No se encontró el lote PROCESANDO "
                        "para generar el conflicto."
                    )

        finally:
            conexion_b.rollback()
            conexion_b.close()

        return resultados

    monkeypatch.setattr(
        modulo_procesador,
        "calcular_proyecto_con_actividades",
        calcular_y_generar_conflicto
    )

    # El motor debe recibir el SerializationFailure real.
    with pytest.raises(psycopg.errors.SerializationFailure):
        procesar_lote_calculo(
            proyecto_id=1,
            actividades_por_elemento=actividades,
            version_motor=version_prueba
        )

    # Verificar desde una conexión independiente que
    # el lote quedó registrado como ERROR.
    conexion_verificacion = obtener_conexion()

    try:
        with conexion_verificacion.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, estado, error_detalle
                FROM construccion.lote_calculo
                WHERE version_motor = %s
                ORDER BY id DESC
                LIMIT 1;
                """,
                (version_prueba,)
            )

            lote = cursor.fetchone()

        assert lote is not None
        assert lote["estado"] == "ERROR"
        assert lote["error_detalle"] is not None
        assert "serializ" in lote["error_detalle"].lower()

        with conexion_verificacion.cursor() as cursor:
            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM construccion.cantidad_obra
                WHERE lote_calculo_id = %s;
                """,
                (lote["id"],)
            )

            cantidades = cursor.fetchone()["total"]

        assert cantidades == 0

        print("\nRESULTADO DEL CONFLICTO DE SERIALIZACIÓN:")
        print("Base de datos: presupuobra_transacciones_test")
        print("Lote:", lote["id"])
        print("Estado:", lote["estado"])
        print("Error:", lote["error_detalle"])
        print("Cantidades persistidas:", cantidades)

    finally:
        conexion_verificacion.rollback()
        conexion_verificacion.close()


def test_repositorio_persiste_lote_masivo_y_conserva_jsonb(conexion_test):
    total_esperado = 1000

    lote = crear_lote_calculo(
        proyecto_id=1,
        version_motor="TEST-COPY-001",
        total_elementos=0,
        observaciones="Prueba de persistencia masiva",
        conexion=conexion_test,
    )

    lote_id = lote["id"]

    resultados = []

    for numero in range(total_esperado):
        resultados.append({
            "proyecto_id": 1,
            "elemento_id": None,
            "actividad_id": 1,
            "descripcion": f"Resultado masivo {numero + 1}",
            "cantidad_calculada": Decimal("10.50"),
            "cantidad_ajustada": None,
            "cantidad_final": Decimal("10.50"),
            "unidad_medida_id": 2,
            "parametros_calculo": {
                "numero": numero + 1,
                "origen": "PRUEBA_MASIVA",
                "validacion": True,
            },
            "observaciones": f"Registro {numero + 1}",
        })

    lote_finalizado = guardar_y_finalizar_lote(
        lote_id=lote_id,
        resultados=resultados,
        conexion=conexion_test,
    )

    assert lote_finalizado["estado"] == "FINALIZADO"
    assert lote_finalizado["total_resultados"] == total_esperado

    with conexion_test.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(cantidad_final) AS suma_cantidades,
                MIN((parametros_calculo->>'numero')::INTEGER) AS primero,
                MAX((parametros_calculo->>'numero')::INTEGER) AS ultimo,
                BOOL_AND(parametros_calculo->>'origen' = 'PRUEBA_MASIVA')
                    AS jsonb_correcto
            FROM construccion.cantidad_obra
            WHERE lote_calculo_id = %s;
            """,
            (lote_id,),
        )

        datos = cursor.fetchone()

    assert datos["total"] == total_esperado
    assert datos["suma_cantidades"] == Decimal("10500.00")
    assert datos["primero"] == 1
    assert datos["ultimo"] == total_esperado
    assert datos["jsonb_correcto"] is True


def test_postgresql_copy_revierte_todo_si_falla_clave_foranea(conexion_test):
    import json
    import psycopg

    lote = crear_lote_calculo(
        proyecto_id=1,
        version_motor="TEST-COPY-ROLLBACK",
        total_elementos=0,
        observaciones="Prueba COPY y rollback",
        conexion=conexion_test,
    )

    lote_id = lote["id"]

    sql_copy = """
        COPY construccion.cantidad_obra (
            proyecto_id,
            lote_calculo_id,
            actividad_id,
            elemento_id,
            formula_id,
            descripcion,
            cantidad_calculada,
            cantidad_ajustada,
            cantidad_final,
            unidad_medida_id,
            parametros_calculo,
            observaciones
        )
        FROM STDIN
    """

    filas = [
        (
            1, lote_id, 1, None, None,
            "Resultado válido",
            10.00, None, 10.00, 2,
            json.dumps({"origen": "COPY", "numero": 1}),
            "Primera fila",
        ),
        (
            1, lote_id, 999999, None, None,
            "Resultado inválido",
            20.00, None, 20.00, 2,
            json.dumps({"origen": "COPY", "numero": 2}),
            "Debe provocar error",
        ),
    ]

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        with conexion_test.transaction():
            with conexion_test.cursor() as cursor:
                with cursor.copy(sql_copy) as copia:
                    for fila in filas:
                        copia.write_row(fila)

    with conexion_test.cursor() as cursor:
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM construccion.cantidad_obra
            WHERE lote_calculo_id = %s;
            """,
            (lote_id,),
        )
        total = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT estado
            FROM construccion.lote_calculo
            WHERE id = %s;
            """,
            (lote_id,),
        )
        estado = cursor.fetchone()["estado"]

    assert total == 0
    assert estado == "PROCESANDO"


def test_postgresql_copy_respeta_trigger_lote_finalizado(conexion_test):
    import json
    import psycopg

    lote = crear_lote_calculo(
        proyecto_id=1,
        version_motor="TEST-COPY-TRIGGER",
        total_elementos=0,
        observaciones="Prueba COPY y trigger",
        conexion=conexion_test,
    )

    lote_id = lote["id"]

    # Finalizar el lote antes de intentar insertar.
    with conexion_test.cursor() as cursor:
        cursor.execute(
            """
            UPDATE construccion.lote_calculo
            SET
                estado = 'FINALIZADO',
                fecha_fin = CURRENT_TIMESTAMP
            WHERE id = %s;
            """,
            (lote_id,),
        )

    sql_copy = """
        COPY construccion.cantidad_obra (
            proyecto_id,
            lote_calculo_id,
            actividad_id,
            elemento_id,
            formula_id,
            descripcion,
            cantidad_calculada,
            cantidad_ajustada,
            cantidad_final,
            unidad_medida_id,
            parametros_calculo,
            observaciones
        )
        FROM STDIN
    """

    fila = (
        1, lote_id, 1, None, None,
        "Intento de insertar en lote finalizado",
        10.00, None, 10.00, 2,
        json.dumps({"origen": "COPY_TRIGGER"}),
        "Esta fila debe ser rechazada",
    )

    with pytest.raises(psycopg.errors.ObjectNotInPrerequisiteState):
        with conexion_test.transaction():
            with conexion_test.cursor() as cursor:
                with cursor.copy(sql_copy) as copia:
                    copia.write_row(fila)

    with conexion_test.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                l.estado,
                COUNT(c.id) AS total
            FROM construccion.lote_calculo l
            LEFT JOIN construccion.cantidad_obra c
                ON c.lote_calculo_id = l.id
            WHERE l.id = %s
            GROUP BY l.id, l.estado;
            """,
            (lote_id,),
        )

        resultado = cursor.fetchone()

    assert resultado["estado"] == "FINALIZADO"
    assert resultado["total"] == 0
