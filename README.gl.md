# DroidSeed

*(Leer en [Español](README.md))*

CLI en Python para Termux + Shizuku que inventaría e restaura apps sen root.

## Funcións
- **Fontes:** IzzyOnDroid, F-Droid, GitHub (sen API) e Play Store en paralelo (caché 6 h).
- **Splits e SHA-256:** Verifica hashes e instala .apkm/.xapk/.apks mediante pm install-create.
- **Permisos e Batería:** Clona runtime (pm grant), AppOps e batería (deviceidle whitelist).
- **Logs e Simulación:** Soporta --dry-run, --list e rexistro en droid_seed.log.

## Limitación
Ao operar sen root, Android impide copiar datos internos privados (/data/data).

## Uso

    ./manage_rish.sh install
    python3 droid_seed.py --backup [--export-apks]
    python3 droid_seed.py --list
    python3 droid_seed.py --restore [--dry-run]

## Licenza
GPL-3.0
