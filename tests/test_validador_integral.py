
from decimal import Decimal
from types import SimpleNamespace

from app.motor.validador_integral import (
    validar_entrada_presupuesto,
    validar_actividades_presupuesto,
    validar_resultados_presupuesto,
)


def crear_elemento(
    elemento_id=1,
    tipo="MURO",
    largo=Decimal("4.00"),
    ancho=None,
    altura=Decimal("2.50"),
    cantidad=Decimal("1"),
    estado="NUEVO"
):
    return SimpleNamespace(
        id=elemento_id,
        tipo_elemento=tipo,
        largo_m=largo,
        ancho_m=ancho,
        altura_m=altura,
        espesor_m=None,
        cantidad=cantidad,
        estado_elemento=estado,
        snapshot={
            "proyecto": {"id": 1},
            "elemento": {"id": elemento_id}
        }
    )


def crear_resultado(
    elemento_id=1,
    actividad_codigo="MAM_MURO_001",
    calculada=Decimal("10.0000"),
    ajustada=None,
    final=Decimal("10.0000"),
    unidad="M2",
    parametros=None,
    observaciones="Prueba automatizada"
):
    return SimpleNamespace(
        elemento_id=elemento_id,
        actividad_codigo=actividad_codigo,
        cantidad_calculada=calculada,
        cantidad_ajustada=ajustada,
        cantidad_final=final,
        unidad=unidad,
        parametros=parametros if parametros is not None else {},
        observaciones=observaciones
    )


# --------------------------------------------------
# PRUEBAS DE ENTRADA
# --------------------------------------------------

def test_entrada_valida():

    elementos = [crear_elemento()]

    actividades = {
        1: "MAM_MURO_001"
    }

    informe = validar_entrada_presupuesto(
        elementos,
        actividades
    )

    assert informe.aprobado is True
    assert informe.estado.value == "APROBADO"
    assert len(informe.errores) == 0


def test_entrada_sin_elementos():

    informe = validar_entrada_presupuesto(
        [],
        {}
    )

    assert informe.aprobado is False
    assert informe.estado.value == "RECHAZADO"


def test_elemento_con_dimension_obligatoria_faltante():

    elemento = crear_elemento(
        largo=None
    )

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-DIM-003"
        for hallazgo in informe.errores
    )


def test_elemento_con_dimension_negativa():

    elemento = crear_elemento(
        largo=Decimal("-4.00")
    )

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-DIM-002"
        for hallazgo in informe.errores
    )


def test_elemento_sin_actividad():

    informe = validar_entrada_presupuesto(
        [crear_elemento()],
        {}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ACT-001"
        for hallazgo in informe.errores
    )


def test_snapshot_invalido_genera_advertencia():

    elemento = crear_elemento()
    elemento.snapshot = None

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is True
    assert len(informe.advertencias) == 1
    assert informe.estado.value == "APROBADO_CON_ADVERTENCIAS"


# --------------------------------------------------
# PRUEBAS DE ACTIVIDADES
# --------------------------------------------------

def test_actividad_especial_valida():

    actividad = {
        "actividad_codigo": "MAM_MURO_001",
        "regla_codigo": "REG_MAM_MURO_001",
        "tipo_regla": "ESPECIAL"
    }

    informe = validar_actividades_presupuesto({
        "MAM_MURO_001": actividad
    })

    assert informe.aprobado is True
    assert len(informe.errores) == 0


def test_actividad_sin_codigo():

    actividad = {
        "actividad_codigo": "",
        "regla_codigo": "REG_MAM_MURO_001",
        "tipo_regla": "ESPECIAL"
    }

    informe = validar_actividades_presupuesto({
        "MAM_MURO_001": actividad
    })

    assert informe.aprobado is False
    assert len(informe.errores) == 1


def test_formula_con_unidad_incompatible():

    actividad = {
        "actividad_codigo": "PIS_AREA_001",
        "regla_codigo": "REG_PIS_AREA_001",
        "tipo_regla": "FORMULA",
        "formula_codigo": "AREA_RECTANGULO",
        "formula_activa": True,
        "actividad_unidad_codigo": "M2",
        "formula_unidad_codigo": "M3",
        "actividad_magnitud": "AREA",
        "formula_magnitud": "VOLUMEN"
    }

    informe = validar_actividades_presupuesto({
        "PIS_AREA_001": actividad
    })

    assert informe.aprobado is False
    assert len(informe.errores) >= 1


# --------------------------------------------------
# PRUEBAS DE RESULTADOS
# --------------------------------------------------

def test_resultado_valido():

    resultado = crear_resultado()

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is True
    assert len(informe.errores) == 0


def test_resultado_con_cantidad_negativa():

    resultado = crear_resultado(
        calculada=Decimal("-5"),
        final=Decimal("-5")
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False
    assert len(informe.errores) >= 1


def test_resultado_con_cantidad_float():

    resultado = crear_resultado(
        calculada=10.0,
        final=Decimal("10")
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False


def test_resultados_duplicados():

    resultados = [
        crear_resultado(),
        crear_resultado()
    ]

    informe = validar_resultados_presupuesto(
        resultados
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-RES-004"
        for hallazgo in informe.errores
    )


def test_ajuste_correctamente_reflejado():

    resultado = crear_resultado(
        calculada=Decimal("10"),
        ajustada=Decimal("9.5"),
        final=Decimal("9.5")
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is True


def test_ajuste_no_reflejado_en_cantidad_final():

    resultado = crear_resultado(
        calculada=Decimal("10"),
        ajustada=Decimal("9.5"),
        final=Decimal("10")
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-RES-007"
        for hallazgo in informe.errores
    )


def test_resultado_sin_unidad():

    resultado = crear_resultado(
        unidad=""
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-RES-009"
        for hallazgo in informe.errores
    )


def test_resultado_sin_parametros_dict():

    resultado = crear_resultado(
        parametros=None
    )

    resultado.parametros = None

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-RES-010"
        for hallazgo in informe.errores
    )

def test_elemento_con_identificador_cero():

    elemento = crear_elemento(elemento_id=0)

    informe = validar_entrada_presupuesto(
        [elemento],
        {0: "MAM_MURO_001"}
    )

    assert informe.aprobado is False


def test_elemento_con_cantidad_infinita():

    elemento = crear_elemento(
        cantidad=Decimal("Infinity")
    )

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False

def test_elemento_sin_tipo():

    elemento = crear_elemento(tipo="")

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-005"
        for hallazgo in informe.errores
    )

def test_elemento_con_identificador_texto():

    elemento = crear_elemento(elemento_id="ABC")

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-001"
        for hallazgo in informe.errores
    )

def test_elemento_con_identificador_decimal():

    elemento = crear_elemento(elemento_id=1.5)

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-001"
        for hallazgo in informe.errores
    )

def test_elemento_con_identificador_booleano():

    elemento = crear_elemento(elemento_id=True)

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-001"
        for hallazgo in informe.errores
    )

def test_elemento_con_identificador_none():

    elemento = crear_elemento(elemento_id=None)

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-001"
        for hallazgo in informe.errores
    )

def test_elemento_con_identificador_negativo():

    elemento = crear_elemento(elemento_id=-1)

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-001"
        for hallazgo in informe.errores
    )

def test_elementos_con_identificadores_duplicados():

    elemento_1 = crear_elemento(elemento_id=1)
    elemento_2 = crear_elemento(elemento_id=1)

    informe = validar_entrada_presupuesto(
        [elemento_1, elemento_2],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-003"
        for hallazgo in informe.errores
    )

def test_elemento_con_cantidad_cero():

    elemento = crear_elemento(
        cantidad=Decimal("0")
    )

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-004"
        for hallazgo in informe.errores
    )

def test_elemento_con_cantidad_negativa():

    elemento = crear_elemento(
        cantidad=Decimal("-2")
    )

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-004"
        for hallazgo in informe.errores
    )

def test_elemento_con_cantidad_float():

    elemento = crear_elemento(
        cantidad=2.5
    )

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-004"
        for hallazgo in informe.errores
    )

def test_elemento_con_cantidad_none():

    elemento = crear_elemento(
        cantidad=None
    )

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-004"
        for hallazgo in informe.errores
    )

def test_elemento_con_cantidad_nan():

    elemento = crear_elemento(
        cantidad=Decimal("NaN")
    )

    informe = validar_entrada_presupuesto(
        [elemento],
        {1: "MAM_MURO_001"}
    )

    assert informe.aprobado is False
    assert any(
        hallazgo.codigo == "VAL-ELE-004"
        for hallazgo in informe.errores
    )

def test_resultado_con_actividad_codigo_lista():

    resultado = crear_resultado(
        actividad_codigo=["MAM_MURO_001"]
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-003"
        for hallazgo in informe.errores
    )

def test_resultado_con_actividad_codigo_diccionario():

    resultado = crear_resultado(
        actividad_codigo={"codigo": "MAM_MURO_001"}
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-003"
        for hallazgo in informe.errores
    )

def test_resultado_con_actividad_codigo_numerico():

    resultado = crear_resultado(
        actividad_codigo=12345
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-003"
        for hallazgo in informe.errores
    )

def test_resultado_con_actividad_codigo_none():

    resultado = crear_resultado(
        actividad_codigo=None
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-003"
        for hallazgo in informe.errores
    )

def test_resultado_con_actividad_codigo_vacio():

    resultado = crear_resultado(
        actividad_codigo=""
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-003"
        for hallazgo in informe.errores
    )

def test_resultado_con_actividad_codigo_espacios():

    resultado = crear_resultado(
        actividad_codigo="   "
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-003"
        for hallazgo in informe.errores
    )

def test_resultado_con_elemento_id_none():

    resultado = crear_resultado(
        elemento_id=None
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-002"
        for hallazgo in informe.errores
    )

def test_resultado_con_elemento_id_booleano():

    resultado = crear_resultado(
        elemento_id=True
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-002"
        for hallazgo in informe.errores
    )

def test_resultado_con_elemento_id_negativo():

    resultado = crear_resultado(
        elemento_id=-1
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-002"
        for hallazgo in informe.errores
    )

def test_resultado_con_elemento_id_decimal():

    resultado = crear_resultado(
        elemento_id=1.5
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-002"
        for hallazgo in informe.errores
    )

def test_resultado_con_elemento_id_texto():

    resultado = crear_resultado(
        elemento_id="ABC"
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-002"
        for hallazgo in informe.errores
    )

def test_resultado_con_elemento_id_cero():

    resultado = crear_resultado(
        elemento_id=0
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-002"
        for hallazgo in informe.errores
    )

def test_resultados_con_identificadores_duplicados():

    resultado_1 = crear_resultado(
        elemento_id=1,
        actividad_codigo="MAM_MURO_001"
    )

    resultado_2 = crear_resultado(
        elemento_id=1,
        actividad_codigo="MAM_MURO_001"
    )

    informe = validar_resultados_presupuesto(
        [resultado_1, resultado_2]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-004"
        for hallazgo in informe.errores
    )

def test_resultado_con_cantidad_calculada_nan():

    resultado = crear_resultado(
        calculada=Decimal("NaN")
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-005"
        and hallazgo.campo == "cantidad_calculada"
        for hallazgo in informe.errores
    )

def test_resultado_con_cantidad_calculada_infinita():

    resultado = crear_resultado(
        calculada=Decimal("Infinity")
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-005"
        and hallazgo.campo == "cantidad_calculada"
        for hallazgo in informe.errores
    )

def test_resultado_con_cantidad_calculada_negativa():

    resultado = crear_resultado(
        calculada=Decimal("-5.0000")
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is False

    assert any(
        hallazgo.codigo == "VAL-RES-005"
        and hallazgo.campo == "cantidad_calculada"
        for hallazgo in informe.errores
    )

def test_resultado_con_cantidad_calculada_cero():

    resultado = crear_resultado(
        calculada=Decimal("0.0000")
    )

    informe = validar_resultados_presupuesto(
        [resultado]
    )

    assert informe.aprobado is True
    assert len(informe.errores) == 0

