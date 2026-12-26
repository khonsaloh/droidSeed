# DroidSeed

*(Leer en [Español](README.md))*

Ferramenta en Python para **Termux + Shizuku** que inventaría as apps instaladas en Android, detecta a súa orixe e permite restauralas en lote sen root.

## Características

* **Detección dinámica e caché (6 h):** Cruza paquetes con **IzzyOnDroid**, **F-Droid**, **GitHub / Obtainium** e **Google Play** en paralelo.
* **Descarga paralela e SHA-256:** Verifica a integridade criptográfica e omite apps xa instaladas na súa última versión.
* **Split APKs e copia local:** Instala `.apkm`/`.xapk`/`.apks` mediante `pm install-create` e extrae APKs locais con `--export-apks`.
* **Batería e Google Play:** Restaura excepcións **Sen restricións** (`cmd deviceidle whitelist`) e abre fichas oficiais de **Google Play** en cola.
* **Simulación (`--dry-run`):** Verifica Shizuku, dispoñibilidade HTTP e tamaños antes de instalar.

## Uso

    python3 droid_seed.py --backup [--export-apks]
    python3 droid_seed.py --list
    python3 droid_seed.py --restore [--dry-run]

## Licenza

Distribuído baixo licenza **GNU General Public License v3.0 (GPL-3.0)**.
