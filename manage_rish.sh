#!/data/data/com.termux/files/usr/bin/sh

SRC_DIR="/sdcard/Download/rish"
[ -f "/sdcard/Download/rish" ] && SRC_DIR="/sdcard/Download"
BIN_DIR="$PREFIX/bin"

install_rish() {
    if [ ! -f "$SRC_DIR/rish" ] || [ ! -f "$SRC_DIR/rish_shizuku.dex" ]; then
        echo "Error: No se encontraron rish y rish_shizuku.dex en /sdcard/Download/rish."
        echo "Abre Shizuku -> Usar Shizuku en aplicaciones de terminal -> Exportar archivos en la carpeta Download/rish."
        exit 1
    fi

    cp "$SRC_DIR/rish" "$BIN_DIR/rish"
    cp "$SRC_DIR/rish_shizuku.dex" "$BIN_DIR/rish_shizuku.dex"
    chmod +x "$BIN_DIR/rish"
    sed -i "s/PKG/com.termux/g" "$BIN_DIR/rish"

    echo "OK: rish instalado y configurado para com.termux en $BIN_DIR."
    echo "Prueba ahora ejecutando: rish -c id"
}

uninstall_rish() {
    rm -f "$BIN_DIR/rish" "$BIN_DIR/rish_shizuku.dex"
    echo "OK: rish y rish_shizuku.dex eliminados de $BIN_DIR."
}

case "$1" in
    i|-i|install)
        install_rish
        ;;
    u|-u|uninstall)
        uninstall_rish
        ;;
    *)
        echo "Uso: ./manage_rish.sh {i|u}  (o install|uninstall)"
        exit 1
        ;;
esac
