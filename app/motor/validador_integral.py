
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from decimal import Decimal
from app.motor.validador import validar_elemento
from app.motor.validador_actividad import validar_actividad
from app.excepciones import ErrorActividad

class SeveridadValidacion(str, Enum):
    ERROR = "ERROR"
    ADVERTENCIA = "ADVERTENCIA"
    INFORMACION = "INFORMACION"


class EstadoValidacion(str, Enum):
    RECHAZADO = "RECHAZADO"
    APROBADO_CON_ADVERTENCIAS = "APROBADO_CON_ADVERTENCIAS"
    APROBADO = "APROBADO"


@dataclass
class HallazgoValidacion:
    codigo: str
    severidad: SeveridadValidacion
    etapa: str
    mensaje: str
    elemento_id: Optional[int] = None
    actividad_codigo: Optional[str] = None
    campo: Optional[str] = None

    def como_dict(self):
        return {
            "codigo": self.codigo,
            "severidad": self.severidad.value,
            "etapa": self.etapa,
            "elemento_id": self.elemento_id,
            "actividad_codigo": self.actividad_codigo,
            "campo": self.campo,
            "mensaje": self.mensaje
        }


@dataclass
class InformeValidacion:
    hallazgos: list = field(default_factory=list)

    @property
    def errores(self):
        return [
            h for h in self.hallazgos
            if h.severidad == SeveridadValidacion.ERROR
        ]

    @property
    def advertencias(self):
        return [
            h for h in self.hallazgos
            if h.severidad == SeveridadValidacion.ADVERTENCIA
        ]

    @property
    def informacion(self):
        return [
            h for h in self.hallazgos
            if h.severidad == SeveridadValidacion.INFORMACION
        ]

    @property
    def aprobado(self):
        return len(self.errores) == 0

    @property
    def estado(self):
        if self.errores:
            return EstadoValidacion.RECHAZADO

        if self.advertencias:
            return EstadoValidacion.APROBADO_CON_ADVERTENCIAS

        return EstadoValidacion.APROBADO

    def agregar(
        self,
        codigo,
        severidad,
        etapa,
        mensaje,
        elemento_id=None,
        actividad_codigo=None,
        campo=None
    ):
        hallazgo = HallazgoValidacion(
            codigo=codigo,
            severidad=SeveridadValidacion(severidad),
            etapa=etapa,
            mensaje=mensaje,
            elemento_id=elemento_id,
            actividad_codigo=actividad_codigo,
            campo=campo
        )

        self.hallazgos.append(hallazgo)

    def como_dict(self):
        return {
            "aprobado": self.aprobado,
            "estado": self.estado.value,
            "total_hallazgos": len(self.hallazgos),
            "errores": [
                h.como_dict() for h in self.errores
            ],
            "advertencias": [
                h.como_dict() for h in self.advertencias
            ],
            "informacion": [
                h.como_dict() for h in self.informacion
            ]
        }


def _validar_dimension(elemento, campo, informe):
    """
    Comprueba que una dimensión, cuando está informada,
    sea un Decimal finito y mayor que cero.
    """

    valor = getattr(elemento, campo, None)

    if valor is None:
        return

    if not isinstance(valor, Decimal):
        informe.agregar(
            codigo="VAL-DIM-001",
            severidad="ERROR",
            etapa="ENTRADA",
            mensaje=f"La dimensión {campo} debe ser Decimal.",
            elemento_id=getattr(elemento, "id", None),
            campo=campo
        )
        return

    if not valor.is_finite() or valor <= 0:
        informe.agregar(
            codigo="VAL-DIM-002",
            severidad="ERROR",
            etapa="ENTRADA",
            mensaje=f"La dimensión {campo} debe ser finita y mayor que cero.",
            elemento_id=getattr(elemento, "id", None),
            campo=campo
        )


def _validar_dimensiones_elemento(elemento, informe):
    """
    Valida las dimensiones generales y las requeridas
    para los tipos de elemento actualmente soportados.
    """

    elemento_id = getattr(elemento, "id", None)
    tipo = str(
        getattr(elemento, "tipo_elemento", "") or ""
    ).strip().upper()

    dimensiones = (
        "largo_m",
        "ancho_m",
        "altura_m",
        "espesor_m"
    )

    for campo in dimensiones:
        _validar_dimension(elemento, campo, informe)

    dimensiones_requeridas = {
        "MURO": ("largo_m", "altura_m"),
        "PISO": ("largo_m", "ancho_m")
    }

    for campo in dimensiones_requeridas.get(tipo, ()):
        if getattr(elemento, campo, None) is None:
            informe.agregar(
                codigo="VAL-DIM-003",
                severidad="ERROR",
                etapa="ENTRADA",
                mensaje=(
                    f"El elemento tipo {tipo} requiere "
                    f"la dimensión {campo}."
                ),
                elemento_id=elemento_id,
                campo=campo
            )


def validar_entrada_presupuesto(
    elementos,
    actividades_por_elemento
):
    """
    Valida los elementos y sus asignaciones antes del cálculo.

    Retorna un InformeValidacion.
    """

    informe = InformeValidacion()

    if not isinstance(elementos, (list, tuple)) or not elementos:
        informe.agregar(
            codigo="VAL-ENT-001",
            severidad="ERROR",
            etapa="ENTRADA",
            mensaje="El proyecto no contiene elementos válidos."
        )
        return informe

    if not isinstance(actividades_por_elemento, dict):
        informe.agregar(
            codigo="VAL-ENT-002",
            severidad="ERROR",
            etapa="ENTRADA",
            mensaje="Las asignaciones deben ser un diccionario."
        )
        return informe

    ids_elementos = []

    for elemento in elementos:
        elemento_id = getattr(elemento, "id", None)

        if (
            not isinstance(elemento_id, int)
            or isinstance(elemento_id, bool)
            or elemento_id <= 0
        ):
            informe.agregar(
                codigo="VAL-ELE-001",
                severidad="ERROR",
                etapa="ENTRADA",
                mensaje="El identificador del elemento no es válido.",
                elemento_id=elemento_id,
                campo="id"
            )
            continue

        ids_elementos.append(elemento_id)

        cantidad = getattr(elemento, "cantidad", None)

        cantidad_invalida = (
            not isinstance(cantidad, Decimal)
            or not cantidad.is_finite()
            or cantidad <= 0
        )

        if cantidad_invalida:
            informe.agregar(
                codigo="VAL-ELE-004",
                severidad="ERROR",
                etapa="ENTRADA",
                mensaje=(
                    "La cantidad del elemento debe ser "
                    "un Decimal finito y mayor que cero."
                ),
                elemento_id=elemento_id,
                campo="cantidad"
            )

        tipo_elemento = getattr(elemento, "tipo_elemento", None)

        tipo_invalido = (
            not isinstance(tipo_elemento, str)
            or not tipo_elemento.strip()
        )

        if tipo_invalido:
            informe.agregar(
                codigo="VAL-ELE-005",
                severidad="ERROR",
                etapa="ENTRADA",
                mensaje=(
                    "El tipo de elemento debe ser una cadena "
                    "de texto no vacía."
                ),
                elemento_id=elemento_id,
                campo="tipo_elemento"
            )

        elif not cantidad_invalida:
            try:
                validar_elemento(elemento)
            except (ValueError, TypeError, AttributeError) as error:
                informe.agregar(
                    codigo="VAL-ELE-002",
                    severidad="ERROR",
                    etapa="ENTRADA",
                    mensaje=str(error),
                    elemento_id=elemento_id,
                    campo="elemento"
                )

        _validar_dimensiones_elemento(elemento, informe)

        snapshot = getattr(elemento, "snapshot", None)

        if not isinstance(snapshot, dict):
            informe.agregar(
                codigo="VAL-TRA-001",
                severidad="ADVERTENCIA",
                etapa="ENTRADA",
                mensaje="El elemento no tiene un snapshot histórico válido.",
                elemento_id=elemento_id,
                campo="snapshot"
            )

    duplicados = {
        elemento_id
        for elemento_id in ids_elementos
        if ids_elementos.count(elemento_id) > 1
    }

    for elemento_id in sorted(duplicados):
        informe.agregar(
            codigo="VAL-ELE-003",
            severidad="ERROR",
            etapa="ENTRADA",
            mensaje="El identificador del elemento está duplicado.",
            elemento_id=elemento_id,
            campo="id"
        )

    ids_proyecto = set(ids_elementos)
    ids_asignados = set(actividades_por_elemento)

    for elemento_id in sorted(
        ids_proyecto - ids_asignados,
        key=str
    ):
        informe.agregar(
            codigo="VAL-ACT-001",
            severidad="ERROR",
            etapa="ENTRADA",
            mensaje="El elemento no tiene actividad asignada.",
            elemento_id=elemento_id,
            campo="actividad_codigo"
        )

    for elemento_id in sorted(
        ids_asignados - ids_proyecto,
        key=str
    ):
        informe.agregar(
            codigo="VAL-ACT-002",
            severidad="ERROR",
            etapa="ENTRADA",
            mensaje="La asignación corresponde a un elemento ajeno al proyecto.",
            elemento_id=elemento_id,
            campo="actividad_codigo"
        )

    for elemento_id, codigo in actividades_por_elemento.items():
        if not isinstance(codigo, str) or not codigo.strip():
            informe.agregar(
                codigo="VAL-ACT-003",
                severidad="ERROR",
                etapa="ENTRADA",
                mensaje="El código de actividad está vacío o no es válido.",
                elemento_id=elemento_id,
                campo="actividad_codigo"
            )

    return informe


def validar_actividades_presupuesto(actividades):
    """
    Valida las actividades, sus reglas de medición,
    fórmulas, unidades y magnitudes físicas.

    actividades: diccionario {codigo: actividad}
    """

    informe = InformeValidacion()

    if not isinstance(actividades, dict):
        informe.agregar(
            codigo="VAL-ACT-004",
            severidad="ERROR",
            etapa="ACTIVIDAD",
            mensaje="Las actividades deben proporcionarse en un diccionario."
        )
        return informe

    for codigo, actividad in actividades.items():

        if not isinstance(actividad, dict):
            informe.agregar(
                codigo="VAL-ACT-005",
                severidad="ERROR",
                etapa="ACTIVIDAD",
                mensaje="La información de la actividad no es válida.",
                actividad_codigo=str(codigo)
            )
            continue

        try:
            validar_actividad(actividad)

        except (ErrorActividad, ValueError, KeyError, TypeError) as error:
            informe.agregar(
                codigo="VAL-ACT-006",
                severidad="ERROR",
                etapa="ACTIVIDAD",
                mensaje=str(error),
                actividad_codigo=str(codigo),
                campo="actividad"
            )

    return informe


def _es_decimal_valido(valor):
    """
    Comprueba que el valor sea Decimal, finito
    y no negativo.
    """

    return (
        isinstance(valor, Decimal)
        and valor.is_finite()
        and valor >= 0
    )


def validar_resultados_presupuesto(resultados):
    """
    Valida los resultados generados por el motor
    antes de su persistencia en PostgreSQL.
    """

    informe = InformeValidacion()

    if not isinstance(resultados, (list, tuple)) or not resultados:
        informe.agregar(
            codigo="VAL-RES-001",
            severidad="ERROR",
            etapa="RESULTADO",
            mensaje="El motor no produjo resultados válidos."
        )
        return informe

    identificadores = set()

    for resultado in resultados:

        elemento_id = getattr(resultado, "elemento_id", None)
        actividad_codigo = getattr(
            resultado, "actividad_codigo", None
        )

        if (
            not isinstance(elemento_id, int)
            or isinstance(elemento_id, bool)
            or elemento_id <= 0
        ):
            informe.agregar(
                codigo="VAL-RES-002",
                severidad="ERROR",
                etapa="RESULTADO",
                mensaje="El resultado tiene un identificador de elemento inválido.",
                actividad_codigo=actividad_codigo,
                campo="elemento_id"
            )

        if not isinstance(actividad_codigo, str) or not actividad_codigo.strip():
            informe.agregar(
                codigo="VAL-RES-003",
                severidad="ERROR",
                etapa="RESULTADO",
                mensaje="El resultado no tiene código de actividad válido.",
                elemento_id=elemento_id,
                campo="actividad_codigo"
            )

        if (
            isinstance(elemento_id, int)
            and not isinstance(elemento_id, bool)
            and elemento_id > 0
            and isinstance(actividad_codigo, str)
            and actividad_codigo.strip()
        ):
            clave = (elemento_id, actividad_codigo)

            if clave in identificadores:
                informe.agregar(
                    codigo="VAL-RES-004",
                    severidad="ERROR",
                    etapa="RESULTADO",
                    mensaje=(
                        "Existe un resultado duplicado "
                        "para el elemento y actividad."
                    ),
                    elemento_id=elemento_id,
                    actividad_codigo=actividad_codigo
                )

            identificadores.add(clave)

        for campo in (
            "cantidad_calculada",
            "cantidad_final"
        ):
            valor = getattr(resultado, campo, None)

            if not _es_decimal_valido(valor):
                informe.agregar(
                    codigo="VAL-RES-005",
                    severidad="ERROR",
                    etapa="RESULTADO",
                    mensaje=(
                        f"El campo {campo} debe ser un Decimal "
                        "finito y no negativo."
                    ),
                    elemento_id=elemento_id,
                    actividad_codigo=actividad_codigo,
                    campo=campo
                )

        cantidad_ajustada = getattr(
            resultado,
            "cantidad_ajustada",
            None
        )

        if (
            cantidad_ajustada is not None
            and not _es_decimal_valido(cantidad_ajustada)
        ):
            informe.agregar(
                codigo="VAL-RES-006",
                severidad="ERROR",
                etapa="RESULTADO",
                mensaje="La cantidad ajustada no es válida.",
                elemento_id=elemento_id,
                actividad_codigo=actividad_codigo,
                campo="cantidad_ajustada"
            )

        if (
            isinstance(cantidad_ajustada, Decimal)
            and _es_decimal_valido(
                getattr(resultado, "cantidad_calculada", None)
            )
            and _es_decimal_valido(
                getattr(resultado, "cantidad_final", None)
            )
            and resultado.cantidad_final != cantidad_ajustada
        ):
            informe.agregar(
                codigo="VAL-RES-007",
                severidad="ERROR",
                etapa="RESULTADO",
                mensaje=(
                    "La cantidad final debe coincidir con "
                    "la cantidad ajustada cuando existe un ajuste."
                ),
                elemento_id=elemento_id,
                actividad_codigo=actividad_codigo,
                campo="cantidad_final"
            )

        if (
            isinstance(cantidad_ajustada, Decimal)
            and cantidad_ajustada.is_finite()
            and cantidad_ajustada >= 0
            and resultado.cantidad_final == resultado.cantidad_calculada
            and cantidad_ajustada != resultado.cantidad_calculada
        ):
            informe.agregar(
                codigo="VAL-RES-008",
                severidad="ERROR",
                etapa="RESULTADO",
                mensaje=(
                    "La cantidad final no refleja el ajuste registrado."
                ),
                elemento_id=elemento_id,
                actividad_codigo=actividad_codigo,
                campo="cantidad_final"
            )

        unidad = getattr(resultado, "unidad", None)

        if not isinstance(unidad, str) or not unidad.strip():
            informe.agregar(
                codigo="VAL-RES-009",
                severidad="ERROR",
                etapa="RESULTADO",
                mensaje="El resultado no tiene unidad de medida válida.",
                elemento_id=elemento_id,
                actividad_codigo=actividad_codigo,
                campo="unidad"
            )

        parametros = getattr(resultado, "parametros", None)

        if not isinstance(parametros, dict):
            informe.agregar(
                codigo="VAL-RES-010",
                severidad="ERROR",
                etapa="RESULTADO",
                mensaje="Los parámetros de cálculo no tienen formato válido.",
                elemento_id=elemento_id,
                actividad_codigo=actividad_codigo,
                campo="parametros"
            )

        observaciones = getattr(resultado, "observaciones", None)

        if not isinstance(observaciones, str):
            informe.agregar(
                codigo="VAL-RES-011",
                severidad="ADVERTENCIA",
                etapa="RESULTADO",
                mensaje="Las observaciones no tienen formato de texto.",
                elemento_id=elemento_id,
                actividad_codigo=actividad_codigo,
                campo="observaciones"
            )

    return informe

