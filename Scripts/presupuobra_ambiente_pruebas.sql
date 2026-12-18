
BEGIN;

WITH empresa_nueva AS (
    INSERT INTO seguridad.empresa (
        razon_social,
        nombre_comercial,
        ciudad,
        departamento
    )
    VALUES (
        'Empresa de Pruebas PresupuObra',
        'PresupuObra Pruebas',
        'Bogota',
        'Cundinamarca'
    )
    RETURNING id
),
proyecto_nuevo AS (
    INSERT INTO proyectos.proyecto (
        empresa_id,
        tipo_obra_id,
        codigo,
        nombre,
        descripcion,
        direccion,
        barrio,
        localidad,
        numero_pisos
    )
    SELECT
        e.id,
        1,
        'PRUEBA-PRESUPUOBRA-001',
        'Vivienda de prueba',
        'Proyecto para probar el motor de cantidades',
        'Direccion de prueba',
        'Barrio de prueba',
        'Fontibon',
        1
    FROM empresa_nueva e
    RETURNING id
),
piso_nuevo AS (
    INSERT INTO construccion.piso (
        proyecto_id,
        numero_piso,
        nombre,
        altura_nivel_m
    )
    SELECT
        p.id,
        1,
        'Primer piso',
        2.40
    FROM proyecto_nuevo p
    RETURNING id
),
elementos_nuevos AS (
    INSERT INTO construccion.elemento (
        piso_id,
        codigo,
        tipo_elemento,
        nombre,
        largo_m,
        altura_m,
        cantidad,
        estado_elemento,
        geometria
    )
    SELECT
        pn.id,
        v.codigo,
        v.tipo_elemento,
        v.nombre,
        v.largo_m,
        v.altura_m,
        1,
        'NUEVO',
        '{}'::jsonb
    FROM piso_nuevo pn
    CROSS JOIN (
        VALUES
        (
            'MUR-001',
            'MURO',
            'Muro 1',
            5.00::numeric,
            2.40::numeric
        ),
        (
            'MUR-002',
            'MURO',
            'Muro 2',
            3.00::numeric,
            2.40::numeric
        )
    ) AS v(
        codigo,
        tipo_elemento,
        nombre,
        largo_m,
        altura_m
    )
    RETURNING
        id,
        piso_id,
        nombre,
        largo_m,
        altura_m
)
SELECT
    pr.id AS proyecto_id,
    pn.id AS piso_id,
    en.id AS elemento_id,
    en.nombre,
    en.largo_m,
    en.altura_m,
    en.largo_m * en.altura_m AS area_bruta_m2
FROM proyecto_nuevo pr
CROSS JOIN piso_nuevo pn
CROSS JOIN elementos_nuevos en
ORDER BY en.id;

COMMIT;
