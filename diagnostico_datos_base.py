
import psycopg
from app.config import obtener_configuracion


def consultar(cursor, titulo, sql, parametros):
    print(f"\n{'=' * 70}")
    print(titulo)
    print("=" * 70)

    cursor.execute(sql, parametros)

    for fila in cursor.fetchall():
        print(fila)

    print(f"Registros: {cursor.rowcount}")


def main():
    cfg = obtener_configuracion()
    cfg["dbname"] = "presupuobra_test"

    proyecto_id = 1

    with psycopg.connect(
        **cfg,
        connect_timeout=10
    ) as conexion:

        with conexion.cursor() as cursor:

            consultar(
                cursor,
                "PROYECTO",
                """
                SELECT
                    id, codigo, tipo_obra_id, nombre,
                    area_lote_m2, area_construida_m2,
                    numero_pisos, estado
                FROM proyectos.proyecto
                WHERE id = %s
                """,
                (proyecto_id,)
            )

            consultar(
                cursor,
                "PLANOS",
                """
                SELECT
                    id, proyecto_id, nombre,
                    tipo_captura, formato_archivo,
                    escala, validado
                FROM construccion.plano
                WHERE proyecto_id = %s
                """,
                (proyecto_id,)
            )

            consultar(
                cursor,
                "PISOS",
                """
                SELECT
                    id, proyecto_id, plano_id,
                    numero_piso, nombre,
                    altura_nivel_m, area_m2
                FROM construccion.piso
                WHERE proyecto_id = %s
                """,
                (proyecto_id,)
            )

            consultar(
                cursor,
                "ESPACIOS",
                """
                SELECT
                    e.id, e.piso_id, e.codigo,
                    e.nombre, e.tipo_espacio,
                    e.largo_m, e.ancho_m,
                    e.altura_m, e.area_m2,
                    e.perimetro_ml
                FROM construccion.espacio e
                JOIN construccion.piso p
                    ON p.id = e.piso_id
                WHERE p.proyecto_id = %s
                """,
                (proyecto_id,)
            )

            consultar(
                cursor,
                "ELEMENTOS",
                """
                SELECT
                    e.id, e.espacio_id, e.piso_id,
                    e.codigo, e.tipo_elemento,
                    e.nombre, e.largo_m,
                    e.ancho_m, e.altura_m,
                    e.espesor_m, e.cantidad,
                    e.estado_elemento
                FROM construccion.elemento e
                JOIN construccion.piso p
                    ON p.id = e.piso_id
                WHERE p.proyecto_id = %s
                """,
                (proyecto_id,)
            )

            consultar(
                cursor,
                "VANOS",
                """
                SELECT
                    v.id, v.elemento_id,
                    v.codigo, v.tipo_vano,
                    v.ancho_m, v.altura_m,
                    v.cantidad, v.activo
                FROM construccion.vano v
                JOIN construccion.elemento e
                    ON e.id = v.elemento_id
                JOIN construccion.piso p
                    ON p.id = e.piso_id
                WHERE p.proyecto_id = %s
                """,
                (proyecto_id,)
            )

            consultar(
                cursor,
                "LOTES DE CALCULO",
                """
                SELECT
                    id, proyecto_id, estado,
                    version_motor, fecha_inicio,
                    fecha_fin, total_elementos,
                    total_resultados
                FROM construccion.lote_calculo
                WHERE proyecto_id = %s
                """,
                (proyecto_id,)
            )

            consultar(
                cursor,
                "CANTIDADES DE OBRA",
                """
                SELECT
                    co.id, co.proyecto_id,
                    co.elemento_id, co.actividad_id,
                    a.codigo AS actividad_codigo,
                    co.cantidad_calculada,
                    co.cantidad_ajustada,
                    co.cantidad_final,
                    co.unidad_medida_id,
                    co.lote_calculo_id
                FROM construccion.cantidad_obra co
                JOIN catalogos.actividad a
                    ON a.id = co.actividad_id
                WHERE co.proyecto_id = %s
                ORDER BY co.lote_calculo_id, co.id
                """,
                (proyecto_id,)
            )


if __name__ == "__main__":
    main()
