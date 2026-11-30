"""Contrato (interfaz) que cumplen todos los repositorios.

Gracias a este contrato podemos cambiar SQLAlchemy por Memoria
sin cambiar el resto del programa (principio de sustitución de Liskov, LSP).
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from estudiante import Estudiante


class IRepositorioEstudiante(ABC):
    @abstractmethod
    def guardar(self, estudiante: Estudiante) -> None:
        """Inserta o actualiza (según el código)."""

    @abstractmethod
    def buscar(self, codigo: int) -> Estudiante | None:
        """Devuelve el estudiante o None si no existe."""

    @abstractmethod
    def listar(self) -> list[Estudiante]:
        """Todos los estudiantes ordenados por código."""

    @abstractmethod
    def eliminar(self, codigo: int) -> bool:
        """True si se eliminó, False si no existía."""

    @abstractmethod
    def filtrar_aprobados(self, umbral: float) -> list[Estudiante]:
        """PPA >= umbral, de mayor a menor PPA (empate: menor código primero)."""

    @abstractmethod
    def ranking_top_n(self, n: int) -> list[Estudiante]:
        """Los n mejores PPA (empate: menor código primero)."""
