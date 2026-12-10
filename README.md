<div align="center">

# Capturador

**Herramienta ligera e instantánea para recortes de pantalla en XFCE / X11, inspirada en la Herramienta Recortes de Windows.**

Español · [English](README.md)

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![GTK](https://img.shields.io/badge/GTK-3-7FE719?logo=gtk&logoColor=white)
![Plataforma](https://img.shields.io/badge/plataforma-Linux%20%2F%20X11-FCC624?logo=linux&logoColor=black)
![Licencia](https://img.shields.io/badge/licencia-MIT-F963A2)

<img src="docs/screenshot.png" alt="Captura del Capturador" width="720">

</div>

## Por qué

La herramienta de capturas de XFCE se sentía lenta y anticuada para recortes rápidos. Capturador se abre al instante con `ImprPant`: arrastras sobre una zona y queda en el portapapeles, lista para pegar.

## Características

- **Selección exacta al píxel**: congela todos los monitores en memoria y muestra la imagen a escala 1:1 en una ventana *override-redirect*, así el gestor de ventanas no puede moverla, redimensionarla ni desplazarla. Lo que seleccionas es exactamente lo que obtienes.
- **Varios monitores**, incluso con resoluciones y posiciones distintas.
- **Directo al portapapeles**: copia la imagen automáticamente (con `xclip`) y muestra una notificación.
- **Una sola instancia**: un bloqueo de archivo (`fcntl`) evita dos capturadores si presionas `ImprPant` dos veces.
- **Cero consumo en espera**: sin archivos temporales, sin procesos en segundo plano y sin animaciones mientras eliges.

## Uso

| Acción | Resultado |
|---|---|
| `ImprPant` | Abrir Capturador |
| Arrastrar | Copiar la zona seleccionada al portapapeles |
| `Shift` al soltar | Copiar **y** guardar en `~/Imágenes/Screenshots` |
| `Enter` | Copiar el monitor donde está el ratón |
| `S` | Guardar (y copiar) el monitor donde está el ratón |
| Clic derecho | Deshacer la selección |
| `Esc` | Cancelar |

## Requisitos

Arch Linux / CachyOS:

```bash
sudo pacman -S python python-gobject python-cairo gtk3 xclip libnotify
```

## Instalación

```bash
git clone https://github.com/ricardo-hdez-dev/capturador.git
cd capturador
./install.sh
```

El instalador copia el script a `~/.local/bin/capturador` y lo asigna a `ImprPant` en XFCE.
Para quitarlo, ejecuta `./uninstall.sh`, que también restaura el atajo original de XFCE.

## Cómo funciona

1. Al iniciar, copia toda la ventana raíz de X11 a un `GdkPixbuf`.
2. Abre una ventana `POPUP` sin bordes que cubre todos los monitores y dibuja esa imagen congelada con Cairo, oscureciendo lo que queda fuera de la selección.
3. Captura el ratón y el teclado con `Gdk.Seat` (con reintentos, por si la tecla del atajo sigue presionada).
4. Recorta la zona elegida de la imagen congelada y la envía al portapapeles.

## Licencia

[MIT](LICENSE)
