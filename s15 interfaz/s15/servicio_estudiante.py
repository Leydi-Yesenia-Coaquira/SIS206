"""Capa de servicio: la interfaz gráfica habla con esta clase, no con la BD."""
from __future__ import annotations

from estudiante import Estudiante
from irepositorio_estudiante import IRepositorioEstudiante


class ServicioEstudiante:
    def __init__(self, repositorio: IRepositorioEstudiante):
        self.repo = repositorio

    def registrar(self, estudiante: Estudiante) -> None:
        self.repo.guardar(estudiante)

    def buscar(self, codigo: int) -> Estudiante | None:
        return self.repo.buscar(codigo)

    def listar(self) -> list[Estudiante]:
        return self.repo.listar()

    def eliminar(self, codigo: int) -> bool:
        return self.repo.eliminar(codigo)

    def filtrar_aprobados(self, umbral: float = 10.5) -> list[Estudiante]:
        if not 0 <= umbral <= 20:
            raise ValueError("El umbral debe estar entre 0 y 20.")
        return self.repo.filtrar_aprobados(umbral)

    def ranking_top_n(self, n: int = 3) -> list[Estudiante]:
        if n < 1:
            raise ValueError("N debe ser al menos 1.")
        return self.repo.ranking_top_n(n)
