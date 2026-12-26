# DroidSeed

*(Ler en [Galego](README.gl.md))*

CLI en Python para Termux + Shizuku que inventaría y restaura apps sin root.

## Funciones
- **Fuentes:** IzzyOnDroid, F-Droid, GitHub (sin API) y Play Store en paralelo (caché 6 h).
- **Splits y SHA-256:** Verifica hashes e instala .apkm/.xapk/.apks vía pm install-create.
- **Permisos y Batería:** Clona runtime (pm grant), AppOps y batería (deviceidle whitelist).
- **Logs y Simulación:** Soporta --dry-run, --list y registro en droid_seed.log.

## Limitación
Al operar sin root, Android impide copiar datos internos privados (/data/data).

## Uso

    ./manage_rish.sh install
    python3 droid_seed.py --backup [--export-apks]
    python3 droid_seed.py --list
    python3 droid_seed.py --restore [--dry-run]

## Licencia
GPL-3.0
