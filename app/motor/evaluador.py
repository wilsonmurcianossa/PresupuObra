
import ast
import operator
from decimal import Decimal, InvalidOperation
from app.excepciones import ErrorFormula

# Operadores matemáticos autorizados
OPERADORES = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv
}

def evaluar_formula(expresion: str, parametros: dict) -> Decimal:

    if not expresion or not expresion.strip():
        raise ErrorFormula("La fórmula está vacía.")

    if len(expresion) > 500:
        raise ErrorFormula("La fórmula supera la longitud permitida.")

    try:
        arbol = ast.parse(expresion, mode="eval")

        nodos = list(ast.walk(arbol))

        if len(nodos) > 100:
            raise ErrorFormula("La fórmula es demasiado compleja.")

        if any(isinstance(n, ast.Constant) and
            isinstance(n.value, int) and
            len(str(abs(n.value))) > 18 for n in nodos):
            raise ErrorFormula("La fórmula contiene un número demasiado grande.")

    except SyntaxError as error:
        raise ErrorFormula("La sintaxis de la fórmula no es válida.") from error

    def evaluar_nodo(nodo):

        # Números enteros o decimales
        if isinstance(nodo, ast.Constant):

            if isinstance(nodo.value, bool):
                raise ErrorFormula("Los valores booleanos no están permitidos.")

            if not isinstance(nodo.value, (int, float)):
                raise ErrorFormula("Solo se permiten números.")

            try:
                return Decimal(str(nodo.value))
            except InvalidOperation as error:
                raise ErrorFormula("Número no válido.") from error

        # Variables
        elif isinstance(nodo, ast.Name):

            nombre = nodo.id

            if nombre not in parametros:
                raise ErrorFormula(
                f"No se recibió el parámetro: {nombre}"
                )

            valor = parametros[nombre]

            if isinstance(valor, bool):
                raise ErrorFormula("Los valores booleanos no están permitidos.")

            try:
                numero = Decimal(str(valor))
            except (InvalidOperation, ValueError, TypeError) as error:
                raise ErrorFormula(
                f"El parámetro {nombre} no es numérico."
                ) from error

            if not numero.is_finite():
                raise ErrorFormula(
                f"El parámetro {nombre} no es un número finito."
                )

            return numero

        # Operaciones binarias
        elif isinstance(nodo, ast.BinOp):

            tipo_operador = type(nodo.op)

            if tipo_operador not in OPERADORES:
                raise ErrorFormula("Operador no permitido.")

            izquierda = evaluar_nodo(nodo.left)
            derecha = evaluar_nodo(nodo.right)

            if isinstance(nodo.op, ast.Div):
                if derecha == Decimal("0"):
                    raise ErrorFormula("No se permite dividir por cero.")

            try:
                resultado = OPERADORES[tipo_operador](
                izquierda,
                derecha
                )
            except (ArithmeticError, InvalidOperation) as error:
                raise ErrorFormula(
                    "No fue posible realizar la operación matemática."
                ) from error

            if not resultado.is_finite():
                raise ErrorFormula("El resultado no es un número finito.")

            return resultado

        # Operaciones unarias: -5 y +5
        elif isinstance(nodo, ast.UnaryOp):

            if isinstance(nodo.op, ast.USub):
                return -evaluar_nodo(nodo.operand)

            if isinstance(nodo.op, ast.UAdd):
                return evaluar_nodo(nodo.operand)

            raise ErrorFormula("Operador unario no permitido.")

        else:
            raise ErrorFormula(
                f"Expresión no autorizada: {type(nodo).__name__}"
            )

    resultado = evaluar_nodo(arbol.body)

    if not resultado.is_finite():
        raise ErrorFormula("El resultado no es un número finito.")

    try:
        return resultado.quantize(Decimal("0.0001"))
    except (InvalidOperation, ArithmeticError) as error:
        raise ErrorFormula(
            "No fue posible normalizar el resultado de la fórmula."
        ) from error
