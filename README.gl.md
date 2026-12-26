# DroidSeed

*(Leer en [Español](README.md))*

Ferramenta lixeira en Python (só usa a biblioteca estándar de Python) para **Termux + Shizuku** que inventaría todas as aplicacións de usuario instaladas en Android, las clasifica automáticamente según a súa orixe e permite restaurarlas en lote ao cambiar de teléfono ou formatear.

## Características

* **Detección dinámica de fontes:** Cruza os teus paquetes instalados cos índices oficiais de **IzzyOnDroid**, **F-Droid**, o catálogo comunitario de **GitHub / Obtainium** e aplicacións de **Google Play (`com.android.vending`)**.
* **Descarga paralela e verificación SHA-256:** Descarga manifestos e APIks en paralelo e comproba a integridade criptográfica SHA-256 antes de instalar.
* **Soporte para Split APIks (`.apkm`, `.xapk`, `.apks`):** Instala paquetes divididos mediante sesións multi-paquete de `Android PackageManager` (`pm install-create` / `pm install-commit`).
* **Copia de optimización de batería:** Guarda e restaura a lista branca de aplicacións **Sen restricións** (`cmd deviceidle whitelist`) - ideal para Xiaomi HyperOS.
* **Exportación dual:**
  * `full_phone_deploy.json`: Copia de seguridade unificada para restauración automatizada con `DroidSeed`.
  * `obtainium_import.json`: Arquivo listo para inportar directamente en **Obtainium**.
* **Preservación de sinatura oficial para apps bancarias:** Abre en cola directa as fichas de **Google Play** para que as aplicacións bancarias e de administración pública conserven o seu instalador oficial (`com.android.vending`).

## Requisitos

* [Termux](https://f-droid.org/packages/com.termux/) con `python` instalado (`pkg install python`).
* [Shizuku](https://github.com/RikkaApps/Shizuku) activo e o seu binario `rish` configurado en Termux (necesario únicamente para o modo `--restore`).

## Instalación e Uso

    git clone https://github.com/khonsaloh/droidSeed.git
    cd droidSeed

1. **Crear copia de seguridade do teléfono actual:**

       python3 droid_seed.py --backup

2. **Restaurar nun teléfono novo ou recentemente formateado:**

       python3 droid_seed.py --restore

   *(Opcional) Se tes paquetes Split locais (`.apkm`, `.xapk`), colócalos en `/sdcard/Download/DroidSeed_Splits/` y instalaranse automáticamente durante a restauración.*

## Licenza

Distribuído baixo licenza **GNU General Public License v3.0 (GPL-3.0)**.
