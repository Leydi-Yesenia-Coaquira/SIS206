"""Repositorio que guarda los estudiantes en un diccionario (RAM)."""
from __future__ import annotations

from copy import deepcopy

from estudiante import Estudiante
from irepositorio_estudiante import IRepositorioEstudiante


def _orden_ranking(e: Estudiante):
    return (-e.ppa, e.codigo)


class RepositorioMemoria(IRepositorioEstudiante):
    def __init__(self):
        self._datos: dict[int, Estudiante] = {}

    def guardar(self, estudiante: Estudiante) -> None:
        self._datos[estudiante.codigo] = deepcopy(estudiante)

    def buscar(self, codigo: int) -> Estudiante | None:
        e = self._datos.get(codigo)
        return deepcopy(e) if e else None

    def listar(self) -> list[Estudiante]:
        return [deepcopy(self._datos[c]) for c in sorted(self._datos)]

    def eliminar(self, codigo: int) -> bool:
        return self._datos.pop(codigo, None) is not None

    def filtrar_aprobados(self, umbral: float) -> list[Estudiante]:
        return sorted((e for e in self.listar() if e.ppa >= umbral), key=_orden_ranking)

    def ranking_top_n(self, n: int) -> list[Estudiante]:
        if n <= 0:
            return []
        return sorted(self.listar(), key=_orden_ranking)[:n]
