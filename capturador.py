#!/usr/bin/env python3
"""
Capturador de Pantalla para XFCE (X11).

Flujo:
  1. Congela la pantalla (todas las pantallas) en memoria.
  2. Muestra esa imagen congelada a tamaño real (1:1) en una ventana
     que el gestor de ventanas no puede mover ni recortar.
  3. Arrastras para seleccionar -> se copia al portapapeles.

Atajos:
  Arrastrar   Copiar la zona seleccionada
  Shift+soltar  Copiar y además guardar en <Imágenes>/Screenshots
  Enter       Copiar el monitor donde está el ratón
  S           Guardar (y copiar) el monitor donde está el ratón
  Clic der.   Deshacer la selección actual
  Esc         Cancelar
"""

import fcntl
import os
import subprocess
import sys
import time

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib  # noqa: E402
import cairo  # noqa: E402

SAVE_DIR = os.path.join(
    GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES)
    or os.path.expanduser("~/Pictures"),
    "Screenshots",
)
MIN_SIZE = 4          # px mínimos para considerar una selección válida
DIM_ALPHA = 0.45      # oscurecimiento fuera de la selección
ACCENT = (0.30, 0.62, 1.0)
PANEL_BG = (0.08, 0.08, 0.08)   # fondo de la barra de ayuda y de la etiqueta
TEXT = (1.0, 1.0, 1.0)
MUTED = (0.85, 0.85, 0.85)


def load_colors():
    """Colores opcionales: ~/.config/capturador/colores.conf (accent/bg/text/muted = #RRGGBB).
    Lo escribe, por ejemplo, carrusel-wallpaper para seguir el tema del escritorio."""
    global ACCENT, PANEL_BG, TEXT, MUTED
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    try:
        with open(os.path.join(base, "capturador", "colores.conf"), encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return
    vals = {}
    for line in lines:
        key, sep, value = line.partition("=")
        value = value.strip().lstrip("#")
        if sep and len(value) == 6:
            try:
                vals[key.strip()] = tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))
            except ValueError:
                pass
    ACCENT = vals.get("accent", ACCENT)
    PANEL_BG = vals.get("bg", PANEL_BG)
    TEXT = vals.get("text", TEXT)
    MUTED = vals.get("muted", MUTED)


def acquire_single_instance_lock():
    """Evita abrir dos capturadores a la vez (p. ej. doble Print)."""
    runtime = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
    lock_file = open(os.path.join(runtime, "capturador.lock"), "w")
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(0)
    return lock_file  # mantener referencia viva mientras corre el programa


def grab_screen():
    """Captura toda la pantalla X (todos los monitores) en memoria."""
    root = Gdk.get_default_root_window()
    w, h = root.get_width(), root.get_height()
    pixbuf = Gdk.pixbuf_get_from_window(root, 0, 0, w, h)
    if pixbuf is not None:
        return pixbuf
    # Respaldo: maim por stdout, sin archivos temporales.
    try:
        png = subprocess.run(["maim", "-u"], capture_output=True,
                             timeout=5, check=True).stdout
        loader = GdkPixbuf.PixbufLoader.new_with_type("png")
        loader.write(png)
        loader.close()
        return loader.get_pixbuf()
    except Exception as e:  # noqa: BLE001
        print(f"Error capturando pantalla: {e}", file=sys.stderr)
        return None


def pixbuf_to_png(pixbuf):
    ok, data = pixbuf.save_to_bufferv("png", [], [])
    return data if ok else None


def copy_png_to_clipboard(png):
    # xclip se queda en segundo plano sirviendo el portapapeles.
    subprocess.run(["xclip", "-selection", "clipboard", "-t", "image/png"],
                   input=png, timeout=5, check=True)


def notify(title, body=""):
    try:
        subprocess.Popen(["notify-send", "-a", "Capturador", "-i",
                          "camera-photo", "-t", "2500", title, body],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        pass


class Capturador:
    def __init__(self, screenshot):
        self.shot = screenshot
        self.img_w = screenshot.get_width()
        self.img_h = screenshot.get_height()
        self.surface = Gdk.cairo_surface_create_from_pixbuf(screenshot, 1, None)

        self.display = Gdk.Display.get_default()
        self.start = None          # (x, y) donde empezó el arrastre
        self.sel = None            # (x, y, w, h) en píxeles de pantalla
        self.mouse = self._pointer_pos()
        self.grab_tries = 0
        self.done = False

        # POPUP = override-redirect: xfwm4 no la mueve ni la recorta por
        # paneles o monitores; así la imagen se muestra exactamente 1:1.
        win = Gtk.Window(type=Gtk.WindowType.POPUP)
        win.set_app_paintable(True)
        win.move(0, 0)
        win.resize(self.img_w, self.img_h)
        win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK |
                       Gdk.EventMask.BUTTON_RELEASE_MASK |
                       Gdk.EventMask.POINTER_MOTION_MASK |
                       Gdk.EventMask.KEY_PRESS_MASK)
        win.connect("draw", self.on_draw)
        win.connect("button-press-event", self.on_press)
        win.connect("button-release-event", self.on_release)
        win.connect("motion-notify-event", self.on_motion)
        win.connect("key-press-event", self.on_key)
        win.connect("map-event", lambda *_: self.try_grab())
        win.connect("destroy", lambda *_: Gtk.main_quit())
        self.win = win
        win.show_all()

    # ---------- utilidades ----------
    def _pointer_pos(self):
        seat = self.display.get_default_seat()
        _, x, y = seat.get_pointer().get_position()
        return x, y

    def monitor_rect_at(self, x, y):
        mon = self.display.get_monitor_at_point(int(x), int(y))
        g = mon.get_geometry()
        return g.x, g.y, g.width, g.height

    def try_grab(self):
        """Toma teclado y ratón. El atajo Print puede seguir presionado,
        así que reintentamos unos milisegundos si falla."""
        gdk_win = self.win.get_window()
        cursor = Gdk.Cursor.new_for_display(self.display, Gdk.CursorType.CROSSHAIR)
        status = self.display.get_default_seat().grab(
            gdk_win, Gdk.SeatCapabilities.ALL, False, cursor, None, None)
        if status == Gdk.GrabStatus.SUCCESS:
            return False
        self.grab_tries += 1
        if self.grab_tries < 40:           # ~1 s en total
            GLib.timeout_add(25, self.try_grab)
        else:
            print("No se pudo tomar el teclado/ratón", file=sys.stderr)
            self.close()
        return False

    def close(self):
        if not self.done:
            self.done = True
            self.display.get_default_seat().ungrab()
            self.win.destroy()

    # ---------- dibujo ----------
    def on_draw(self, _widget, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_surface(self.surface, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        # Oscurecer todo excepto la selección (regla par-impar = "agujero").
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        cr.rectangle(0, 0, self.img_w, self.img_h)
        if self.sel:
            cr.rectangle(*self.sel)
        cr.set_source_rgba(0, 0, 0, DIM_ALPHA)
        cr.fill()

        if self.sel:
            self.draw_selection(cr)
        else:
            self.draw_crosshair(cr)
        self.draw_help(cr)

    def draw_crosshair(self, cr):
        mx, my = self.mouse
        cr.set_source_rgba(1, 1, 1, 0.35)
        cr.set_line_width(1)
        cr.set_dash([4, 4])
        cr.move_to(mx + 0.5, 0)
        cr.line_to(mx + 0.5, self.img_h)
        cr.move_to(0, my + 0.5)
        cr.line_to(self.img_w, my + 0.5)
        cr.stroke()
        cr.set_dash([])

    def draw_selection(self, cr):
        x, y, w, h = self.sel
        cr.set_source_rgb(*ACCENT)
        cr.set_line_width(2)
        cr.rectangle(x - 1, y - 1, w + 2, h + 2)
        cr.stroke()

        label = f"{w} × {h}"
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(12)
        ext = cr.text_extents(label)
        lx = x
        ly = y - 8 if y > 28 else y + h + ext.height + 10
        cr.set_source_rgba(*PANEL_BG, 0.85)
        cr.rectangle(lx, ly - ext.height - 5, ext.width + 12, ext.height + 10)
        cr.fill()
        cr.set_source_rgb(*TEXT)
        cr.move_to(lx + 6, ly)
        cr.show_text(label)

    def draw_help(self, cr):
        items = [("Arrastra", "copiar zona"), ("Shift", "+ guardar"),
                 ("Enter", "monitor"), ("S", "guardar monitor"), ("Esc", "salir")]
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(12)
        widths = [cr.text_extents(k).x_advance + 6 + cr.text_extents(a).x_advance
                  for k, a in items]
        pad, gap, bar_h = 16, 22, 34
        bar_w = sum(widths) + gap * (len(items) - 1) + pad * 2

        # Barra en el monitor donde está el ratón, abajo al centro.
        mx, my, mw, mh = self.monitor_rect_at(*self.mouse)
        bx = mx + (mw - bar_w) / 2
        by = my + mh - bar_h - 24

        # Si la selección tapa la barra, súbela arriba.
        if self.sel:
            sx, sy, sw, sh = self.sel
            if sy + sh > by and sx < bx + bar_w and sx + sw > bx:
                by = my + 24

        r = 8
        cr.new_sub_path()
        cr.arc(bx + bar_w - r, by + r, r, -1.5708, 0)
        cr.arc(bx + bar_w - r, by + bar_h - r, r, 0, 1.5708)
        cr.arc(bx + r, by + bar_h - r, r, 1.5708, 3.1416)
        cr.arc(bx + r, by + r, r, 3.1416, 4.7124)
        cr.close_path()
        cr.set_source_rgba(*PANEL_BG, 0.88)
        cr.fill()

        x = bx + pad
        base = by + bar_h / 2 + 4
        for i, (key, action) in enumerate(items):
            cr.set_source_rgb(*ACCENT)
            cr.move_to(x, base)
            cr.show_text(key)
            x += cr.text_extents(key).x_advance + 6
            cr.set_source_rgb(*MUTED)
            cr.move_to(x, base)
            cr.show_text(action)
            x += cr.text_extents(action).x_advance + gap

    # ---------- eventos ----------
    def _rect_from(self, x0, y0, x1, y1):
        x, y = int(min(x0, x1)), int(min(y0, y1))
        w, h = int(abs(x1 - x0)), int(abs(y1 - y0))
        # Recortar a los límites de la imagen.
        x, y = max(0, x), max(0, y)
        w, h = min(w, self.img_w - x), min(h, self.img_h - y)
        return (x, y, w, h)

    def on_press(self, _w, ev):
        if ev.button == 3:              # clic derecho: deshacer selección
            self.start, self.sel = None, None
            self.win.queue_draw()
        elif ev.button == 1:
            self.start = (ev.x_root, ev.y_root)
            self.sel = None
        return True

    def on_motion(self, _w, ev):
        self.mouse = (ev.x_root, ev.y_root)
        if self.start:
            self.sel = self._rect_from(*self.start, ev.x_root, ev.y_root)
        self.win.queue_draw()
        return True

    def on_release(self, _w, ev):
        if ev.button != 1 or not self.start:
            return True
        rect = self._rect_from(*self.start, ev.x_root, ev.y_root)
        self.start = None
        if rect[2] < MIN_SIZE or rect[3] < MIN_SIZE:
            self.sel = None
            self.win.queue_draw()
            return True
        save = bool(ev.state & Gdk.ModifierType.SHIFT_MASK)
        self.finish(rect, save)
        return True

    def on_key(self, _w, ev):
        k = ev.keyval
        if k == Gdk.KEY_Escape:
            self.close()
        elif k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self.finish(self.sel or self.monitor_rect_at(*self.mouse), save=False)
        elif k in (Gdk.KEY_s, Gdk.KEY_S):
            self.finish(self.sel or self.monitor_rect_at(*self.mouse), save=True)
        return True

    # ---------- resultado ----------
    def finish(self, rect, save):
        x, y, w, h = rect
        # Ocultar primero: la ventana desaparece al instante.
        self.close()
        img = self.shot.new_subpixbuf(x, y, w, h)
        png = pixbuf_to_png(img)
        if png is None:
            notify("Error al procesar la captura")
            return
        msg = f"{w} × {h} copiada al portapapeles"
        try:
            copy_png_to_clipboard(png)
        except Exception as e:  # noqa: BLE001
            msg = f"No se pudo copiar: {e}"
        if save:
            os.makedirs(SAVE_DIR, exist_ok=True)
            path = os.path.join(SAVE_DIR, time.strftime("captura_%Y-%m-%d_%H-%M-%S.png"))
            with open(path, "wb") as f:
                f.write(png)
            msg += f"\nGuardada en {path}"
        notify("Captura lista", msg)


def main():
    _lock = acquire_single_instance_lock()  # noqa: F841
    shot = grab_screen()
    if shot is None:
        notify("Error", "No se pudo capturar la pantalla")
        sys.exit(1)
    load_colors()  # después de capturar: la captura sigue siendo instantánea
    Capturador(shot)
    Gtk.main()


if __name__ == "__main__":
    main()
