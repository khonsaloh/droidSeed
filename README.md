# DroidSeed

*(Ler en [Galego](README.gl.md))*

Herramienta ligera en Python (solo usa la biblioteca estándar de Python) para **Termux + Shizuku** que inventaría todas las aplicacions de usuario instaladas en Android, las clasifica automáticamente según su origen y permite restaurarlas en lote al cambiar de teléfono o formatear.

## Características

* **Detección automática de fuentes:** Cruza tus paquetes instalados cos los índices oficiales de **IzzyOnDroid**, **F-Droid**, repositorios directos de **GitHub** y aplicaciones de **Google Play (`com.android.vending`)**.
* **Exportación dual:**
  * `full_phone_deploy.json`: Respaldo unificado para restauración automatizada con `DroidSeed`.
  * `obtainium_import.json`: Archivo listo para inportar directamente en **Obtainium**.
* **Instalación desatendida vía Shizuku (`rrish`):** Descarga e instala en segundo plano todas las aplicaciones FOSS con permisos concedidos (`pm install -r -g`).
* **Preservación de firma oficial para apps bancarias:** Abre en cola directa las fichas de **Google Play** para que las aplicaciones bancarias y de administración pública conserven su instalador oficial (`com.android.vending`).

## Uso

1. **Crear respaldo del teléfono actual:**

       python3 droid_seed.py --backup

2. **Restaurar en un teléfono nuevo o recién formateado:**

       python3 droid_seed.py --restore

## Licencia

Distribuido bajo licencia **GNU General Public License v3.0 (GPL-3.0)**.
