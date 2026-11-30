"""Crea datos reales PREVIOS a la migración para demostrar su preservación.

Uso: python bootstrap_inicial.py
ATENCIÓN: no ejecutarlo sobre una base ya migrada, ni con datos valiosos.
"""
from sqlalchemy import create_engine, inspect, select, func
from sqlalchemy.orm import Session
from modelos_iniciales import BaseInicial, EstudianteORMInicial

REGISTROS = [
    (101, "Ana Quispe", 18.5, [18, 19]),
    (102, "Luis Mamani", 9.8, [9, 11]),
    (103, "María Choque", 15.2, [15, 16]),
    (104, "José Condori", 10.5, [10, 11]),
    (105, "Rosa Apaza", 12.7, [12, 13]),
]


def crear_bd_inicial(url: str = "sqlite:///academico.db") -> int:
    engine = create_engine(url)
    try:
        if inspect(engine).has_table("estudiante"):
            raise RuntimeError("Ya existe la tabla estudiante. Use una BD nueva para preservar datos.")
        BaseInicial.metadata.create_all(engine)
        with Session(engine) as s:
            for codigo, nombre, ppa, notas in REGISTROS:
                s.add(EstudianteORMInicial(
                    codigo=codigo, nombre=nombre, ppa=ppa, notas=notas
                ))
            s.commit()
            return s.scalar(select(func.count()).select_from(EstudianteORMInicial))
    finally:
        engine.dispose()


if __name__ == "__main__":
    total = crear_bd_inicial()
    print(f"Base inicial: {total} estudiantes; NO existe columna email.")
