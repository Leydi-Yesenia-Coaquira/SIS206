"""Prueba de integración Alembic: las filas previas sobreviven a ambas revisiones."""
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from bootstrap_inicial import crear_bd_inicial
from repositorio_sqlalchemy import RepositorioSQLAlchemy

PROYECTO = Path(__file__).resolve().parents[1]


def test_migracion_email_e_indice_sin_perdida(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'migracion_prueba.db'}"
    assert crear_bd_inicial(db_url) == 5

    engine = create_engine(db_url)
    antes = inspect(engine)
    assert "email" not in [c["name"] for c in antes.get_columns("estudiante")]
    with engine.connect() as c:
        filas_antes = c.execute(text(
            "SELECT codigo, nombre, ppa, notas FROM estudiante ORDER BY codigo"
        )).all()
    engine.dispose()

    config = Config(str(PROYECTO / "alembic.ini"))
    config.set_main_option("script_location", str(PROYECTO / "migrations"))
    config.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(config, "head")

    engine = create_engine(db_url)
    despues = inspect(engine)
    assert "email" in [c["name"] for c in despues.get_columns("estudiante")]
    assert "ix_estudiante_nombre" in [i["name"] for i in despues.get_indexes("estudiante")]
    with engine.connect() as c:
        filas_despues = c.execute(text(
            "SELECT codigo, nombre, ppa, notas FROM estudiante ORDER BY codigo"
        )).all()
        assert c.scalar(text("SELECT count(*) FROM estudiante")) == 5
        assert c.scalar(text("SELECT count(*) FROM alembic_version")) == 1
    assert filas_antes == filas_despues

    repo = RepositorioSQLAlchemy(engine=engine)
    assert len(repo.filtrar_aprobados()) == 4
    assert [e.codigo for e in repo.ranking_top_n(3)] == [101, 103, 105]
    engine.dispose()
