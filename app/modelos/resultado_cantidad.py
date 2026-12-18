
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class ResultadoCantidad:
    elemento_id: int
    actividad_codigo: str
    cantidad_calculada: Decimal
    cantidad_ajustada: Optional[Decimal]
    cantidad_final: Decimal
    unidad: str
    parametros: dict
    observaciones: str
