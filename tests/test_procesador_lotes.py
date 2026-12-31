
from contextlib import nullcontext, contextmanager
from unittest.mock import MagicMock, patch
from types import SimpleNamespace
import pytest
from app.excepciones import ErrorPersistencia

from app.motor.procesador_lotes import (
    procesar_lote_calculo
)

from app.motor.procesador_lotes import (
    validar_asignaciones_actividades
)

from decimal import Decimal


def crear_elemento_falso(elemento_id=1):
    return SimpleNamespace(
        id=elemento_id,
        tipo_elemento="MURO",
        largo_m=Decimal("4.00"),
        ancho_m=None,
        altura_m=Decimal("2.50"),
        espesor_m=Decimal("0.12"),
        cantidad=Decimal("1"),
        estado_elemento="NUEVO",
        snapshot={
            "proyecto": {"id": 1},
            "elemento": {"id": elemento_id}
        }
    )

def crear_actividad_falsa():
    return {
        "actividad_id": 1,
        "actividad_codigo": "MAM_MURO_001",
        "actividad_nombre": "Levantamiento de muro",
        "actividad_unidad_id": 2,
        "actividad_unidad_codigo": "M2",
        "actividad_magnitud": "AREA",
        "formula_id": None,
        "formula_codigo": None,
        "regla_codigo": "REG_MAM_MURO_001",
        "tipo_regla": "ESPECIAL"
    }

@pytest.fixture(autouse=True)
def conexion_procesamiento_simulada(monkeypatch):

    conexion_falsa = MagicMock()

    conexion_falsa.transaction.return_value = nullcontext()

    @contextmanager
    def administrar_conexion(conexion=None):
        yield conexion_falsa

    monkeypatch.setattr(
        "app.motor.procesador_lotes.conexion_para_procesamiento",
        administrar_conexion
    )

def crear_resultado_falso(
    elemento_id=1,
    actividad_codigo="MAM_MURO_001"
):
    """
    Construye un resultado simulado del motor.
    """

    from types import SimpleNamespace

    return SimpleNamespace(
        elemento_id=elemento_id,
        actividad_codigo=actividad_codigo,
        cantidad_calculada=Decimal("8.91"),
        cantidad_ajustada=None,
        cantidad_final=Decimal("8.91"),
        unidad="M2",
        parametros={
            "area_bruta": 12.0,
            "area_vanos": 3.09,
            "area_neta": 8.91
        },
        observaciones="Prueba automatizada"
    )


def crear_lote_falso(estado="PROCESANDO"):
    return {
        "id": 100,
        "proyecto_id": 1,
        "estado": estado,
        "version_motor": "0.1.0"
    }


def crear_lote_finalizado_falso():
    return {
        "id": 100,
        "proyecto_id": 1,
        "estado": "FINALIZADO",
        "version_motor": "0.1.0",
        "total_elementos": 1,
        "total_resultados": 1
    }


def test_procesamiento_exitoso():

    elementos = [
        crear_elemento_falso(1)
    ]

    actividades = {
        1: "MAM_MURO_001"
    }

    resultado_motor = [
        crear_resultado_falso()
    ]

    with patch(
        "app.motor.procesador_lotes.consultar_elementos_proyecto",
        return_value=elementos
    ), patch(
        "app.motor.procesador_lotes.crear_lote_calculo",
        return_value=crear_lote_falso()
    ), patch(
        "app.motor.procesador_lotes.calcular_proyecto_con_actividades",
        return_value=resultado_motor
    ), patch(
        "app.motor.procesador_lotes.consultar_actividad_activa",
        return_value={
            "actividad_id": 1,
            "actividad_codigo": "MAM_MURO_001",
            "actividad_nombre": "Levantamiento de muro",
            "actividad_unidad_id": 2,
            "actividad_unidad_codigo": "M2",
            "actividad_magnitud": "AREA",
            "formula_id": None,
            "formula_codigo": None,
            "regla_codigo": "REG_MAM_MURO_001",
            "tipo_regla": "ESPECIAL"
        }
    ), patch(
        "app.motor.procesador_lotes.guardar_y_finalizar_lote",
        return_value=crear_lote_finalizado_falso()
    ) as guardar:

        resultado = procesar_lote_calculo(
            proyecto_id=1,
            actividades_por_elemento=actividades
        )

        assert resultado["lote"]["estado"] == "FINALIZADO"
        assert resultado["total_resultados_calculados"] == 1
        guardar.assert_called_once()


def test_proyecto_sin_elementos():

    with patch(
        "app.motor.procesador_lotes.consultar_elementos_proyecto",
        return_value=[]
    ):

        with pytest.raises(
            ValueError,
            match="no tiene elementos"
        ):

            procesar_lote_calculo(
                proyecto_id=1,
                actividades_por_elemento={}
            )


def test_error_durante_el_calculo():

    with patch(
        "app.motor.procesador_lotes.consultar_elementos_proyecto",
        return_value=[crear_elemento_falso(1)]
    ), patch(
        "app.motor.procesador_lotes.consultar_actividad_activa",
        return_value=crear_actividad_falsa()
    ), patch(
        "app.motor.procesador_lotes.crear_lote_calculo",
        return_value=crear_lote_falso()
    ), patch(
        "app.motor.procesador_lotes.calcular_proyecto_con_actividades",
        side_effect=ValueError("Error simulado de cálculo")
    ), patch(
        "app.motor.procesador_lotes.marcar_lote_error"
    ) as marcar_error:

        with pytest.raises(
            ValueError,
            match="Error simulado"
        ):

            procesar_lote_calculo(
                proyecto_id=1,
                actividades_por_elemento={
                    1: "MAM_MURO_001"
                }
            )

        marcar_error.assert_called_once()


def test_falla_registro_error_lote_conserva_error_original():

    error_calculo = ValueError("Error original del cálculo")
    error_registro = RuntimeError("Error al registrar estado ERROR")

    with patch(
        "app.motor.procesador_lotes.consultar_elementos_proyecto",
        return_value=[crear_elemento_falso(1)]
    ), patch(
        "app.motor.procesador_lotes.consultar_actividad_activa",
        return_value=crear_actividad_falsa()
    ), patch(
        "app.motor.procesador_lotes.crear_lote_calculo",
        return_value=crear_lote_falso()
    ), patch(
        "app.motor.procesador_lotes.calcular_proyecto_con_actividades",
        side_effect=error_calculo
    ), patch(
        "app.motor.procesador_lotes.marcar_lote_error",
        side_effect=error_registro
    ) as marcar_error:

        with pytest.raises(ErrorPersistencia) as captura:

            procesar_lote_calculo(
                proyecto_id=1,
                actividades_por_elemento={
                    1: "MAM_MURO_001"
                }
            )

        # Verificar que se intentó registrar el error.
        marcar_error.assert_called_once()

        # Verificar que se generó el error combinado.
        assert "Error original del cálculo" in str(captura.value)
        assert "Error al registrar estado ERROR" in str(captura.value)

        # Verificar que se conserva la excepción original.
        assert captura.value.__cause__ is error_calculo

def test_error_durante_la_persistencia():

    with patch(
        "app.motor.procesador_lotes.consultar_elementos_proyecto",
        return_value=[crear_elemento_falso(1)]
    ), patch(
        "app.motor.procesador_lotes.crear_lote_calculo",
        return_value=crear_lote_falso()
    ), patch(
        "app.motor.procesador_lotes.calcular_proyecto_con_actividades",
        return_value=[crear_resultado_falso()]
    ), patch(
        "app.motor.procesador_lotes.consultar_actividad_activa",
        return_value=crear_actividad_falsa()
    ), patch(
        "app.motor.procesador_lotes.guardar_y_finalizar_lote",
        side_effect=RuntimeError("Error de persistencia")
    ), patch(
        "app.motor.procesador_lotes.marcar_lote_error"
    ) as marcar_error:

        with pytest.raises(
            RuntimeError,
            match="Error de persistencia"
        ):

            procesar_lote_calculo(
                proyecto_id=1,
                actividades_por_elemento={
                    1: "MAM_MURO_001"
                }
            )

        marcar_error.assert_called_once()


def test_elemento_sin_actividad_asignada():
    elementos = [
        crear_elemento_falso(1),
        crear_elemento_falso(2)
    ]

    actividades = {
        1: "MAM_MURO_001"
    }

    with pytest.raises(
        ValueError,
        match="Elementos sin actividad asignada"
    ):
        validar_asignaciones_actividades(elementos, actividades)


def test_asignacion_a_elemento_ajeno_al_proyecto():
    elementos = [
        crear_elemento_falso(1),
        crear_elemento_falso(2)
    ]

    actividades = {
        1: "MAM_MURO_001",
        2: "MAM_MURO_001",
        999: "MAM_MURO_001"
    }

    with pytest.raises(
        ValueError,
        match="Elementos ajenos al proyecto"
    ):
        validar_asignaciones_actividades(elementos, actividades)


def test_codigo_actividad_invalido():
    elementos = [
        crear_elemento_falso(1),
        crear_elemento_falso(2)
    ]

    actividades = {
        1: "MAM_MURO_001",
        2: " "
    }

    with pytest.raises(
        ValueError,
        match="Códigos de actividad vacíos o inválidos"
    ):
        validar_asignaciones_actividades(elementos, actividades)


def test_actividad_inexistente_no_crea_lote():

    with patch(
        "app.motor.procesador_lotes.consultar_elementos_proyecto",
        return_value=[crear_elemento_falso(1)]
    ), patch(
        "app.motor.procesador_lotes.consultar_actividad_activa",
        side_effect=ValueError(
            "No existe una actividad activa con ese código"
        )
    ), patch(
        "app.motor.procesador_lotes.crear_lote_calculo"
    ) as crear_lote:

        with pytest.raises(
            ValueError,
            match="No existe una actividad activa"
        ):
            procesar_lote_calculo(
                proyecto_id=1,
                actividades_por_elemento={
                    1: "ACTIVIDAD_INEXISTENTE"
                }
            )

        crear_lote.assert_not_called()


def test_actividad_inactiva_no_crea_lote():

    with patch(
        "app.motor.procesador_lotes.consultar_elementos_proyecto",
        return_value=[crear_elemento_falso(1)]
    ), patch(
        "app.motor.procesador_lotes.consultar_actividad_activa",
        side_effect=ValueError(
            "La actividad está inactiva o no tiene regla vigente"
        )
    ), patch(
        "app.motor.procesador_lotes.crear_lote_calculo"
    ) as crear_lote:

        with pytest.raises(
            ValueError,
            match="actividad está inactiva"
        ):
            procesar_lote_calculo(
                proyecto_id=1,
                actividades_por_elemento={
                    1: "MAM_MURO_001"
                }
            )

        crear_lote.assert_not_called()

from app.repositorios.lotes_calculo import (
    validar_resultados_sin_duplicados
)


def test_rechazar_resultados_duplicados():

    resultados = [
        {
            "elemento_id": 1,
            "actividad_id": 1
        },
        {
            "elemento_id": 1,
            "actividad_id": 1
        }
    ]

    with pytest.raises(
        ValueError,
        match="Resultado duplicado"
    ):
        validar_resultados_sin_duplicados(resultados)


def test_permitir_actividades_distintas_y_elementos_distintos():

    resultados = [
        {
            "elemento_id": 1,
            "actividad_id": 1
        },
        {
            "elemento_id": 1,
            "actividad_id": 2
        },
        {
            "elemento_id": 2,
            "actividad_id": 1
        }
    ]

    # No debe generar ninguna excepción.
    validar_resultados_sin_duplicados(resultados)
