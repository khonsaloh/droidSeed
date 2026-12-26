# DroidSeed

*(Ler en [Galego](README.gl.md))*

Herramienta ligera en Python (solo usa la biblioteca estándar de Python) para **Termux + Shizuku** que inventaría todas las aplicaciones de usuario instaladas en Android, las clasifica automáticamente según su origen y permite restaurarlas en lote al cambiar de teléfono o formatear.

## Características

* **Detección dinámica de fuentes:** Cruza tus paquetes instalados con los índices oficiales de **IzzyOnDroid**, **F-Droid**, el catálogo comunitario de **GitHub / Obtainium** y aplicaciones de **Google Play (`com.android.vending`)**.
* **Descarga paralela y verificación SHA-256:** Descarga manifiestos y APIks en paralelo y comprueba la integridad criptográfica SHA-256 antes de instalar.
* **Soporte para Split APKs (`.apkm`, `.xapk`, `.apks`):** Instala paquetes divididos mediante sesiones multi-paquete de `Android PackageManager` (`pm install-create` / `pm install-commit`).
* **Respaldo de optimización de batería:** Guarda y restaura la lista blanca de aplicaciones **Sin restricciones** (`cmd deviceidle whitelist`)ƺn perfecto para Xiaomi HyperOS.
* **Exportación múltiple:**
  * `full_phone_deploy.json`: Respaldo unificado para restauración automatizada con `DroidSeed`.
  * `obtainium_import.json`: Archivo listo para inportar directamente en **Obtainium**.
  * `lista_apps.md`: Inventario legible agrupado por categorías mediante `python3 droid_seed.py --list`.
* **Preservación de firma oficial para apps bancarias:** Abre en cola directa las fichas de **Google Play** para que las aplicaciones bancarias y de administración pública conserven su instalador oficial (`com.android.vending`).

## Requisitos

* [Termux](https://f-droid.org/packages/com.termux/) con `python` instalado (`pkg install python`).
* [Shizuku](https://github.com/RikkaApps/Shizuku) activo y su binario `rish` configurado en Termux (necesario únicamente para el modo `--restore`).

## Instalación y Uso

    git clone https://github.com/khonsaloh/droidSeed.git
    cd droidSeed

1. **Crear respaldo del teléfono actual:**

       python3 droid_seed.py --backup

2. **Ver y exportar lista legible de apps instaladas:**

       python3 droid_seed.py --list

3. **Restaurar en un teléfono nuevo o recién formateado:**

       python3 droid_seed.py --restore

   *(Opcional) Si tienes paquetes Split locales (`.apkm`, `.xapk`), colócalos en `/sdcard/Download/DroidSeed_Splits/` y se instalarán automáticamente durante el restaurado.*

## Licencia

Distribuido bajo licencia **GNU General Public Public License v3.0 (GPL-3.0)**.
