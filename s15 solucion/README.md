# SIS206 — POO II | Semana 15 resuelta

**Universidad Nacional del Altiplano · Semestre 2026-II**  
**Práctica:** ORM SQLAlchemy 2.0 y migraciones con Alembic.

Este proyecto contiene las dos actividades completamente implementadas, más pruebas de integración, repositorio en memoria para el principio de sustitución y una base SQLite de ejemplo ya migrada. Todo funciona con Python **3.12 o superior**.

## Estructura

```text
SIS206_S15_Solucion/
├── estudiante.py                   Entidad de dominio
├── interfaces.py                   IRepositorioEstudiante
├── modelos_iniciales.py            Tabla ANTES de la migración
├── modelos.py                      Tabla DESPUÉS: email e índice
├── repositorio_memoria.py          Sustitución LSP
├── repositorio_sqlalchemy.py       CRUD y select() nativo
├── servicio_estudiante.py          Servicio que recibe la interfaz
├── bootstrap_inicial.py           Crea BD inicial con 5 alumnos, sin email
├── demo.py                        Ejecuta aprobados y ranking_top_n
├── verificar_bd.py                 Alternativa a sqlite3 .schema
├── alembic.ini                     Configuración de las migraciones
├── migrations/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── d66f3e0f0402_agregar_email_estudiante.py
│       └── db31ba5b777b_add_idx_nombre.py
├── tests/
│   ├── test_repositorios.py
│   └── test_migraciones.py
├── academico.db                   Base migrada, 5 registros
└── requirements.txt
```

## 1. Instalar y ejecutar en VS Code / PowerShell

Abra la **carpeta del proyecto** en VS Code y ejecute:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python demo.py
python verificar_bd.py
python -m pytest -v
alembic history
alembic current
```

En Linux/macOS cambie la activación por `source .venv/bin/activate` y use `python3` si corresponde.

En Windows, si PowerShell bloquea la activación, use directamente `.venv\Scripts\python.exe` antepuesto a cada orden; no es obligatorio cambiar la política de seguridad.

## 2. Actividad 1A — ORM / repositorio / sustitución

- `EstudianteORM` emplea `DeclarativeBase`, `Mapped` y `mapped_column`, con tipos `String`, `Float` y `JSON`.
- `RepositorioSQLAlchemy(IRepositorioEstudiante)` implementa `guardar`, `buscar`, `listar`, `eliminar`, `filtrar_aprobados` y `ranking_top_n`.
- `guardar()` realiza inserción o actualización por código con `Session.merge()`.
- `filtrar_aprobados(10.5)` usa `select().where().order_by()` en la BD, no filtrado en Python.
- `ranking_top_n(3)` aplica `order_by(ppa.desc()).limit(3)` y devuelve tres alumnos, en orden descendente.
- `RepositorioMemoria` implementa el mismo contrato. Las pruebas parametrizadas de `pytest` ejecutan idénticos casos sobre ambos repositorios y comprueban el principio de sustitución.

**Datos incluidos:** Ana 18.5, Luis 9.8, María 15.2, José 10.5 y Rosa 12.7.

**Aprobados esperados (umbral inclusivo 10.5):** Ana, María, Rosa y José.  
**Top 3 esperado:** Ana, María y Rosa.

**Nota sobre Semana 13:** la guía S15 hace referencia a la interfaz y a la prueba de la S13, pero no aporta el código original. Se incluyó una interfaz local coherente y un test parametrizado reproducible. Si el código S13 del estudiante usa firmas diferentes, habrá que ajustar la interfaz/servicio para integrarlo directamente.

## 3. Actividad 2A — Migración reproducible sin pérdida

El ZIP trae `academico.db` **ya migrada** para verificar inmediatamente. Si desea reproducir el proceso completo desde cero, **trabaje con una copia de la carpeta** o elimine solo la base de ejemplo después de respaldarla:

```powershell
# Solo si desea REINICIAR la práctica y no conservar esa BD:
Remove-Item .\academico.db
python bootstrap_inicial.py
alembic history
alembic upgrade head
python verificar_bd.py
python demo.py
```

1. `python bootstrap_inicial.py` crea una tabla de **5 estudiantes sin email** y con sus notas.
2. `migrations/env.py` importa `Base.metadata` desde `modelos.py`.
3. Se generó realmente la primera versión usando `alembic revision --autogenerate -m "agregar_email_estudiante"`: su `upgrade()` contiene `op.add_column(...)`.
4. Se aplicó `alembic upgrade head` al primer estado; los registros se conservaron.
5. Se creó la revisión adicional mediante `alembic revision -m "add_idx_nombre"` y se editó para añadir `op.create_index(...)` y su `downgrade()`.
6. Se aplicó nuevamente `alembic upgrade head`; los 5 registros siguen presentes.
7. `alembic history`, `alembic current` y `python verificar_bd.py` permiten examinar el resultado final. `alembic check` confirma ausencia de cambios pendientes según metadatos.

**Importante:** las dos revisiones ya están incluidas en `migrations/versions/`. No ejecute `alembic revision --autogenerate` nuevamente intentando obtener la MISMA revisión: en el proyecto entregado la migración ya existe. Para generar su propia migración, parta de una copia nueva del proyecto sin revisiones y ajuste secuencialmente el modelo inicial y el modelo actualizado.

En la actividad original se sugiere `sqlite3 academico.db ".schema estudiante"`, pero `sqlite3` como ejecutable externo puede no estar instalado en Windows. `python verificar_bd.py` informa las mismas columnas/índices y resulta portable. Otra opción es SQLite Viewer en VS Code.

## 4. Comprobaciones y resultados

| Prueba | Resultado esperado |
|---|---|
| Sustitución con repositorios memoria/SQLAlchemy | Pasan los mismos casos CRUD |
| Aprobados con PPA >= 10.5 | 4 estudiantes |
| `ranking_top_n(3)` | 3 estudiantes, orden 18.5, 15.2, 12.7 |
| Migrar BD original | Los 5 estudiantes persisten sin cambios de sus datos originales |
| Columnas de tabla `estudiante` | `codigo`, `nombre`, `ppa`, `notas`, `email` |
| Índice nuevo | `ix_estudiante_nombre` |
| `alembic history` | 2 revisiones: email e índice |

## 5. Explicación técnica breve

El **modelo de dominio** (`Estudiante`) no está acoplado a SQLAlchemy. La clase `EstudianteORM` es la representación persistente, y `RepositorioSQLAlchemy` realiza la conversión entre ambas mediante `_dom`. El patrón repositorio encapsula la persistencia; `ServicioEstudiante` depende del contrato `IRepositorioEstudiante`. Esa separación permite reemplazar el repositorio por uno en memoria sin modificar el servicio (Liskov e inversión de dependencias).

La migración Alembic usa `nullable=True` para `email`, ya que los cinco estudiantes preexistentes no tienen todavía correo registrado. Al dejar el campo opcional, la base puede incorporar la columna sin requerir inventar direcciones de correo ni borrar filas. Es necesario verificar los scripts generados automáticamente antes de aplicarlos.

## Referencias

- SQLAlchemy. ORM Quick Start: https://docs.sqlalchemy.org/en/20/orm/quickstart.html
- SQLAlchemy. ORM Querying Guide: https://docs.sqlalchemy.org/en/20/orm/queryguide/select.html
- Alembic. Auto Generating Migrations: https://alembic.sqlalchemy.org/en/latest/autogenerate.html
