"""Prueba de sustitución: las mismas operaciones deben funcionar en ambos repositorios."""
import pytest
from sqlalchemy import create_engine
from estudiante import Estudiante
from interfaces import IRepositorioEstudiante
from repositorio_memoria import RepositorioMemoria
from repositorio_sqlalchemy import RepositorioSQLAlchemy


@pytest.fixture(params=["memoria", "sqlalchemy"], ids=["memoria", "sqlalchemy"])
def repo(request, tmp_path):
    if request.param == "memoria":
        yield RepositorioMemoria()
    else:
        engine = create_engine(f"sqlite:///{tmp_path / 'prueba.db'}")
        try:
            yield RepositorioSQLAlchemy(engine=engine, crear_tablas=True)
        finally:
            engine.dispose()


def estudiantes():
    return [
        Estudiante(101, "Ana", 18.5, [18, 19], "ana@example.edu"),
        Estudiante(102, "Luis", 9.8, [9, 11]),
        Estudiante(103, "María", 15.2, [15, 16]),
        Estudiante(104, "José", 10.5, [10, 11]),
        Estudiante(105, "Rosa", 12.7, [12, 13]),
    ]


def test_sustitucion_crud(repo):
    assert isinstance(repo, IRepositorioEstudiante)
    for e in estudiantes():
        repo.guardar(e)
    assert len(repo.listar()) == 5
    assert repo.buscar(103).nombre == "María"
    assert repo.buscar(999) is None
    assert repo.buscar(101).email == "ana@example.edu"

    # Guardar otra vez con el mismo código actualiza; no duplica.
    repo.guardar(Estudiante(103, "María actualizada", 16.0, [16, 16]))
    assert len(repo.listar()) == 5
    assert repo.buscar(103).ppa == 16.0
    assert repo.buscar(103).nombre == "María actualizada"

    assert repo.eliminar(102) is True
    assert repo.eliminar(102) is False
    assert len(repo.listar()) == 4
    assert [e.codigo for e in repo.listar()] == [101, 103, 104, 105]


def test_filtrar_aprobados_y_top3(repo):
    for e in estudiantes():
        repo.guardar(e)
    aprobados = repo.filtrar_aprobados(10.5)
    assert [e.codigo for e in aprobados] == [101, 103, 105, 104]
    assert [e.ppa for e in aprobados] == [18.5, 15.2, 12.7, 10.5]
    assert all(e.ppa >= 10.5 for e in aprobados)

    top3 = repo.ranking_top_n(3)
    assert len(top3) == 3
    assert [e.codigo for e in top3] == [101, 103, 105]
    assert repo.ranking_top_n(0) == []
    assert repo.ranking_top_n(-2) == []
    assert len(repo.ranking_top_n(20)) == 5


def test_orden_de_desempate(repo):
    repo.guardar(Estudiante(3, "C", 15.0))
    repo.guardar(Estudiante(1, "A", 15.0))
    repo.guardar(Estudiante(2, "B", 15.0))
    assert [x.codigo for x in repo.ranking_top_n(3)] == [1, 2, 3]


def test_rechaza_ppa_invalido():
    with pytest.raises(ValueError):
        Estudiante(1, "Fuera de rango", 20.1)
    with pytest.raises(ValueError):
        Estudiante(-1, "Código inválido", 15)
