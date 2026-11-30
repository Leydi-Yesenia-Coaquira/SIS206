"""Implementación alternativa para probar el principio de sustitución."""
from copy import deepcopy
from estudiante import Estudiante
from interfaces import IRepositorioEstudiante


class RepositorioMemoria(IRepositorioEstudiante):
    def __init__(self) -> None:
        self._datos: dict[int, Estudiante] = {}

    def guardar(self, e: Estudiante) -> None:
        self._datos[e.codigo] = deepcopy(e)

    def buscar(self, cod: int) -> Estudiante | None:
        e = self._datos.get(cod)
        return deepcopy(e) if e is not None else None

    def listar(self) -> list[Estudiante]:
        return [deepcopy(self._datos[c]) for c in sorted(self._datos)]

    def eliminar(self, cod: int) -> bool:
        return self._datos.pop(cod, None) is not None

    def filtrar_aprobados(self, umbral: float = 10.5) -> list[Estudiante]:
        return sorted(
            (e for e in self.listar() if e.ppa >= umbral),
            key=lambda e: (-e.ppa, e.codigo),
        )

    def ranking_top_n(self, n: int = 5) -> list[Estudiante]:
        if n <= 0:
            return []
        return sorted(self.listar(), key=lambda e: (-e.ppa, e.codigo))[:n]
