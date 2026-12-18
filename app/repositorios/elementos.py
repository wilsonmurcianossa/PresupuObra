
from contextlib import nullcontext

from app.database import obtener_conexion
from app.modelos.elemento import ElementoConstructivo


def consultar_elementos_proyecto(
    proyecto_id: int,
    conexion=None
):
    """
    Consulta los elementos de un proyecto y construye
    una fotografía histórica de sus datos relacionados.

    No modifica las tablas originales.
    """

    sql = """
        SELECT
            -- Elemento: datos operativos
            e.id,
            e.tipo_elemento,
            e.largo_m,
            e.ancho_m,
            e.altura_m,
            e.espesor_m,
            e.cantidad,
            e.estado_elemento,

            -- Proyecto
            jsonb_build_object(
                'id', pr.id,
                'empresa_id', pr.empresa_id,
                'cliente_id', pr.cliente_id,
                'tipo_obra_id', pr.tipo_obra_id,
                'codigo', pr.codigo,
                'nombre', pr.nombre,
                'descripcion', pr.descripcion,
                'direccion', pr.direccion,
                'barrio', pr.barrio,
                'localidad', pr.localidad,
                'ciudad', pr.ciudad,
                'departamento', pr.departamento,
                'area_lote_m2', pr.area_lote_m2,
                'area_construida_m2', pr.area_construida_m2,
                'numero_pisos', pr.numero_pisos,
                'fecha_inicio_estimada', pr.fecha_inicio_estimada,
                'fecha_fin_estimada', pr.fecha_fin_estimada,
                'estado', pr.estado,
                'fecha_creacion', pr.fecha_creacion,
                'fecha_actualizacion', pr.fecha_actualizacion
            ) AS snapshot_proyecto,

            -- Plano: puede no existir
            CASE
                WHEN pl.id IS NULL THEN NULL
                ELSE jsonb_build_object(
                    'id', pl.id,
                    'nombre', pl.nombre,
                    'tipo_captura', pl.tipo_captura,
                    'archivo_url', pl.archivo_url,
                    'formato_archivo', pl.formato_archivo,
                    'escala', pl.escala,
                    'unidad_medida_id', pl.unidad_medida_id,
                    'geometria', pl.geometria,
                    'observaciones', pl.observaciones,
                    'validado', pl.validado,
                    'validado_por', pl.validado_por,
                    'fecha_validacion', pl.fecha_validacion,
                    'fecha_creacion', pl.fecha_creacion
                )
            END AS snapshot_plano,

            -- Piso
            jsonb_build_object(
                'id', pi.id,
                'proyecto_id', pi.proyecto_id,
                'plano_id', pi.plano_id,
                'numero_piso', pi.numero_piso,
                'nombre', pi.nombre,
                'altura_nivel_m', pi.altura_nivel_m,
                'area_m2', pi.area_m2,
                'observaciones', pi.observaciones
            ) AS snapshot_piso,

            -- Espacio: puede no existir
            CASE
                WHEN es.id IS NULL THEN NULL
                ELSE jsonb_build_object(
                    'id', es.id,
                    'piso_id', es.piso_id,
                    'codigo', es.codigo,
                    'nombre', es.nombre,
                    'tipo_espacio', es.tipo_espacio,
                    'largo_m', es.largo_m,
                    'ancho_m', es.ancho_m,
                    'altura_m', es.altura_m,
                    'area_m2', es.area_m2,
                    'perimetro_ml', es.perimetro_ml,
                    'geometria', es.geometria,
                    'observaciones', es.observaciones
                )
            END AS snapshot_espacio,

            -- Elemento: fotografía completa
            jsonb_build_object(
                'id', e.id,
                'espacio_id', e.espacio_id,
                'piso_id', e.piso_id,
                'codigo', e.codigo,
                'tipo_elemento', e.tipo_elemento,
                'nombre', e.nombre,
                'largo_m', e.largo_m,
                'ancho_m', e.ancho_m,
                'altura_m', e.altura_m,
                'espesor_m', e.espesor_m,
                'cantidad', e.cantidad,
                'estado_elemento', e.estado_elemento,
                'geometria', e.geometria,
                'observaciones', e.observaciones
            ) AS snapshot_elemento

        FROM construccion.elemento e

        INNER JOIN construccion.piso pi
            ON pi.id = e.piso_id

        INNER JOIN proyectos.proyecto pr
            ON pr.id = pi.proyecto_id

        LEFT JOIN construccion.plano pl
            ON pl.id = pi.plano_id

        LEFT JOIN construccion.espacio es
            ON es.id = e.espacio_id

        WHERE pi.proyecto_id = %s

        ORDER BY e.id
    """

    elementos = []

    contexto = (
        obtener_conexion()
        if conexion is None
        else nullcontext(conexion)
    )

    with contexto as conexion_actual:
        with conexion_actual.cursor() as cursor:

            cursor.execute(sql, (proyecto_id,))
            filas = cursor.fetchall()

            for fila in filas:

                elemento = ElementoConstructivo.desde_fila(fila)

                elemento.snapshot = {
                    "proyecto": fila["snapshot_proyecto"],
                    "plano": fila["snapshot_plano"],
                    "piso": fila["snapshot_piso"],
                    "espacio": fila["snapshot_espacio"],
                    "elemento": fila["snapshot_elemento"]
                }

                elementos.append(elemento)

    return elementos
