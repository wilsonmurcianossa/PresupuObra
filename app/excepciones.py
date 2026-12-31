"""
Jerarquía de excepciones propias de PresupuObra.

Centraliza los errores de entrada, validación, cálculo,
persistencia, conexión y transacciones.
"""


class PresupuObraError(Exception):
    """Excepción base de la aplicación."""


class ErrorEntrada(PresupuObraError, ValueError):
    """Datos de entrada ausentes, incorrectos o incompatibles."""


class ErrorValidacion(PresupuObraError, ValueError):
    """Incumplimiento de reglas de validación."""


class ErrorFormula(ErrorValidacion):
    """Error al analizar o evaluar una fórmula."""


class ErrorActividad(ErrorValidacion):
    """Error en la definición o validación de una actividad."""


class ErrorCalculo(PresupuObraError, ValueError):
    """Error durante el cálculo de cantidades."""


class ErrorPersistencia(PresupuObraError):
    """Error al guardar, consultar o actualizar información."""


class ErrorConexion(PresupuObraError):
    """Error al establecer o utilizar una conexión."""


class ErrorTransaccion(PresupuObraError):
    """Error en el manejo de una transacción."""