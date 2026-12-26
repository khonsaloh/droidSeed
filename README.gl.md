# DroidSeed

*(Leer en [Español](README.md))*

Utilidade en Python para **Termux + Shizuku** que inventaría e restaura apps en lote sen root.

## Funcións
- **Fontes e caché:** Cruza IzzyOnDroid, F-Droid, GitHub/Obtainium e Google Play en paralelo (caché 6 h).
- **Integridade e Splits:** Verifica SHA-256 e instala `.apkm`/`.xapk`/`.apks` mediante `pm install-create`.
- **Batería e Rexistro:** Restaura excepcións de batería (`deviceidle whitelist`), abre Google Play en cola e garda historial rotativo en `droid_seed.log`.

## Preparación de Shizuku (`rish`)
Exporta `rish` e `rish_shizuku.dex` desde a app Shizuku a `/sdcard/Download` e executa:

    ./manage_rish.sh install

Para desinstalalo cando queiras:

    ./manage_rish.sh uninstall

## Uso

    python3 droid_seed.py --backup [--export-apks]
    python3 droid_seed.py --list
    python3 droid_seed.py --restore [--dry-run]

## Licenza

Distribuído baixo licenza **GPL-3.0**.
