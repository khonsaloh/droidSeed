#!/data/data/com.termux/files/usr/bin/sh

BIN_DIR="$PREFIX/bin"

show_help() {
    echo "=== Gestor de rish (Shizuku) para Termux ==="
    echo ""
    echo "Pasos previos antes de instalar:"
    echo "  1. Abre la app Shizuku e iniciala (por Depuracion inalambrica o ADB)."
    echo "  2. Entra en: Usar Shizuku en aplicaciones de terminal -> Exportar archivos."
    echo "  3. En el selector, crea/elige la carpeta Download/rish y pulsa Usar esta carpeta."
    echo ""
    echo "Uso:"
    echo "  ./manage_rish.sh i    Instala y configura rish en Termux"
    echo "  ./manage_rish.sh u    Desinstala rish de Termux"
    echo "  ./manage_rish.sh h    Muestra esta ayuda"
}

install_rish() {
    if [ -f "/sdcard/Download/rish/rish" ] && [ -f "/sdcard/Download/rish/rish_shizuku.dex" ]; then
        SRC_DIR="/sdcard/Download/rish"
    elif [ -f "/sdcard/Download/rish" ] && [ -f "/sdcard/Download/rish_shizuku.dex" ]; then
        SRC_DIR="/sdcard/Download"
    else
        echo "Error: No se encontraron rish y rish_shizuku.dex."
        echo ""
        show_help
        exit 1
    fi

    cp "$SRC_DIR/rish" "$BIN_DIR/rish"
    cp "$SRC_DIR/rish_shizuku.dex" "$BIN_DIR/rish_shizuku.dex"
    chmod +x "$BIN_DIR/rish"
    sed -i "s/PKG/com.termux/g" "$BIN_DIR/rish"

    echo "OK: rish instalado y configurado para com.termux desde $SRC_DIR."
    echo "Siguiente paso: ejecuta python3 droid_seed.py --backup (acepta el permiso de Shizuku la primera vez)."
}

uninstall_rish() {
    rm -f "$BIN_DIR/rish" "$BIN_DIR/rish_shizuku.dex"
    echo "OK: rish eliminado de $BIN_DIR."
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
