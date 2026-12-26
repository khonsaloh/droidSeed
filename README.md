# DroidSeed

*(Ler en [Galego](README.gl.md))*

Utilidad en Python para **Termux + Shizuku** que inventaría y restaura apps en lote sin root.

## Funciones
- **Fuentes y caché:** Cruza IzzyOnDroid, F-Droid, GitHub/Obtainium y Google Play en paralelo (caché 6 h).
- **Integridad y Splits:** Verifica SHA-256 e instala `.apkm`/`.xapk`/`.apks` vía `pm install-create`.
- **Batería y Registro:** Restaura excepciones de batería (`deviceidle whitelist`), abre Google Play en cola y guarda historial rotativo en `droid_seed.log`.

## Preparación de Shizuku (`rish`)
Exporta `rish` y `rish_shizuku.dex` desde la app Shizuku a `/sdcard/Download` y ejecuta:

    ./manage_rish.sh install

Para desinstalarlo cuando quieras:

    ./manage_rish.sh uninstall

## Uso

    python3 droid_seed.py --backup [--export-apks]
    python3 droid_seed.py --list
    python3 droid_seed.py --restore [--dry-run]

## Licencia

Distribuido bajo licencia **GPL-3.0**.
