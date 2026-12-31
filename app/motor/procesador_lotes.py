
from decimal import Decimal
from psycopg import IsolationLevel
from psycopg.pq import TransactionStatus

from app.database import obtener_conexion

from app.excepciones import (
    ErrorPersistencia,
    ErrorTransaccion,
    ErrorValidacion,
    ErrorCalculo,
)

from contextlib import contextmanager

from app.repositorios.elementos import (
    consultar_elementos_proyecto
)

from app.repositorios.actividades import (
    consultar_actividad_activa
)

from app.repositorios.lotes_calculo import (
    crear_lote_calculo,
    guardar_y_finalizar_lote,
    marcar_lote_error
)

from app.motor.calculador import (
    calcular_proyecto_con_actividades
)

from app.motor.validador_integral import (
    validar_entrada_presupuesto,
    validar_actividades_presupuesto,
    validar_resultados_presupuesto
)

from app.repositorios.vanos import consultar_vanos_elementos

@contextmanager
def conexion_para_procesamiento(conexion=None):
    """
    Administra la conexión utilizada por el motor.

    Conexión propia:
    - La crea.
    - Configura REPEATABLE READ.
    - La cierra al terminar.

    Conexión externa:
    - Exige una transacción activa.
    - Exige aislamiento REPEATABLE READ.
    - No la cierra ni modifica su configuración.
    """

    conexion_propia = conexion is None

    conexion_actual = (
        obtener_conexion()
        if conexion_propia
        else conexion
    )

    try:

        if conexion_propia:

            # Configurar antes de iniciar cualquier transacción.
            conexion_actual.isolation_level = (
                IsolationLevel.REPEATABLE_READ
            )

        else:

            if (
                conexion_actual.info.transaction_status
                != TransactionStatus.INTRANS
            ):
                raise ErrorTransaccion(
                    "La conexión externa debe tener "
                    "una transacción activa."
                )

            if (
                conexion_actual.isolation_level
                != IsolationLevel.REPEATABLE_READ
            ):
                raise ErrorTransaccion(
                    "La conexión externa debe utilizar "
                    "REPEATABLE READ."
                )

        yield conexion_actual

    finally:

        if conexion_propia:
            conexion_actual.close()


def convertir_json(valor):
    """
    Convierte valores Decimal y estructuras Python
    a valores compatibles con JSON.
    """

    if isinstance(valor, Decimal):
        return float(valor)

    if isinstance(valor, dict):
        return {
            clave: convertir_json(dato)
            for clave, dato in valor.items()
        }

    if isinstance(valor, (list, tuple)):
        return [
            convertir_json(dato)
            for dato in valor
        ]

    return valor

def registrar_error_lote(
    lote_id: int,
    error_original: Exception,
    conexion=None
):
    """
    Registra el error de procesamiento del lote.

    Si también falla el registro, conserva información
    de ambas excepciones.
    """

    try:
        marcar_lote_error(
            lote_id=lote_id,
            error_detalle=str(error_original),
            conexion=conexion
        )

    except Exception as error_registro:

        raise ErrorPersistencia(
            f"Falló el procesamiento del lote {lote_id}: "
            f"{error_original}. "
            f"También falló el registro del estado ERROR: "
            f"{error_registro}"
        ) from error_original

def procesar_lote_calculo(
    proyecto_id: int,
    actividades_por_elemento: dict,
    version_motor: str = "0.1.0",
    conexion=None
) -> dict:
    """
    Coordina el cálculo completo de un proyecto.

    Con conexión propia:
    utiliza transacciones independientes para crear,
    procesar y registrar errores del lote.

    Con conexión externa:
    conserva el control transaccional del llamador.
    """

    # Las conexiones propias utilizan el flujo transaccional independiente.
    if conexion is None:
        return procesar_lote_con_conexion_propia(
            proyecto_id=proyecto_id,
            actividades_por_elemento=actividades_por_elemento,
            version_motor=version_motor
        )

    error_procesamiento = None
    resultado_final = None

    with conexion_para_procesamiento(conexion) as conexion_actual:

        # La conexión propia inicia una transacción.
        # La externa utiliza un savepoint dentro de su transacción.
        with conexion_actual.transaction():

            # 1. Consultar elementos y snapshots.
            elementos = consultar_elementos_proyecto(
                proyecto_id,
                conexion=conexion_actual
            )

            if not elementos:
                raise ErrorValidacion(
                    f"El proyecto {proyecto_id} no tiene elementos."
                )

            validar_asignaciones_actividades(
                elementos,
                actividades_por_elemento
            )

            informe_entrada = validar_entrada_presupuesto(
                elementos,
                actividades_por_elemento
            )

            if not informe_entrada.aprobado:
                raise ErrorValidacion(
                    "Validación integral de entrada rechazada: "
                    f"{informe_entrada.como_dict()}"
                )
            # 2. Consultar y validar las actividades.
            actividades_cache = {}

            for codigo in set(actividades_por_elemento.values()):

                codigo_normalizado = codigo.strip().upper()

                if codigo_normalizado not in actividades_cache:
                    actividades_cache[codigo_normalizado] = (
                        consultar_actividad_activa(
                            codigo_normalizado,
                            conexion=conexion_actual
                        )
                    )

            # Consultar masivamente los vanos necesarios.
            vanos_por_elemento = consultar_vanos_para_calculo(
                elementos,
                actividades_por_elemento,
                actividades_cache,
                conexion_actual
            )

            # 3. Crear lote.
            lote = crear_lote_calculo(
                proyecto_id=proyecto_id,
                version_motor=version_motor,
                total_elementos=len(elementos),
                observaciones=(
                    "Ejecución automática del motor PresupuObra"
                ),
                conexion=conexion_actual
            )

            lote_id = lote["id"]

            try:

                # Savepoint: permite revertir el cálculo
                # sin perder el lote creado.
                with conexion_actual.transaction():

                    # 4. Ejecutar el motor.
                    resultados = calcular_proyecto_con_actividades(
                        elementos,
                        actividades_por_elemento,
                        conexion=conexion_actual,
                        actividades_cache=actividades_cache,
                        vanos_por_elemento=vanos_por_elemento
                    )

                    if not resultados:
                        raise ErrorCalculo(
                            "El motor no produjo resultados."
                        )

                    informe_resultados = validar_resultados_presupuesto(
                        resultados
                    )

                    if not informe_resultados.aprobado:
                        raise ErrorValidacion(
                            "Validación integral de resultados rechazada: "
                            f"{informe_resultados.como_dict()}"
                        )
                    # 5. Preparar resultados.
                    resultados_db = []

                    for resultado in resultados:

                        codigo = resultado.actividad_codigo
                        codigo_normalizado = codigo.strip().upper()

                        actividad = actividades_cache[
                            codigo_normalizado
                        ]

                        resultados_db.append({
                            "proyecto_id": proyecto_id,
                            "actividad_id": actividad["actividad_id"],
                            "elemento_id": resultado.elemento_id,
                            "formula_id": actividad.get("formula_id"),
                            "descripcion": (
                                f"{actividad['actividad_nombre']} "
                                f"- Elemento {resultado.elemento_id}"
                            ),
                            "cantidad_calculada": (
                                resultado.cantidad_calculada
                            ),
                            "cantidad_ajustada": (
                                resultado.cantidad_ajustada
                            ),
                            "cantidad_final": resultado.cantidad_final,
                            "unidad_medida_id": (
                                actividad["actividad_unidad_id"]
                            ),
                            "parametros_calculo": convertir_json(
                                resultado.parametros or {}
                            ),
                            "observaciones": resultado.observaciones
                        })

                    # 6. Guardar y finalizar.
                    lote_finalizado = guardar_y_finalizar_lote(
                        lote_id=lote_id,
                        resultados=resultados_db,
                        conexion=conexion_actual
                    )

                    resultado_final = {
                        "lote": lote_finalizado,
                        "total_resultados_calculados": len(resultados)
                    }

            except Exception as error:

                # El savepoint interior ya fue revertido.
                # La transacción exterior sigue disponible.
                registrar_error_lote(
                    lote_id=lote_id,
                    error_original=error,
                    conexion=conexion_actual
                )

                error_procesamiento = error

    # La transacción exterior terminó correctamente.
    # Ahora podemos propagar el error sin perder el lote ERROR.
    if error_procesamiento is not None:
        raise error_procesamiento

    return resultado_final


def procesar_lote_con_conexion_propia(
    proyecto_id: int,
    actividades_por_elemento: dict,
    version_motor: str
) -> dict:
    """
    Procesa un lote utilizando conexiones independientes
    para crear el lote, calcular y registrar errores.
    """

    # 1. Validar previamente el proyecto y las actividades.
    with conexion_para_procesamiento() as conexion_validacion:

        with conexion_validacion.transaction():

            elementos = consultar_elementos_proyecto(
                proyecto_id,
                conexion=conexion_validacion
            )

            if not elementos:
                raise ErrorValidacion(
                    f"El proyecto {proyecto_id} no tiene elementos."
                )

            validar_asignaciones_actividades(
                elementos,
                actividades_por_elemento
            )

            informe_entrada = validar_entrada_presupuesto(
                elementos,
                actividades_por_elemento
            )

            if not informe_entrada.aprobado:
                raise ErrorValidacion(
                    "Validación integral de entrada rechazada: "
                    f"{informe_entrada.como_dict()}"
                )

            actividades_cache = {}

            for codigo in set(actividades_por_elemento.values()):

                codigo_normalizado = codigo.strip().upper()

                if codigo_normalizado not in actividades_cache:
                    actividades_cache[codigo_normalizado] = (
                        consultar_actividad_activa(
                            codigo_normalizado,
                            conexion=conexion_validacion
                        )
                    )

    # 2. Crear y confirmar el lote mediante conexión propia.
    lote = crear_lote_calculo(
        proyecto_id=proyecto_id,
        version_motor=version_motor,
        total_elementos=len(elementos),
        observaciones=(
            "Ejecución automática del motor PresupuObra"
        )
    )

    lote_id = lote["id"]

    try:

        # 3. Ejecutar el cálculo en una transacción independiente.
        with conexion_para_procesamiento() as conexion_calculo:

            with conexion_calculo.transaction():

                # Consultar nuevamente los datos para que el
                # cálculo utilice un snapshot consistente propio.
                elementos = consultar_elementos_proyecto(
                    proyecto_id,
                    conexion=conexion_calculo
                )

                if not elementos:
                    raise ErrorValidacion(
                        f"El proyecto {proyecto_id} no tiene elementos."
                    )

                validar_asignaciones_actividades(
                    elementos,
                    actividades_por_elemento
                )

                # Consultar las actividades dentro del snapshot
                # de la transacción de cálculo.

                actividades_cache = {}

                for codigo in set(actividades_por_elemento.values()):

                    codigo_normalizado = codigo.strip().upper()

                    if codigo_normalizado not in actividades_cache:
                        actividades_cache[codigo_normalizado] = (
                            consultar_actividad_activa(
                                codigo_normalizado,
                                conexion=conexion_calculo
                            )
                        )

                # Consultar masivamente los vanos necesarios.
                vanos_por_elemento = consultar_vanos_para_calculo(
                    elementos,
                    actividades_por_elemento,
                    actividades_cache,
                    conexion_calculo
                )

                # 4. Calcular cantidades.
                resultados = calcular_proyecto_con_actividades(
                    elementos,
                    actividades_por_elemento,
                    conexion=conexion_calculo,
                    actividades_cache=actividades_cache,
                    vanos_por_elemento=vanos_por_elemento
                )

                if not resultados:
                    raise ErrorCalculo(
                        "El motor no produjo resultados."
                    )

                informe_resultados = validar_resultados_presupuesto(
                    resultados
                )

                if not informe_resultados.aprobado:
                    raise ErrorValidacion(
                        "Validación integral de resultados rechazada: "
                        f"{informe_resultados.como_dict()}"
                    )

                resultados_db = []

                for resultado in resultados:

                    codigo_normalizado = (
                        resultado.actividad_codigo.strip().upper()
                    )

                    actividad = actividades_cache[codigo_normalizado]

                    resultados_db.append({
                        "proyecto_id": proyecto_id,
                        "actividad_id": actividad["actividad_id"],
                        "elemento_id": resultado.elemento_id,
                        "formula_id": actividad.get("formula_id"),
                        "descripcion": (
                            f"{actividad['actividad_nombre']} "
                            f"- Elemento {resultado.elemento_id}"
                        ),
                        "cantidad_calculada": resultado.cantidad_calculada,
                        "cantidad_ajustada": resultado.cantidad_ajustada,
                        "cantidad_final": resultado.cantidad_final,
                        "unidad_medida_id": actividad["actividad_unidad_id"],
                        "parametros_calculo": convertir_json(
                            resultado.parametros or {}
                        ),
                        "observaciones": resultado.observaciones
                    })

                # 5. Guardar cantidades y finalizar el lote.
                lote_finalizado = guardar_y_finalizar_lote(
                    lote_id=lote_id,
                    resultados=resultados_db,
                    conexion=conexion_calculo
                )

                resultado_final = {
                    "lote": lote_finalizado,
                    "total_resultados_calculados": len(resultados)
                }

        # El COMMIT de la transacción de cálculo ya terminó.
        return resultado_final

    except Exception as error:

        # La transacción de cálculo ya fue revertida.
        # Registrar el error mediante una conexión independiente.
        registrar_error_lote(
            lote_id=lote_id,
            error_original=error
        )

        raise


def validar_asignaciones_actividades(elementos, actividades_por_elemento):
    """
    Valida que cada elemento del proyecto tenga una actividad asignada
    y que no existan asignaciones para elementos ajenos al proyecto.
    """

    if not isinstance(actividades_por_elemento, dict):
        raise TypeError(
            "Las asignaciones deben proporcionarse como un diccionario."
        )

    # Identificadores reales de los elementos del proyecto.
    ids_proyecto = {elemento.id for elemento in elementos}

    # Identificadores incluidos en el diccionario de asignaciones.
    ids_asignados = set(actividades_por_elemento.keys())

    # Elementos que no tienen actividad asignada.
    faltantes = ids_proyecto - ids_asignados

    # Elementos asignados que no pertenecen al proyecto.
    sobrantes = ids_asignados - ids_proyecto

    # Actividades con códigos vacíos o de tipo incorrecto.
    codigos_invalidos = [
        elemento_id
        for elemento_id, codigo in actividades_por_elemento.items()
        if not isinstance(codigo, str) or not codigo.strip()
    ]

    errores = []

    if faltantes:
        errores.append(
            f"Elementos sin actividad asignada: {sorted(faltantes)}"
        )

    if sobrantes:
        errores.append(
            f"Elementos ajenos al proyecto: {sorted(sobrantes, key=str)}"
        )

    if codigos_invalidos:
        errores.append(
            f"Códigos de actividad vacíos o inválidos: "
            f"{sorted(codigos_invalidos, key=str)}"
        )

    if errores:
        raise ErrorValidacion(
            "Validación de asignaciones fallida. " + " | ".join(errores)
        )

def consultar_vanos_para_calculo(
    elementos,
    actividades_por_elemento,
    actividades_cache,
    conexion
):
    """
    Recupera en una sola consulta los vanos de los
    elementos cuya actividad requiere descontarlos.
    """

    elementos_ids = []

    for elemento in elementos:

        codigo = actividades_por_elemento[elemento.id]
        codigo_normalizado = codigo.strip().upper()

        actividad = actividades_cache[codigo_normalizado]

        if actividad["tipo_regla"] != "MURO":
            continue

        configuracion = actividad["regla_configuracion"]

        if configuracion.get("descontar_vanos", False):
            elementos_ids.append(elemento.id)

    return consultar_vanos_elementos(
        elementos_ids,
        conexion=conexion
    )