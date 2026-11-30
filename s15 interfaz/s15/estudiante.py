"""Entidad de dominio: Estudiante (no depende de la base de datos)."""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class Estudiante:
    codigo: int
    nombre: str
    ppa: float
    notas: list[float] = field(default_factory=list)
    email: str | None = None

    def __post_init__(self):
        if not isinstance(self.codigo, int) or self.codigo <= 0:
            raise ValueError("El código debe ser un número entero positivo.")
        self.nombre = (self.nombre or "").strip()
        if not self.nombre:
            raise ValueError("El nombre no puede estar vacío.")
        self.ppa = float(self.ppa)
        if not math.isfinite(self.ppa) or not 0 <= self.ppa <= 20:
            raise ValueError("El PPA debe estar entre 0 y 20.")
        self.notas = [float(n) for n in self.notas]
        if any(not 0 <= n <= 20 for n in self.notas):
            raise ValueError("Cada nota debe estar entre 0 y 20.")

    def aprobado(self, umbral: float = 10.5) -> bool:
        return self.ppa >= umbral
