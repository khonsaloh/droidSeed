# DroidSeed

*(Leer en [Español](README.md))*

Ferramenta lixeira en Python (só usa a biblioteca estándar de Python) para **Termux + Shizuku** que inventaría as aplicacións de usuario instaladas en Android e permite restauralas en lote.

## Características

* **Detección dinámica:** Cruza os paquetes instalados cos índices de **IzzyOnDroid**, **F-Droid**, **GitHub / Obtainium** e **Google Play**.
* **Descarga paralela e SHA-256:** Verifica a integridade criptográfica antes de instalar.
* **Split APKs:** Instala paquetes `.apkm`, `.xapk` e `.apks` mediante `pm install-create`.
* **Lista branca de batería:** Garda e restaura as excepcións **Sen restricións** (`cmd deviceidle whitelist`).
* **Exportación múltiple:** Xera `full_phone_deploy.json`, `obtainium_import.json` e `lista_apps.md`.

## Uso

    python3 droid_seed.py --backup
    python3 droid_seed.py --list
    python3 droid_seed.py --restore

## Licenza

Distribuído baixo licenza **GNU General Public License v3.0 (GPL-3.0)**.
