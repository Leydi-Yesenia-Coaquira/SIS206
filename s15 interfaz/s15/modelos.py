"""Modelo ORM: cómo se ve un Estudiante como fila de la tabla 'estudiante'."""
from __future__ import annotations

import json

from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from estudiante import Estudiante


class Base(DeclarativeBase):
    pass


class EstudianteORM(Base):
    __tablename__ = "estudiante"

    codigo: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    ppa: Mapped[float] = mapped_column(Float, nullable=False)
    notas: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    # Columna agregada por la migración 1 (por eso admite NULL).
    email: Mapped[str | None] = mapped_column(String(150), nullable=True)

    @classmethod
    def desde_dominio(cls, e: Estudiante) -> "EstudianteORM":
        return cls(codigo=e.codigo, nombre=e.nombre, ppa=e.ppa,
                   notas=json.dumps(e.notas), email=e.email)

    def actualizar_desde(self, e: Estudiante) -> None:
        self.nombre = e.nombre
        self.ppa = e.ppa
        self.notas = json.dumps(e.notas)
        self.email = e.email

    def a_dominio(self) -> Estudiante:
        return Estudiante(self.codigo, self.nombre, self.ppa,
                          json.loads(self.notas or "[]"), self.email)
