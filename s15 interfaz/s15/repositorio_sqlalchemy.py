"""Repositorio que guarda los estudiantes en SQLite usando SQLAlchemy.

El esquema de la tabla lo controla Alembic (carpeta migrations/),
por eso aquí NO se usa create_all().
"""
from __future__ import annotations

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from estudiante import Estudiante
from irepositorio_estudiante import IRepositorioEstudiante
from modelos import EstudianteORM


class RepositorioSQLAlchemy(IRepositorioEstudiante):
    def __init__(self, url: str = "sqlite:///academico.db"):
        self.engine = create_engine(url)
        self._Session = sessionmaker(bind=self.engine, expire_on_commit=False)

    def _sesion(self) -> Session:
        return self._Session()

    def guardar(self, estudiante: Estudiante) -> None:
        with self._sesion() as s, s.begin():
            fila = s.get(EstudianteORM, estudiante.codigo)
            if fila is None:
                s.add(EstudianteORM.desde_dominio(estudiante))
            else:
                fila.actualizar_desde(estudiante)

    def buscar(self, codigo: int) -> Estudiante | None:
        with self._sesion() as s:
            fila = s.get(EstudianteORM, codigo)
            return fila.a_dominio() if fila else None

    def listar(self) -> list[Estudiante]:
        with self._sesion() as s:
            filas = s.scalars(select(EstudianteORM).order_by(EstudianteORM.codigo))
            return [f.a_dominio() for f in filas]

    def eliminar(self, codigo: int) -> bool:
        with self._sesion() as s, s.begin():
            fila = s.get(EstudianteORM, codigo)
            if fila is None:
                return False
            s.delete(fila)
            return True

    def filtrar_aprobados(self, umbral: float) -> list[Estudiante]:
        consulta = (select(EstudianteORM)
                    .where(EstudianteORM.ppa >= umbral)
                    .order_by(EstudianteORM.ppa.desc(), EstudianteORM.codigo))
        with self._sesion() as s:
            return [f.a_dominio() for f in s.scalars(consulta)]

    def ranking_top_n(self, n: int) -> list[Estudiante]:
        if n <= 0:
            return []
        consulta = (select(EstudianteORM)
                    .order_by(EstudianteORM.ppa.desc(), EstudianteORM.codigo)
                    .limit(n))
        with self._sesion() as s:
            return [f.a_dominio() for f in s.scalars(consulta)]
