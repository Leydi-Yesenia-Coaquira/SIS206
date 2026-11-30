"""Prepara academico.db en un solo paso:
1) crea la tabla inicial con 5 estudiantes (si no existe)
2) aplica las migraciones de Alembic hasta la última versión (head)

Uso:  python preparar_bd.py
"""
from pathlib import Path

from alembic import command
from alembic.config import Config

from bootstrap_inicial import crear_bd_inicial

RAIZ = Path(__file__).resolve().parent
URL_BD = f"sqlite:///{(RAIZ / 'academico.db').as_posix()}"

if __name__ == "__main__":
    crear_bd_inicial(URL_BD)
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("script_location", str(RAIZ / "migrations"))
    cfg.set_main_option("sqlalchemy.url", URL_BD)
    command.upgrade(cfg, "head")
    print("academico.db lista y migrada. Ahora ejecuta: python interfaz_s15.py")
