
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional


@dataclass
class ElementoConstructivo:
    id: int
    tipo_elemento: str
    largo_m: Optional[Decimal]
    ancho_m: Optional[Decimal]
    altura_m: Optional[Decimal]
    espesor_m: Optional[Decimal]
    cantidad: Decimal
    estado_elemento: str

    # Información histórica del elemento y su contexto
    snapshot: dict = field(default_factory=dict)

    @classmethod
    def desde_fila(cls, fila):
        """Convierte una fila de PostgreSQL en un objeto Python."""

        def convertir_decimal(valor):
            if valor is None:
                return None
            return Decimal(str(valor))

        return cls(
            id=fila["id"],
            tipo_elemento=fila["tipo_elemento"],
            largo_m=convertir_decimal(fila["largo_m"]),
            ancho_m=convertir_decimal(fila["ancho_m"]),
            altura_m=convertir_decimal(fila["altura_m"]),
            espesor_m=convertir_decimal(fila["espesor_m"]),
            cantidad=convertir_decimal(fila["cantidad"]),
            estado_elemento=fila["estado_elemento"]
        )
