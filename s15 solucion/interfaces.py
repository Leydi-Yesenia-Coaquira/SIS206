"""Contrato común para demostrar sustitución de repositorios (LSP)."""
from abc import ABC, abstractmethod
from estudiante import Estudiante


class IRepositorioEstudiante(ABC):
    @abstractmethod
    def guardar(self, e: Estudiante) -> None:
        """Inserta o actualiza según el código del estudiante."""

    @abstractmethod
    def buscar(self, cod: int) -> Estudiante | None:
        """Devuelve el estudiante o None."""

    @abstractmethod
    def listar(self) -> list[Estudiante]:
        """Retorna todos los estudiantes."""

    @abstractmethod
    def eliminar(self, cod: int) -> bool:
        """Elimina por código; devuelve True si existía."""

    @abstractmethod
    def filtrar_aprobados(self, umbral: float = 10.5) -> list[Estudiante]:
        """Retorna estudiantes con PPA >= umbral, ordenados de mayor a menor."""

    @abstractmethod
    def ranking_top_n(self, n: int = 5) -> list[Estudiante]:
        """Devuelve a lo sumo n estudiantes por PPA descendente."""
