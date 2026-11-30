"""Servicio que depende de una interfaz, no de un repositorio concreto."""
from estudiante import Estudiante
from interfaces import IRepositorioEstudiante


class ServicioEstudiante:
    def __init__(self, repositorio: IRepositorioEstudiante) -> None:
        self.repositorio = repositorio

    def registrar(self, estudiante: Estudiante) -> None:
        self.repositorio.guardar(estudiante)

    def listar(self) -> list[Estudiante]:
        return self.repositorio.listar()

    def buscar(self, codigo: int) -> Estudiante | None:
        return self.repositorio.buscar(codigo)

    def filtrar_aprobados(self, umbral: float = 10.5) -> list[Estudiante]:
        return self.repositorio.filtrar_aprobados(umbral)

    def ranking_top_n(self, n: int = 5) -> list[Estudiante]:
        return self.repositorio.ranking_top_n(n)
