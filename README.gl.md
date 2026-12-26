# DroidSeed

*(Leer en [Español](README.md))*

Ferramenta lixeira en Python (só usa a biblioteca estándar de Python) para **Termux + Shizuku** que inventaría todas as aplicacións de usuario instaladas en Android, clasifícaas automáticamente segundo a súa orixe e permite restauralas en lote ao cambiar de teléfono ou formatear.

## Características

* **Detección automática de fontes:** Cruza os teus paquetes instalados cos índices oficiais de **IzzyOnDroid**, **F-Droid**, repositorios directos de **GitHub** e aplicacións de **Google Play (`com.android.vending`)**.
* **Exportación dual:**
  * `full_phone_deploy.json`: Copia de seguridade unificada para restauración automatizada con `DroidSeed`.
  * `obtainium_import.json`: Arquivo listo para inportar directamente en **Obtainium**.
* **Instalación desatendida vía Shizuku (`rrish`):** Descarga e instala en segundo plano todas as aplicacións FOSS con permisos concedidos (`pm install -r -g`).
* **Preservación de sinatura oficial para apps bancarias:** Abre en cola directa as fichas de **Google Play** para que as aplicacións bancarias e de administración pública conserven o seu instalador oficial (`com.android.vending`).

## Uso

1. **Crear copia de seguridade do teléfono actual:**

       python3 droid_seed.py --backup

2. **Restaurar nun teléfono novo ou recentemente formateado:**

       python3 droid_seed.py --restore

## Licenza

Distribuído baixo licenza **GNU General Public License v3.0 (GPL-3.0)**.
