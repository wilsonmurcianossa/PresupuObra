
import json
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from app.config import obtener_configuracion


EMPRESA_ID = 2
TIPO_OBRA_ID = 1

ESCENARIOS = {
    10: 10,
    100: 100,
    1000: 1000,
    10000: 10000,
}

ACTIVIDAD_MURO = "MAM_MURO_001"
ACTIVIDAD_PISO = "PIS_AREA_001"

CODIGOS_PROYECTO = {
    cantidad: f"BENCH-PRESUPUOBRA-{cantidad}"
    for cantidad in ESCENARIOS
}


def verificar_datos_maestros(cursor):
    cursor.execute(
        """
        SELECT id
        FROM seguridad.empresa
        WHERE id = %s AND activo = TRUE
        """,
        (EMPRESA_ID,)
    )

    if cursor.fetchone() is None:
        raise RuntimeError(
            f"La empresa {EMPRESA_ID} no existe o está inactiva."
        )

    cursor.execute(
        """
        SELECT id
        FROM proyectos.tipo_obra
        WHERE id = %s AND activo = TRUE
        """,
        (TIPO_OBRA_ID,)
    )

    if cursor.fetchone() is None:
        raise RuntimeError(
            f"El tipo de obra {TIPO_OBRA_ID} no existe o está inactivo."
        )

    cursor.execute(
        """
        SELECT codigo
        FROM catalogos.actividad
        WHERE codigo = ANY(%s)
          AND activo = TRUE
        """,
        ([ACTIVIDAD_MURO, ACTIVIDAD_PISO],)
    )

    encontrados = {fila["codigo"] for fila in cursor.fetchall()}
    esperados = {ACTIVIDAD_MURO, ACTIVIDAD_PISO}

    if encontrados != esperados:
        raise RuntimeError(
            f"Actividades activas incorrectas. "
            f"Esperadas: {esperados}. Encontradas: {encontrados}"
        )


def verificar_codigos_disponibles(cursor):
    codigos = list(CODIGOS_PROYECTO.values())

    cursor.execute(
        """
        SELECT id, codigo
        FROM proyectos.proyecto
        WHERE empresa_id = %s
          AND codigo = ANY(%s)
        """,
        (EMPRESA_ID, codigos)
    )

    existentes = cursor.fetchall()

    if existentes:
        raise RuntimeError(
            "Ya existen proyectos con códigos de benchmark. "
            f"No se insertó ningún dato: {existentes}"
        )


def crear_proyecto(cursor, cantidad):
    codigo = CODIGOS_PROYECTO[cantidad]

    cursor.execute(
        """
        INSERT INTO proyectos.proyecto (
            empresa_id,
            tipo_obra_id,
            codigo,
            nombre,
            descripcion,
            estado
        )
        VALUES (%s, %s, %s, %s, %s, 'BORRADOR')
        RETURNING id
        """,
        (
            EMPRESA_ID,
            TIPO_OBRA_ID,
            codigo,
            f"Proyecto benchmark PresupuObra - {cantidad} elementos",
            (
                f"Escenario de rendimiento controlado. "
                f"Empresa {EMPRESA_ID}. "
                f"Cantidad objetivo: {cantidad} elementos."
            )
        )
    )

    return cursor.fetchone()["id"]


def crear_piso(cursor, proyecto_id):
    cursor.execute(
        """
        INSERT INTO construccion.piso (
            proyecto_id,
            numero_piso,
            nombre,
            altura_nivel_m,
            observaciones
        )
        VALUES (%s, 1, 'Piso benchmark', 2.40, %s)
        RETURNING id
        """,
        (
            proyecto_id,
            "Piso creado exclusivamente para pruebas de rendimiento."
        )
    )

    return cursor.fetchone()["id"]


def crear_elementos(cursor, piso_id, cantidad):
    actividades = {}
    registros_vanos = []

    cantidad_muros = cantidad // 2
    cantidad_pisos = cantidad - cantidad_muros
    indice_muro = 0
    indice_piso = 0

    for posicion in range(1, cantidad + 1):

        if posicion <= cantidad_muros:
            indice_muro += 1

            codigo = f"MUR-{indice_muro:05d}"
            tipo = "MURO"
            nombre = f"Muro benchmark {indice_muro}"

            cursor.execute(
                """
                INSERT INTO construccion.elemento (
                    piso_id,
                    codigo,
                    tipo_elemento,
                    nombre,
                    largo_m,
                    altura_m,
                    espesor_m,
                    cantidad,
                    estado_elemento
                )
                VALUES (
                    %s, %s, %s, %s,
                    5.00, 2.40, 0.12, 1, 'NUEVO'
                )
                RETURNING id
                """,
                (piso_id, codigo, tipo, nombre)
            )

            elemento_id = cursor.fetchone()["id"]
            actividades[str(elemento_id)] = ACTIVIDAD_MURO

            # La mitad de los muros recibe una puerta y una ventana.
            # Para cantidades impares se incluye el último muro.
            if indice_muro % 2 == 1:
                registros_vanos.extend([
                    (
                        elemento_id,
                        "PUE-001",
                        "PUERTA",
                        0.90,
                        2.10,
                        1
                    ),
                    (
                        elemento_id,
                        "VEN-001",
                        "VENTANA",
                        1.20,
                        1.00,
                        1
                    )
                ])

        else:
            indice_piso += 1

            codigo = f"PIS-{indice_piso:05d}"
            tipo = "PISO"
            nombre = f"Piso benchmark {indice_piso}"

            cursor.execute(
                """
                INSERT INTO construccion.elemento (
                    piso_id,
                    codigo,
                    tipo_elemento,
                    nombre,
                    largo_m,
                    ancho_m,
                    espesor_m,
                    cantidad,
                    estado_elemento
                )
                VALUES (
                    %s, %s, %s, %s,
                    4.00, 3.00, 0.10, 1, 'NUEVO'
                )
                RETURNING id
                """,
                (piso_id, codigo, tipo, nombre)
            )

            elemento_id = cursor.fetchone()["id"]
            actividades[str(elemento_id)] = ACTIVIDAD_PISO

    if registros_vanos:
        cursor.executemany(
            """
            INSERT INTO construccion.vano (
                elemento_id,
                codigo,
                tipo_vano,
                ancho_m,
                altura_m,
                cantidad
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            registros_vanos
        )

    return {
        "actividades_por_elemento": actividades,
        "total_muros": cantidad_muros,
        "total_pisos": cantidad_pisos,
        "total_vanos": len(registros_vanos),
    }


def main():
    config = obtener_configuracion()
    config["dbname"] = "presupuobra_test"

    manifiesto = {
        "base_datos": "presupuobra_test",
        "empresa_id": EMPRESA_ID,
        "escenarios": {}
    }

    print("\nCARGA DE ESCENARIOS BENCHMARK")
    print("=============================")
    print("Base de datos objetivo: presupuobra_test")
    print(f"Empresa autorizada: {EMPRESA_ID}")
    print("Preparando inserciones...\n")

    with psycopg.connect(
        **config,
        row_factory=dict_row,
        connect_timeout=10
    ) as conexion:

        with conexion.transaction():

            with conexion.cursor() as cursor:

                cursor.execute(
                    "SELECT current_database() AS base"
                )

                base = cursor.fetchone()["base"]

                if base != "presupuobra_test":
                    raise RuntimeError(
                        f"Base de datos incorrecta: {base}"
                    )

                verificar_datos_maestros(cursor)
                verificar_codigos_disponibles(cursor)

                for cantidad in ESCENARIOS:

                    print(
                        f"Preparando escenario de {cantidad:,} elementos..."
                    )

                    proyecto_id = crear_proyecto(
                        cursor,
                        cantidad
                    )

                    piso_id = crear_piso(
                        cursor,
                        proyecto_id
                    )

                    datos = crear_elementos(
                        cursor,
                        piso_id,
                        cantidad
                    )

                    manifiesto["escenarios"][str(cantidad)] = {
                        "proyecto_id": proyecto_id,
                        "piso_id": piso_id,
                        "codigo": CODIGOS_PROYECTO[cantidad],
                        "total_elementos": cantidad,
                        "total_muros": datos["total_muros"],
                        "total_pisos": datos["total_pisos"],
                        "total_vanos": datos["total_vanos"],
                        "actividades_por_elemento": (
                            datos["actividades_por_elemento"]
                        )
                    }

                    print(
                        f"  Proyecto ID: {proyecto_id}"
                    )
                    print(
                        f"  Muros: {datos['total_muros']}"
                    )
                    print(
                        f"  Pisos: {datos['total_pisos']}"
                    )
                    print(
                        f"  Vanos: {datos['total_vanos']}"
                    )

                print("\nVerificando inserciones...")

                for cantidad, escenario in manifiesto[
                    "escenarios"
                ].items():

                    proyecto_id = escenario["proyecto_id"]

                    cursor.execute(
                        """
                        SELECT COUNT(*) AS total
                        FROM construccion.piso p
                        JOIN construccion.elemento e
                          ON e.piso_id = p.id
                        WHERE p.proyecto_id = %s
                        """,
                        (proyecto_id,)
                    )

                    total_elementos = cursor.fetchone()["total"]

                    cursor.execute(
                        """
                        SELECT COUNT(*) AS total
                        FROM construccion.vano v
                        JOIN construccion.elemento e
                          ON e.id = v.elemento_id
                        JOIN construccion.piso p
                          ON p.id = e.piso_id
                        WHERE p.proyecto_id = %s
                        """,
                        (proyecto_id,)
                    )

                    total_vanos = cursor.fetchone()["total"]

                    if total_elementos != int(cantidad):
                        raise RuntimeError(
                            f"Cantidad incorrecta en proyecto "
                            f"{proyecto_id}: {total_elementos}"
                        )

                    if total_vanos != escenario["total_vanos"]:
                        raise RuntimeError(
                            f"Cantidad de vanos incorrecta en "
                            f"proyecto {proyecto_id}: {total_vanos}"
                        )

                    print(
                        f"  Proyecto {proyecto_id}: "
                        f"{total_elementos} elementos, "
                        f"{total_vanos} vanos. OK"
                    )

    # El manifiesto se genera después de confirmar la transacción.
    ruta_resultados = (
        Path(__file__).resolve().parent / "resultados"
    )
    ruta_resultados.mkdir(parents=True, exist_ok=True)

    ruta_manifiesto = (
        ruta_resultados / "escenarios_postgresql.json"
    )

    with ruta_manifiesto.open(
        "w",
        encoding="utf-8"
    ) as archivo:
        json.dump(
            manifiesto,
            archivo,
            ensure_ascii=False,
            indent=2
        )

    print("\n===================================")
    print("CARGA FINALIZADA CORRECTAMENTE")
    print("===================================")
    print("Base: presupuobra_test")
    print("Empresa: 2")
    print("Proyectos creados: 4")
    print("Elementos creados: 11.110")
    print("Vanos creados: 5.556")
    print(f"Manifiesto: {ruta_manifiesto}")
    print("\nLos datos quedaron confirmados en PostgreSQL.")


if __name__ == "__main__":
    main()
