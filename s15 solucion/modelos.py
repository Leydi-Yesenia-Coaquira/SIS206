"""Modelo final SQLAlchemy 2.0, con columna email (post-migración)."""
from sqlalchemy import Float, JSON, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class EstudianteORM(Base):
    __tablename__ = "estudiante"

    codigo: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    ppa: Mapped[float] = mapped_column(Float, default=0.0)
    notas: Mapped[list] = mapped_column(JSON, default=list)
    email: Mapped[str | None] = mapped_column(String(150), nullable=True)

    def __repr__(self) -> str:
        return f"EstudianteORM(codigo={self.codigo}, nombre={self.nombre!r})"
