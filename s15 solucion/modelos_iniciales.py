"""Esquema ANTES de la migración: NO tiene email ni índice en nombre.

Este archivo existe para reproducir una migración real sin pérdida de registros.
No debe importarse desde migrations/env.py.
"""
from sqlalchemy import Float, JSON, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class BaseInicial(DeclarativeBase):
    pass


class EstudianteORMInicial(BaseInicial):
    __tablename__ = "estudiante"
    codigo: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    ppa: Mapped[float] = mapped_column(Float, default=0.0)
    notas: Mapped[list] = mapped_column(JSON, default=list)
