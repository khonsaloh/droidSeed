# DroidSeed

*(Ler en [Galego](README.gl.md))*

Herramienta en Python para **Termux + Shizuku** que inventaría las apps instaladas en Android, detecta su origen y permite restaurarlas en lote sin root.

## Características

* **Detección dinámica y caché (6 h):** Cruza paquetes con **IzzyOnDroid**, **F-Droid**, **GitHub / Obtainium** y **Google Play** en paralelo.
* **Descarga paralela y SHA-256:** Verifica integridad criptográfica y omite apps ya instaladas en su última versión.
* **Split APKs y respaldo local:** Instala `.apkm`/`.xapk`/`.apks` vía `pm install-create` y extrae APKs locales con `--export-apks`.
* **Batería y Google Play:** Restaura excepciones **Sin restricciones** (`cmd deviceidle whitelist`) y abre fichas oficiales de **Google Play** en cola.
* **Simulación (`--dry-run`):** Verifica Shizuku, disponibilidad HTTP y tamaños antes de instalar.

## Uso

    python3 droid_seed.py --backup [--export-apks]
    python3 droid_seed.py --list
    python3 droid_seed.py --restore [--dry-run]

## Licencia

Distribuido bajo licencia **GNU General Public License v3.0 (GPL-3.0)**.
