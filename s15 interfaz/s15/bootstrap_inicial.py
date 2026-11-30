"""Crea la base de datos en su VERSIÓN INICIAL (antes de las migraciones).

La tabla inicial NO tiene la columna email ni el índice por nombre:
eso lo agregan las migraciones de Alembic.
"""
from __future__ import annotations

import json

from sqlalchemy import create_engine, inspect, text

ESTUDIANTES_INICIALES = [
    (1001, "Ana Quispe Mamani", 16.5, [15, 17, 18]),
    (1002, "Luis Condori Apaza", 12.0, [11, 12, 13]),
    (1003, "María Huanca Flores", 18.2, [18, 19, 17]),
    (1004, "Jorge Ccama Turpo", 9.5, [8, 10, 11]),
    (1005, "Rosa Pari Choque", 14.0, [13, 14, 15]),
]


def crear_bd_inicial(db_url: str = "sqlite:///academico.db") -> None:
    engine = create_engine(db_url)
    try:
        if "estudiante" in inspect(engine).get_table_names():
            return  # Ya existe: no se toca.
        with engine.begin() as con:
            con.execute(text(
                "CREATE TABLE estudiante ("
                " codigo INTEGER PRIMARY KEY,"
                " nombre VARCHAR(120) NOT NULL,"
                " ppa FLOAT NOT NULL,"
                " notas TEXT NOT NULL DEFAULT '[]')"
            ))
            for codigo, nombre, ppa, notas in ESTUDIANTES_INICIALES:
                con.execute(
                    text("INSERT INTO estudiante (codigo, nombre, ppa, notas) "
                         "VALUES (:c, :n, :p, :notas)"),
                    {"c": codigo, "n": nombre, "p": ppa, "notas": json.dumps(notas)},
                )
    finally:
        engine.dispose()


if __name__ == "__main__":
    crear_bd_inicial()
    print("Base inicial lista (sin email ni índice).")
