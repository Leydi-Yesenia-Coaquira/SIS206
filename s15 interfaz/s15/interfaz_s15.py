"""Interfaz gráfica de la práctica SIS206 - Semana 15 (Tkinter + SQLAlchemy/Alembic).

Uso (desde la carpeta del proyecto):
    python interfaz_s15.py

No necesita paquetes gráficos adicionales: Tkinter forma parte de Python en Windows.
La aplicación usa academico.db de ESTA carpeta, no la carpeta de trabajo de la terminal.
"""
from __future__ import annotations

import queue
import re
import math
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

from bootstrap_inicial import crear_bd_inicial
from estudiante import Estudiante
from repositorio_memoria import RepositorioMemoria
from repositorio_sqlalchemy import RepositorioSQLAlchemy
from servicio_estudiante import ServicioEstudiante

RAIZ = Path(__file__).resolve().parent
RUTA_BD = RAIZ / "academico.db"
URL_BD = f"sqlite:///{RUTA_BD.as_posix()}"

COLORES = {
    "fondo": "#f3f6fa",
    "blanco": "#ffffff",
    "primario": "#172b4d",
    "subtitulo": "#63748b",
    "acento": "#087f8c",
    "acento_suave": "#e6f6f5",
    "borde": "#dce4ee",
    "verde": "#137e54",
    "rojo": "#a73535",
    "oscuro": "#25344c",
}


def interpretar_notas(valor: str) -> list[float]:
    """Convierte '12, 15, 18' en lista de notas con validación 0..20."""
    if not valor.strip():
        return []
    partes = [n.strip() for n in re.split(r"[;,]", valor)]
    if any(not p for p in partes):
        raise ValueError("Escribe las notas separadas por comas, sin separadores vacíos.")
    try:
        notas = [float(p) for p in partes]
    except ValueError as exc:
        raise ValueError("Las notas deben ser números separados por comas, por ejemplo 12, 15, 18.") from exc
    if any(not math.isfinite(nota) or not 0 <= nota <= 20 for nota in notas):
        raise ValueError("Cada nota debe estar comprendida entre 0 y 20.")
    return notas


def leer_estudiante(codigo: str, nombre: str, ppa: str, notas: str, email: str) -> Estudiante:
    """Valida el formulario sin depender de Tkinter para facilitar pruebas."""
    try:
        cod = int(codigo.strip())
    except ValueError as exc:
        raise ValueError("El código debe ser un número entero positivo.") from exc
    try:
        promedio = float(ppa.strip().replace(",", "."))
    except ValueError as exc:
        raise ValueError("El PPA debe ser numérico (por ejemplo, 15.5).") from exc
    if not math.isfinite(promedio):
        raise ValueError("El PPA debe ser un número finito entre 0 y 20.")
    nombre_limpio = nombre.strip()
    if len(nombre_limpio) > 120:
        raise ValueError("El nombre no puede superar los 120 caracteres.")
    correo = email.strip() or None
    if correo and (len(correo) > 150 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", correo)):
        raise ValueError("El email debe tener un formato válido (ejemplo@dominio.edu.pe).")
    return Estudiante(cod, nombre_limpio, promedio, interpretar_notas(notas), correo)


def obtener_estado_bd(db_url: str = URL_BD) -> dict:
    """Consulta esquema real, registros e historial de migraciones de SQLite."""
    engine = create_engine(db_url)
    try:
        insp = inspect(engine)
        tablas = insp.get_table_names()
        columnas = insp.get_columns("estudiante") if "estudiante" in tablas else []
        indices = insp.get_indexes("estudiante") if "estudiante" in tablas else []
        with engine.connect() as con:
            cantidad = con.scalar(text("SELECT COUNT(*) FROM estudiante")) if "estudiante" in tablas else 0
            revision = (con.scalar(text("SELECT version_num FROM alembic_version"))
                        if "alembic_version" in tablas else None)
        return {"tablas": tablas, "columnas": columnas, "indices": indices,
                "cantidad": cantidad, "revision": revision}
    finally:
        engine.dispose()


def obtener_historial() -> list[tuple[str, str]]:
    config = Config(str(RAIZ / "alembic.ini"))
    config.set_main_option("script_location", str(RAIZ / "migrations"))
    return [(s.revision, s.doc or "Sin descripción")
            for s in ScriptDirectory.from_config(config).walk_revisions()]


def simular_migracion_sin_perdida() -> dict:
    """Prueba las 2 migraciones en una BD TEMPORAL, sin alterar academico.db."""
    with tempfile.TemporaryDirectory(prefix="sis206_s15_") as carpeta:
        db_url = f"sqlite:///{(Path(carpeta) / 'prueba_migracion.db').as_posix()}"
        crear_bd_inicial(db_url)
        eng = create_engine(db_url)
        try:
            columnas_antes = [c["name"] for c in inspect(eng).get_columns("estudiante")]
            with eng.connect() as con:
                filas_antes = con.execute(text(
                    "SELECT codigo, nombre, ppa, notas FROM estudiante ORDER BY codigo"
                )).all()
        finally:
            eng.dispose()

        cfg = Config(str(RAIZ / "alembic.ini"))
        cfg.set_main_option("script_location", str(RAIZ / "migrations"))
        cfg.set_main_option("sqlalchemy.url", db_url)
        command.upgrade(cfg, "head")

        eng = create_engine(db_url)
        try:
            insp = inspect(eng)
            columnas_despues = [c["name"] for c in insp.get_columns("estudiante")]
            indices = [i["name"] for i in insp.get_indexes("estudiante")]
            with eng.connect() as con:
                filas_despues = con.execute(text(
                    "SELECT codigo, nombre, ppa, notas FROM estudiante ORDER BY codigo"
                )).all()
                revision_final = con.scalar(text("SELECT version_num FROM alembic_version"))
        finally:
            eng.dispose()

        return {
            "columnas_antes": columnas_antes,
            "columnas_despues": columnas_despues,
            "indices": indices,
            "antes": len(filas_antes),
            "despues": len(filas_despues),
            "sin_perdida": filas_antes == filas_despues,
            "email_agregado": "email" not in columnas_antes and "email" in columnas_despues,
            "indice_agregado": "ix_estudiante_nombre" in indices,
            "revision_final": revision_final,
        }


class AppS15(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SIS206 · Semana 15 | Laboratorio visual SQLAlchemy + Alembic")
        self.geometry("1250x790")
        self.minsize(1020, 660)
        self.configure(bg=COLORES["fondo"])
        self._configurar_estilo()
        self.repo_sql = RepositorioSQLAlchemy(url=URL_BD)
        self.repo_memoria = RepositorioMemoria()
        self.modo = tk.StringVar(value="SQLite · SQLAlchemy")
        self.estado = tk.StringVar(value="Proyecto listo. Selecciona una opción para empezar.")
        self.consulta_actual = tk.StringVar(value="Todos")
        self.umbral = tk.StringVar(value="10.5")
        self.top_n = tk.StringVar(value="3")
        self.campo = {k: tk.StringVar() for k in ("codigo", "nombre", "ppa", "notas", "email")}
        self.campo["ppa"].set("0.0")
        self.cola_pruebas: queue.Queue = queue.Queue()
        self.tests_en_ejecucion = False

        self._construir_cabecera()
        self._construir_estado()
        self._construir_pestanas()
        self._poblar_memoria_desde_sqlite()
        self.mostrar_estudiantes()
        self.mostrar_analisis()
        self.mostrar_esquema()
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def _configurar_estilo(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=COLORES["fondo"])
        style.configure("Tarjeta.TFrame", background=COLORES["blanco"])
        style.configure("TLabel", background=COLORES["fondo"], foreground=COLORES["oscuro"], font=("Segoe UI", 10))
        style.configure("Tarjeta.TLabel", background=COLORES["blanco"], foreground=COLORES["oscuro"], font=("Segoe UI", 10))
        style.configure("Titular.TLabel", background=COLORES["blanco"], foreground=COLORES["primario"], font=("Segoe UI", 14, "bold"))
        style.configure("Dato.TLabel", background=COLORES["blanco"], foreground=COLORES["acento"], font=("Segoe UI", 21, "bold"))
        style.configure("TButton", font=("Segoe UI", 10), padding=(13, 8))
        style.configure("Accion.TButton", font=("Segoe UI", 10, "bold"), padding=(14, 9),
                        foreground="white", background=COLORES["acento"], borderwidth=0)
        style.map("Accion.TButton", background=[("active", "#056a75"), ("disabled", "#a1c5c7")])
        style.configure("Peligro.TButton", foreground=COLORES["rojo"])
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=27, background="white",
                        foreground=COLORES["oscuro"], fieldbackground="white", bordercolor=COLORES["borde"])
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"),
                        background="#e9f0f6", foreground=COLORES["primario"])
        style.map("Treeview", background=[("selected", "#d1ecec")], foreground=[("selected", "#172b4d")])
        style.configure("TNotebook", background=COLORES["fondo"], borderwidth=0)
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(14, 11))
        style.map("TNotebook.Tab", background=[("selected", "white"), ("!selected", "#e0e7ef")],
                  foreground=[("selected", COLORES["acento"]), ("!selected", COLORES["primario"])])

    def _construir_cabecera(self):
        header = tk.Frame(self, bg=COLORES["primario"], height=108)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="SIS206  /  PROGRAMACIÓN ORIENTADA A OBJETOS II",
                 bg=COLORES["primario"], fg="#a8e0dc", font=("Segoe UI", 10, "bold")
                 ).pack(anchor="w", padx=24, pady=(14, 0))
        tk.Label(header, text="Semana 15 · Laboratorio visual de ORM y migraciones",
                 bg=COLORES["primario"], fg="white", font=("Segoe UI", 19, "bold")
                 ).pack(anchor="w", padx=24, pady=(0, 3))
        tk.Label(header, text=f"Base activa: {RUTA_BD}", bg=COLORES["primario"],
                 fg="#bed2e7", font=("Consolas", 9)).pack(anchor="w", padx=24)

    def _construir_pestanas(self):
        wrap = ttk.Frame(self, padding=(16, 14, 16, 8))
        wrap.pack(fill="both", expand=True)
        self.tabs = ttk.Notebook(wrap)
        self.tabs.pack(fill="both", expand=True)
        self.tab_estudiantes = ttk.Frame(self.tabs, padding=12)
        self.tab_analisis = ttk.Frame(self.tabs, padding=12)
        self.tab_bd = ttk.Frame(self.tabs, padding=12)
        self.tab_tests = ttk.Frame(self.tabs, padding=12)
        self.tab_diseno = ttk.Frame(self.tabs, padding=12)
        for tab, nombre in [
            (self.tab_estudiantes, "1 · Estudiantes / CRUD"),
            (self.tab_analisis, "2 · Aprobados y ranking"),
            (self.tab_bd, "3 · SQLite y Alembic"),
            (self.tab_tests, "4 · Pruebas automatizadas"),
            (self.tab_diseno, "5 · Arquitectura POO"),
        ]:
            self.tabs.add(tab, text=nombre)
        self._tab_crud()
        self._tab_consultas()
        self._tab_migraciones()
        self._tab_pruebas()
        self._tab_arquitectura()

    def _construir_estado(self):
        pie = tk.Frame(self, bg=COLORES["primario"], height=34)
        pie.pack(side="bottom", fill="x")
        tk.Label(pie, textvariable=self.estado, bg=COLORES["primario"], fg="white",
                 anchor="w", font=("Segoe UI", 9)).pack(fill="x", padx=18, pady=7)

    @staticmethod
    def _tarjeta(parent, title, padding=14):
        card = ttk.Frame(parent, style="Tarjeta.TFrame", padding=padding)
        ttk.Label(card, text=title, style="Titular.TLabel").pack(anchor="w", pady=(0, 10))
        return card

    @staticmethod
    def _tabla(parent, campos, alturas=10):
        container = ttk.Frame(parent, style="Tarjeta.TFrame")
        cols = [x[0] for x in campos]
        tree = ttk.Treeview(container, columns=cols, show="headings", height=alturas, selectmode="browse")
        for nombre, titulo, ancho in campos:
            tree.heading(nombre, text=titulo)
            tree.column(nombre, width=ancho, minwidth=55, anchor="w")
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return container, tree

    def _modo_repositorio(self):
        return self.repo_sql if self.modo.get().startswith("SQLite") else self.repo_memoria

    def _servicio(self):
        return ServicioEstudiante(self._modo_repositorio())

    def _poblar_memoria_desde_sqlite(self):
        try:
            for e in self.repo_sql.listar():
                self.repo_memoria.guardar(e)
        except Exception as exc:
            self.estado.set("Advertencia: no se pudo leer la BD migrada: " + str(exc))

    def cambiar_repositorio(self, *_):
        self.estado.set("Repositorio activo: " + self.modo.get() + " · Misma interfaz, distinta persistencia")
        self.mostrar_estudiantes()
        self.mostrar_analisis()

    def _tab_crud(self):
        pane = self.tab_estudiantes
        banner = ttk.Frame(pane)
        banner.pack(fill="x", pady=(0, 12))
        ttk.Label(banner, text="Repositorio:", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 8))
        selector = ttk.Combobox(banner, textvariable=self.modo, state="readonly", width=25,
                                values=["SQLite · SQLAlchemy", "Memoria · LSP"])
        selector.pack(side="left", padx=(0, 16))
        selector.bind("<<ComboboxSelected>>", self.cambiar_repositorio)
        ttk.Label(banner, text="Cambiar a Memoria permite observar el principio de sustitución (LSP).",
                  foreground=COLORES["subtitulo"]).pack(side="left")
        body = ttk.Frame(pane)
        body.pack(fill="both", expand=True)
        izquierdo = self._tarjeta(body, "Ficha de estudiante")
        izquierdo.pack(side="left", fill="y", padx=(0, 12))
        etiquetas = [("codigo", "Código"), ("nombre", "Nombre completo"),
                     ("ppa", "PPA (0 a 20)"), ("notas", "Notas (ej.: 12, 15, 18)"),
                     ("email", "Correo electrónico")]
        for clave, nombre in etiquetas:
            ttk.Label(izquierdo, text=nombre, style="Tarjeta.TLabel").pack(anchor="w", pady=(3, 2))
            ttk.Entry(izquierdo, textvariable=self.campo[clave], width=34).pack(fill="x", pady=(0, 1))
        ttk.Label(izquierdo, text="Guardar inserta o actualiza por código.",
                  style="Tarjeta.TLabel", wraplength=250).pack(anchor="w", pady=(7, 4))
        acciones = ttk.Frame(izquierdo, style="Tarjeta.TFrame")
        acciones.pack(fill="x")
        acciones.columnconfigure(0, weight=1)
        acciones.columnconfigure(1, weight=1)
        ttk.Button(acciones, text="Guardar / actualizar", style="Accion.TButton",
                   command=self.guardar_estudiante).grid(row=0, column=0, columnspan=2, sticky="ew", pady=2)
        ttk.Button(acciones, text="Buscar", command=self.buscar_estudiante).grid(row=1, column=0, sticky="ew", padx=(0, 3), pady=2)
        ttk.Button(acciones, text="Eliminar", style="Peligro.TButton",
                   command=self.eliminar_estudiante).grid(row=1, column=1, sticky="ew", padx=(3, 0), pady=2)
        ttk.Button(acciones, text="Limpiar formulario", command=self.limpiar_formulario).grid(row=2, column=0, columnspan=2, sticky="ew", pady=2)
        derecho = self._tarjeta(body, "Registros de estudiantes (selecciona una fila para editar)")
        derecho.pack(side="left", fill="both", expand=True)
        tb, self.tabla_estudiantes = self._tabla(derecho,
            [("codigo", "Código", 80), ("nombre", "Nombre", 190), ("ppa", "PPA", 70),
             ("notas", "Notas", 145), ("email", "Email", 200)], 10)
        tb.pack(fill="both", expand=True)
        self.tabla_estudiantes.bind("<<TreeviewSelect>>", self.seleccionar_estudiante)
        inferior = ttk.Frame(derecho, style="Tarjeta.TFrame")
        inferior.pack(fill="x", pady=(10, 0))
        self.cantidad_texto = tk.StringVar(value="0 estudiantes")
        ttk.Label(inferior, textvariable=self.cantidad_texto, style="Tarjeta.TLabel").pack(side="left")
        ttk.Button(inferior, text="Actualizar listado", command=self.mostrar_estudiantes).pack(side="right")

    def mostrar_estudiantes(self):
        for item in self.tabla_estudiantes.get_children():
            self.tabla_estudiantes.delete(item)
        try:
            estudiantes = self._servicio().listar()
            for e in estudiantes:
                self.tabla_estudiantes.insert("", "end", iid=str(e.codigo), values=(
                    e.codigo, e.nombre, f"{e.ppa:.1f}", ", ".join(f"{x:g}" for x in e.notas), e.email or "—"))
            self.cantidad_texto.set(f"{len(estudiantes)} estudiante(s) · {self.modo.get()}")
        except Exception as exc:
            self.cantidad_texto.set("No se pudo consultar la BD")
            self.estado.set("Error de lectura: " + str(exc))

    def seleccionar_estudiante(self, _event=None):
        seleccion = self.tabla_estudiantes.selection()
        if seleccion:
            item = self.tabla_estudiantes.item(seleccion[0])
            datos = item["values"]
            if datos:
                codigo = int(datos[0])
                try:
                    e = self._servicio().buscar(codigo)
                    if e:
                        self._mostrar_en_formulario(e)
                except Exception as exc:
                    self.estado.set(f"No se pudo abrir el estudiante: {exc}")

    def _mostrar_en_formulario(self, e):
        self.campo["codigo"].set(str(e.codigo))
        self.campo["nombre"].set(e.nombre)
        self.campo["ppa"].set(f"{e.ppa:g}")
        self.campo["notas"].set(", ".join(f"{x:g}" for x in e.notas))
        self.campo["email"].set(e.email or "")

    def guardar_estudiante(self):
        try:
            estudiante = leer_estudiante(*(self.campo[x].get() for x in
                                            ("codigo", "nombre", "ppa", "notas", "email")))
            anterior = self._servicio().buscar(estudiante.codigo)
            self._servicio().registrar(estudiante)
            self.estado.set(("Actualizado" if anterior else "Registrado") + f": {estudiante.nombre} (#{estudiante.codigo})")
            self.mostrar_estudiantes()
            self.mostrar_analisis()
            self.mostrar_esquema()
        except Exception as exc:
            messagebox.showerror("No se pudo guardar", str(exc), parent=self)

    def buscar_estudiante(self):
        try:
            codigo = int(self.campo["codigo"].get().strip())
            e = self._servicio().buscar(codigo)
            if e is None:
                messagebox.showinfo("Sin resultados", "No existe el código indicado.", parent=self)
                return
            self._mostrar_en_formulario(e)
            if self.tabla_estudiantes.exists(str(codigo)):
                self.tabla_estudiantes.selection_set(str(codigo))
                self.tabla_estudiantes.see(str(codigo))
            self.estado.set(f"Estudiante encontrado: {e.nombre}")
        except ValueError:
            messagebox.showerror("Código inválido", "Introduce un código numérico entero.", parent=self)
        except Exception as exc:
            messagebox.showerror("Error de búsqueda", str(exc), parent=self)

    def eliminar_estudiante(self):
        try:
            codigo = int(self.campo["codigo"].get().strip())
            e = self._servicio().buscar(codigo)
            if e is None:
                messagebox.showinfo("Sin resultados", "No existe ese estudiante.", parent=self)
                return
            if not messagebox.askyesno("Confirmar eliminación",
                    f"¿Eliminar a {e.nombre} (código {codigo}) del repositorio {self.modo.get()}?",
                    icon="warning", parent=self):
                return
            self._modo_repositorio().eliminar(codigo)
            self.limpiar_formulario()
            self.mostrar_estudiantes()
            self.mostrar_analisis()
            self.mostrar_esquema()
            self.estado.set(f"Estudiante #{codigo} eliminado de {self.modo.get()}.")
        except ValueError:
            messagebox.showerror("Código inválido", "Indica o selecciona el código a eliminar.", parent=self)
        except Exception as exc:
            messagebox.showerror("Error de eliminación", str(exc), parent=self)

    def limpiar_formulario(self):
        for var in self.campo.values():
            var.set("")
        self.campo["ppa"].set("0.0")
        self.tabla_estudiantes.selection_remove(*self.tabla_estudiantes.selection())

    def _tab_consultas(self):
        header = self._tarjeta(self.tab_analisis, "Consultas SQL con select(), where(), order_by() y limit()", 14)
        header.pack(fill="x", pady=(0, 10))
        toolbar = ttk.Frame(header, style="Tarjeta.TFrame")
        toolbar.pack(fill="x")
        ttk.Label(toolbar, text="Umbral de aprobados:", style="Tarjeta.TLabel").pack(side="left")
        ttk.Entry(toolbar, width=8, textvariable=self.umbral).pack(side="left", padx=(8, 24))
        ttk.Label(toolbar, text="Top N:", style="Tarjeta.TLabel").pack(side="left")
        ttk.Entry(toolbar, width=6, textvariable=self.top_n).pack(side="left", padx=(8, 16))
        ttk.Button(toolbar, text="Ejecutar consultas", style="Accion.TButton",
                   command=self.mostrar_analisis).pack(side="left")
        self.resumen_analisis = tk.StringVar(value="")
        ttk.Label(header, textvariable=self.resumen_analisis, style="Tarjeta.TLabel").pack(anchor="w", pady=(9, 0))
        paneles = ttk.Frame(self.tab_analisis)
        paneles.pack(fill="both", expand=True)
        card_a = self._tarjeta(paneles, "Aprobados: PPA >= umbral")
        card_a.pack(side="left", fill="both", expand=True, padx=(0, 7))
        holder_a, self.tabla_aprobados = self._tabla(card_a, [("codigo", "Código", 80),
            ("nombre", "Estudiante", 180), ("ppa", "PPA", 90)], 8)
        holder_a.pack(fill="both", expand=True)
        self.sql_aprobados = ttk.Label(card_a, style="Tarjeta.TLabel", wraplength=450,
                                       text="SELECT ... WHERE ppa >= :umbral ORDER BY ppa DESC")
        self.sql_aprobados.pack(anchor="w", pady=(8, 0))
        card_r = self._tarjeta(paneles, "Ranking de los mejores estudiantes")
        card_r.pack(side="left", fill="both", expand=True, padx=(7, 0))
        holder_r, self.tabla_ranking = self._tabla(card_r, [("pos", "#", 45),
            ("nombre", "Estudiante", 170), ("ppa", "PPA", 80)], 7)
        holder_r.pack(fill="both", expand=True)
        self.canvas_ranking = tk.Canvas(card_r, bg="white", height=165, highlightthickness=0)
        self.canvas_ranking.pack(fill="x", pady=(10, 0))
        ttk.Label(card_r, text="SELECT ... ORDER BY ppa DESC LIMIT :n",
                  style="Tarjeta.TLabel").pack(anchor="w", pady=(4, 0))

    def mostrar_analisis(self):
        try:
            umbral = float(self.umbral.get().strip().replace(",", "."))
            n = int(self.top_n.get().strip())
            if not 0 <= umbral <= 20 or not 1 <= n <= 50:
                raise ValueError("Umbral entre 0 y 20; Top N entre 1 y 50.")
            servicio = self._servicio()
            aprobados = servicio.filtrar_aprobados(umbral)
            mejores = servicio.ranking_top_n(n)
            total = len(servicio.listar())
            for tree in (self.tabla_aprobados, self.tabla_ranking):
                for item in tree.get_children():
                    tree.delete(item)
            for e in aprobados:
                self.tabla_aprobados.insert("", "end", values=(e.codigo, e.nombre, f"{e.ppa:.1f}"))
            for i, e in enumerate(mejores, 1):
                self.tabla_ranking.insert("", "end", values=(i, e.nombre, f"{e.ppa:.1f}"))
            self.resumen_analisis.set(f"Repositorio: {self.modo.get()}     ·     Total: {total}     ·     Aprobados: {len(aprobados)}     ·     Ranking: {len(mejores)}")
            self.sql_aprobados.configure(text=f"SELECT ... WHERE ppa >= {umbral:g} ORDER BY ppa DESC")
            self._dibujar_barras(mejores)
        except Exception as exc:
            self.estado.set(f"No se pueden ejecutar las consultas: {exc}")

    def _dibujar_barras(self, mejores):
        cv = self.canvas_ranking
        cv.delete("all")
        # Se presenta el máximo de 5 barras para que las etiquetas sigan siendo legibles.
        for i, e in enumerate(mejores[:5]):
            y = 8 + i * 30
            etiqueta = e.nombre[:14] + ("…" if len(e.nombre) > 14 else "")
            cv.create_text(4, y + 10, text=etiqueta, anchor="w", fill=COLORES["primario"], font=("Segoe UI", 9))
            cv.create_rectangle(145, y + 4, 395, y + 19, fill="#e4edf2", outline="")
            cv.create_rectangle(145, y + 4, 145 + 250 * (e.ppa / 20), y + 19,
                                fill=COLORES["acento"], outline="")
            cv.create_text(403, y + 11, text=f"{e.ppa:.1f}", anchor="w", fill=COLORES["primario"])
        if not mejores:
            cv.create_text(9, 20, text="Sin resultados para el criterio seleccionado", anchor="w")

    def _tab_migraciones(self):
        resumen = self._tarjeta(self.tab_bd, "Estructura real de la base de datos y migraciones")
        resumen.pack(fill="x", pady=(0, 10))
        self.info_bd = tk.StringVar(value="Cargando ...")
        ttk.Label(resumen, textvariable=self.info_bd, style="Tarjeta.TLabel", wraplength=1030,
                  justify="left").pack(anchor="w")
        ttk.Button(resumen, text="Actualizar esquema", command=self.mostrar_esquema).pack(anchor="e", pady=(8, 0))
        medio = ttk.Frame(self.tab_bd)
        medio.pack(fill="both", expand=True)
        izq = self._tarjeta(medio, "Columnas / índices reales")
        izq.pack(side="left", fill="both", expand=True, padx=(0, 8))
        holder, self.tabla_columnas = self._tabla(izq, [("col", "Columna", 140), ("tipo", "Tipo", 150),
            ("nulo", "Admite NULL", 100)], 8)
        holder.pack(fill="both", expand=True)
        self.label_indices = tk.StringVar(value="Índices: —")
        ttk.Label(izq, textvariable=self.label_indices, style="Tarjeta.TLabel", wraplength=450).pack(anchor="w", pady=(8, 0))
        der = self._tarjeta(medio, "Historial Alembic / demostración real")
        der.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.historial = tk.Text(der, height=10, font=("Consolas", 9), bg="#f6f9fc", fg=COLORES["oscuro"],
                                relief="flat", wrap="word", padx=10, pady=9)
        self.historial.pack(fill="both", expand=True)
        ttk.Button(der, text="Simular migración sin perder datos", style="Accion.TButton",
                   command=self.ver_simulacion).pack(fill="x", pady=(10, 0))
        ttk.Label(der, text="Crea una BD temporal nueva, agrega email e índice y compara filas."
                  " No modifica academico.db.", style="Tarjeta.TLabel", wraplength=460).pack(anchor="w", pady=(7, 0))

    def mostrar_esquema(self):
        for item in self.tabla_columnas.get_children():
            self.tabla_columnas.delete(item)
        try:
            estado = obtener_estado_bd()
            cols = estado["columnas"]
            for col in cols:
                self.tabla_columnas.insert("", "end", values=(col["name"], str(col["type"]),
                    "Sí" if col["nullable"] else "No"))
            self.info_bd.set(f"Archivo: academico.db   ·   Tablas: {', '.join(estado['tablas']) or 'ninguna'}"
                             f"   ·   Estudiantes: {estado['cantidad']}   ·   Versión aplicada: {estado['revision'] or 'SIN VERSIÓN'}")
            indices = [i["name"] for i in estado["indices"]]
            self.label_indices.set("Índices en estudiante: " + (", ".join(indices) if indices else "ninguno"))
            historia = obtener_historial()
            info = ["MIGRACIONES DISPONIBLES", "-" * 48]
            for rev, titulo in historia:
                info.append(f"{rev}  {titulo}")
            info += ["", "ESTADO DEL PROYECTO", f"Versión de la BD: {estado['revision'] or '(sin migrar)'}",
                     f"Campo email: {'PRESENTE' if any(c['name']=='email' for c in cols) else 'AUSENTE'}",
                     f"Índice nombre: {'PRESENTE' if 'ix_estudiante_nombre' in indices else 'AUSENTE'}",
                     "", "Pulsa el botón para demostrar la migración",
                     "en una base temporal sin tocar los datos de clase."]
            self._escribir_historial("\n".join(info))
        except Exception as exc:
            self.info_bd.set("Error al inspeccionar SQLite: " + str(exc))

    def _escribir_historial(self, contenido):
        self.historial.configure(state="normal")
        self.historial.delete("1.0", "end")
        self.historial.insert("end", contenido)
        self.historial.configure(state="disabled")

    def ver_simulacion(self):
        try:
            datos = simular_migracion_sin_perdida()
            ok = all(datos[k] for k in ("sin_perdida", "email_agregado", "indice_agregado"))
            texto = ["DEMOSTRACIÓN REAL EN BD TEMPORAL", "=" * 47,
                     "1. Crear tabla inicial y 5 estudiantes",
                     f"   Columnas: {', '.join(datos['columnas_antes'])}",
                     f"   Registros antes: {datos['antes']}", "",
                     "2. Ejecutar command.upgrade(cfg, 'head')",
                     f"   Columnas: {', '.join(datos['columnas_despues'])}",
                     f"   Índices: {', '.join(datos['indices'])}",
                     f"   Registros después: {datos['despues']}", "",
                     "3. Comparar código, nombre, PPA y notas originales",
                     f"   Idénticos antes y después: {'SÍ' if datos['sin_perdida'] else 'NO'}",
                     f"   email agregado: {'SÍ' if datos['email_agregado'] else 'NO'}",
                     f"   índice agregado: {'SÍ' if datos['indice_agregado'] else 'NO'}",
                     f"   revision final: {datos['revision_final']}", "",
                     "RESULTADO: " + ("CORRECTO · SIN PÉRDIDA" if ok else "REVISAR RESULTADOS"),
                     "La BD principal no se ha modificado."]
            self._escribir_historial("\n".join(texto))
            self.estado.set("Demostración Alembic: " + ("correcta, sin pérdida" if ok else "revisar resultado"))
        except Exception as exc:
            messagebox.showerror("Error de demostración Alembic", str(exc), parent=self)

    def _tab_pruebas(self):
        card = self._tarjeta(self.tab_tests, "Pruebas de sustitución y migración con pytest")
        card.pack(fill="both", expand=True)
        ttk.Label(card, text="Se ejecutan las pruebas reales del proyecto (SQLAlchemy y Alembic), en"
                  " bases de datos temporales; no se eliminan alumnos de academico.db.",
                  style="Tarjeta.TLabel", wraplength=940).pack(anchor="w", pady=(0, 10))
        self.boton_tests = ttk.Button(card, text="Ejecutar pruebas ahora", style="Accion.TButton",
                                      command=self.ejecutar_pruebas)
        self.boton_tests.pack(anchor="w", pady=(0, 10))
        self.salida_tests = tk.Text(card, font=("Consolas", 10), bg="#13233c", fg="#e9f4fa",
                                   wrap="word", padx=14, pady=12)
        self.salida_tests.insert("end", "Presiona «Ejecutar pruebas ahora» para ver el resultado real.\n\n"
             "Incluye: CRUD, consulta de aprobados, ranking, desempates, validaciones,\n"
             "LSP memoria/SQLAlchemy y migración preservando los registros.")
        self.salida_tests.configure(state="disabled")
        self.salida_tests.pack(fill="both", expand=True)

    def ejecutar_pruebas(self):
        if self.tests_en_ejecucion:
            return
        self.tests_en_ejecucion = True
        self.boton_tests.configure(state="disabled")
        self.estado.set("Ejecutando pruebas automatizadas ...")
        self._salida_pruebas("Ejecutando: python -m pytest -v --color=no\n")
        threading.Thread(target=self._trabajador_tests, daemon=True).start()
        self.after(150, self._comprobar_cola_tests)

    def _trabajador_tests(self):
        try:
            p = subprocess.run([sys.executable, "-m", "pytest", "-v", "--color=no"],
                               cwd=RAIZ, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=90)
            self.cola_pruebas.put((p.returncode, p.stdout + "\n" + p.stderr))
        except Exception as exc:
            self.cola_pruebas.put((1, str(exc)))

    def _comprobar_cola_tests(self):
        try:
            codigo, salida = self.cola_pruebas.get_nowait()
        except queue.Empty:
            self.after(150, self._comprobar_cola_tests)
            return
        self.tests_en_ejecucion = False
        self.boton_tests.configure(state="normal")
        self._salida_pruebas(salida)
        self.estado.set("Pruebas: " + ("todas correctas" if codigo == 0 else "hay fallos; revisa el detalle"))

    def _salida_pruebas(self, texto):
        self.salida_tests.configure(state="normal")
        self.salida_tests.delete("1.0", "end")
        self.salida_tests.insert("end", texto)
        self.salida_tests.see("end")
        self.salida_tests.configure(state="disabled")

    def _tab_arquitectura(self):
        card = self._tarjeta(self.tab_diseno, "Arquitectura orientada a objetos · Patrón repositorio + LSP")
        card.pack(fill="both", expand=True)
        intro = ("La vista utiliza ServicioEstudiante, que depende de IRepositorioEstudiante. "
                 "El contrato permite cambiar entre SQLAlchemy y un repositorio en memoria "
                 "sin reescribir las consultas de la interfaz. SQLAlchemy transforma objetos en filas SQLite; "
                 "Alembic controla la evolución del esquema.")
        ttk.Label(card, text=intro, style="Tarjeta.TLabel", wraplength=1020).pack(anchor="w", pady=(0, 16))
        canvas = tk.Canvas(card, bg=COLORES["blanco"], highlightthickness=0, height=300)
        canvas.pack(fill="x")
        canvas.update_idletasks()
        nodos = [
            (25, 43, 195, 111, "Vista Tkinter", "Interacción gráfica"),
            (225, 43, 415, 111, "ServicioEstudiante", "Reglas de aplicación"),
            (445, 43, 675, 111, "IRepositorioEstudiante", "Contrato / sustitución"),
            (720, 15, 960, 83, "RepositorioSQLAlchemy", "Persistencia relacional"),
            (720, 112, 960, 180, "RepositorioMemoria", "Almacenamiento RAM"),
            (720, 220, 960, 288, "SQLite + Alembic", "Datos y migraciones"),
        ]
        for x1, y1, x2, y2, titulo, sub in nodos:
            canvas.create_rectangle(x1, y1, x2, y2, fill="#eff7f9", outline="#b3d7db", width=1)
            canvas.create_text((x1 + x2) / 2, y1 + 23, text=titulo, fill=COLORES["primario"], font=("Segoe UI", 11, "bold"))
            canvas.create_text((x1 + x2) / 2, y1 + 46, text=sub, fill=COLORES["subtitulo"], font=("Segoe UI", 9))
        def flecha(x1,y1,x2,y2):
            canvas.create_line(x1,y1,x2,y2,fill=COLORES["acento"],width=2,arrow="last")
        flecha(195, 77, 225, 77)
        flecha(415, 77, 445, 77)
        flecha(675, 77, 720, 49)
        flecha(675, 77, 720, 146)
        # La flecha del repositorio SQL va por fuera del bloque de Memoria.
        canvas.create_line(960, 49, 991, 49, 991, 254, 960, 254,
                           fill=COLORES["acento"], width=2, arrow="last")
        bloques = [
            ("Entidad de dominio", "estudiante.py → Estudiante (dataclass)"),
            ("Modelo ORM", "modelos.py → EstudianteORM, Mapped, mapped_column"),
            ("CRUD", "guardar, buscar, listar y eliminar"),
            ("Consultas", "select().where().order_by() y limit()"),
            ("Migración 1", "op.add_column(...) → agregar email opcional"),
            ("Migración 2", "op.create_index(...) → índice ix_estudiante_nombre"),
            ("Pruebas", "pytest comprueba LSP y preservación de datos"),
        ]
        cont = ttk.Frame(card, style="Tarjeta.TFrame")
        cont.pack(fill="both", expand=True)
        cont.columnconfigure(0, weight=1)
        cont.columnconfigure(1, weight=1)
        for i, (titulo, descripcion) in enumerate(bloques):
            r = ttk.Frame(cont, style="Tarjeta.TFrame")
            r.grid(row=i // 2, column=i % 2, sticky="w", pady=5, padx=(0, 8))
            ttk.Label(r, text=f"{titulo}: ", style="Tarjeta.TLabel",
                      font=("Segoe UI", 9, "bold")).pack(side="left")
            ttk.Label(r, text=descripcion, style="Tarjeta.TLabel",
                      font=("Segoe UI", 9)).pack(side="left")


if __name__ == "__main__":
    app = AppS15()
    app.mainloop()
