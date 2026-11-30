"""Pruebas automatizadas (pytest). Usan bases TEMPORALES: no tocan academico.db."""
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from bootstrap_inicial import crear_bd_inicial
from estudiante import Estudiante
from interfaz_s15 import interpretar_notas, leer_estudiante
from repositorio_memoria import RepositorioMemoria
from repositorio_sqlalchemy import RepositorioSQLAlchemy
from servicio_estudiante import ServicioEstudiante

RAIZ = Path(__file__).resolve().parent


def migrar(db_url: str) -> None:
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("script_location", str(RAIZ / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")


@pytest.fixture(params=["memoria", "sqlalchemy"])
def servicio(request, tmp_path):
    """La MISMA prueba corre con los dos repositorios (LSP)."""
    if request.param == "memoria":
        repo = RepositorioMemoria()
    else:
        url = f"sqlite:///{(tmp_path / 'prueba.db').as_posix()}"
        crear_bd_inicial(url)
        migrar(url)
        repo = RepositorioSQLAlchemy(url=url)
        for e in repo.listar():
            repo.eliminar(e.codigo)
    return ServicioEstudiante(repo)


def test_crud_completo(servicio):
    servicio.registrar(Estudiante(1, "Ana", 15, [14, 16], "ana@unap.edu.pe"))
    assert servicio.buscar(1).email == "ana@unap.edu.pe"
    servicio.registrar(Estudiante(1, "Ana María", 17, [17]))
    assert servicio.buscar(1).nombre == "Ana María"
    assert len(servicio.listar()) == 1
    assert servicio.eliminar(1) is True
    assert servicio.buscar(1) is None
    assert servicio.eliminar(1) is False


def test_aprobados_y_ranking(servicio):
    for cod, ppa in [(1, 9), (2, 12), (3, 18), (4, 10.5)]:
        servicio.registrar(Estudiante(cod, f"E{cod}", ppa))
    assert [e.codigo for e in servicio.filtrar_aprobados(10.5)] == [3, 2, 4]
    assert [e.codigo for e in servicio.ranking_top_n(2)] == [3, 2]


def test_desempate_por_codigo(servicio):
    servicio.registrar(Estudiante(7, "B", 15))
    servicio.registrar(Estudiante(3, "A", 15))
    assert [e.codigo for e in servicio.ranking_top_n(2)] == [3, 7]


def test_validaciones():
    with pytest.raises(ValueError):
        Estudiante(1, "X", 25)
    with pytest.raises(ValueError):
        Estudiante(1, "", 10)
    with pytest.raises(ValueError):
        interpretar_notas("12, abc")
    with pytest.raises(ValueError):
        leer_estudiante("1", "Ana", "15", "12", "correo-malo")
    assert interpretar_notas("12, 15; 18") == [12, 15, 18]


def test_migracion_preserva_datos(tmp_path):
    url = f"sqlite:///{(tmp_path / 'mig.db').as_posix()}"
    crear_bd_inicial(url)
    eng = create_engine(url)
    with eng.connect() as con:
        antes = con.execute(text("SELECT codigo, nombre, ppa, notas FROM estudiante")).all()
    eng.dispose()

    migrar(url)

    eng = create_engine(url)
    insp = inspect(eng)
    columnas = [c["name"] for c in insp.get_columns("estudiante")]
    indices = [i["name"] for i in insp.get_indexes("estudiante")]
    with eng.connect() as con:
        despues = con.execute(text("SELECT codigo, nombre, ppa, notas FROM estudiante")).all()
    eng.dispose()
    assert "email" in columnas
    assert "ix_estudiante_nombre" in indices
    assert antes == despues and len(despues) == 5
