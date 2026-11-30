"""Ejecución de las consultas solicitadas (BD debe estar migrada)."""
from estudiante import Estudiante
from repositorio_sqlalchemy import RepositorioSQLAlchemy
from servicio_estudiante import ServicioEstudiante


if __name__ == "__main__":
    svc = ServicioEstudiante(RepositorioSQLAlchemy())
    # El bootstrap crea 5 registros. El guardado permite actualizarlos, sin duplicarlos.
    svc.registrar(Estudiante(101, "Ana Quispe", 18.5, [18, 19], "ana@unap.edu.pe"))
    print("TODOS LOS ESTUDIANTES:")
    for e in svc.listar():
        print(f"  {e.codigo} | {e.nombre:16} | PPA={e.ppa:4.1f} | email={e.email}")

    aprobados = svc.filtrar_aprobados(10.5)
    print("\nAPROBADOS (PPA >= 10.5):")
    for e in aprobados:
        print(f"  {e.nombre:16} {e.ppa:4.1f}")

    top3 = svc.ranking_top_n(3)
    print("\nTOP 3:")
    for pos, e in enumerate(top3, start=1):
        print(f"  {pos}. {e.nombre:16} {e.ppa:4.1f}")

    assert len(svc.listar()) == 5
    assert len(aprobados) == 4
    assert len(top3) == 3
    assert [e.ppa for e in top3] == sorted((e.ppa for e in top3), reverse=True)
    print("\nValidaciones del ejemplo: OK")
