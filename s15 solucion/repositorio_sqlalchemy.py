"""Repositorio SQLAlchemy 2.0 con consultas select() nativas."""
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session
from estudiante import Estudiante
from interfaces import IRepositorioEstudiante
from modelos import Base, EstudianteORM


class RepositorioSQLAlchemy(IRepositorioEstudiante):
    def __init__(
        self,
        engine: Engine | None = None,
        url: str = "sqlite:///academico.db",
        crear_tablas: bool = False,
    ) -> None:
        self._engine = engine if engine is not None else create_engine(url, echo=False)
        # Solo para tests / bases nuevas. Para esquemas existentes, usar Alembic.
        if crear_tablas:
            Base.metadata.create_all(self._engine)

    def guardar(self, e: Estudiante) -> None:
        with Session(self._engine) as s:
            s.merge(EstudianteORM(
                codigo=e.codigo,
                nombre=e.nombre,
                ppa=e.ppa,
                notas=list(e.notas),
                email=e.email,
            ))
            s.commit()

    def buscar(self, cod: int) -> Estudiante | None:
        with Session(self._engine) as s:
            orm = s.get(EstudianteORM, cod)
            return self._dom(orm)

    def listar(self) -> list[Estudiante]:
        with Session(self._engine) as s:
            stmt = select(EstudianteORM).order_by(EstudianteORM.codigo.asc())
            return [self._dom(r) for r in s.scalars(stmt)]

    def eliminar(self, cod: int) -> bool:
        with Session(self._engine) as s:
            orm = s.get(EstudianteORM, cod)
            if orm is None:
                return False
            s.delete(orm)
            s.commit()
            return True

    def filtrar_aprobados(self, umbral: float = 10.5) -> list[Estudiante]:
        with Session(self._engine) as s:
            stmt = (
                select(EstudianteORM)
                .where(EstudianteORM.ppa >= umbral)
                .order_by(EstudianteORM.ppa.desc(), EstudianteORM.codigo.asc())
            )
            return [self._dom(r) for r in s.scalars(stmt)]

    def ranking_top_n(self, n: int = 5) -> list[Estudiante]:
        if n <= 0:
            return []
        with Session(self._engine) as s:
            stmt = (
                select(EstudianteORM)
                .order_by(EstudianteORM.ppa.desc(), EstudianteORM.codigo.asc())
                .limit(n)
            )
            return [self._dom(r) for r in s.scalars(stmt)]

    @staticmethod
    def _dom(orm: EstudianteORM | None) -> Estudiante | None:
        if orm is None:
            return None
        return Estudiante(
            codigo=orm.codigo,
            nombre=orm.nombre,
            ppa=orm.ppa,
            notas=list(orm.notas or []),
            email=orm.email,
        )
