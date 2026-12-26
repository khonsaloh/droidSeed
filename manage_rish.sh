#!/data/data/com.termux/files/usr/bin/sh

BIN_DIR="$PREFIX/bin"
RISH_DIR="/sdcard/Download/rish"

show_help() {
    echo "=== Gestor de rish (Shizuku) para Termux ==="
    echo ""
    echo "Pasos previos (solo la primera vez):"
    echo "  1. Abre la app Shizuku e iniciala (por Depuracion inalambrica o ADB)."
    echo "  2. Entra en: Usar Shizuku en aplicaciones de terminal -> Exportar archivos."
    echo "  3. En el selector, crea/elige la carpeta Download/rish y pulsa Usar esta carpeta."
    echo ""
    echo "Uso:"
    echo "  ./manage_rish.sh i    Instala y configura rish desde Download/rish"
    echo "  ./manage_rish.sh u    Desinstala rish de Termux y borra Download/rish"
    echo "  ./manage_rish.sh h    Muestra esta ayuda"
}

install_rish() {
    mkdir -p "$RISH_DIR"
    if [ -f "/sdcard/Download/rish" ] && [ -f "/sdcard/Download/rish_shizuku.dex" ]; then
        mv "/sdcard/Download/rish" "$RISH_DIR/rish"
        mv "/sdcard/Download/rish_shizuku.dex" "$RISH_DIR/rish_shizuku.dex"
    fi

    if [ ! -f "$RISH_DIR/rish" ] || [ ! -f "$RISH_DIR/rish_shizuku.dex" ]; then
        echo "Error: No se encontraron rish y rish_shizuku.dex en $RISH_DIR."
        echo ""
        show_help
        exit 1
    fi

    cp "$RISH_DIR/rish" "$BIN_DIR/rish"
    cp "$RISH_DIR/rish_shizuku.dex" "$BIN_DIR/rish_shizuku.dex"
    chmod +x "$BIN_DIR/rish"
    sed -i "s/PKG/com.termux/g" "$BIN_DIR/rish"

    echo "OK: rish instalado en $BIN_DIR desde $RISH_DIR."
    echo "Siguiente paso: ejecuta python3 droid_seed.py --backup"
}

uninstall_rish() {
    rm -f "$BIN_DIR/rish" "$BIN_DIR/rish_shizuku.dex"
    rm -rf "$RISH_DIR"
    echo "OK: rish desinstalado y carpeta $RISH_DIR eliminada."
}

case "$1" in
    i|-i|install)
        install_rish
        ;;
    u|-u|uninstall)
        uninstall_rish
        ;;
    h|-h|--help|"")
        show_help
        ;;
    *)
        show_help
        exit 1
        ;;
esac
