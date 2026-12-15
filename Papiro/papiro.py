"""
Papiro - Bloc de notas de escritorio
------------------------------------
- Interfaz estilo bento con esquinas redondeadas y 4 temas (se recuerda el último).
- Pestañas (+ para agregar, x para cerrar).
- Lo escrito se conserva al cerrar y volver a abrir (sesión automática).
- Estilos de párrafo (Título ... Cuerpo), negrita, cursiva, subrayado, tachado,
  color de texto, resaltado, listas de puntos y numeradas, zoom.

Requiere: Python 3 (Tkinter viene incluido). Para el ícono: icono.ico junto a este archivo.
Instrucciones para crear el .exe al final del archivo.
"""

import json
import os
import re
import sys
import time
import ctypes
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from tkinter import font as tkfont

NOMBRE = "Papiro"
FUENTE = "Segoe UI"
TAM_INICIAL = 14

# Fondo de la página = color indicado; el resto se deriva de él
TEMAS = {
    "Predeterminado": {"fondo": "#300B40", "texto": "#F1E6F7", "marco": "#210730", "panel": "#3E1652",
                       "boton": "#512568", "hover": "#663381", "acento": "#C08BE8", "sel": "#7A3FA0", "oscuro": True},
    "Claro":          {"fondo": "#F9ECE5", "texto": "#3A2A26", "marco": "#EAD7CC", "panel": "#F3E2D8",
                       "boton": "#E9D1C3", "hover": "#DEBBA8", "acento": "#C0643C", "sel": "#F0B79B", "oscuro": False},
    "Noche":          {"fondo": "#0C0533", "texto": "#C3C8F5", "marco": "#070321", "panel": "#160C48",
                       "boton": "#231566", "hover": "#33208A", "acento": "#8B7CF6", "sel": "#3A2C9E", "oscuro": True},
    "Lectura":        {"fondo": "#FAE6C3", "texto": "#3D2E17", "marco": "#EBD2A6", "panel": "#F2DCB2",
                       "boton": "#E6CB98", "hover": "#D9B97A", "acento": "#B06A1C", "sel": "#EFBE6E", "oscuro": False},
}
ORDEN_TEMAS = ["Predeterminado", "Claro", "Noche", "Lectura"]

# Estilos de párrafo (como el Bloc de Notas de Windows 11): clave, nombre, factor de tamaño
ESTILOS = [("titulo", "Título", 2.3), ("subtitulo", "Subtítulo", 1.9), ("encabezado", "Encabezado", 1.55),
           ("subencabezado", "Subencabezado", 1.3), ("seccion", "Sección", 1.15),
           ("subseccion", "Subsección", 1.05), ("cuerpo", "Cuerpo", 1.0)]
FACTOR = {k: f for k, _, f in ESTILOS}
NOMBRE_ESTILO = {k: n for k, n, _ in ESTILOS}

PALETA_TEXTO = ["#000000", "#FFFFFF", "#E53935", "#FB8C00", "#FDD835", "#43A047",
                "#1E88E5", "#8E24AA", "#EC407A", "#6D4C41", "#757575", "#00ACC1"]
PALETA_RESALTE = ["#FFF59D", "#C5E1A5", "#81D4FA", "#F8BBD0", "#FFCC80", "#D1C4E9",
                  "#B2DFDB", "#FFAB91"]

PAT_LISTA = re.compile(r"^(?:(• )|(\d+)\. )")
MOVIMIENTO = {"Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next"}


# ---------- Utilidades ----------

def ruta_recurso(nombre_archivo):
    """Ruta correcta a un recurso, tanto en script como dentro del .exe (PyInstaller)."""
    base = getattr(sys, "_MEIPASS", None) or os.path.abspath(os.path.dirname(__file__))
    return os.path.join(base, nombre_archivo)


def carpeta_datos():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    ruta = os.path.join(base, NOMBRE)
    os.makedirs(ruta, exist_ok=True)
    return ruta


def leer_json(ruta, defecto):
    datos = defecto
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError):
        datos = defecto
    return datos


def escribir_json(ruta, datos):
    tmp = ruta + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False)
        os.replace(tmp, ruta)
    except OSError:
        pass


def mezclar(a, b, k):
    """Mezcla el color a hacia el color b (k entre 0 y 1)."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    c = [int(x + (y - x) * k) for x, y in zip(ca, cb)]
    return "#%02x%02x%02x" % tuple(c)


def rect_redondo(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r,
           x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2,
           x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


def recortar(fuente, txt, limite):
    corto = txt
    if fuente.measure(txt) > limite:
        corto = txt
        while len(corto) > 1 and fuente.measure(corto + "…") > limite:
            corto = corto[:-1]
        corto = corto + "…"
    return corto


def es_inline(n):
    return n in ("bold", "italic", "underline", "overstrike") or n.startswith(("fg_", "bg_"))


def es_linea(n):
    return n.startswith(("est_", "lista_"))


# ---------- Widgets con esquinas redondeadas ----------

class Tarjeta(tk.Canvas):
    """Panel redondeado (estilo bento). Los widgets van en self.interior."""

    def __init__(self, padre, app, radio=16, margen=6, relleno="panel"):
        super().__init__(padre, highlightthickness=0, bd=0)
        self.app = app
        self.radio = radio
        self.margen = margen
        self.relleno = relleno
        self.interior = tk.Frame(self)
        self.ventana = self.create_window(margen, margen, window=self.interior, anchor="nw")
        self.bind("<Configure>", self.redibujar)

    def ajustar(self):
        """Tamaño natural según su contenido."""
        self.interior.update_idletasks()
        w = self.interior.winfo_reqwidth() + 2 * self.margen
        h = self.interior.winfo_reqheight() + 2 * self.margen
        self.configure(width=w, height=h)

    def pintar(self):
        t = self.app.t
        self.configure(bg=t["marco"])
        self.interior.configure(bg=t[self.relleno])
        self.redibujar()

    def redibujar(self, e=None):
        w = self.winfo_width()
        h = self.winfo_height()
        self.delete("fondo")
        rect_redondo(self, 1, 1, w - 1, h - 1, self.radio, fill=self.app.t[self.relleno],
                     outline="", tags="fondo")
        self.tag_lower("fondo")
        self.itemconfigure(self.ventana, width=max(1, w - 2 * self.margen),
                           height=max(1, h - 2 * self.margen))


class Boton(tk.Canvas):
    def __init__(self, padre, app, texto, comando, ancho=None, fuente=None, fondo="panel"):
        self.app = app
        self.texto = texto
        self.comando = comando
        self.fuente = fuente or app.f_ui
        self.clave_fondo = fondo
        self.activo = False
        self.sobre = False
        w = ancho or self.fuente.measure(texto) + 24
        super().__init__(padre, width=w, height=30, highlightthickness=0, bd=0, cursor="hand2")
        self.bind("<Enter>", self.entrar)
        self.bind("<Leave>", self.salir)
        self.bind("<Button-1>", self.clic)
        self.dibujar()

    def entrar(self, e):
        self.sobre = True
        self.dibujar()

    def salir(self, e):
        self.sobre = False
        self.dibujar()

    def clic(self, e):
        self.comando()

    def poner_texto(self, txt):
        self.texto = txt
        self.dibujar()

    def dibujar(self):
        t = self.app.t
        w = int(float(self.cget("width")))
        h = int(float(self.cget("height")))
        self.delete("all")
        self.configure(bg=t[self.clave_fondo])
        if self.activo:
            relleno = t["acento"]
            color = t["fondo"]
        else:
            relleno = t["hover"] if self.sobre else t["boton"]
            color = t["texto"]
        rect_redondo(self, 1, 1, w - 1, h - 1, 10, fill=relleno, outline="")
        self.create_text(w / 2, h / 2, text=self.texto, font=self.fuente, fill=color)


class Popup(tk.Toplevel):
    """Menú flotante que se cierra al perder el foco."""

    def __init__(self, app, ancla):
        super().__init__(app.root)
        self.app = app
        self.ancla = ancla
        self.overrideredirect(True)
        self.configure(bg=app.t["acento"])
        self.cuerpo = tk.Frame(self, bg=app.t["panel"])
        self.cuerpo.pack(padx=1, pady=1)
        self.bind("<Escape>", lambda e: self.cerrar())

    def mostrar(self):
        self.update_idletasks()
        x = self.ancla.winfo_rootx()
        y = self.ancla.winfo_rooty() + self.ancla.winfo_height() + 4
        self.geometry(f"+{x}+{y}")
        self.focus_force()
        self.bind("<FocusOut>", lambda e: self.after(80, self.revisar))

    def revisar(self):
        try:
            if self.winfo_exists():
                f = self.focus_displayof()
                if f is None or not str(f).startswith(str(self)):
                    self.cerrar()
        except (tk.TclError, KeyError):
            pass

    def cerrar(self):
        if self.winfo_exists():
            self.destroy()
            self.app.enfocar()

    def destroy(self):
        self.app.ult_ancla = self.ancla
        self.app.ult_cierre = time.time()
        super().destroy()


class BarraPestanas(tk.Canvas):
    def __init__(self, padre, app):
        super().__init__(padre, height=46, highlightthickness=0, bd=0, cursor="hand2")
        self.app = app
        self.f = tkfont.Font(family=FUENTE, size=10)
        self.fx = tkfont.Font(family=FUENTE, size=13, weight="bold")
        self.fm = tkfont.Font(family=FUENTE, size=16)
        self.bind("<Configure>", lambda e: self.redibujar())

    def redibujar(self):
        app = self.app
        t = app.t
        self.delete("all")
        self.configure(bg=t["marco"])
        ancho = max(self.winfo_width(), 300)
        n = len(app.pestanas)
        util = ancho - 52
        w = 190
        off = 0
        if n * w > util:
            w = max(110, util // max(n, 1))
            off = max(0, (app.indice + 1) * w - util)
        for i, p in enumerate(app.pestanas):
            x = i * w - off
            activa = (i == app.indice)
            relleno = t["acento"] if activa else t["panel"]
            color = t["fondo"] if activa else t["texto"]
            rect_redondo(self, x + 3, 7, x + w - 3, 41, 14, fill=relleno, outline="", tags=f"tab{i}")
            titulo = ("● " if (p.modificado and p.ruta) else "") + p.titulo
            titulo = recortar(self.f, titulo, w - 56)
            self.create_text(x + 18, 24, text=titulo, anchor="w", fill=color, font=self.f, tags=f"tab{i}")
            self.create_oval(x + w - 31, 14, x + w - 11, 34, fill=relleno, outline="", tags=f"x{i}")
            self.create_text(x + w - 21, 23, text="×", fill=color, font=self.fx, tags=f"x{i}")
            self.tag_bind(f"tab{i}", "<Button-1>", lambda e, i=i: app.seleccionar(i))
            self.tag_bind(f"tab{i}", "<Button-2>", lambda e, i=i: app.cerrar(i))
            self.tag_bind(f"x{i}", "<Button-1>", lambda e, i=i: app.cerrar(i))
        x = min(n * w - off, util) + 8
        rect_redondo(self, x, 7, x + 36, 41, 14, fill=t["panel"], outline="", tags="mas")
        self.create_text(x + 18, 23, text="+", fill=t["texto"], font=self.fm, tags="mas")
        self.tag_bind("mas", "<Button-1>", lambda e: app.nueva_pestana())


# ---------- Pestaña ----------

class Pestana:
    def __init__(self, app, titulo, ruta=None):
        self.app = app
        self.titulo = titulo
        self.ruta = ruta
        self.modificado = False
        self.pend = {}   # estilos "pendientes" cuando no hay texto seleccionado
        self.marco = tk.Frame(app.zona)
        self.barra = ttk.Scrollbar(self.marco, orient="vertical", style="Papiro.Vertical.TScrollbar")
        self.barra.pack(side="right", fill="y")
        self.texto = tk.Text(self.marco, wrap="word", undo=True, bd=0, highlightthickness=0,
                             relief="flat", padx=24, pady=16, exportselection=False,
                             font=(FUENTE, app.tam), yscrollcommand=self.barra.set,
                             insertwidth=2, spacing1=1, spacing3=3)
        self.barra.configure(command=self.texto.yview)
        self.texto.pack(side="left", fill="both", expand=True)

        t = self.texto
        t.tag_configure("underline", underline=True)
        t.tag_configure("overstrike", overstrike=True)
        app.configurar_lista(t)
        app.pintar_texto(self)

        t.bind("<KeyPress>", lambda e: app.tecla(e, self))
        t.bind("<KeyRelease>", lambda e: app.al_soltar(e, self))
        t.bind("<Return>", lambda e: app.enter(self))
        t.bind("<KP_Enter>", lambda e: app.enter(self))
        t.bind("<ButtonRelease-1>", lambda e: app.al_clic(self))
        t.bind("<<Selection>>", lambda e: app.root.after_idle(app.actualizar_estado))
        t.bind("<<Modified>>", lambda e: app.al_modificar(self))
        t.bind("<<Paste>>", lambda e: app.tras_pegar(self))
        t.bind("<Control-MouseWheel>", app.rueda)
        for letra, fn in (("b", lambda e: app.alternar("bold")),
                          ("i", lambda e: app.alternar("italic")),
                          ("u", lambda e: app.alternar("underline")),
                          ("s", lambda e: app.guardar()),
                          ("o", lambda e: app.abrir()),
                          ("t", lambda e: app.nueva_pestana()),
                          ("w", lambda e: app.cerrar(app.indice))):
            t.bind(f"<Control-{letra}>", fn)
            t.bind(f"<Control-{letra.upper()}>", fn)
        t.bind("<Control-Shift-S>", lambda e: app.guardar(como=True))
        t.bind("<Control-Tab>", lambda e: app.cambiar(1))
        t.bind("<Control-Shift-Tab>", lambda e: app.cambiar(-1))
        t.bind("<Control-ISO_Left_Tab>", lambda e: app.cambiar(-1))


# ---------- Aplicación ----------

class Papiro:
    def __init__(self, root):
        self.root = root
        self.dir = carpeta_datos()
        self.f_conf = os.path.join(self.dir, "config.json")
        self.f_ses = os.path.join(self.dir, "sesion.json")
        self.config = leer_json(self.f_conf, {})
        if not isinstance(self.config, dict):
            self.config = {}
        nombre = self.config.get("tema", "Predeterminado")
        if nombre not in TEMAS:
            nombre = "Predeterminado"
        self.nombre_tema = nombre
        self.t = TEMAS[nombre]
        try:
            self.tam = max(8, min(48, int(self.config.get("zoom", TAM_INICIAL))))
        except (TypeError, ValueError):
            self.tam = TAM_INICIAL

        self.pestanas = []
        self.indice = 0
        self.sucio = False
        self.popup = None
        self.ult_ancla = None
        self.ult_cierre = 0.0
        self.tarjetas = []
        self.botones = []
        self.separadores = []
        self.msg_id = None

        root.title(NOMBRE)
        root.geometry("1180x740")
        root.minsize(1040, 480)
        self.poner_icono()

        self.f_ui = tkfont.Font(family=FUENTE, size=10)
        self.f_neg = tkfont.Font(family=FUENTE, size=10, weight="bold")
        self.f_cur = tkfont.Font(family=FUENTE, size=10, slant="italic")
        self.f_sub = tkfont.Font(family=FUENTE, size=10, underline=True)
        self.f_tach = tkfont.Font(family=FUENTE, size=10, overstrike=True)

        self.estilo = ttk.Style()
        self.estilo.theme_use("clam")
        self.estilo.layout("Papiro.Vertical.TScrollbar", [
            ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
                ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])

        self.construir()
        self.aplicar_tema(self.nombre_tema)
        self.restaurar_sesion()
        root.protocol("WM_DELETE_WINDOW", self.salir)
        root.after(5000, self.autoguardar)

    # ----- Ventana -----

    def poner_icono(self):
        try:
            self.root.iconbitmap(ruta_recurso("icono.ico"))
        except tk.TclError:
            pass
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Papiro.BlocDeNotas")
        except (AttributeError, OSError):
            pass

    def colorear_barra_titulo(self):
        """Pinta la barra de título de Windows 11 con el color del tema (si se puede)."""
        try:
            if sys.platform == "win32":
                self.root.update_idletasks()
                hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())

                def rgb(h):
                    return int(h[1:3], 16) | (int(h[3:5], 16) << 8) | (int(h[5:7], 16) << 16)

                dwm = ctypes.windll.dwmapi
                for attr, val in ((20, 1 if self.t["oscuro"] else 0),
                                  (35, rgb(self.t["marco"])), (36, rgb(self.t["texto"]))):
                    v = ctypes.c_int(val)
                    dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v))
        except (AttributeError, OSError):
            pass

    # ----- Construcción de la interfaz -----

    def boton(self, padre, texto, cmd, ancho=None, fuente=None):
        b = Boton(padre, self, texto, cmd, ancho, fuente)
        b.pack(side="left", padx=2, pady=3)
        self.botones.append(b)
        return b

    def sep(self, padre):
        s = tk.Frame(padre, width=1, height=22)
        s.pack(side="left", padx=6)
        self.separadores.append(s)

    def construir(self):
        r = self.root
        self.barra = BarraPestanas(r, self)
        self.barra.pack(side="top", fill="x", padx=12, pady=(10, 0))

        self.fila = tk.Frame(r)
        self.fila.pack(side="top", fill="x", padx=12, pady=8)

        # Tarjeta de formato
        a = Tarjeta(self.fila, self, radio=16, margen=6)
        self.tarjetas.append(a)
        i = a.interior
        self.boton(i, "A−", lambda: self.zoom(-2), 36)
        self.boton(i, "A+", lambda: self.zoom(2), 36)
        self.sep(i)
        self.btn_estilo = self.boton(i, "Cuerpo ▾", lambda: self.abrir_estilos(self.btn_estilo), 116)
        self.sep(i)
        self.btn_punto = self.boton(i, "• Lista", lambda: self.alternar_lista("punto"), 68)
        self.btn_num = self.boton(i, "1. Lista", lambda: self.alternar_lista("num"), 72)
        self.sep(i)
        self.btn_n = self.boton(i, "N", lambda: self.alternar("bold"), 32, self.f_neg)
        self.btn_c = self.boton(i, "C", lambda: self.alternar("italic"), 32, self.f_cur)
        self.btn_s = self.boton(i, "S", lambda: self.alternar("underline"), 32, self.f_sub)
        self.btn_t = self.boton(i, "ab", lambda: self.alternar("overstrike"), 32, self.f_tach)
        self.sep(i)
        self.btn_color = self.boton(i, "Color ▾", lambda: self.abrir_paleta("fg", self.btn_color), 64)
        self.btn_resalte = self.boton(i, "Resaltar ▾", lambda: self.abrir_paleta("bg", self.btn_resalte), 88)
        a.ajustar()
        a.pack(side="left")

        # Tarjeta de tema y archivo
        b = Tarjeta(self.fila, self, radio=16, margen=6)
        self.tarjetas.append(b)
        j = b.interior
        self.btn_tema = self.boton(j, "Tema ▾", lambda: self.abrir_temas(self.btn_tema), 80)
        self.sep(j)
        self.boton(j, "Guardar", lambda: self.guardar(), 76)
        self.boton(j, "Abrir", lambda: self.abrir(), 64)
        b.ajustar()
        b.pack(side="left", padx=(8, 0))

        # Pie de página
        self.pie = tk.Frame(r)
        self.pie.pack(side="bottom", fill="x", padx=18, pady=(0, 8))
        self.pie_izq = tk.Label(self.pie, text="Listo", anchor="w", font=(FUENTE, 9))
        self.pie_izq.pack(side="left")
        self.pie_der = tk.Label(self.pie, text="", anchor="e", font=(FUENTE, 9))
        self.pie_der.pack(side="right")

        # Tarjeta del editor (el color del tema es el de la página)
        self.card_ed = Tarjeta(r, self, radio=18, margen=10, relleno="fondo")
        self.tarjetas.append(self.card_ed)
        self.card_ed.pack(side="top", fill="both", expand=True, padx=12, pady=(0, 6))
        self.zona = self.card_ed.interior

    # ----- Temas -----

    def aplicar_tema(self, nombre):
        self.nombre_tema = nombre
        self.t = TEMAS[nombre]
        t = self.t
        self.root.configure(bg=t["marco"])
        self.fila.configure(bg=t["marco"])
        self.pie.configure(bg=t["marco"])
        tenue = mezclar(t["texto"], t["marco"], 0.45)
        self.pie_izq.configure(bg=t["marco"], fg=tenue)
        self.pie_der.configure(bg=t["marco"], fg=tenue)
        self.estilo.configure("Papiro.Vertical.TScrollbar", troughcolor=t["fondo"], background=t["boton"],
                              bordercolor=t["fondo"], lightcolor=t["boton"], darkcolor=t["boton"],
                              gripcount=0, width=10)
        self.estilo.map("Papiro.Vertical.TScrollbar", background=[("active", t["hover"])])
        for tj in self.tarjetas:
            tj.pintar()
        for s in self.separadores:
            s.configure(bg=t["boton"])
        for b in self.botones:
            b.dibujar()
        for p in self.pestanas:
            self.pintar_texto(p)
        self.barra.redibujar()
        self.colorear_barra_titulo()

    def pintar_texto(self, p):
        t = self.t
        p.marco.configure(bg=t["fondo"])
        p.texto.configure(bg=t["fondo"], fg=t["texto"], insertbackground=t["texto"],
                          selectbackground=t["sel"], selectforeground=t["texto"],
                          inactiveselectbackground=t["sel"])

    def elegir_tema(self, nombre):
        self.aplicar_tema(nombre)
        self.config["tema"] = nombre
        escribir_json(self.f_conf, self.config)

    # ----- Popups -----

    def nuevo_popup(self, ancla):
        pop = None
        mismo = False
        if self.popup is not None and self.popup.winfo_exists():
            mismo = self.popup.ancla is ancla
            self.popup.destroy()
        reciente = (self.ult_ancla is ancla) and (time.time() - self.ult_cierre < 0.3)
        if not mismo and not reciente:
            pop = Popup(self, ancla)
            self.popup = pop
        return pop

    def fila_popup(self, pop, texto, fuente, comando, marcado=False, color_punto=None):
        t = self.t
        fila = tk.Frame(pop.cuerpo, bg=t["panel"], cursor="hand2")
        fila.pack(fill="x", padx=4, pady=1)
        barra = tk.Frame(fila, width=3, bg=t["acento"] if marcado else t["panel"])
        barra.pack(side="left", fill="y")
        if color_punto:
            c = tk.Canvas(fila, width=22, height=22, bg=t["panel"], highlightthickness=0)
            c.create_oval(2, 2, 20, 20, fill=color_punto, outline=t["acento"] if marcado else t["boton"], width=2)
            c.pack(side="left", padx=(8, 0))
        lbl = tk.Label(fila, text=texto, font=fuente, bg=t["panel"], fg=t["texto"], anchor="w",
                       padx=12, pady=3)
        lbl.pack(side="left", fill="x", expand=True)
        for w in (fila, lbl):
            w.bind("<Enter>", lambda e: lbl.configure(bg=t["hover"]))
            w.bind("<Leave>", lambda e: lbl.configure(bg=t["panel"]))
            w.bind("<Button-1>", lambda e: comando())

    def abrir_estilos(self, ancla):
        pop = self.nuevo_popup(ancla)
        if pop:
            actual = self.estilo_actual()
            for clave, nombre, f in ESTILOS:
                self.fila_popup(pop, nombre, (FUENTE, int(11 * f)),
                                lambda c=clave: self.elegir_estilo(pop, c), marcado=(clave == actual))
            tk.Frame(pop.cuerpo, height=4, bg=self.t["panel"]).pack()
            pop.mostrar()

    def elegir_estilo(self, pop, clave):
        pop.cerrar()
        self.aplicar_estilo_parrafo(clave)

    def abrir_temas(self, ancla):
        pop = self.nuevo_popup(ancla)
        if pop:
            for nombre in ORDEN_TEMAS:
                self.fila_popup(pop, nombre, (FUENTE, 11), lambda n=nombre: self.tema_desde_popup(pop, n),
                                marcado=(nombre == self.nombre_tema), color_punto=TEMAS[nombre]["fondo"])
            tk.Frame(pop.cuerpo, height=4, bg=self.t["panel"]).pack()
            pop.mostrar()

    def tema_desde_popup(self, pop, nombre):
        pop.cerrar()
        self.elegir_tema(nombre)

    def abrir_paleta(self, modo, ancla):
        pop = self.nuevo_popup(ancla)
        if pop:
            t = self.t
            colores = PALETA_TEXTO if modo == "fg" else PALETA_RESALTE
            rejilla = tk.Frame(pop.cuerpo, bg=t["panel"])
            rejilla.pack(padx=8, pady=8)
            for n, col in enumerate(colores):
                c = tk.Canvas(rejilla, width=28, height=28, bg=t["panel"], highlightthickness=0, cursor="hand2")
                rect_redondo(c, 2, 2, 26, 26, 8, fill=col, outline=t["boton"])
                c.grid(row=n // 6, column=n % 6, padx=2, pady=2)
                c.bind("<Button-1>", lambda e, col=col: self.color_desde_popup(pop, modo, col))
            inferior = tk.Frame(pop.cuerpo, bg=t["panel"])
            inferior.pack(fill="x", padx=8, pady=(0, 8))
            b1 = Boton(inferior, self, "Otro color…", lambda: self.otro_color(pop, modo), 100)
            b1.pack(side="left", padx=(0, 4))
            etiqueta = "Automático" if modo == "fg" else "Quitar"
            b2 = Boton(inferior, self, etiqueta, lambda: self.color_desde_popup(pop, modo, None), 84)
            b2.pack(side="left")
            pop.mostrar()

    def color_desde_popup(self, pop, modo, color):
        pop.cerrar()
        self.aplicar_color(modo, color)

    def otro_color(self, pop, modo):
        pop.cerrar()
        elegido = colorchooser.askcolor(title="Elige un color", parent=self.root)[1]
        if elegido:
            self.aplicar_color(modo, elegido)

    # ----- Utilidades del editor -----

    def actual(self):
        return self.pestanas[self.indice]

    def enfocar(self):
        if self.pestanas:
            self.actual().texto.focus_set()

    def rango_sel(self, t):
        r = None
        try:
            r = (t.index("sel.first"), t.index("sel.last"))
        except tk.TclError:
            r = None
        return r

    def lineas_sel(self, t):
        try:
            a = t.index("sel.first")
            b = t.index("sel.last")
            l1 = int(a.split(".")[0])
            l2 = int(b.split(".")[0])
            if b.endswith(".0") and l2 > l1:
                l2 -= 1
        except tk.TclError:
            l1 = l2 = int(t.index("insert").split(".")[0])
        return l1, l2

    def cubre(self, t, tag, ini, fin):
        r = t.tag_prevrange(tag, fin)
        return bool(r) and t.compare(r[0], "<=", ini) and t.compare(r[1], ">=", fin)

    def marcar(self, p):
        p.modificado = True
        self.sucio = True
        self.barra.redibujar()

    def configurar_tag(self, t, n):
        if n.startswith("fg_"):
            t.tag_configure(n, foreground="#" + n[3:])
        elif n.startswith("bg_"):
            t.tag_configure(n, background="#" + n[3:], foreground="#1A1A1A")
            t.tag_lower(n)
        elif n.startswith("f_"):
            partes = n.split("_")
            est, b, i = partes[1], partes[2], partes[3]
            tam = max(6, round(self.tam * FACTOR[est]))
            estilos = []
            if b == "1":
                estilos.append("bold")
            if i == "1":
                estilos.append("italic")
            t.tag_configure(n, font=tuple([FUENTE, tam] + estilos))

    def configurar_lista(self, t):
        f = tkfont.Font(family=FUENTE, size=self.tam)
        t.tag_configure("lista_punto", lmargin1=0, lmargin2=f.measure("• "))
        t.tag_configure("lista_num", lmargin1=0, lmargin2=f.measure("0. "))

    def reconfigurar_fuentes(self, t):
        t.configure(font=(FUENTE, self.tam))
        for n in t.tag_names():
            if n.startswith("f_"):
                self.configurar_tag(t, n)
        self.configurar_lista(t)

    def refrescar_fuentes(self, t, ini="1.0", fin="end"):
        """Recalcula la fuente (tamaño/negrita/cursiva) del rango según sus marcas."""
        ini = t.index(ini)
        fin = t.index(fin)
        if t.compare(ini, "<", fin):
            for n in t.tag_names():
                if n.startswith("f_"):
                    t.tag_remove(n, ini, fin)
            activos = set(t.tag_names(ini))
            pos = ini
            for clave, valor, idx in t.dump(ini, fin, tag=True):
                if not (valor.startswith("f_") or valor == "sel"):
                    if t.compare(idx, ">", pos):
                        self.poner_fnt(t, pos, idx, activos)
                        pos = idx
                    if clave == "tagon":
                        activos.add(valor)
                    else:
                        activos.discard(valor)
            if t.compare(pos, "<", fin):
                self.poner_fnt(t, pos, fin, activos)

    def poner_fnt(self, t, a, b, activos):
        est = "cuerpo"
        for clave in FACTOR:
            if "est_" + clave in activos:
                est = clave
        nombre = "f_%s_%d_%d" % (est, "bold" in activos, "italic" in activos)
        try:
            t.tag_cget(nombre, "font")
        except tk.TclError:
            self.configurar_tag(t, nombre)
        t.tag_add(nombre, a, b)

    def marcas_en(self, t, pos, pend):
        """Marcas en línea que heredaría un texto escrito en pos, con los cambios pendientes."""
        base = set()
        if t.compare(pos, ">", "1.0"):
            base = {n for n in t.tag_names(f"{pos}-1c") if es_inline(n)}
        for k, v in pend.items():
            if k in ("fg", "bg"):
                base = {n for n in base if not n.startswith(k + "_")}
                if v:
                    base.add(f"{k}_{v[1:].upper()}")
            elif v:
                base.add(k)
            else:
                base.discard(k)
        return base

    # ----- Escritura: herencia de formato, Enter y listas -----

    def tecla(self, e, p):
        t = p.texto
        if len(e.char) == 1 and e.char >= " " and e.char != "\x7f":
            r = self.rango_sel(t)
            pos = r[0] if r else t.index("insert")
            t.after_idle(self.heredar, p, pos)
        return None

    def heredar(self, p, pos):
        t = p.texto
        fin = t.index("insert")
        if t.compare(fin, ">", pos):
            marcas = self.marcas_en(t, pos, p.pend)
            de_linea = {n for n in t.tag_names(f"{pos} lineend") if es_linea(n)}
            for n in t.tag_names():
                if es_inline(n) or es_linea(n):
                    t.tag_remove(n, pos, fin)
            for n in marcas | de_linea:
                self.configurar_tag(t, n)
                t.tag_add(n, pos, fin)
            self.refrescar_fuentes(t, pos, fin)
            t.tag_raise("sel")

    def uniformar_linea(self, t, l):
        """Copia las marcas de línea (estilo/lista) del salto de línea a toda la línea."""
        for n in t.tag_names(f"{l}.end"):
            if es_linea(n):
                t.tag_add(n, f"{l}.0", f"{l}.end")

    def marcar_lista(self, t, l):
        a = f"{l}.0"
        b = f"{l + 1}.0"
        for n in ("lista_punto", "lista_num"):
            t.tag_remove(n, a, b)
        m = PAT_LISTA.match(t.get(a, f"{l}.end"))
        if m:
            t.tag_add("lista_punto" if m.group(1) else "lista_num", a, b)

    def tipo_lista(self, t, l):
        m = PAT_LISTA.match(t.get(f"{l}.0", f"{l}.end"))
        res = None
        if m:
            res = "punto" if m.group(1) else "num"
        return res

    def renumerar(self, t, l):
        ult = int(t.index("end-1c").split(".")[0])
        if 1 <= l <= ult and self.tipo_lista(t, l) == "num":
            ini = l
            while ini > 1 and self.tipo_lista(t, ini - 1) == "num":
                ini -= 1
            n = 1
            k = ini
            while k <= ult and self.tipo_lista(t, k) == "num":
                m = PAT_LISTA.match(t.get(f"{k}.0", f"{k}.end"))
                if int(m.group(2)) != n:
                    t.delete(f"{k}.0", f"{k}.{m.end()}")
                    t.insert(f"{k}.0", f"{n}. ")
                    self.uniformar_linea(t, k)
                n += 1
                k += 1
            self.refrescar_fuentes(t, f"{ini}.0", f"{k}.0")

    def enter(self, p):
        t = p.texto
        if self.rango_sel(t):
            t.delete("sel.first", "sel.last")
        pos = t.index("insert")
        l = int(pos.split(".")[0])
        linea = t.get("insert linestart", "insert lineend")
        resto = t.get("insert", "insert lineend")
        m = PAT_LISTA.match(linea)
        if m and linea[m.end():].strip() == "":
            # Elemento de lista vacío: termina la lista
            t.delete("insert linestart", "insert lineend")
            self.marcar_lista(t, l)
        else:
            t.insert("insert", "\n")
            nl = l + 1
            if resto == "":
                for n in t.tag_names():
                    if n.startswith("est_") or n.startswith("lista_"):
                        t.tag_remove(n, f"{nl}.0", f"{nl + 1}.0")
            if m:
                pref = "• " if m.group(1) else f"{int(m.group(2)) + 1}. "
                t.insert(f"{nl}.0", pref)
                self.marcar_lista(t, nl)
                self.uniformar_linea(t, nl)
                self.renumerar(t, nl)
            self.refrescar_fuentes(t, f"{l}.0", f"{nl + 1}.0")
        t.see("insert")
        self.marcar(p)
        return "break"

    # ----- Formato -----

    def alternar(self, tag):
        p = self.actual()
        t = p.texto
        r = self.rango_sel(t)
        if r:
            if self.cubre(t, tag, r[0], r[1]):
                t.tag_remove(tag, r[0], r[1])
            else:
                t.tag_add(tag, r[0], r[1])
            self.refrescar_fuentes(t, r[0], r[1])
            self.marcar(p)
        else:
            marcas = self.marcas_en(t, "insert", p.pend)
            p.pend[tag] = tag not in marcas
        self.actualizar_estado()
        t.focus_set()
        return "break"

    def aplicar_color(self, modo, color):
        p = self.actual()
        t = p.texto
        r = self.rango_sel(t)
        if r:
            for n in t.tag_names():
                if n.startswith(modo + "_"):
                    t.tag_remove(n, r[0], r[1])
            if color:
                nombre = f"{modo}_{color[1:].upper()}"
                self.configurar_tag(t, nombre)
                t.tag_add(nombre, r[0], r[1])
            t.tag_raise("sel")
            self.marcar(p)
        else:
            p.pend[modo] = color or ""
        self.actualizar_estado()
        t.focus_set()

    def aplicar_estilo_parrafo(self, clave):
        p = self.actual()
        t = p.texto
        l1, l2 = self.lineas_sel(t)
        for l in range(l1, l2 + 1):
            for c in FACTOR:
                t.tag_remove("est_" + c, f"{l}.0", f"{l + 1}.0")
            if clave != "cuerpo":
                t.tag_add("est_" + clave, f"{l}.0", f"{l + 1}.0")
        self.refrescar_fuentes(t, f"{l1}.0", f"{l2 + 1}.0")
        self.marcar(p)
        self.actualizar_estado()
        t.focus_set()

    def alternar_lista(self, tipo):
        p = self.actual()
        t = p.texto
        l1, l2 = self.lineas_sel(t)
        todas = True
        for l in range(l1, l2 + 1):
            if self.tipo_lista(t, l) != tipo:
                todas = False
        n = 1
        for l in range(l1, l2 + 1):
            m = PAT_LISTA.match(t.get(f"{l}.0", f"{l}.end"))
            if m:
                t.delete(f"{l}.0", f"{l}.{m.end()}")
            if not todas:
                t.insert(f"{l}.0", "• " if tipo == "punto" else f"{n}. ")
                n += 1
            self.uniformar_linea(t, l)
            self.marcar_lista(t, l)
        self.refrescar_fuentes(t, f"{l1}.0", f"{l2 + 1}.0")
        self.renumerar(t, l1)
        self.renumerar(t, l2 + 1)
        self.marcar(p)
        self.actualizar_estado()
        t.focus_set()
        return "break"

    def estilo_actual(self):
        p = self.actual()
        t = p.texto
        r = self.rango_sel(t)
        pos = r[0] if r else t.index("insert")
        est = "cuerpo"
        for n in t.tag_names(f"{pos} lineend"):
            if n.startswith("est_") and n[4:] in FACTOR:
                est = n[4:]
        return est

    def actualizar_estado(self):
        if self.pestanas:
            p = self.actual()
            t = p.texto
            r = self.rango_sel(t)
            if r:
                marcas = set(t.tag_names(r[0]))
            else:
                marcas = self.marcas_en(t, "insert", p.pend)
            for tag, btn in (("bold", self.btn_n), ("italic", self.btn_c),
                             ("underline", self.btn_s), ("overstrike", self.btn_t)):
                activo = tag in marcas
                if btn.activo != activo:
                    btn.activo = activo
                    btn.dibujar()
            tipo = self.tipo_lista(t, int(t.index("insert").split(".")[0]))
            for nom, btn in (("punto", self.btn_punto), ("num", self.btn_num)):
                activo = tipo == nom
                if btn.activo != activo:
                    btn.activo = activo
                    btn.dibujar()
            self.btn_estilo.poner_texto(NOMBRE_ESTILO[self.estilo_actual()] + " ▾")

    def actualizar_pie(self):
        if self.pestanas:
            t = self.actual().texto
            palabras = len(t.get("1.0", "end-1c").split())
            self.pie_der.configure(text=f"{palabras} palabras  ·  Zoom {self.tam}")

    def mensaje(self, txt):
        self.pie_izq.configure(text=txt)
        if self.msg_id:
            self.root.after_cancel(self.msg_id)
        self.msg_id = self.root.after(3500, lambda: self.pie_izq.configure(text="Listo"))

    # ----- Eventos del texto -----

    def al_soltar(self, e, p):
        if e.keysym in MOVIMIENTO:
            p.pend = {}
        t = p.texto
        self.marcar_lista(t, int(t.index("insert").split(".")[0]))
        self.actualizar_estado()
        self.actualizar_pie()

    def al_clic(self, p):
        p.pend = {}
        self.actualizar_estado()

    def al_modificar(self, p):
        t = p.texto
        if t.edit_modified():
            t.edit_modified(False)
            p.modificado = True
            self.sucio = True
            if p.ruta:
                self.barra.redibujar()

    def tras_pegar(self, p):
        p.texto.after_idle(lambda: self.refrescar_fuentes(p.texto))

    def rueda(self, e):
        self.zoom(2 if e.delta > 0 else -2)
        return "break"

    def zoom(self, d):
        self.tam = max(8, min(48, self.tam + d))
        for p in self.pestanas:
            self.reconfigurar_fuentes(p.texto)
        self.config["zoom"] = self.tam
        escribir_json(self.f_conf, self.config)
        self.actualizar_pie()
        self.mensaje(f"Zoom: {self.tam}")

    # ----- Pestañas -----

    def nuevo_titulo(self):
        usados = {p.titulo for p in self.pestanas}
        n = 1
        while f"Nota {n}" in usados:
            n += 1
        return f"Nota {n}"

    def crear_pestana(self, titulo, ruta=None, contenido=None, modificado=False, activar=True):
        p = Pestana(self, titulo, ruta)
        if contenido:
            self.deserializar(p.texto, contenido)
        p.texto.edit_modified(False)
        p.modificado = modificado
        self.pestanas.append(p)
        if activar:
            self.seleccionar(len(self.pestanas) - 1)
        return p

    def nueva_pestana(self):
        self.crear_pestana(self.nuevo_titulo())
        return "break"

    def seleccionar(self, i):
        for q in self.pestanas:
            q.marco.pack_forget()
        self.indice = i
        p = self.pestanas[i]
        p.marco.pack(fill="both", expand=True)
        p.texto.focus_set()
        self.barra.redibujar()
        self.actualizar_estado()
        self.actualizar_pie()
        self.refrescar_titulo()
        self.sucio = True

    def cambiar(self, d):
        self.seleccionar((self.indice + d) % len(self.pestanas))
        return "break"

    def refrescar_titulo(self):
        self.root.title(f"{self.actual().titulo} - {NOMBRE}")

    def tiene_contenido(self, p):
        return p.texto.get("1.0", "end-1c").strip() != ""

    def cerrar(self, i):
        p = self.pestanas[i]
        sw = True
        if self.tiene_contenido(p) and (p.ruta is None or p.modificado):
            sw = messagebox.askyesno("Cerrar pestaña",
                                     f"¿Cerrar «{p.titulo}»?\nLo que no hayas guardado en un archivo se perderá.",
                                     parent=self.root)
        if sw:
            activa = self.pestanas[self.indice]
            p.marco.pack_forget()
            p.marco.destroy()
            del self.pestanas[i]
            if not self.pestanas:
                self.crear_pestana(self.nuevo_titulo())
            else:
                nuevo = min(i, len(self.pestanas) - 1) if activa is p else self.pestanas.index(activa)
                self.seleccionar(nuevo)
        return "break"

    # ----- Guardar / abrir -----

    def serializar(self, t):
        tags = []
        for n in t.tag_names():
            if es_inline(n) or es_linea(n):
                rg = t.tag_ranges(n)
                for k in range(0, len(rg), 2):
                    tags.append({"tag": n, "ini": str(rg[k]), "fin": str(rg[k + 1])})
        return {"texto": t.get("1.0", "end-1c"), "tags": tags}

    def deserializar(self, t, data):
        t.delete("1.0", "end")
        t.insert("1.0", data.get("texto", ""))
        for info in data.get("tags", []):
            n = info.get("tag", "")
            if n.startswith("color_") and info.get("color"):      # formato antiguo (.bloc)
                n = "fg_" + info["color"].lstrip("#").upper()
            if es_inline(n) or es_linea(n):
                self.configurar_tag(t, n)
                try:
                    t.tag_add(n, info.get("ini") or info.get("inicio"), info["fin"])
                except tk.TclError:
                    pass
        self.refrescar_fuentes(t)
        t.tag_raise("sel")
        t.edit_reset()
        t.edit_modified(False)

    def guardar(self, como=False):
        p = self.actual()
        t = p.texto
        ruta = p.ruta
        if como or not ruta:
            ruta = filedialog.asksaveasfilename(
                parent=self.root, defaultextension=".papiro", initialfile=p.titulo,
                filetypes=[("Nota de Papiro", "*.papiro"), ("Texto plano", "*.txt")])
        if ruta:
            try:
                if ruta.lower().endswith(".txt"):
                    with open(ruta, "w", encoding="utf-8") as f:
                        f.write(t.get("1.0", "end-1c"))
                else:
                    with open(ruta, "w", encoding="utf-8") as f:
                        json.dump(self.serializar(t), f, ensure_ascii=False, indent=2)
                p.ruta = ruta
                p.titulo = os.path.splitext(os.path.basename(ruta))[0]
                p.modificado = False
                self.sucio = True
                self.barra.redibujar()
                self.refrescar_titulo()
                self.mensaje(f"Guardado: {os.path.basename(ruta)}")
            except OSError as err:
                messagebox.showerror("Error al guardar", str(err), parent=self.root)
        t.focus_set()
        return "break"

    def abrir(self):
        rutas = filedialog.askopenfilenames(
            parent=self.root,
            filetypes=[("Notas", "*.papiro *.bloc *.txt"), ("Todos", "*.*")])
        for ruta in rutas:
            self.abrir_ruta(ruta)
        return "break"

    def abrir_ruta(self, ruta):
        ya = [i for i, p in enumerate(self.pestanas) if p.ruta == ruta]
        if ya:
            self.seleccionar(ya[0])
        else:
            try:
                if ruta.lower().endswith((".papiro", ".bloc")):
                    with open(ruta, "r", encoding="utf-8") as f:
                        data = json.load(f)
                else:
                    with open(ruta, "r", encoding="utf-8") as f:
                        data = {"texto": f.read(), "tags": []}
                titulo = os.path.splitext(os.path.basename(ruta))[0]
                actual = self.actual()
                if actual.ruta is None and not self.tiene_contenido(actual):
                    self.deserializar(actual.texto, data)
                    actual.ruta = ruta
                    actual.titulo = titulo
                    actual.modificado = False
                    self.seleccionar(self.indice)
                else:
                    self.crear_pestana(titulo, ruta, data)
                self.mensaje(f"Abierto: {os.path.basename(ruta)}")
            except (OSError, ValueError, UnicodeDecodeError) as err:
                messagebox.showerror("No se pudo abrir", f"{ruta}\n\n{err}", parent=self.root)

    # ----- Sesión (lo escrito se conserva al cerrar) -----

    def guardar_sesion(self):
        datos = {"activa": self.indice, "pestanas": [
            {"titulo": p.titulo, "ruta": p.ruta, "modificado": p.modificado,
             "contenido": self.serializar(p.texto)} for p in self.pestanas]}
        escribir_json(self.f_ses, datos)
        self.sucio = False

    def restaurar_sesion(self):
        ses = leer_json(self.f_ses, None)
        if isinstance(ses, dict) and ses.get("pestanas"):
            for d in ses["pestanas"]:
                self.crear_pestana(d.get("titulo") or self.nuevo_titulo(), d.get("ruta"),
                                   d.get("contenido"), d.get("modificado", False), activar=False)
            activa = ses.get("activa", 0)
            if not isinstance(activa, int) or not 0 <= activa < len(self.pestanas):
                activa = 0
            self.seleccionar(activa)
        else:
            self.crear_pestana(self.nuevo_titulo())
        self.sucio = False

    def autoguardar(self):
        if self.sucio:
            self.guardar_sesion()
        self.root.after(5000, self.autoguardar)

    def salir(self):
        self.guardar_sesion()
        escribir_json(self.f_conf, self.config)
        self.root.destroy()


if __name__ == "__main__":
    ventana = tk.Tk()
    app = Papiro(ventana)
    ventana.mainloop()


# ============================================================
# CÓMO CONVERTIR ESTE SCRIPT EN UN .exe (EN TU PC CON WINDOWS)
# ============================================================
#
# 1. pip install pyinstaller pillow
# 2. (Opcional) Regenerar el ícono:  python crear_icono.py
# 3. Con icono.ico junto a papiro.py, ejecuta (en una sola línea):
#
#    python -m PyInstaller --onefile --windowed --name "Papiro" ^
#        --icon=icono.ico --add-data "icono.ico;." papiro.py
#
# 4. El .exe queda en la carpeta "dist".
#
# Tus datos (tema, zoom y notas abiertas) se guardan en:
#    %APPDATA%\Papiro\config.json  y  %APPDATA%\Papiro\sesion.json
# ============================================================
