<div align="center">

<img src="docs/images/pera_icon.png" alt="Logo PERA" width="96" />

# PERA — Programa Estadístico de Rutas de Automóviles (Colombia)

**Sistema dual de escritorio (Python) y consola (C++98) para cálculo de rutas óptimas, estimación de combustible y peajes, visualización cartográfica interactiva y análisis estadístico de la red vial de Colombia.**

[![Python](https://img.shields.io/badge/Python-3.15%20(64--bit)-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![C++98](https://img.shields.io/badge/C%2B%2B-C%2B%2B98%20(MinGW%20g%2B%2B)-00599C?style=for-the-badge&logo=cplusplus&logoColor=white)](https://isocpp.org/)
[![PySide6](https://img.shields.io/badge/GUI-PySide6%20%2B%20Folium%20%2B%20Matplotlib-41CD52?style=for-the-badge)](https://doc.qt.io/qtforpython-6/)
[![SQLite](https://img.shields.io/badge/Persistencia-SQLite%20WAL-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org/)
[![Platform](https://img.shields.io/badge/Plataforma-Windows%2010%20%2F%2011%20x64-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![License: MIT](https://img.shields.io/badge/Licencia-MIT-F59E0B?style=for-the-badge)](LICENSE)

*Universidad Popular del Cesar — Ingeniería de Sistemas (3.er Semestre · Estructura de Datos)*

</div>

---

## 📋 Tabla de contenidos

- [Descripción general](#descripcion-general)
- [Capturas de pantalla](#capturas-de-pantalla)
- [Características principales](#caracteristicas-principales)
- [Arquitectura del proyecto](#arquitectura-del-proyecto)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Conjunto de datos nacional](#conjunto-de-datos-nacional)
- [Requisitos del sistema](#requisitos-del-sistema)
- [Instalación y compilación](#instalacion-y-compilacion)
- [Guía de uso](#guia-de-uso)
- [Funcionamiento sin conexión](#funcionamiento-sin-conexion)
- [Verificación y pruebas automatizadas](#verificacion-y-pruebas-automatizadas)
- [Fuentes de datos y créditos](#fuentes-de-datos-y-creditos)
- [Licencia](#licencia)

---

<a id="descripcion-general"></a>
## 📖 Descripción general

**PERA** es una solución integral de software diseñada para modelar la red vial terrestre de Colombia como un **grafo dirigido y ponderado**, permitiendo comparar rutas óptimas entre capitales departamentales e intersecciones clave según **distancia**, **tiempo estimado** y **costo económico total** (combustible + peajes según tipo de vehículo y categoría tarifaria).

El proyecto está compuesto por **dos aplicaciones independientes que comparten la misma información** a través de un servicio local unificado:

1. **Aplicativo de Escritorio en Python (`Aplicativo_de_Python/DLDD-MAFF-JDLA.py`):** interfaz gráfica moderna con mapa interactivo de Colombia, modo sin conexión, panel estadístico con gráficas, administración de datos y cambio de tema visual (Sistema, Claro u Oscuro). También incluye el servicio local encargado de gestionar el almacenamiento compartido.
2. **Aplicativo de Consola en C++98 (`Aplicativo_de_C++/DLDD-MAFF-JDLA.cpp`):** implementación nativa ligera en consola de Windows con interfaz por menús y colores, cálculo de rutas, estadísticas descriptivas y administración completa de la red vial, cumpliendo estrictamente el estándar **C++98**.

---

<a id="capturas-de-pantalla"></a>
## 🖼️ Capturas de pantalla

### 🖥️ Aplicativo de Escritorio (Python — Modo Claro y Modo Oscuro)

| Modo Claro | Modo Oscuro |
| :---: | :---: |
| ![Interfaz de Escritorio en Modo Claro](docs/images/interfaz_de_escritorio_modo_claro.png) | ![Interfaz de Escritorio en Modo Oscuro](docs/images/interfaz_de_escritorio_modo_oscuro.png) |

### ⌨️ Aplicativo de Consola (C++98)

<div align="center">
  <img src="docs/images/interfaz_de_consola.png" alt="Interfaz de Consola en C++98" width="760" />
</div>

---

<a id="caracteristicas-principales"></a>
## ✨ Características principales

### 🖥️ Aplicativo Gráfico de Escritorio (Python)
- **Inicio flexible:** permite elegir entre **Cargar con datos** (abre tus cambios e historial guardados con guardado automático) o **Cargar sin datos** (inicia limpio con la red vial base de Colombia y permite guardar los cambios al final).
- **Explorador de Rutas y Mapa:**
  - Selectores buscables de origen y destino con navegación rápida por teclado (`Enter` para pasar al destino, `Esc` para regresar al origen) e intercambio directo (`O <-> D`).
  - Comparación simultánea de las 3 rutas óptimas (**más corta**, **más rápida** y **más económica**) con desglose completo de tramos, combustible y estaciones de peaje.
  - **Mapa Interactivo** sobre OpenStreetMap con trazados reales de carreteras y conmutador instantáneo a **Mapa sin conexión** (visor vectorial 100 % offline).
- **Dashboard Estadístico:** tarjetas resumen de la red vial, filtros dinámicos por departamento y categoría tarifaria, y gráficas interactivas (distancias, tiempos, peajes, costos de combustible vs. peajes, rutas más consultadas y conectividad).
- **Administración de Datos:** gestión intuitiva de ciudades, tramos viales (con estimación de tiempo INVÍAS), peajes, tarifas por categoría, asignación de peajes por tramo, perfiles de vehículos y combustibles (con conversor de galón US a litro).
- **Configuración y Exportación:** ventana dedicada para elegir tema (**Modo Sistema**, **Claro** u **Oscuro**), revisar el estado de conexión, guardar cambios de sesiones sin datos, generar **reportes detallados de viaje en PDF** (con tablas estilizadas, tramos, peajes y captura del mapa) y exportar tablas del sistema a **Excel (`.xlsx`)** o **CSV (`.csv`)**.

### ⌨️ Aplicativo de Consola (C++98)
- **Cálculo de rutas óptimas** con algoritmo de Dijkstra implementado manualmente sobre listas de adyacencia (sin dependencias externas).
- **Soporte completo de viajes ida y vuelta** y comparación directa con viajes previos del historial.
- **Módulos de administración completa** para ciudades, carreteras, peajes, tarifas, combustibles y vehículos.
- **Reportes estadísticos en consola** con métricas descriptivas (mínimo, máximo, media, mediana y desviación estándar), análisis de conectividad y ranking de peajes.
- **Interfaz visual limpia en consola de Windows** con soporte de bordes Unicode/ASCII y paleta de colores verificable.

---

<a id="arquitectura-del-proyecto"></a>
## 🏗️ Arquitectura del proyecto

Ambos aplicativos mantienen **paridad funcional y de resultados** (misma topología, reglas de peajes por sentido, resolución de categorías vehiculares y criterios de optimización) y comparten datos de forma segura sin conflictos:

```mermaid
flowchart LR
    subgraph Clientes["Aplicaciones de Usuario"]
        PY["🖥️ Aplicativo de Escritorio\n(Python · PySide6 + Folium + Matplotlib)"]
        CPP["⌨️ Aplicativo de Consola\n(C++98 · WinHTTP + Consola Windows)"]
    end

    subgraph Servicio["Servicio Local Unificado"]
        API["⚙️ Servicio Local PERA\n(DLDD-MAFF-JDLA.py --api)\nCola secuencial de escrituras"]
    end

    subgraph Datos["Almacenamiento y Datos Base"]
        DB[("🗄️ Persistencia/pera.db\nBase de datos compartida")]
        CSV["📄 datos_iniciales/*.csv\nRed vial base de Colombia"]
    end

    PY <--> API
    CPP <--> API
    API <--> DB
    CSV -. "Carga inicial / Cargar sin datos" .-> API
    CSV -. "Cargar sin datos" .-> PY
    CSV -. "Cargar sin datos" .-> CPP
```

---

<a id="estructura-del-repositorio"></a>
## 📁 Estructura del repositorio

```text
PERA/
├── Aplicativo_de_C++/
│   ├── DLDD-MAFF-JDLA.cpp        # Código fuente único del aplicativo de consola (C++98)
│   └── DLDD-MAFF-JDLA.exe        # Ejecutable compilado para Windows
├── Aplicativo_de_Python/
│   ├── DLDD-MAFF-JDLA.py         # Código fuente único (GUI de escritorio + servicio local)
│   └── requirements.txt          # Dependencias exactas de Python
├── datos_iniciales/              # Dataset base nacional de Colombia (8 archivos CSV UTF-8)
│   ├── ciudades.csv
│   ├── combustibles.csv
│   ├── geometrias_tramos.csv
│   ├── peajes.csv
│   ├── perfiles_vehiculares.csv
│   ├── tarifas_peaje.csv
│   ├── tramo_peajes.csv
│   └── tramos_viales.csv
├── docs/
│   └── images/                   # Capturas de pantalla, logo e ícono (.ico / .png)
├── Persistencia/
│   └── pera.db                   # Base de datos SQLite compartida
├── build_pera.bat                # Script de empaquetado a PERA_App/PERA.exe (PyInstaller)
├── contrato_api_pera.md          # Especificación técnica del contrato de comunicación local
├── LICENSE                       # Licencia MIT del proyecto
├── plan_maestro_pera.md          # Plan maestro y trazabilidad del proyecto
└── README.md                     # Documentación general del proyecto
```

> **Nota:** la carpeta `PERA_App/` (`PERA.exe`, `_internal/` y `pera_config.json`) no se incluye en los commits del repositorio debido al tamaño de las librerías empaquetadas. Puedes descargarla lista para usar en el archivo **`PERA_App.zip`** desde la sección **Releases** de GitHub (descomprímelo en la raíz `PERA/`) o generarla localmente ejecutando [build_pera.bat](build_pera.bat).

---

<a id="conjunto-de-datos-nacional"></a>
## 🗺️ Conjunto de datos nacional

El dataset base incluido en `datos_iniciales/` modela la red vial principal de Colombia:

| Entidad | Registros base | Descripción |
| :--- | :---: | :--- |
| **Ciudades e intersecciones** | `87` | 32 capitales departamentales (incluidas insulares/amazónicas sin conexión terrestre) y nodos viales estratégicos. |
| **Tramos viales** | `148` | Corredores dirigidos con distancia real en km y tiempo estimado de recorrido. |
| **Trazados cartográficos** | `148` | Polilíneas geográficas reales de carretera para visualización en el mapa interactivo y offline. |
| **Estaciones de peaje** | `99` | Estaciones georreferenciadas con concesión y sentido de cobro (`BIDIRECCIONAL` / `UNIDIRECCIONAL`). |
| **Tarifas de peaje** | `551` | Tarifas por estación y categoría vehicular. |
| **Peajes por tramo** | `187` | Asociaciones ordenadas respetando unicidad de cobro por sentido. |
| **Combustibles y perfiles** | `2` / `4` | Gasolina Corriente y ACPM (Diésel) + perfiles vehiculares (automóvil, camioneta, bus y camión de carga). |

---

<a id="requisitos-del-sistema"></a>
## 💻 Requisitos del sistema

- **Sistema operativo:** Windows 10 u 11 (64 bits).
- **Para ejecutar `PERA_App\PERA.exe` (paquete compilado):** no requiere instalar Python ni dependencias adicionales.
- **Para ejecutar desde código fuente en Python:** Python `3.15` (64 bits) y las dependencias declaradas en `Aplicativo_de_Python/requirements.txt`.
- **Para compilar el aplicativo en C++ (opcional, ya se incluye `.exe`):** compilador `g++` (MinGW-w64 / MSYS2 UCRT64) con soporte `-std=c++98` y librería `winhttp`.

---

<a id="instalacion-y-compilacion"></a>
## ⚙️ Instalación y compilación

### 1. Instalar dependencias de Python

Desde la raíz del repositorio (`PERA/`):

```powershell
pip install -r "Aplicativo_de_Python\requirements.txt"
```

O desde la carpeta `Aplicativo_de_Python/`:

```powershell
pip install -r requirements.txt
```

### 2. Compilar el aplicativo en C++98 (opcional)

Desde la raíz del repositorio (`PERA/`):

```powershell
g++ -g -std=c++98 -pedantic-errors -Wall -Wextra -static -static-libgcc -static-libstdc++ "Aplicativo_de_C++\DLDD-MAFF-JDLA.cpp" -o "Aplicativo_de_C++\DLDD-MAFF-JDLA.exe" -lwinhttp
```

### 3. Obtener o compilar el ejecutable portátil `PERA_App\PERA.exe` (opcional)

- **Descarga directa (sin compilar):** descarga **`PERA_App.zip`** desde la sección **Releases** de este repositorio y descomprímelo en la raíz del proyecto (`PERA/`). Quedará lista la carpeta `PERA_App/` con `PERA.exe` y sus librerías (`_internal/`).
- **Compilación manual:** si prefieres generarlo desde el código fuente, ejecuta [build_pera.bat](build_pera.bat) con `PyInstaller` instalado para construir `PERA_App/PERA.exe` en modo directorio sin consola.

---

<a id="guia-de-uso"></a>
## 🚀 Guía de uso

### Ejecutar el aplicativo gráfico (Python)

#### Opción 1 — Usando el ejecutable compilado `PERA_App\PERA.exe` *(recomendada para usuario final)*

1. Descarga **`PERA_App.zip`** desde la sección **Releases** de GitHub y descomprímelo en la raíz del proyecto (`PERA/`), o compílalo con [build_pera.bat](build_pera.bat).
2. Haz doble clic sobre **`PERA_App\PERA.exe`** (abre directamente en modo ventana sin consola y guarda su configuración en `PERA_App\pera_config.json`), o ejecútalo desde PowerShell:

```powershell
# Desde la raíz del proyecto (PERA/)
".\PERA_App\PERA.exe"

# Opciones directas de inicio sin pasar por la pantalla de selección:
".\PERA_App\PERA.exe" --modo persistente   # Cargar con datos
".\PERA_App\PERA.exe" --modo temporal      # Cargar sin datos
```

#### Opción 2 — Desde el código fuente (`.py`)

```powershell
# Desde la raíz del proyecto (PERA/)
python "Aplicativo_de_Python\DLDD-MAFF-JDLA.py"

# Opciones directas de inicio sin pasar por la pantalla de selección:
python "Aplicativo_de_Python\DLDD-MAFF-JDLA.py" --modo persistente   # Cargar con datos
python "Aplicativo_de_Python\DLDD-MAFF-JDLA.py" --modo temporal      # Cargar sin datos
```

### Ejecutar el aplicativo de consola (C++)

```powershell
# Desde la raíz del proyecto (PERA/)
".\Aplicativo_de_C++\DLDD-MAFF-JDLA.exe"
```

### Modos de inicio disponibles en ambas aplicaciones

| Opción de inicio | Comportamiento para el usuario |
| :--- | :--- |
| **1. Cargar con datos** | Carga tus cambios previos e historial de viajes. Toda modificación se guarda automáticamente y se mantiene actualizada entre ambas aplicaciones. |
| **2. Cargar sin datos** | Inicia limpio con las carreteras y datos base de Colombia (sin historial previo). Puedes explorar y probar cambios libremente, y elegir al final si deseas guardarlos mediante **Guardar datos**. |

---

<a id="funcionamiento-sin-conexion"></a>
## 📶 Funcionamiento sin conexión

- **Funciona 100 % sin internet:** carga de la red vial, cálculo de rutas, costos de combustible y peajes, administración de registros, Dashboard Estadístico, exportación de reportes y el **Mapa sin conexión** (visor vectorial).
- **Requiere internet únicamente para el mapa detallado:** la vista **Mapa: Con conexión** descarga las imágenes de fondo de OpenStreetMap; si no cuentas con internet, puedes alternar en cualquier momento al botón **Mapa: Sin conexión**.

---

<a id="verificacion-y-pruebas-automatizadas"></a>
## 🧪 Verificación y pruebas automatizadas

El proyecto incluye suites de autoverificación aisladas que operan sobre bases de datos temporales sin alterar `Persistencia/pera.db`:

```powershell
# Pruebas de interfaz gráfica, mapas, dashboard y exportación (Python)
python "Aplicativo_de_Python\DLDD-MAFF-JDLA.py" --test-etapa5

# Pruebas de núcleo cliente, paridad real C++98 vs Python y PoC aislada
python "Aplicativo_de_Python\DLDD-MAFF-JDLA.py" --test-fase4b

# Pruebas del servicio local y base de datos
python "Aplicativo_de_Python\DLDD-MAFF-JDLA.py" --test-fase4a

# Prueba de concepto gráfica aislada (levanta y limpia su propio entorno temporal)
python "Aplicativo_de_Python\DLDD-MAFF-JDLA.py" --poc-check

# Pruebas unitarias del núcleo C++98
".\Aplicativo_de_C++\DLDD-MAFF-JDLA.exe" --test-etapa2
```

---

<a id="fuentes-de-datos-y-creditos"></a>
## 📚 Fuentes de datos y créditos

- **Cartografía y trazados viales:** © OpenStreetMap contributors (licencia abierta **ODbL**), preprocesados con OSRM y simplificación geométrica Douglas–Peucker.
- **Referencias oficiales de Colombia:** DANE (DIVIPOLA), IGAC, ANI / INVÍAS / Concesiones viales 2026 y CREG / Ministerio de Minas y Energía.
- **Tecnologías de terceros:** Python (PSF), PySide6 (LGPLv3), Folium / Leaflet (MIT / BSD-2), Matplotlib (PSF), SQLite (Dominio Público) y C++98 (WinHTTP).

---

<a id="licencia"></a>
## 📄 Licencia

Este proyecto se distribuye bajo la **[Licencia MIT](LICENSE)** (`Copyright (c) 2026 DLDD-MAFF-JDLA`).

- **Permisos:** se autoriza de forma gratuita el uso, copia, modificación, fusión, publicación, distribución, sublicenciamiento y venta de copias del código fuente y documentación del software.
- **Condiciones:** el aviso de derechos de autor y el texto completo de la licencia deben conservarse en todas las copias o porciones sustanciales del software.
- **Limitación de responsabilidad:** el software se proporciona *«tal cual»*, sin garantías expresas ni implícitas de ningún tipo.
- **Nota sobre datos y librerías externas:** la licencia MIT cubre el código propio de **PERA**; la cartografía base de OpenStreetMap y las librerías de terceros conservan sus respectivas licencias indicadas en la sección anterior.

Consulta el texto completo en el archivo [LICENSE](LICENSE).
