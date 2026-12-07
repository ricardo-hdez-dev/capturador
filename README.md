<div align="center">

# Capturador

**A lightweight, instant screen snipping tool for XFCE / X11, inspired by the Windows Snipping Tool.**

[Español](README.es.md) · English

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![GTK](https://img.shields.io/badge/GTK-3-7FE719?logo=gtk&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Linux%20%2F%20X11-FCC624?logo=linux&logoColor=black)
![License](https://img.shields.io/badge/license-MIT-F963A2)

<img src="docs/screenshot.png" alt="Capturador screenshot" width="720">

</div>

## Why

The default XFCE screenshot tool felt slow and dated for quick snips. Capturador opens instantly with `PrintScreen`: drag over an area and it lands on your clipboard, ready to paste.

## Features

- **Pixel-exact selection**: freezes every monitor in memory and shows the image at 1:1 scale in an override-redirect window, so the window manager can't move, resize or offset it. What you select is exactly what you get.
- **Multi-monitor aware**, including monitors with different resolutions and offsets.
- **Clipboard first**: copies the image automatically (via `xclip`) and shows a desktop notification.
- **Single instance**: a file lock (`fcntl`) prevents two overlays when `PrintScreen` is pressed twice.
- **Zero idle cost**: no temp files, no background process and no animations while you choose.

## Usage

| Input | Result |
|---|---|
| `PrintScreen` | Open Capturador |
| Drag | Copy the selected area to the clipboard |
| `Shift` on release | Copy **and** save to `~/Pictures/Screenshots` |
| `Enter` | Copy the monitor under the pointer |
| `S` | Save (and copy) the monitor under the pointer |
| Right click | Undo the current selection |
| `Esc` | Cancel |

## Requirements

Arch Linux / CachyOS:

```bash
sudo pacman -S python python-gobject python-cairo gtk3 xclip libnotify
```

## Installation

```bash
git clone https://github.com/ricardo-hdez-dev/capturador.git
cd capturador
./install.sh
```

The installer copies the script to `~/.local/bin/capturador` and binds it to `PrintScreen` in XFCE.
To remove it, run `./uninstall.sh`, which also restores the default XFCE shortcut.

## How it works

1. Grabs the whole X11 root window into a `GdkPixbuf` the moment it starts.
2. Opens a borderless `POPUP` window covering every monitor and paints that frozen image with Cairo, dimming everything outside the selection.
3. Grabs pointer and keyboard through `Gdk.Seat` (with retries, in case the shortcut key is still held).
4. Crops the selected area from the frozen image and sends it to the clipboard.

## License

[MIT](LICENSE)
