"""Entidad de dominio independiente de SQLAlchemy."""
from dataclasses import dataclass, field


@dataclass
class Estudiante:
    codigo: int
    nombre: str
    ppa: float = 0.0
    notas: list[float] = field(default_factory=list)
    email: str | None = None

    def __post_init__(self) -> None:
        if self.codigo <= 0:
            raise ValueError("El código debe ser positivo")
        if not self.nombre.strip():
            raise ValueError("El nombre es obligatorio")
        if not 0 <= self.ppa <= 20:
            raise ValueError("El PPA debe estar entre 0 y 20")
