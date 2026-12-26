#!/data/data/com.termux/files/usr/bin/sh

BIN_DIR="$PREFIX/bin"

install_rish() {
    if [ -f "/sdcard/Download/rish/rish" ] && [ -f "/sdcard/Download/rish/rish_shizuku.dex" ]; then
        SRC_DIR="/sdcard/Download/rish"
    elif [ -f "/sdcard/Download/rish" ] && [ -f "/sdcard/Download/rish_shizuku.dex" ]; then
        SRC_DIR="/sdcard/Download"
    else
        echo "Error: No se encontraron rish y rish_shizuku.dex en Download/rish ni en Download."
        exit 1
    fi

    cp "$SRC_DIR/rish" "$BIN_DIR/rish"
    cp "$SRC_DIR/rish_shizuku.dex" "$BIN_DIR/rish_shizuku.dex"
    chmod +x "$BIN_DIR/rish"
    sed -i "s/PKG/com.termux/g" "$BIN_DIR/rish"

    echo "OK: rish instalado en $BIN_DIR desde $SRC_DIR."
}

uninstall_rish() {
    rm -f "$BIN_DIR/rish" "$BIN_DIR/rish_shizuku.dex"
    echo "OK: rish desinstalado de $BIN_DIR."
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
