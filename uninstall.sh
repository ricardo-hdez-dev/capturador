#!/bin/bash
# Desinstalador del Capturador de Pantalla para Linux

set -e

INSTALL_DIR="$HOME/.local/bin"
AUTOSTART_DIR="$HOME/.config/autostart"

echo "=== Desinstalando Capturador de Pantalla ==="
echo ""

# Eliminar binario
echo "Eliminando binario..."
rm -f "$INSTALL_DIR/capturador"

# Eliminar autostart
echo "Eliminando auto-inicio..."
rm -f "$AUTOSTART_DIR/capturador.desktop"

# Restaurar atajo por defecto de xfce4-screenshooter
echo "Restaurando atajos por defecto..."
if command -v xfconf-query &> /dev/null; then
    xfconf-query -c xfce4-keyboard-shortcuts -p "/commands/custom/Print" -s "xfce4-screenshooter -f" 2>/dev/null || true
fi

echo ""
echo "=== Desinstalación completada ==="
echo "Es posible que necesites cerrar sesión y volver a iniciar para que los cambios surtan efecto."
