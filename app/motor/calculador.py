
from decimal import Decimal

from app.motor.validador import validar_elemento
from app.motor.evaluador import evaluar_formula
from app.motor.validador_formula import validar_parametros_formula

from app.repositorios.formulas import consultar_formula_activa

from app.modelos.resultado_cantidad import ResultadoCantidad

from app.repositorios.vanos import consultar_vanos_elemento
from app.reglas.muros import calcular_area_neta_muro
from app.excepciones import ErrorActividad, ErrorCalculo
from app.excepciones import ErrorActividad, ErrorCalculo, ErrorFormula


# Fórmulas geométricas configuradas en PostgreSQL
FORMULAS_POR_ELEMENTO = {
    "MURO": {
        "codigo": "AREA_MURO",
        "magnitud_esperada": "AREA"
    },
    "PISO": {
        "codigo": "AREA_RECTANGULO",
        "magnitud_esperada": "AREA"
    }
}


def calcular_elemento(elemento):

    # 1. Validar los datos del elemento
    validar_elemento(elemento)

    tipo = elemento.tipo_elemento.strip().upper()

    # 2. Identificar la fórmula correspondiente
    configuracion = FORMULAS_POR_ELEMENTO.get(tipo)

    if configuracion is None:
        raise ErrorCalculo(
            f"No existe una fórmula configurada para: {tipo}"
        )

    # 3. Recuperar la fórmula desde PostgreSQL
    formula = consultar_formula_activa(
        configuracion["codigo"]
    )

    # 4. Verificar la magnitud de la unidad
    if formula["tipo_magnitud"] != configuracion["magnitud_esperada"]:
        raise ErrorFormula(
            f"La fórmula {formula['codigo']} tiene una "
            f"magnitud incompatible: {formula['tipo_magnitud']}"
        )

    # 5. Preparar los parámetros geométricos
    parametros = {
        "LARGO": elemento.largo_m,
        "ANCHO": elemento.ancho_m,
        "ALTURA": elemento.altura_m
    }

    # 6. Validar los parámetros requeridos por PostgreSQL
    parametros = validar_parametros_formula(
        formula,
        parametros
    )

    # 7. Evaluar la fórmula
    cantidad_unitaria = evaluar_formula(
        formula["expresion"],
        parametros
    )

    # 8. Aplicar la cantidad de elementos
    multiplicidad = Decimal(str(elemento.cantidad))

    cantidad_total = (
        cantidad_unitaria * multiplicidad
    ).quantize(Decimal("0.0001"))

    # 9. Preparar información para trazabilidad
    parametros_resultado = {
        nombre: str(valor)
        for nombre, valor in parametros.items()
    }

    parametros_resultado.update({
        "cantidad_elementos": str(multiplicidad),
        "formula_id": formula["id"],
        "formula_codigo": formula["codigo"],
        "formula_version": formula["version"],
        "expresion": formula["expresion"]
    })

    # 10. Construir el resultado
    return ResultadoCantidad(
        elemento_id=elemento.id,
        actividad_codigo=formula["codigo"],
        cantidad_calculada=cantidad_total,
        cantidad_ajustada=None,
        cantidad_final=cantidad_total,
        unidad=formula["unidad_codigo"],
        parametros=parametros_resultado,
        observaciones=(
            f"Cálculo realizado con fórmula "
            f"{formula['codigo']}, versión {formula['version']}."
        )
    )


def calcular_proyecto(elementos):

    resultados = []

    for elemento in elementos:
        resultado = calcular_elemento(elemento)
        resultados.append(resultado)

    return resultados


from decimal import Decimal

from app.repositorios.actividades import consultar_actividad_activa
from app.motor.validador_actividad import validar_actividad
from app.motor.validador_formula import validar_parametros_formula
from app.motor.evaluador import evaluar_formula
from app.modelos.resultado_cantidad import ResultadoCantidad


def calcular_elemento_con_actividad(
    elemento,
    actividad_codigo,
    conexion=None,
    actividad=None,
    vanos_por_elemento=None
):
    """
    Calcula un elemento utilizando la actividad,
    la regla y la configuración recuperadas de PostgreSQL.
    """

    # 1. Utilizar actividad suministrada o consultar PostgreSQL.
    if actividad is None:
        actividad = consultar_actividad_activa(
            actividad_codigo,
            conexion=conexion
        )

    # 2. Validar configuración.
    validar_actividad(actividad)

    tipo_regla = actividad["tipo_regla"]

    # 3. Ejecutar la regla correspondiente.
    if tipo_regla == "MURO":

        if elemento.tipo_elemento.strip().upper() != "MURO":
            raise ErrorCalculo(
                "La regla MURO solamente puede aplicarse "
                "a elementos de tipo MURO."
            )

        configuracion = actividad["regla_configuracion"]

        if configuracion.get("descontar_vanos", False):

            if vanos_por_elemento is not None:
                vanos = vanos_por_elemento.get(
                    elemento.id,
                    []
                )
            else:
                vanos = consultar_vanos_elemento(
                    elemento.id,
                    conexion=conexion
                )

        else:
            vanos = []

        datos_calculo = calcular_area_neta_muro(
            elemento,
            vanos
        )


        resultado_configurado = configuracion.get(
            "resultado",
            "AREA_NETA"
        )

        if resultado_configurado == "AREA_BRUTA":
            cantidad_total = datos_calculo["area_bruta"]

        elif resultado_configurado == "AREA_NETA":
            cantidad_total = datos_calculo["area_neta"]

        else:
            raise ErrorCalculo(
                f"Resultado de muro no soportado: {resultado_configurado}"
            )

        parametros_resultado = {
            "actividad_id": actividad["actividad_id"],
            "actividad_codigo": actividad["actividad_codigo"],
            "regla_id": actividad["regla_id"],
            "regla_codigo": actividad["regla_codigo"],
            "regla_version": actividad["regla_version"],
            "resultado": configuracion.get(
                "resultado", "AREA_NETA"
            ),
            "largo_m": str(elemento.largo_m),
            "altura_m": str(elemento.altura_m),
            "area_bruta_m2": str(datos_calculo["area_bruta"]),
            "area_vanos_m2": str(datos_calculo["area_vanos"]),
            "area_neta_m2": str(datos_calculo["area_neta"]),
            "cantidad_muros": str(datos_calculo["cantidad_muros"]),
            "detalle_vanos": datos_calculo["detalle_vanos"]
        }

    elif tipo_regla == "FORMULA":

        if actividad["formula_codigo"] is None:
            raise ErrorActividad(
                "La regla FORMULA requiere una fórmula asociada."
            )

        parametros_disponibles = {
            "LARGO": elemento.largo_m,
            "ANCHO": elemento.ancho_m,
            "ALTURA": elemento.altura_m
        }

        parametros = validar_parametros_formula(
            {
                "parametros": actividad["formula_parametros"]
            },
            parametros_disponibles
        )

        cantidad_unitaria = evaluar_formula(
            actividad["formula_expresion"],
            parametros
        )

        multiplicidad = Decimal(str(elemento.cantidad))

        cantidad_total = (
            cantidad_unitaria * multiplicidad
        ).quantize(Decimal("0.0001"))

        parametros_resultado = {
            nombre: str(valor)
            for nombre, valor in parametros.items()
        }

        parametros_resultado.update({
            "cantidad_elementos": str(multiplicidad),
            "actividad_id": actividad["actividad_id"],
            "actividad_codigo": actividad["actividad_codigo"],
            "regla_id": actividad["regla_id"],
            "regla_codigo": actividad["regla_codigo"],
            "regla_version": actividad["regla_version"],
            "formula_id": actividad["formula_id"],
            "formula_codigo": actividad["formula_codigo"],
            "formula_version": actividad["formula_version"],
            "expresion": actividad["formula_expresion"]
        })

    else:
        raise NotImplementedError(
            f"La regla {tipo_regla} todavía no está implementada."
        )

    # 4. Incorporar fotografía histórica del elemento y sus vanos.
    snapshot = dict(elemento.snapshot)

    snapshot["vanos"] = parametros_resultado.get(
        "detalle_vanos",
        []
    )

    parametros_resultado["snapshot"] = snapshot

    # 5. Construir el resultado común.
    return ResultadoCantidad(
        elemento_id=elemento.id,
        actividad_codigo=actividad["actividad_codigo"],
        cantidad_calculada=cantidad_total,
        cantidad_ajustada=None,
        cantidad_final=cantidad_total,
        unidad=actividad["actividad_unidad_codigo"],
        parametros=parametros_resultado,
        observaciones=(
            f"Actividad {actividad['actividad_codigo']}. "
            f"Regla {actividad['regla_codigo']}, "
            f"versión {actividad['regla_version']}."
        )
    )

def calcular_proyecto_con_actividades(
    elementos,
    actividades_por_elemento,
    conexion=None,
    actividades_cache=None,
    vanos_por_elemento=None
):
    """
    Calcula los elementos utilizando asignaciones explícitas
    de elemento_id a actividad_codigo.

    Si se suministra actividades_cache, reutiliza las actividades
    previamente consultadas desde PostgreSQL.
    """

    resultados = []

    for elemento in elementos:

        actividad_codigo = actividades_por_elemento.get(
            elemento.id
        )

        if not actividad_codigo:
            raise ErrorActividad(
                f"El elemento {elemento.id} "
                "no tiene una actividad asignada."
            )

        actividad = None

        if actividades_cache is not None:
            codigo_normalizado = actividad_codigo.strip().upper()
            actividad = actividades_cache.get(codigo_normalizado)

        resultado = calcular_elemento_con_actividad(
            elemento,
            actividad_codigo,
            conexion=conexion,
            actividad=actividad,
            vanos_por_elemento=vanos_por_elemento
        )

        resultados.append(resultado)

    return resultados
