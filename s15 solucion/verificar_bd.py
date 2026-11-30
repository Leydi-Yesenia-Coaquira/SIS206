"""Alternativa portable a `sqlite3 academico.db '.schema estudiante'`."""
from sqlalchemy import create_engine, inspect, text


if __name__ == "__main__":
    engine = create_engine("sqlite:///academico.db")
    ins = inspect(engine)
    print("TABLAS:", ins.get_table_names())
    print("COLUMNAS estudiante:")
    for c in ins.get_columns("estudiante"):
        print("  -", c["name"], "->", c["type"])
    print("ÍNDICES:", [x["name"] for x in ins.get_indexes("estudiante")])
    with engine.connect() as conn:
        print("TOTAL REGISTROS:", conn.scalar(text("SELECT count(*) FROM estudiante")))
        print("VERSION ALEMBIC:", conn.scalar(text("SELECT version_num FROM alembic_version")))
    engine.dispose()
