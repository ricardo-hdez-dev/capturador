#!/bin/bash
# Instalador del Capturador de Pantalla para Linux
# Sustituye la herramienta por defecto de XFCE

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="$HOME/.local/bin"
AUTOSTART_DIR="$HOME/.config/autostart"
SHORTCUTS_DIR="$HOME/.config/xfce4/xfconf/xfce-perchannel-xml"

echo "=== Instalador del Capturador de Pantalla ==="
echo ""

# Verificar dependencias
echo "Verificando dependencias..."

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 no está instalado"
    echo "Instalar con: sudo pacman -S python"
    exit 1
fi

# Verificar xclip
if ! command -v xclip &> /dev/null; then
    echo "Instalando xclip..."
    sudo pacman -S --noconfirm xclip
fi

# Verificar Python GTK
if ! python3 -c "import gi; gi.require_version('Gtk', '3.0')" 2>/dev/null; then
    echo "Instalando Python GTK bindings..."
    sudo pacman -S --noconfirm python-gobject python-cairo gtk3
fi

echo "Dependencias verificadas."
echo ""

# Crear directorio de instalación
echo "Creando directorio de instalación..."
mkdir -p "$INSTALL_DIR"

# Copiar script principal
echo "Instalando capturador..."
cp "$SCRIPT_DIR/capturador.py" "$INSTALL_DIR/capturador"
chmod +x "$INSTALL_DIR/capturador"

# Quitar autoarranque de versiones anteriores (no hace falta: se abre con PrintScreen)
rm -f "$AUTOSTART_DIR/capturador.desktop"

# Configurar atajo de teclado para nuestro capturador
echo "Configurando atajo de teclado (PrintScreen)..."
if command -v xfconf-query &> /dev/null; then
    # Eliminar atajo por defecto si existe
    xfconf-query -c xfce4-keyboard-shortcuts -p "/commands/custom/Print" -r 2>/dev/null || true
    
    # Crear nuevo atajo para nuestro capturador
    xfconf-query -c xfce4-keyboard-shortcuts -p "/commands/custom/Print" -n -t string -s "$INSTALL_DIR/capturador" 2>/dev/null || true
    
    echo "Atajo PrintScreen configurado para: $INSTALL_DIR/capturador"
fi

# Verificar si el directorio de bin está en PATH
if [[ ":$PATH:" != *":$INSTALL_DIR:"* ]]; then
    echo ""
    echo "NOTA: El directorio $INSTALL_DIR no está en tu PATH"
    echo "Agrega esta línea a tu ~/.bashrc o ~/.profile:"
    echo "export PATH=\"\$HOME/.local/bin:\$PATH\""
    echo ""
fi

echo ""
echo "=== Instalación completada ==="
echo ""
echo "Uso:"
echo "  1. Presiona PrintScreen para abrir el capturador"
echo "  2. Arrastra para seleccionar un área (se copia al portapapeles)"
echo "  3. Shift al soltar: además la guarda en tu carpeta de Imágenes/Screenshots"
echo "  4. Enter: copia el monitor actual | S: lo guarda"
echo "  5. Esc para cancelar"
echo ""
echo "Para desinstalar, ejecuta: $SCRIPT_DIR/uninstall.sh"
