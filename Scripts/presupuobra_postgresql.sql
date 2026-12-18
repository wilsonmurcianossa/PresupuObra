-- =============================================================================
-- PRESUPUOBRA COLOMBIA
-- Implementacion inicial ejecutable para PostgreSQL
-- Version: 1.0
-- Requiere: PostgreSQL 14 o superior
--
-- Ejecucion:
--   createdb presupuobra
--   psql -v ON_ERROR_STOP=1 -d presupuobra -f presupuobra_postgresql.sql
--
-- NOTAS:
-- 1. Ejecutar en una base de datos nueva o revisar previamente los esquemas.
-- 2. Este script no crea usuarios/roles del servidor PostgreSQL.
-- 3. La autenticacion y autorizacion de la aplicacion deben implementarse
--    tambien en el backend. No almacenar contrasenas en texto plano.
-- 4. Los precios y presupuestos conservan valores historicos.
-- 5. Las cantidades calculadas son estimaciones; los disenos tecnicos deben
--    ser definidos/revisados por profesionales competentes.
-- =============================================================================

BEGIN;

CREATE SCHEMA IF NOT EXISTS seguridad;
CREATE SCHEMA IF NOT EXISTS proyectos;
CREATE SCHEMA IF NOT EXISTS construccion;
CREATE SCHEMA IF NOT EXISTS catalogos;
CREATE SCHEMA IF NOT EXISTS recursos;
CREATE SCHEMA IF NOT EXISTS costos;
CREATE SCHEMA IF NOT EXISTS presupuestos;
CREATE SCHEMA IF NOT EXISTS auditoria;

-- ---------------------------------------------------------------------------
-- 1. SEGURIDAD Y EMPRESAS
-- ---------------------------------------------------------------------------

CREATE TABLE seguridad.empresa (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    razon_social        VARCHAR(200) NOT NULL,
    nombre_comercial    VARCHAR(150),
    nit                 VARCHAR(20),
    email               VARCHAR(150),
    telefono            VARCHAR(30),
    direccion           VARCHAR(250),
    ciudad              VARCHAR(100),
    departamento        VARCHAR(100),
    pais                VARCHAR(60) NOT NULL DEFAULT 'Colombia',
    moneda              CHAR(3) NOT NULL DEFAULT 'COP',
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_empresa_moneda CHECK (moneda ~ '^[A-Z]{3}$')
);

CREATE TABLE seguridad.usuario (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre              VARCHAR(100) NOT NULL,
    apellido            VARCHAR(100),
    email               VARCHAR(150) NOT NULL,
    password_hash       VARCHAR(255) NOT NULL,
    telefono            VARCHAR(30),
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    ultimo_acceso       TIMESTAMPTZ,
    fecha_creacion      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_usuario_email UNIQUE (email)
);

CREATE TABLE seguridad.rol (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo              VARCHAR(30) NOT NULL UNIQUE,
    nombre              VARCHAR(80) NOT NULL,
    descripcion         TEXT,
    activo              BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE seguridad.empresa_usuario (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id          BIGINT NOT NULL REFERENCES seguridad.empresa(id),
    usuario_id          BIGINT NOT NULL REFERENCES seguridad.usuario(id),
    rol_id              BIGINT NOT NULL REFERENCES seguridad.rol(id),
    fecha_vinculacion   TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_empresa_usuario UNIQUE (empresa_id, usuario_id)
);

-- ---------------------------------------------------------------------------
-- 2. CLIENTES Y PROYECTOS
-- ---------------------------------------------------------------------------

CREATE TABLE proyectos.cliente (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id          BIGINT NOT NULL REFERENCES seguridad.empresa(id),
    tipo_persona        VARCHAR(15) NOT NULL DEFAULT 'NATURAL',
    identificacion      VARCHAR(30),
    nombre              VARCHAR(150) NOT NULL,
    apellido            VARCHAR(150),
    email               VARCHAR(150),
    telefono            VARCHAR(30),
    direccion           VARCHAR(250),
    ciudad              VARCHAR(100),
    observaciones       TEXT,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_cliente_tipo_persona
        CHECK (tipo_persona IN ('NATURAL', 'JURIDICA'))
);

CREATE UNIQUE INDEX uq_cliente_identificacion_empresa
    ON proyectos.cliente (empresa_id, identificacion)
    WHERE identificacion IS NOT NULL;

CREATE TABLE proyectos.tipo_obra (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo              VARCHAR(30) NOT NULL UNIQUE,
    nombre              VARCHAR(100) NOT NULL,
    descripcion         TEXT,
    activo              BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE proyectos.proyecto (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id              BIGINT NOT NULL REFERENCES seguridad.empresa(id),
    cliente_id              BIGINT REFERENCES proyectos.cliente(id),
    tipo_obra_id            BIGINT NOT NULL REFERENCES proyectos.tipo_obra(id),
    codigo                  VARCHAR(30) NOT NULL,
    nombre                  VARCHAR(200) NOT NULL,
    descripcion             TEXT,
    direccion               VARCHAR(250),
    barrio                  VARCHAR(100),
    localidad               VARCHAR(100),
    ciudad                  VARCHAR(100) NOT NULL DEFAULT 'Bogota',
    departamento            VARCHAR(100) NOT NULL DEFAULT 'Cundinamarca',
    area_lote_m2            NUMERIC(14,3),
    area_construida_m2      NUMERIC(14,3),
    numero_pisos            SMALLINT,
    fecha_inicio_estimada   DATE,
    fecha_fin_estimada      DATE,
    estado                  VARCHAR(20) NOT NULL DEFAULT 'BORRADOR',
    creado_por              BIGINT REFERENCES seguridad.usuario(id),
    fecha_creacion          TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion     TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_proyecto_empresa_codigo UNIQUE (empresa_id, codigo),
    CONSTRAINT ck_proyecto_estado CHECK
        (estado IN ('BORRADOR','EN_ELABORACION','EN_REVISION','APROBADO','CERRADO')),
    CONSTRAINT ck_proyecto_areas CHECK
        ((area_lote_m2 IS NULL OR area_lote_m2 >= 0)
         AND (area_construida_m2 IS NULL OR area_construida_m2 >= 0)),
    CONSTRAINT ck_proyecto_pisos CHECK (numero_pisos IS NULL OR numero_pisos > 0),
    CONSTRAINT ck_proyecto_fechas CHECK
        (fecha_fin_estimada IS NULL OR fecha_inicio_estimada IS NULL
         OR fecha_fin_estimada >= fecha_inicio_estimada)
);

-- ---------------------------------------------------------------------------
-- 3. UNIDADES, CATALOGOS Y FORMULAS
-- Se crean antes de planos/actividades por sus dependencias.
-- ---------------------------------------------------------------------------

CREATE TABLE catalogos.unidad_medida (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo              VARCHAR(10) NOT NULL UNIQUE,
    nombre              VARCHAR(50) NOT NULL,
    simbolo             VARCHAR(10) NOT NULL,
    tipo_magnitud       VARCHAR(20) NOT NULL,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_unidad_magnitud CHECK
        (tipo_magnitud IN ('LONGITUD','AREA','VOLUMEN','MASA','TIEMPO',
                           'UNIDAD','MONEDA','OTRO'))
);

CREATE TABLE catalogos.capitulo (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id          BIGINT REFERENCES seguridad.empresa(id),
    codigo              VARCHAR(20) NOT NULL,
    nombre              VARCHAR(120) NOT NULL,
    descripcion         TEXT,
    orden               SMALLINT,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_capitulo_empresa_codigo UNIQUE (empresa_id, codigo)
);
CREATE UNIQUE INDEX uq_capitulo_global_codigo
    ON catalogos.capitulo (codigo) WHERE empresa_id IS NULL;

CREATE TABLE catalogos.formula_calculo (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo              VARCHAR(30) NOT NULL UNIQUE,
    nombre              VARCHAR(120) NOT NULL,
    descripcion         TEXT,
    expresion           TEXT NOT NULL,
    unidad_resultado_id BIGINT NOT NULL REFERENCES catalogos.unidad_medida(id),
    parametros          JSONB NOT NULL DEFAULT '{}'::JSONB,
    version             INTEGER NOT NULL DEFAULT 1,
    activa              BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_formula_version CHECK (version > 0)
);

CREATE TABLE catalogos.actividad (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id          BIGINT REFERENCES seguridad.empresa(id),
    capitulo_id         BIGINT NOT NULL REFERENCES catalogos.capitulo(id),
    codigo              VARCHAR(30) NOT NULL,
    nombre              VARCHAR(200) NOT NULL,
    descripcion         TEXT,
    unidad_medida_id    BIGINT NOT NULL REFERENCES catalogos.unidad_medida(id),
    formula_id          BIGINT REFERENCES catalogos.formula_calculo(id),
    tipo_actividad      VARCHAR(30),
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_actividad_empresa_codigo UNIQUE (empresa_id, codigo)
);
CREATE UNIQUE INDEX uq_actividad_global_codigo
    ON catalogos.actividad (codigo) WHERE empresa_id IS NULL;

-- ---------------------------------------------------------------------------
-- 4. PLANOS, PISOS, ESPACIOS, ELEMENTOS Y MEDIDAS
-- ---------------------------------------------------------------------------

CREATE TABLE construccion.plano (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proyecto_id         BIGINT NOT NULL REFERENCES proyectos.proyecto(id) ON DELETE CASCADE,
    nombre              VARCHAR(150) NOT NULL,
    tipo_captura        VARCHAR(20) NOT NULL,
    archivo_url         TEXT,
    formato_archivo     VARCHAR(20),
    escala              NUMERIC(12,5),
    unidad_medida_id    BIGINT REFERENCES catalogos.unidad_medida(id),
    geometria           JSONB NOT NULL DEFAULT '{}'::JSONB,
    observaciones       TEXT,
    validado            BOOLEAN NOT NULL DEFAULT FALSE,
    validado_por        BIGINT REFERENCES seguridad.usuario(id),
    fecha_validacion    TIMESTAMPTZ,
    fecha_creacion      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_plano_tipo_captura CHECK
        (tipo_captura IN ('MANUAL','DIGITAL','IMAGEN','IA_ASISTIDA')),
    CONSTRAINT ck_plano_escala CHECK (escala IS NULL OR escala > 0),
    CONSTRAINT ck_plano_validacion CHECK
        ((validado = FALSE) OR (validado_por IS NOT NULL AND fecha_validacion IS NOT NULL))
);

CREATE TABLE construccion.piso (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proyecto_id         BIGINT NOT NULL REFERENCES proyectos.proyecto(id) ON DELETE CASCADE,
    plano_id            BIGINT REFERENCES construccion.plano(id),
    numero_piso         SMALLINT NOT NULL,
    nombre              VARCHAR(100),
    altura_nivel_m      NUMERIC(10,3),
    area_m2             NUMERIC(14,3),
    observaciones       TEXT,
    CONSTRAINT uq_piso_proyecto_numero UNIQUE (proyecto_id, numero_piso),
    CONSTRAINT ck_piso_numero CHECK (numero_piso >= -5),
    CONSTRAINT ck_piso_medidas CHECK
        ((altura_nivel_m IS NULL OR altura_nivel_m >= 0)
         AND (area_m2 IS NULL OR area_m2 >= 0))
);

CREATE TABLE construccion.espacio (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    piso_id             BIGINT NOT NULL REFERENCES construccion.piso(id) ON DELETE CASCADE,
    codigo              VARCHAR(30) NOT NULL,
    nombre              VARCHAR(100) NOT NULL,
    tipo_espacio        VARCHAR(30) NOT NULL,
    largo_m             NUMERIC(12,3),
    ancho_m             NUMERIC(12,3),
    altura_m            NUMERIC(12,3),
    area_m2             NUMERIC(14,3),
    perimetro_ml        NUMERIC(14,3),
    geometria           JSONB NOT NULL DEFAULT '{}'::JSONB,
    observaciones       TEXT,
    CONSTRAINT uq_espacio_piso_codigo UNIQUE (piso_id, codigo),
    CONSTRAINT ck_espacio_medidas CHECK
        ((largo_m IS NULL OR largo_m >= 0)
         AND (ancho_m IS NULL OR ancho_m >= 0)
         AND (altura_m IS NULL OR altura_m >= 0)
         AND (area_m2 IS NULL OR area_m2 >= 0)
         AND (perimetro_ml IS NULL OR perimetro_ml >= 0))
);

CREATE TABLE construccion.elemento (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    espacio_id          BIGINT REFERENCES construccion.espacio(id) ON DELETE SET NULL,
    piso_id             BIGINT NOT NULL REFERENCES construccion.piso(id) ON DELETE CASCADE,
    codigo              VARCHAR(30),
    tipo_elemento       VARCHAR(30) NOT NULL,
    nombre              VARCHAR(120),
    largo_m             NUMERIC(12,3),
    ancho_m             NUMERIC(12,3),
    altura_m            NUMERIC(12,3),
    espesor_m            NUMERIC(12,3),
    cantidad            NUMERIC(14,3) NOT NULL DEFAULT 1,
    estado_elemento     VARCHAR(20) NOT NULL DEFAULT 'NUEVO',
    geometria           JSONB NOT NULL DEFAULT '{}'::JSONB,
    observaciones       TEXT,
    CONSTRAINT ck_elemento_medidas CHECK
        ((largo_m IS NULL OR largo_m >= 0)
         AND (ancho_m IS NULL OR ancho_m >= 0)
         AND (altura_m IS NULL OR altura_m >= 0)
         AND (espesor_m IS NULL OR espesor_m >= 0)
         AND cantidad >= 0),
    CONSTRAINT ck_elemento_estado CHECK
        (estado_elemento IN ('EXISTENTE','CONSERVAR','DEMOLER','NUEVO','MODIFICAR'))
);

CREATE TABLE construccion.medida (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    elemento_id         BIGINT NOT NULL REFERENCES construccion.elemento(id) ON DELETE CASCADE,
    tipo_medida         VARCHAR(30) NOT NULL,
    valor               NUMERIC(16,5) NOT NULL,
    unidad_medida_id    BIGINT NOT NULL REFERENCES catalogos.unidad_medida(id),
    origen              VARCHAR(20) NOT NULL DEFAULT 'MANUAL',
    precision_estimada  NUMERIC(8,5),
    validada            BOOLEAN NOT NULL DEFAULT FALSE,
    observaciones       TEXT,
    registrado_por      BIGINT REFERENCES seguridad.usuario(id),
    fecha_registro      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_medida_valor CHECK (valor >= 0),
    CONSTRAINT ck_medida_origen CHECK
        (origen IN ('MANUAL','DIGITAL','IMAGEN','IA_ASISTIDA')),
    CONSTRAINT ck_medida_precision CHECK
        (precision_estimada IS NULL OR precision_estimada >= 0)
);

-- ---------------------------------------------------------------------------
-- 5. MOTOR DE CANTIDADES
-- ---------------------------------------------------------------------------

CREATE TABLE construccion.cantidad_obra (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proyecto_id         BIGINT NOT NULL REFERENCES proyectos.proyecto(id) ON DELETE CASCADE,
    actividad_id        BIGINT NOT NULL REFERENCES catalogos.actividad(id),
    elemento_id         BIGINT REFERENCES construccion.elemento(id),
    formula_id          BIGINT REFERENCES catalogos.formula_calculo(id),
    descripcion         VARCHAR(200) NOT NULL,
    cantidad_calculada  NUMERIC(16,5) NOT NULL,
    cantidad_ajustada   NUMERIC(16,5),
    cantidad_final      NUMERIC(16,5) NOT NULL,
    unidad_medida_id    BIGINT NOT NULL REFERENCES catalogos.unidad_medida(id),
    parametros_calculo  JSONB NOT NULL DEFAULT '{}'::JSONB,
    observaciones       TEXT,
    fecha_calculo       TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_cantidad_obra_valores CHECK
        (cantidad_calculada >= 0
         AND (cantidad_ajustada IS NULL OR cantidad_ajustada >= 0)
         AND cantidad_final >= 0)
);

-- ---------------------------------------------------------------------------
-- 6. RECURSOS
-- ---------------------------------------------------------------------------

CREATE TABLE recursos.recurso (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id          BIGINT REFERENCES seguridad.empresa(id),
    codigo              VARCHAR(30) NOT NULL,
    nombre              VARCHAR(180) NOT NULL,
    tipo_recurso        VARCHAR(20) NOT NULL,
    unidad_medida_id    BIGINT NOT NULL REFERENCES catalogos.unidad_medida(id),
    descripcion         TEXT,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_recurso_empresa_codigo UNIQUE (empresa_id, codigo),
    CONSTRAINT ck_recurso_tipo CHECK
        (tipo_recurso IN ('MATERIAL','MANO_OBRA','EQUIPO','OTRO'))
);
CREATE UNIQUE INDEX uq_recurso_global_codigo
    ON recursos.recurso (codigo) WHERE empresa_id IS NULL;

CREATE TABLE recursos.material (
    recurso_id          BIGINT PRIMARY KEY REFERENCES recursos.recurso(id) ON DELETE CASCADE,
    categoria           VARCHAR(80),
    marca               VARCHAR(100),
    referencia          VARCHAR(100),
    presentacion        VARCHAR(100),
    unidad_compra_id    BIGINT REFERENCES catalogos.unidad_medida(id),
    unidad_consumo_id   BIGINT REFERENCES catalogos.unidad_medida(id),
    factor_conversion   NUMERIC(16,6),
    CONSTRAINT ck_material_factor CHECK
        (factor_conversion IS NULL OR factor_conversion > 0)
);

CREATE TABLE recursos.mano_obra (
    recurso_id          BIGINT PRIMARY KEY REFERENCES recursos.recurso(id) ON DELETE CASCADE,
    categoria_laboral   VARCHAR(80),
    especialidad        VARCHAR(100),
    costo_base_jornal   NUMERIC(16,2),
    horas_jornada       NUMERIC(5,2) NOT NULL DEFAULT 8,
    CONSTRAINT ck_mano_obra_costos CHECK
        ((costo_base_jornal IS NULL OR costo_base_jornal >= 0)
         AND horas_jornada > 0)
);

CREATE TABLE recursos.equipo (
    recurso_id          BIGINT PRIMARY KEY REFERENCES recursos.recurso(id) ON DELETE CASCADE,
    categoria           VARCHAR(80),
    marca               VARCHAR(100),
    modelo              VARCHAR(100),
    tipo_costo          VARCHAR(20),
    costo_operacion     NUMERIC(16,2),
    CONSTRAINT ck_equipo_costo CHECK
        (costo_operacion IS NULL OR costo_operacion >= 0)
);

-- ---------------------------------------------------------------------------
-- 7. PRECIOS Y APU
-- ---------------------------------------------------------------------------

CREATE TABLE costos.fuente_precio (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id          BIGINT REFERENCES seguridad.empresa(id),
    nombre              VARCHAR(150) NOT NULL,
    tipo_fuente         VARCHAR(30),
    proveedor           VARCHAR(150),
    ciudad              VARCHAR(100),
    direccion_web       TEXT,
    observaciones       TEXT,
    activo              BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE costos.precio_recurso (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    recurso_id              BIGINT NOT NULL REFERENCES recursos.recurso(id),
    fuente_precio_id        BIGINT REFERENCES costos.fuente_precio(id),
    ciudad                  VARCHAR(100) NOT NULL,
    departamento            VARCHAR(100),
    unidad_medida_id        BIGINT NOT NULL REFERENCES catalogos.unidad_medida(id),
    precio_unitario         NUMERIC(16,2) NOT NULL,
    fecha_consulta          DATE NOT NULL,
    fecha_vigencia_desde    DATE NOT NULL,
    fecha_vigencia_hasta    DATE,
    incluye_iva             BOOLEAN,
    observaciones           TEXT,
    CONSTRAINT ck_precio_recurso_valor CHECK (precio_unitario >= 0),
    CONSTRAINT ck_precio_recurso_fechas CHECK
        (fecha_vigencia_hasta IS NULL OR fecha_vigencia_hasta >= fecha_vigencia_desde)
);

CREATE INDEX ix_precio_recurso_busqueda
    ON costos.precio_recurso (recurso_id, ciudad, fecha_vigencia_desde DESC);

CREATE TABLE costos.apu (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    actividad_id        BIGINT NOT NULL REFERENCES catalogos.actividad(id),
    codigo              VARCHAR(30) NOT NULL,
    version             INTEGER NOT NULL DEFAULT 1,
    rendimiento         NUMERIC(16,5),
    unidad_medida_id    BIGINT NOT NULL REFERENCES catalogos.unidad_medida(id),
    costo_materiales    NUMERIC(16,2) NOT NULL DEFAULT 0,
    costo_mano_obra     NUMERIC(16,2) NOT NULL DEFAULT 0,
    costo_equipos       NUMERIC(16,2) NOT NULL DEFAULT 0,
    costo_otros         NUMERIC(16,2) NOT NULL DEFAULT 0,
    costo_directo       NUMERIC(16,2) NOT NULL DEFAULT 0,
    fecha_vigencia      DATE,
    aprobado            BOOLEAN NOT NULL DEFAULT FALSE,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_apu_actividad_version UNIQUE (actividad_id, version),
    CONSTRAINT ck_apu_version CHECK (version > 0),
    CONSTRAINT ck_apu_costos CHECK
        (costo_materiales >= 0 AND costo_mano_obra >= 0
         AND costo_equipos >= 0 AND costo_otros >= 0
         AND costo_directo >= 0),
    CONSTRAINT ck_apu_rendimiento CHECK
        (rendimiento IS NULL OR rendimiento > 0)
);

CREATE TABLE costos.apu_detalle (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    apu_id              BIGINT NOT NULL REFERENCES costos.apu(id) ON DELETE CASCADE,
    recurso_id          BIGINT NOT NULL REFERENCES recursos.recurso(id),
    precio_recurso_id   BIGINT REFERENCES costos.precio_recurso(id),
    cantidad            NUMERIC(16,6) NOT NULL,
    desperdicio_pct     NUMERIC(8,4) NOT NULL DEFAULT 0,
    cantidad_total      NUMERIC(16,6) NOT NULL,
    precio_unitario     NUMERIC(16,2) NOT NULL,
    costo_total         NUMERIC(16,2) NOT NULL,
    orden               SMALLINT,
    CONSTRAINT ck_apu_detalle_valores CHECK
        (cantidad >= 0 AND desperdicio_pct >= 0
         AND cantidad_total >= 0 AND precio_unitario >= 0 AND costo_total >= 0)
);

-- ---------------------------------------------------------------------------
-- 8. PRESUPUESTOS Y VERSIONAMIENTO
-- ---------------------------------------------------------------------------

CREATE TABLE presupuestos.presupuesto (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proyecto_id         BIGINT NOT NULL REFERENCES proyectos.proyecto(id),
    codigo              VARCHAR(30) NOT NULL,
    nombre              VARCHAR(180) NOT NULL,
    descripcion         TEXT,
    moneda              CHAR(3) NOT NULL DEFAULT 'COP',
    ciudad_precios      VARCHAR(100) NOT NULL DEFAULT 'Bogota',
    fecha_elaboracion   DATE NOT NULL DEFAULT CURRENT_DATE,
    estado              VARCHAR(20) NOT NULL DEFAULT 'BORRADOR',
    creado_por          BIGINT REFERENCES seguridad.usuario(id),
    fecha_creacion      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_presupuesto_proyecto_codigo UNIQUE (proyecto_id, codigo),
    CONSTRAINT ck_presupuesto_moneda CHECK (moneda ~ '^[A-Z]{3}$'),
    CONSTRAINT ck_presupuesto_estado CHECK
        (estado IN ('BORRADOR','EN_REVISION','APROBADO','RECHAZADO','CERRADO'))
);

CREATE TABLE presupuestos.presupuesto_version (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    presupuesto_id          BIGINT NOT NULL REFERENCES presupuestos.presupuesto(id) ON DELETE CASCADE,
    numero_version          INTEGER NOT NULL,
    fecha_version           TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    costo_materiales        NUMERIC(16,2) NOT NULL DEFAULT 0,
    costo_mano_obra         NUMERIC(16,2) NOT NULL DEFAULT 0,
    costo_equipos           NUMERIC(16,2) NOT NULL DEFAULT 0,
    costo_otros             NUMERIC(16,2) NOT NULL DEFAULT 0,
    costo_directo           NUMERIC(16,2) NOT NULL DEFAULT 0,
    porcentaje_administracion NUMERIC(8,4) NOT NULL DEFAULT 0,
    valor_administracion    NUMERIC(16,2) NOT NULL DEFAULT 0,
    porcentaje_imprevistos  NUMERIC(8,4) NOT NULL DEFAULT 0,
    valor_imprevistos       NUMERIC(16,2) NOT NULL DEFAULT 0,
    porcentaje_utilidad     NUMERIC(8,4) NOT NULL DEFAULT 0,
    valor_utilidad          NUMERIC(16,2) NOT NULL DEFAULT 0,
    valor_impuestos         NUMERIC(16,2) NOT NULL DEFAULT 0,
    valor_total             NUMERIC(16,2) NOT NULL DEFAULT 0,
    observaciones           TEXT,
    creado_por              BIGINT REFERENCES seguridad.usuario(id),
    estado                  VARCHAR(20) NOT NULL DEFAULT 'BORRADOR',
    CONSTRAINT uq_presupuesto_version UNIQUE (presupuesto_id, numero_version),
    CONSTRAINT ck_presupuesto_version_numero CHECK (numero_version > 0),
    CONSTRAINT ck_presupuesto_version_porcentajes CHECK
        (porcentaje_administracion >= 0 AND porcentaje_imprevistos >= 0
         AND porcentaje_utilidad >= 0),
    CONSTRAINT ck_presupuesto_version_valores CHECK
        (costo_materiales >= 0 AND costo_mano_obra >= 0
         AND costo_equipos >= 0 AND costo_otros >= 0
         AND costo_directo >= 0 AND valor_administracion >= 0
         AND valor_imprevistos >= 0 AND valor_utilidad >= 0
         AND valor_impuestos >= 0 AND valor_total >= 0),
    CONSTRAINT ck_presupuesto_version_estado CHECK
        (estado IN ('BORRADOR','EN_REVISION','APROBADO','RECHAZADO','CERRADO'))
);

CREATE TABLE presupuestos.presupuesto_detalle (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    presupuesto_version_id  BIGINT NOT NULL REFERENCES presupuestos.presupuesto_version(id) ON DELETE CASCADE,
    actividad_id            BIGINT REFERENCES catalogos.actividad(id),
    apu_id                  BIGINT REFERENCES costos.apu(id),
    codigo                  VARCHAR(30),
    descripcion             VARCHAR(250) NOT NULL,
    unidad_medida_id        BIGINT NOT NULL REFERENCES catalogos.unidad_medida(id),
    cantidad                NUMERIC(16,5) NOT NULL,
    precio_unitario         NUMERIC(16,2) NOT NULL,
    costo_total             NUMERIC(16,2) NOT NULL,
    orden                   INTEGER,
    observaciones           TEXT,
    CONSTRAINT ck_presupuesto_detalle_valores CHECK
        (cantidad >= 0 AND precio_unitario >= 0 AND costo_total >= 0)
);

CREATE TABLE presupuestos.presupuesto_detalle_recurso (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    presupuesto_detalle_id  BIGINT NOT NULL REFERENCES presupuestos.presupuesto_detalle(id) ON DELETE CASCADE,
    recurso_id              BIGINT REFERENCES recursos.recurso(id),
    precio_recurso_id       BIGINT REFERENCES costos.precio_recurso(id),
    codigo_recurso          VARCHAR(30),
    nombre_recurso          VARCHAR(180) NOT NULL,
    unidad_medida_id        BIGINT NOT NULL REFERENCES catalogos.unidad_medida(id),
    cantidad_unitaria       NUMERIC(16,6) NOT NULL,
    cantidad_total          NUMERIC(16,6) NOT NULL,
    precio_unitario         NUMERIC(16,2) NOT NULL,
    costo_total             NUMERIC(16,2) NOT NULL,
    CONSTRAINT ck_presupuesto_detalle_recurso_valores CHECK
        (cantidad_unitaria >= 0 AND cantidad_total >= 0
         AND precio_unitario >= 0 AND costo_total >= 0)
);

-- ---------------------------------------------------------------------------
-- 9. DOCUMENTOS Y AUDITORIA
-- ---------------------------------------------------------------------------

CREATE TABLE auditoria.documento (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proyecto_id         BIGINT NOT NULL REFERENCES proyectos.proyecto(id) ON DELETE CASCADE,
    plano_id            BIGINT REFERENCES construccion.plano(id) ON DELETE SET NULL,
    tipo_documento      VARCHAR(30) NOT NULL,
    nombre_archivo      VARCHAR(250) NOT NULL,
    ubicacion_archivo   TEXT NOT NULL,
    extension           VARCHAR(15),
    tamano_bytes        BIGINT,
    hash_archivo        VARCHAR(128),
    cargado_por         BIGINT REFERENCES seguridad.usuario(id),
    fecha_carga         TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_documento_tamano CHECK (tamano_bytes IS NULL OR tamano_bytes >= 0)
);

CREATE TABLE auditoria.auditoria (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id          BIGINT REFERENCES seguridad.empresa(id),
    usuario_id          BIGINT REFERENCES seguridad.usuario(id),
    tabla_afectada      VARCHAR(100) NOT NULL,
    registro_id         BIGINT NOT NULL,
    operacion           VARCHAR(20) NOT NULL,
    valores_anteriores  JSONB,
    valores_nuevos      JSONB,
    direccion_ip        INET,
    fecha_operacion     TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_auditoria_operacion CHECK
        (operacion IN ('INSERT','UPDATE','DELETE','APROBACION','CIERRE'))
);

-- ---------------------------------------------------------------------------
-- 10. INDICES ADICIONALES
-- ---------------------------------------------------------------------------

CREATE INDEX ix_empresa_usuario_usuario ON seguridad.empresa_usuario(usuario_id);
CREATE INDEX ix_cliente_empresa ON proyectos.cliente(empresa_id);
CREATE INDEX ix_proyecto_empresa_estado ON proyectos.proyecto(empresa_id, estado);
CREATE INDEX ix_plano_proyecto ON construccion.plano(proyecto_id);
CREATE INDEX ix_piso_proyecto ON construccion.piso(proyecto_id);
CREATE INDEX ix_espacio_piso ON construccion.espacio(piso_id);
CREATE INDEX ix_elemento_espacio ON construccion.elemento(espacio_id);
CREATE INDEX ix_elemento_piso ON construccion.elemento(piso_id);
CREATE INDEX ix_medida_elemento ON construccion.medida(elemento_id);
CREATE INDEX ix_cantidad_proyecto ON construccion.cantidad_obra(proyecto_id);
CREATE INDEX ix_actividad_capitulo ON catalogos.actividad(capitulo_id);
CREATE INDEX ix_recurso_tipo ON recursos.recurso(tipo_recurso);
CREATE INDEX ix_apu_actividad ON costos.apu(actividad_id);
CREATE INDEX ix_apu_detalle_apu ON costos.apu_detalle(apu_id);
CREATE INDEX ix_presupuesto_proyecto ON presupuestos.presupuesto(proyecto_id);
CREATE INDEX ix_presupuesto_version_cabecera ON presupuestos.presupuesto_version(presupuesto_id);
CREATE INDEX ix_presupuesto_detalle_version ON presupuestos.presupuesto_detalle(presupuesto_version_id);
CREATE INDEX ix_auditoria_fecha ON auditoria.auditoria(fecha_operacion DESC);

-- ---------------------------------------------------------------------------
-- 11. FUNCIONES Y TRIGGERS DE AUDITORIA
-- La aplicacion puede establecer app.usuario_id y app.empresa_id por sesion.
-- No confiar en estos valores sin autenticar la sesion desde el backend.
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION auditoria.fn_registrar_cambio()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_usuario_id BIGINT;
    v_empresa_id BIGINT;
    v_registro_id BIGINT;
    v_anterior JSONB;
    v_nuevo JSONB;
    v_operacion VARCHAR(20);
BEGIN
    BEGIN
        v_usuario_id := NULLIF(current_setting('app.usuario_id', TRUE), '')::BIGINT;
    EXCEPTION WHEN OTHERS THEN
        v_usuario_id := NULL;
    END;

    BEGIN
        v_empresa_id := NULLIF(current_setting('app.empresa_id', TRUE), '')::BIGINT;
    EXCEPTION WHEN OTHERS THEN
        v_empresa_id := NULL;
    END;

    IF TG_OP = 'INSERT' THEN
        v_nuevo := to_jsonb(NEW);
        v_registro_id := (v_nuevo ->> 'id')::BIGINT;
        v_operacion := 'INSERT';
    ELSIF TG_OP = 'UPDATE' THEN
        v_anterior := to_jsonb(OLD);
        v_nuevo := to_jsonb(NEW);
        v_registro_id := COALESCE(
            NULLIF(v_nuevo ->> 'id', '')::BIGINT,
            NULLIF(v_anterior ->> 'id', '')::BIGINT
        );
        v_operacion := 'UPDATE';
    ELSE
        v_anterior := to_jsonb(OLD);
        v_registro_id := (v_anterior ->> 'id')::BIGINT;
        v_operacion := 'DELETE';
    END IF;

    INSERT INTO auditoria.auditoria (
        empresa_id, usuario_id, tabla_afectada, registro_id,
        operacion, valores_anteriores, valores_nuevos
    )
    VALUES (
        v_empresa_id, v_usuario_id, TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME,
        COALESCE(v_registro_id, 0), v_operacion, v_anterior, v_nuevo
    );

    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER tr_auditoria_proyecto
AFTER INSERT OR UPDATE OR DELETE ON proyectos.proyecto
FOR EACH ROW EXECUTE FUNCTION auditoria.fn_registrar_cambio();

CREATE TRIGGER tr_auditoria_presupuesto
AFTER INSERT OR UPDATE OR DELETE ON presupuestos.presupuesto
FOR EACH ROW EXECUTE FUNCTION auditoria.fn_registrar_cambio();

CREATE TRIGGER tr_auditoria_presupuesto_version
AFTER INSERT OR UPDATE OR DELETE ON presupuestos.presupuesto_version
FOR EACH ROW EXECUTE FUNCTION auditoria.fn_registrar_cambio();

-- ---------------------------------------------------------------------------
-- 12. VISTAS DE CONSULTA
-- ---------------------------------------------------------------------------

CREATE OR REPLACE VIEW costos.vw_apu_resumen AS
SELECT
    a.id AS apu_id,
    a.actividad_id,
    act.codigo AS actividad_codigo,
    act.nombre AS actividad_nombre,
    a.version,
    a.unidad_medida_id,
    COALESCE(SUM(d.costo_total) FILTER (WHERE r.tipo_recurso = 'MATERIAL'), 0)
        AS total_materiales_detalle,
    COALESCE(SUM(d.costo_total) FILTER (WHERE r.tipo_recurso = 'MANO_OBRA'), 0)
        AS total_mano_obra_detalle,
    COALESCE(SUM(d.costo_total) FILTER (WHERE r.tipo_recurso = 'EQUIPO'), 0)
        AS total_equipos_detalle,
    COALESCE(SUM(d.costo_total) FILTER (WHERE r.tipo_recurso = 'OTRO'), 0)
        AS total_otros_detalle,
    COALESCE(SUM(d.costo_total), 0) AS total_detalle,
    a.aprobado,
    a.activo
FROM costos.apu a
JOIN catalogos.actividad act ON act.id = a.actividad_id
LEFT JOIN costos.apu_detalle d ON d.apu_id = a.id
LEFT JOIN recursos.recurso r ON r.id = d.recurso_id
GROUP BY a.id, a.actividad_id, act.codigo, act.nombre, a.version,
         a.unidad_medida_id, a.aprobado, a.activo;

CREATE OR REPLACE VIEW presupuestos.vw_presupuesto_resumen AS
SELECT
    p.id AS presupuesto_id,
    p.codigo,
    p.nombre,
    p.proyecto_id,
    pv.id AS presupuesto_version_id,
    pv.numero_version,
    pv.fecha_version,
    pv.costo_directo,
    pv.valor_administracion,
    pv.valor_imprevistos,
    pv.valor_utilidad,
    pv.valor_impuestos,
    pv.valor_total,
    pv.estado
FROM presupuestos.presupuesto p
JOIN presupuestos.presupuesto_version pv ON pv.presupuesto_id = p.id;

CREATE OR REPLACE VIEW construccion.vw_espacios_resumen AS
SELECT
    pr.id AS proyecto_id,
    pr.nombre AS proyecto,
    pi.id AS piso_id,
    pi.numero_piso,
    e.id AS espacio_id,
    e.codigo,
    e.nombre AS espacio,
    e.tipo_espacio,
    e.largo_m,
    e.ancho_m,
    e.altura_m,
    e.area_m2,
    e.perimetro_ml
FROM proyectos.proyecto pr
JOIN construccion.piso pi ON pi.proyecto_id = pr.id
JOIN construccion.espacio e ON e.piso_id = pi.id;

-- ---------------------------------------------------------------------------
-- 13. DATOS MAESTROS INICIALES
-- ---------------------------------------------------------------------------

INSERT INTO seguridad.rol (codigo, nombre, descripcion) VALUES
('ADMINISTRADOR', 'Administrador', 'Administra empresa, usuarios y catálogos'),
('PROFESIONAL', 'Profesional', 'Revisa y valida información técnica'),
('OPERADOR', 'Operador', 'Registra proyectos, medidas y presupuestos'),
('CONSULTA', 'Consulta', 'Consulta proyectos e informes')
ON CONFLICT (codigo) DO NOTHING;

INSERT INTO proyectos.tipo_obra (codigo, nombre, descripcion) VALUES
('CONSTRUCCION_NUEVA', 'Construcción nueva', 'Construcción de una edificación nueva'),
('REMODELACION', 'Remodelación', 'Intervención de una edificación existente'),
('AMPLIACION', 'Ampliación', 'Aumento del área construida'),
('ADECUACION', 'Adecuación', 'Adaptación de espacios existentes'),
('REPARACION', 'Reparación', 'Reparaciones puntuales')
ON CONFLICT (codigo) DO NOTHING;

INSERT INTO catalogos.unidad_medida (codigo, nombre, simbolo, tipo_magnitud) VALUES
('M', 'Metro', 'm', 'LONGITUD'),
('M2', 'Metro cuadrado', 'm2', 'AREA'),
('M3', 'Metro cúbico', 'm3', 'VOLUMEN'),
('KG', 'Kilogramo', 'kg', 'MASA'),
('TON', 'Tonelada', 't', 'MASA'),
('UND', 'Unidad', 'und', 'UNIDAD'),
('GL', 'Global', 'gl', 'UNIDAD'),
('JOR', 'Jornal', 'jor', 'TIEMPO'),
('H', 'Hora', 'h', 'TIEMPO'),
('LT', 'Litro', 'l', 'VOLUMEN'),
('BTO', 'Bulto', 'bto', 'UNIDAD'),
('ML', 'Metro lineal', 'ml', 'LONGITUD')
ON CONFLICT (codigo) DO NOTHING;

INSERT INTO catalogos.capitulo (empresa_id, codigo, nombre, orden) VALUES
(NULL, '01', 'Preliminares', 1),
(NULL, '02', 'Demoliciones', 2),
(NULL, '03', 'Excavaciones', 3),
(NULL, '04', 'Cimentación', 4),
(NULL, '05', 'Estructura', 5),
(NULL, '06', 'Mampostería', 6),
(NULL, '07', 'Pañetes', 7),
(NULL, '08', 'Cubiertas', 8),
(NULL, '09', 'Instalaciones hidráulicas y sanitarias', 9),
(NULL, '10', 'Instalaciones eléctricas', 10),
(NULL, '11', 'Pisos y enchapes', 11),
(NULL, '12', 'Carpintería', 12),
(NULL, '13', 'Pintura', 13),
(NULL, '14', 'Acabados', 14)
ON CONFLICT DO NOTHING;

INSERT INTO catalogos.formula_calculo
    (codigo, nombre, descripcion, expresion, unidad_resultado_id, parametros)
SELECT 'AREA_RECTANGULO', 'Área de rectángulo',
       'Largo por ancho', 'LARGO * ANCHO', u.id,
       '{"parametros":["LARGO","ANCHO"]}'::JSONB
FROM catalogos.unidad_medida u WHERE u.codigo = 'M2'
ON CONFLICT (codigo) DO NOTHING;

INSERT INTO catalogos.formula_calculo
    (codigo, nombre, descripcion, expresion, unidad_resultado_id, parametros)
SELECT 'PERIMETRO_RECTANGULO', 'Perímetro de rectángulo',
       'Dos veces la suma de largo y ancho', '2 * (LARGO + ANCHO)', u.id,
       '{"parametros":["LARGO","ANCHO"]}'::JSONB
FROM catalogos.unidad_medida u WHERE u.codigo = 'M'
ON CONFLICT (codigo) DO NOTHING;

INSERT INTO catalogos.formula_calculo
    (codigo, nombre, descripcion, expresion, unidad_resultado_id, parametros)
SELECT 'AREA_MURO', 'Área bruta de muro',
       'Longitud por altura', 'LARGO * ALTURA', u.id,
       '{"parametros":["LARGO","ALTURA"]}'::JSONB
FROM catalogos.unidad_medida u WHERE u.codigo = 'M2'
ON CONFLICT (codigo) DO NOTHING;

INSERT INTO catalogos.formula_calculo
    (codigo, nombre, descripcion, expresion, unidad_resultado_id, parametros)
SELECT 'VOLUMEN_PRISMA', 'Volumen de prisma rectangular',
       'Largo por ancho por altura', 'LARGO * ANCHO * ALTURA', u.id,
       '{"parametros":["LARGO","ANCHO","ALTURA"]}'::JSONB
FROM catalogos.unidad_medida u WHERE u.codigo = 'M3'
ON CONFLICT (codigo) DO NOTHING;

-- ---------------------------------------------------------------------------
-- 14. COMENTARIOS DE DOCUMENTACION
-- ---------------------------------------------------------------------------

COMMENT ON SCHEMA seguridad IS 'Empresas, usuarios y roles de acceso';
COMMENT ON SCHEMA proyectos IS 'Clientes, tipos de obra y proyectos';
COMMENT ON SCHEMA construccion IS 'Planos, pisos, espacios, elementos, medidas y cantidades';
COMMENT ON SCHEMA catalogos IS 'Unidades, capítulos, actividades y fórmulas';
COMMENT ON SCHEMA recursos IS 'Materiales, mano de obra, equipos y recursos';
COMMENT ON SCHEMA costos IS 'Fuentes de precios, precios históricos y análisis unitarios';
COMMENT ON SCHEMA presupuestos IS 'Presupuestos, versiones y detalles';
COMMENT ON SCHEMA auditoria IS 'Documentos y registro de operaciones';

COMMENT ON TABLE construccion.cantidad_obra IS
'Conserva cantidades calculadas y ajustadas; cantidad_final es la cantidad presupuestada.';
COMMENT ON TABLE costos.precio_recurso IS
'Histórico de precios por recurso, fuente, ciudad y periodo de vigencia.';
COMMENT ON TABLE presupuestos.presupuesto_version IS
'Fotografía económica de una versión del presupuesto.';
COMMENT ON TABLE presupuestos.presupuesto_detalle_recurso IS
'Fotografía de los recursos y precios que componen cada actividad presupuestada.';

COMMIT;

-- ---------------------------------------------------------------------------
-- 15. CONSULTAS RAPIDAS DE VERIFICACION
-- ---------------------------------------------------------------------------
-- SELECT table_schema, table_name
-- FROM information_schema.tables
-- WHERE table_schema IN
-- ('seguridad','proyectos','construccion','catalogos',
--  'recursos','costos','presupuestos','auditoria')
--   AND table_type = 'BASE TABLE'
-- ORDER BY table_schema, table_name;
--
-- SELECT * FROM catalogos.unidad_medida ORDER BY id;
-- SELECT * FROM catalogos.capitulo ORDER BY orden;
-- SELECT * FROM proyectos.tipo_obra ORDER BY id;
