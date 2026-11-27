# PLAN MAESTRO DE INGENIERÍA — PROYECTO PERA
**Programa Estadístico de Rutas de Automóviles (Colombia)**  
Universidad Popular del Cesar — Ingeniería de Sistemas (3.er Semestre — Estructura de Datos, Parcial 3)

> [!IMPORTANT]
> **Alcance de este documento:** Este documento constituye exclusivamente el **plan maestro de arquitectura, diseño e implementación por etapas**. No contiene implementación productiva ni crea archivos de código en el repositorio. Toda información real pendiente de verificación externa (coordenadas oficiales, inventario de peajes, tarifas vigentes, precios de combustible y rendimientos vehiculares) se clasifica explícitamente como `pendiente de validación` y se trazan sus fuentes oficiales y etapa de resolución.

---

# PARTE I. ANÁLISIS Y DEFINICIÓN DEL PROYECTO

## 1. Resumen ejecutivo

**PERA (Programa Estadístico de Rutas de Automóviles)** es un sistema académico-práctico orientado a modelar la red vial terrestre entre las capitales departamentales de Colombia (y Bogotá D.C.), permitiendo calcular rutas óptimas entre dos ciudades según tres criterios de optimización (**distancia**, **tiempo estimado** y **costo económico total: combustible + peajes**), administrar los datos del dominio mediante operaciones CRUD completas y generar estadísticas descriptivas sobre la red vial y los recorridos.

### Problema que resuelve
Estimar y comparar viajes terrestres intermunicipales en Colombia exige integrar variables heterogéneas que cambian según la ruta elegida: longitud vial real, tiempo estimado de desplazamiento, consumo de combustible dependiente del perfil vehicular y tarifas de peajes dependientes de la categoría vehicular y del corredor vial. Desde la asignatura *Estructura de Datos*, el problema requiere modelar dicha red vial real como una estructura de grafos ponderados con algoritmos propios de búsqueda de caminos mínimos, evitando tanto datos ficticios (grafos completos con distancias inventadas) como delegar el cálculo del camino óptimo a una API externa que vuelva decorativo el grafo académico.

### Programas a desarrollar
Se construirán **dos aplicaciones cliente funcionalmente equivalentes** que pueden ejecutarse simultáneamente en el mismo equipo compartiendo una única base de datos persistente a través de una API HTTP local, cada una contenida estrictamente en **un único archivo fuente** y bajo reglas absolutas de programación estructurada (sin `break`, `continue`, `switch`, operadores ternarios ni `return` prematuro en procedimientos):

1. **Programa A — C++98 (`Aplicativo en C++/DLDD-MAFF-JDLA.cpp`):** Aplicación cliente de consola en estándar estrictamente **C++98**, sin bibliotecas externas de terceros, con estructuras de datos y algoritmo de Dijkstra implementados manualmente, interfaz visual con `ConsoleRenderer`/`gotoxy`, resúmenes estadísticos por consola y **cliente HTTP nativo mediante WinHTTP** (API nativa de Windows) para comunicarse con el backend local. No accede directamente a SQLite ni mantiene una segunda persistencia local.
2. **Programa B — Python (`Aplicativo en Python/DLDD-MAFF-JDLA.py`):** Único archivo fuente con dos modos de ejecución lógicos: **(a) modo servidor (`--api`)**, que actúa como **backend HTTP local (`127.0.0.1`)** y único componente autorizado para administrar la base de datos SQLite compartida (consultas concurrentes y cola FIFO de escrituras); y **(b) modo cliente gráfico**, con interfaz gráfica, motor de grafos propio y Dijkstra, dashboard estadístico, mapa interactivo de Colombia y cliente HTTP que también consume la API local.

### Arquitectura general recomendada
Se recomienda una **arquitectura cliente-servidor local con núcleo académico propio en ambos lenguajes y persistencia centralizada**:
- **Núcleo de grafos:** Topología vial común (grafo dirigido con listas de adyacencia y vértices auxiliares de intersección troncal) proyectada en **tres grafos ponderados** ($G_d$ distancia, $G_t$ tiempo, $G_c$ costo económico) resueltos mediante **Dijkstra** de forma independiente en C++98 y en Python.
- **Persistencia compartida, modos individuales y sincronización visual:** Una única base de datos **SQLite** ubicada directamente en la raíz del proyecto (`Persistencia/pera.db`), administrada exclusivamente por el **backend Python** (`127.0.0.1`, modo `--api`), bajo el principio rector: **«La persistencia es compartida, pero las sesiones temporales en memoria son independientes»**. Al iniciar, cada aplicativo elige individualmente entre **Modo con datos (persistente)** —operando directamente sobre SQLite vía API con sincronización periódica mediante `revision_datos`, sin botón separado de guardar— o **Modo sin datos (temporal en memoria)** —precargando únicamente el dataset base de Colombia desde `datos_iniciales/*.csv` sin descargar registros persistentes, sin cargar historial ni registros propios del usuario, sin activar heartbeat/polling ni sincronizar cambios externos (permitiendo únicamente una consulta puntual de metadatos `GET /api/sincronizacion/estado` si el backend ya está activo para capturar `revision_base`, sujeto a `P-10`), manteniendo las modificaciones exclusivamente temporales en memoria y disponiendo de una opción exclusiva **Guardar datos** para transferir su paquete completo al backend persistente en una única transacción FIFO (`POST /api/datos/lote`), permaneciendo en modo temporal tras guardar—. Los archivos CSV de `datos_iniciales/` se utilizan tanto para la importación inicial de `Persistencia/pera.db` cuando todavía no existe una inicialización persistente como para la precarga base de solo lectura en modo temporal.
- **Cartografía e interfaz en Python (propuesta técnica pendiente de aprobación):** Datos abiertos de **OpenStreetMap (vía Geofabrik)** preprocesados con un motor de enrutamiento open source (**OSRM** o **openrouteservice**) para extraer distancias viales reales, tiempos base y geometrías simplificadas por tramo de arista, visualizadas en **Folium/Leaflet** embebido dentro de una **aplicación de escritorio nativa con PySide6 (`QWebEngineView`)** —con **Streamlit (web local)** como alternativa de respaldo documentada—. Esta selección de interfaz permanece **pendiente de revisión y aprobación del equipo** y se validará mediante una prueba de concepto al iniciar la Etapa 4 (después de aprobar C++98).

---

## 2. Interpretación de requisitos

Para evitar confundir mandatos académicos con preferencias modificables, los requisitos se clasifican en cinco categorías explícitas:

- **Obligatorio del enunciado (OBL):** Exigido directamente por el enunciado del Parcial 3 o por las reglas formales del curso.
- **Decisión acordada (DEC):** Restricciones y definiciones técnicas ya fijadas por el equipo (archivo único, C++98 estricto, prohibiciones sintácticas, persistencia compartida mediante backend Python + API HTTP local + SQLite única).
- **Preferencia inicial (PREF):** Orientaciones preliminares del equipo sujetas a validación arquitectónica (interfaz de escritorio vs web local, stack OSM + Folium + OSRM/GraphHopper).
- **Funcionalidad adicional / Bono (BONO):** Elementos de valor agregado (mapa interactivo, capacidades offline avanzadas, exportación de reportes).
- **Pendiente de validación (PEND):** Datos reales o parámetros externos que aún deben consolidarse desde fuentes oficiales.

### Matriz de requisitos

| ID | Descripción del requisito | Clasificación | Prioridad | Aplica a |
| :--- | :--- | :--- | :--- | :--- |
| REQ-01 | Modelar rutas terrestres entre las capitales departamentales de Colombia y Bogotá D.C. usando datos reales y trazables | OBL | Crítica | C++98 y Python |
| REQ-02 | Diseñar e implementar estructuras de datos basadas en grafos con tres criterios de optimización (distancia, tiempo, costo económico) | OBL | Crítica | C++98 y Python |
| REQ-03 | Calcular ruta óptima entre dos ciudades con desglose de distancia, tiempo estimado, costo de combustible, peajes y costo total | OBL | Crítica | C++98 y Python |
| REQ-04 | Operaciones CRUD completas: ingresar, consultar, modificar, desactivar (borrado lógico) y eliminar ciudades, rutas/tramos, peajes y tarifas | OBL | Crítica | C++98 y Python |
| REQ-05 | Presentar estadísticas descriptivas por consola (resúmenes numéricos y distribuciones básicas) | OBL | Alta | C++98 |
| REQ-06 | Presentar dashboard estadístico visual con indicadores, histogramas y diagramas de barras | OBL | Alta | Python |
| REQ-07 | Persistir información en `Persistencia/pera.db` y permitir que cada aplicativo elija independientemente al iniciar entre **Modo con datos (persistente)** o **Modo sin datos (temporal en memoria precargando el dataset base de Colombia desde CSV sin historial ni registros de usuario)** | OBL / DEC | Crítica | C++98 y Python |
| REQ-08 | Cumplimiento estricto de estándar del lenguaje C++98 sin bibliotecas de terceros ni características de C++11+, conservando APIs nativas de Windows (`<windows.h>`, `<conio.h>` para `gotoxy`/UTF-8/`CreateProcess`, y `<winhttp.h>` para cliente HTTP WinHTTP) | DEC | Crítica | C++98 |
| REQ-09 | Código fuente completo en un único archivo por programa (`DLDD-MAFF-JDLA.cpp` y `DLDD-MAFF-JDLA.py`) sin módulos de código auxiliares; el backend Python se ejecuta desde el mismo archivo mediante modo `--api` | DEC | Crítica | C++98 y Python |
| REQ-10 | Prohibición absoluta de `break`, `continue`, `switch` (C++), operadores ternarios (`?:` en C++), expresiones condicionales de una línea (`a if c else b` en Python) y `return` prematuro en funciones `void`/procedimientos | DEC | Crítica | C++98 y Python |
| REQ-11 | Persistencia compartida centralizada: única base de datos SQLite administrada exclusivamente por el backend Python vía API HTTP local (`127.0.0.1`), con consultas concurrentes, cola FIFO de escrituras, control de ciclo de vida/heartbeat y CSV iniciales como fuente de importación | DEC | Crítica | C++98 y Python |
| REQ-12 | Gestión de perfiles vehiculares diferenciados de las categorías tarifarias de peajes, con fórmula trazable de combustible | DEC | Alta | C++98 y Python |
| REQ-13 | Manejo explícito de capitales sin conexión terrestre y estados de disponibilidad vial (sin inventar conexiones) | DEC | Alta | C++98 y Python |
| REQ-14 | Mapa interactivo de Colombia con capitales, geometría real de la ruta calculada y peajes del recorrido | BONO / PREF | Alta (Python) | Python |
| REQ-15 | Interfaz gráfica de usuario (evaluación entre escritorio y web local) y exportación/importación CSV | PREF | Alta | Python |
| REQ-16 | Operación offline para consultas, CRUD, cálculo de rutas y estadísticas sobre datos locales | PREF | Media | C++98 y Python |
| REQ-17 | Entregables académicos completos: documento Word técnico, diagramas UML (casos de uso, secuencia, estados), identificación de estudiantes y video de ~10 min | OBL | Crítica | Proyecto general |
| REQ-18 | Consolidación verificada de coordenadas oficiales, inventario de peajes, tarifas vigentes, precios de combustible y rendimientos | PEND | Crítica (bloqueante parcial) | Datos iniciales |
| REQ-19 | Sincronización visual automática entre aplicativos en **modo persistente** mediante versión global (`revision_datos`) y polling periódico (`GET /api/sincronizacion/estado`), actualizando tablas, grafos, estadísticas y mapa sin reinicio, preservando formularios sin guardar y evitando refrescos falsos; las sesiones en **modo temporal** nunca sincronizan cambios externos | DEC | Alta | C++98 y Python |
| REQ-20 | Opción exclusiva **Guardar datos** en modo temporal para enviar el paquete completo en memoria al backend (`POST /api/datos/lote`) mediante cola FIFO y transacción única con resolución de identidad y conflictos, sin cambiar automáticamente al modo persistente | DEC | Alta | C++98 y Python |

> [!NOTE]
> **Estado técnico del entorno actual:** [.vscode/tasks.json](file:///c:/Users/ASUS/Desktop/Estructura%20de%20Datos/PERA/.vscode/tasks.json) se encuentra configurado en estándar C++98 estricto con enlace WinHTTP (`-g -std=c++98 -pedantic-errors -Wall -Wextra` y `-lwinhttp`) sobre `g++ 16.2.0` (MSYS2 UCRT64), y el intérprete Python instalado es `Python 3.15.0`. [DLDD-MAFF-JDLA.cpp](file:///c:/Users/ASUS/Desktop/Estructura%20de%20Datos/PERA/Aplicativo%20en%20C++/DLDD-MAFF-JDLA.cpp) conserva únicamente la plantilla base inicial (`315` bytes) sin implementación de Etapa 2. Una prueba preliminar verificó la compilación en C++98 de `<windows.h>`, `<conio.h>` y `gotoxy`, pero **no acredita** `<winhttp.h>` ni `-lwinhttp` dentro del repositorio; la acreditación reproducible de compilación con WinHTTP permanece como salvedad de la Etapa 0 para ejecutarse al inicio de la Etapa 2 conforme a la Sección 6 de [contrato_api_pera.md](file:///c:/Users/ASUS/Desktop/Estructura%20de%20Datos/PERA/contrato_api_pera.md). La preparación específica del entorno Python se difiere hasta después de terminar y aprobar completamente C++98.

---

## 3. Alcance funcional

El desarrollo se organiza en tres anillos concéntricos para asegurar una entrega completa, estable y defendible en el plazo académico:

### Anillo 1 — MVP (Producto Mínimo Viable — Obligatorio para aprobar el Parcial 3)
- **Dataset inicial interoperable (CSV):** Catálogo de las entidades territoriales/capitales con estado de conectividad, red vial troncal real (aristas entre capitales y nodos de intersección), peajes validados con tarifas por categoría, perfiles vehiculares y parámetros de combustible con fecha y fuente.
- **Núcleo de grafos y algoritmos (C++98 primero, luego Python):** Construcción del grafo dirigido multi-atributo sobre la red vial modelada (capitales e intersecciones troncales), proyección de 3 criterios de peso (distancia, tiempo, costo económico), algoritmo de Dijkstra propio, detección de nodos inalcanzables, aditividad exacta de peajes por sentido, manejo explícito de tarifas pendientes y recálculo ante modificaciones CRUD.
- **Aplicación C++98 completa (prioridad secuencial obligatoria):** Interfaz de consola Windows conservando `gotoxy`, `ConsoleRenderer`, `PaletaColores` y soporte UTF-8/ASCII, elección individual de arranque (**Modo con datos** vía API HTTP local sin botón separado de guardar, o **Modo sin datos** temporal en memoria precargando el dataset base de Colombia desde `datos_iniciales/*.csv` sin historial ni registros propios del usuario y con opción exclusiva **Guardar datos** mediante lote transaccional), CRUD completo, desactivación lógica y eliminación física controlada, cálculo de rutas con desglose completo, resúmenes estadísticos descriptivos por consola, cliente HTTP **WinHTTP**, lanzamiento del backend (`CreateProcess`), heartbeat y seguimiento de solicitudes. **Debe quedar terminada, probada y auditada antes de iniciar la interfaz Python.**
- **Backend Python y Aplicación cliente Python funcional:** Modo servidor (`--api`) en `DLDD-MAFF-JDLA.py` administrando exclusivamente la persistencia compartida `Persistencia/pera.db` (modo WAL, importación inicial desde `datos_iniciales/` cuando no existe inicialización previa, consultas concurrentes, cola FIFO de escrituras individuales y guardado masivo `POST /api/datos/lote` con resolución de identidad/conflictos, `revision_datos` atómico, retención temporal de 5 minutos, instancia única, ventana de gracia, heartbeat y apagado controlado); más modo cliente gráfico con elección individual de modo (persistente vs temporal en memoria), módulos CRUD, consultor de rutas óptimas con comparación de los 3 criterios, dashboard estadístico y mapa interactivo Folium/Leaflet.
- **Entregables académicos completos:** Documento Word, UML, TXT de identificación, `requirements.txt`, `README.md` y video de sustentación.

### Anillo 2 — Funcionalidades complementarias (Valor agregado planificado)
- Comparación lado a lado de las tres rutas óptimas (más corta, más rápida y más económica) simultáneamente en pantalla y en el mapa con capas diferenciadas por color.
- Historial persistente de consultas de viaje (alimentando estadísticas de rutas más consultadas y distribución histórica de costos).
- Exportación e importación de conjuntos de datos y reportes de viaje (CSV) en Python, más respaldo manual (copia de seguridad `.db`) de SQLite.
- Selección interactiva de origen y destino con filtros por departamento/conectividad y popups enriquecidos en el mapa (tarifa por categoría, concesión, fecha de vigencia).

### Anillo 3 — Funcionalidades avanzadas / Fuera de alcance inicial
- **Explícitamente fuera de alcance:** Tráfico en tiempo real, navegación GPS giro a giro, cálculo de rutas puerta a puerta por direcciones urbanas, sincronización en la nube entre C++ y Python, actualización automática por *web scraping* de tarifas ANI/INVÍAS, y empaquetado de mapas vectoriales offline completos de toda Colombia a nivel de calle.
- **Opcional solo si sobra tiempo tras congelar el MVP:** Servidor local de *tiles* offline (MBTiles) para zoom nacional limitado (niveles 5–8) y simulación de cierre temporal de vías desde el mapa.

---

## 4. Análisis de riesgos

| ID | Categoría | Riesgo identificado | Prob. | Impacto | Mitigación concreta |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R-01 | Datos reales | Dificultad para consolidar el 100 % de los peajes de Colombia con tarifas vigentes oficiales antes de iniciar programación | Alta | Alto | Diseñar el sistema orientado a datos (esquema con campo `estado_dato` y `fecha_vigencia`). Iniciar desarrollo con un subconjunto piloto verificado de corredores troncales (ej. red Caribe–Andina) e incorporar el dataset nacional completo en la Etapa 1/2 sin cambiar código. |
| R-02 | Técnico (C++98) | Inclusión accidental de sintaxis C++11+ o infracciones a `break`/`continue`/`switch`/ternarios/`return` en `void` | Alta | Crítico | Cambiar `.vscode/tasks.json` de `-std=c++17` a `-std=c++98 -pedantic-errors -Wall -Wextra` desde la Etapa 0 y ejecutar un protocolo obligatorio de auditoría sintáctica al cierre de cada etapa. |
| R-03 | Técnico (Archivo único) | Degradación de mantenibilidad y conflictos de Git al concentrar todo el código en un solo archivo `.cpp` y un solo `.py` | Alta | Alto | Definir regiones/secciones numeradas fijas dentro de cada archivo, contratos de clases/funciones acordados previamente y turnos o ramas por sección con integración frecuente. |
| R-04 | Técnico (Versión Python y wheels) | Incompatibilidad de paquetes externos (`PySide6`/QtWebEngine, `Matplotlib`, `Folium` o `Streamlit`) con la versión de Python instalada en el equipo (`Python 3.15.0`) por falta de *wheels* precompilados en Windows | Alta | Alto | Al iniciar la Etapa 4 (después de aprobar C++98), comprobar la compatibilidad real y disponibilidad de paquetes precompilados en Windows antes de fijar la versión de Python; utilizar un entorno virtual como medida de aislamiento y organización de dependencias, fijando versiones exactas en `requirements.txt`. |
| R-05 | Cartografía / Offline | Confundir mapa sin internet con datos locales: Folium requiere conexión para descargar *tiles* de OpenStreetMap | Media | Medio | Guardar las geometrías reales de aristas localmente (CSV/SQLite). Si no hay internet, los cálculos, estadísticas y CRUD operan al 100 %, y el mapa degrada graciosamente a un visor vectorial offline con Matplotlib (silueta/coordenadas y rutas) o a *tiles* cacheados. |
| R-06 | Modelado de grafos y peajes | Distorsión en Dijkstra por peajes duplicados en varias aristas o tarifas pendientes tratadas como `0 COP` | Media | Alto | Imponer invariante estructural: cada peaje se asocia a **una única arista dirigida por sentido de cobro** (garantizando aditividad exacta dentro de Dijkstra) y marcar explícitamente como `COSTO_INCOMPLETO` cualquier ruta con tarifas pendientes (con opción de excluirlas en $G_c$). |
| R-09 | Técnico (Consola UTF-8) | Visualización incorrecta de tildes/ñ o desalineación de columnas en consola Windows (`conhost.exe`) | Media | Medio | Configurar `SetConsoleOutputCP(65001)` y `SetConsoleCP(65001)` al inicio, usar `gotoxy` para posicionar columnas sin depender de `setw` en bytes UTF-8, y normalizar búsquedas por ID o sin tildes. |
| R-07 | Consistencia y concurrencia | Divergencia numérica entre C++98 y Python, condiciones de carrera en escrituras simultáneas o instancias duplicadas del backend | Media | Alto | Estandarizar fórmulas exactas y desempate de Dijkstra; centralizar escrituras en única cola FIFO con transacciones SQLite + restricciones `UNIQUE`, habilitar modo WAL para lecturas concurrentes y bloquear el puerto en `127.0.0.1` antes de inicializar SQLite. |
| R-08 | Académico | Dependencia excesiva de una API externa de rutas que impida demostrar el algoritmo de grafos propio en la sustentación | Baja | Crítico | Usar OSRM/GraphHopper **exclusivamente** en fase offline de construcción del dataset de aristas (tramo a tramo), nunca como reemplazo de Dijkstra en tiempo de consulta del usuario. La API local `127.0.0.1` gestiona únicamente persistencia CRUD y ciclo de vida, nunca reemplaza Dijkstra. |
| R-10 | Técnico (Comunicación HTTP y C++98) | Errores de serialización JSON en C++98 sin librerías externas, cierre inesperado de clientes o apagado prematuro del backend | Media | Alto | Definir contrato JSON plano y predecible en Etapa 0, implementar parser/serializador JSON ligero y probado en C++98, supervisar clientes con `state_cpp`/`state_py` + heartbeat y drenar la cola FIFO antes del apagado del backend. |

---

# PARTE II. ARQUITECTURA Y DISEÑO TÉCNICO

## 5. Arquitectura general

PERA adopta una **arquitectura cliente-servidor local en cuatro bloques**: (1) **Preparación de datos reales** (offline / pre-ejecución), (2) **Cliente C++98**, (3) **Cliente Gráfico Python**, y (4) **Backend Python HTTP local (`127.0.0.1`) con Base de Datos SQLite compartida**. Ambos aplicativos clientes conservan sus propios motores de grafos y algoritmos de Dijkstra implementados en sus respectivos lenguajes y pueden ejecutarse simultáneamente sobre los mismos datos persistentes.

```mermaid
flowchart TD
    subgraph Prep["1. Preparacion de Datos (Offline / Pre-ejecucion)"]
        OSM["OpenStreetMap / Geofabrik (Red vial Colombia)"]
        ROUT["Motor Enrutamiento (OSRM / ORS - tramo a tramo)"]
        OFIC["Fuentes Oficiales (DANE, IGAC, ANI, INVIAS, MinMinas)"]
        SEED["Dataset Inicial CSV (datos_iniciales/*.csv)"]
        OSM --> ROUT
        ROUT --> SEED
        OFIC --> SEED
    end

    subgraph CPP["2. Cliente C++98 (Aplicativo en C++/DLDD-MAFF-JDLA.cpp)"]
        CPP_UI["Interfaz Consola (ConsoleRenderer + gotoxy + Modo Persistente / Temporal)"]
        CPP_CORE["Motor Grafos + Dijkstra Manual + Estadisticas + Estructuras Locales"]
        CPP_HTTP["Cliente HTTP WinHTTP (Solo en Modo Persistente o al Guardar Lote)"]
        CPP_UI --> CPP_CORE
        CPP_CORE --> CPP_HTTP
    end

    subgraph PY_CLI["3. Cliente Grafico Python (DLDD-MAFF-JDLA.py - modo cliente)"]
        PY_UI["InterfazPERA (PySide6 / Respaldo Streamlit + Modo Persistente / Temporal)"]
        PY_CTRL["ControladorPERA (Modo Individual + Sincronizacion solo en Persistente)"]
        PY_CORE["GrafoVialPERA (Dijkstra Propio + Estructuras Locales)"]
        PY_DASH["MotorEstadistico + Matplotlib"]
        PY_MAP["GeneradorMapaFolium (Visualizacion Cartografica)"]
        PY_HTTP["ClienteHTTPPython (Solo en Modo Persistente o al Guardar Lote)"]
        PY_UI <--> PY_CTRL
        PY_CTRL --> PY_CORE
        PY_CTRL --> PY_DASH
        PY_CTRL --> PY_MAP
        PY_CTRL --> PY_HTTP
    end

    subgraph BACKEND["4. Backend Python Local (DLDD-MAFF-JDLA.py --api en 127.0.0.1 - Solo Persistencia)"]
        API["Servidor HTTP Local (127.0.0.1) + Instancia Unica"]
        LIFE["Gestor Ciclo de Vida (Gracia inicial, state_cpp, state_py, Heartbeat, SHUTTING_DOWN)"]
        SYNC["GestorSincronizacion (revision_datos atomico + /api/sincronizacion/estado)"]
        READ["Gestor Consultas GET Concurrentes (Lista blanca + SQLite WAL)"]
        FIFO["ColaEscriturasFIFO + Admision Atomica + GestorSolicitudes (5 min)"]
        WORKER["TrabajadorEscritura (TX unica: Registro o Lote + revision_datos -> COMMIT)"]
        REPO["RepositorioSQLite (Unico acceso autorizado a SQLite)"]
        API --> LIFE
        API --> SYNC
        API --> READ
        API --> FIFO
        FIFO --> WORKER
        WORKER -- "Prepara en TX y confirma cache tras COMMIT" --> SYNC
        READ --> REPO
        WORKER --> REPO
    end

    DB[("Base de Datos SQLite Compartida (Persistencia/pera.db - WAL)")]

    CPP_HTTP <--> |"HTTP Local 127.0.0.1 (JSON / Lote)"| API
    PY_HTTP <--> |"HTTP Local 127.0.0.1 (JSON / Lote)"| API
    REPO <--> DB
    SEED -. "Importacion inicial si BD aun no inicializada" .-> REPO
```

### Interacción entre componentes
1. **Principio rector — Persistencia compartida, sesiones temporales independientes:** Ningún aplicativo cliente accede directamente a SQLite. El backend administra **exclusivamente** la persistencia compartida (`Persistencia/pera.db`) y jamás aloja, gestiona ni sincroniza las estructuras temporales en memoria de los aplicativos.
2. **Modos de operación individuales por aplicativo:** Al iniciar, cada aplicativo elige independientemente entre **Modo con datos (persistente)** y **Modo sin datos (temporal en memoria)**. No existe un modo global. Las sesiones en modo persistente trabajan directamente contra SQLite vía API (sin botón independiente de guardar) y se sincronizan automáticamente mediante `revision_datos`; las sesiones en modo temporal operan únicamente en memoria, no sincronizan cambios externos y disponen de la opción exclusiva **Guardar datos** (`POST /api/datos/lote`) para integrar su paquete completo a SQLite sin abandonar el modo temporal.
3. **Inicialización inicial desde semilla CSV:** Cuando una aplicación opera en modo persistente y `Persistencia/pera.db` aún no ha sido inicializada, el backend ejecuta la importación inicial desde `datos_iniciales/*.csv` (marcando `semilla_importada = 1` en `metadatos_sistema`). Si ya existe información persistida, se conserva y utiliza directamente. Cualquier acción futura de reinicialización solicitada por el usuario permanece sujeta a `P-09`.
4. **Núcleo algorítmico propio en ambos lenguajes:** La API local resuelve exclusivamente persistencia, concurrencia, integridad y ciclo de vida. El grafo dirigido, los tres criterios de ponderación y el algoritmo de Dijkstra se ejecutan localmente dentro de `DLDD-MAFF-JDLA.cpp` y dentro de `DLDD-MAFF-JDLA.py` con los datos obtenidos desde la API.

---

## 6. Arquitectura de C++98

### Restricción de archivo único y organización interna
Toda la lógica C++ debe residir exclusivamente en `Aplicativo en C++/DLDD-MAFF-JDLA.cpp`. No se crearán archivos `.h`, `.hpp` ni otros `.cpp`. La modularidad se logra mediante **bloques lógicos claramente delimitados por separadores de comentarios**, con orden estricto de declaración y definición requerido por C++98.

#### Organización interna de secciones dentro de `DLDD-MAFF-JDLA.cpp`
1. **Sección 1 — Cabeceras estándar C++98, APIs de consola Windows y constantes globales:**
   - **Biblioteca estándar C++98:** `<iostream>`, `<fstream>`, `<sstream>`, `<string>`, `<vector>`, `<iomanip>`, `<cmath>`, `<cstdlib>`, `<cctype>`, `<limits>`, `<ctime>`.
   - **APIs nativas de Windows (`<windows.h>`, `<conio.h>` y `<winhttp.h>`):** Se **conservan e integran** explícitamente. Es importante distinguir entre el **estándar del lenguaje C++98** (sintaxis, semántica y biblioteca estándar sin características de C++11+ ni librerías externas de terceros) y las **APIs nativas del sistema operativo Windows** ya presentes en el entorno (`MinGW/MSYS2`):
     - `<windows.h>` y `<conio.h>`: gestión de consola (`gotoxy`, colores, UTF-8) y lanzamiento del proceso backend mediante `CreateProcess`.
     - `<winhttp.h>` (**WinHTTP**): cliente HTTP nativo de Windows para consumir la API local del backend Python en `127.0.0.1`. Su uso **no** incorpora bibliotecas externas de terceros ni abandona el estándar C++98; únicamente requiere enlazar `-lwinhttp` en la compilación de Windows.
   - **Integración de `gotoxy`:** La función existente `void gotoxy(SHORT x, SHORT y)` (basada en `SetConsoleCursorPosition`) y el esquema de consola preparado (`system("cls")`, `system("color F0")`, `getch()`) se mantienen y se encapsulan en la capa de interfaz de consola para dibujar marcos, encabezados, tablas alineadas por coordenadas y menús estructurados.
   - **Estrategia de codificación UTF-8 y Unicode (validada con prueba real en el entorno):**
     - Todos los archivos fuente (`DLDD-MAFF-JDLA.cpp`) y archivos de datos (`*.csv`) se guardan en **UTF-8 sin BOM**.
     - Al iniciar `main()`, se guarda la configuración previa con `GetConsoleOutputCP()` / `GetConsoleCP()`, se activa UTF-8 con `SetConsoleOutputCP(65001)` y `SetConsoleCP(65001)`, y se restaura la configuración original al finalizar el programa.
     - **Resultado de la prueba real en este equipo:** Compilando con `g++ -std=c++98 -pedantic-errors -Wall -Wextra` junto con `<windows.h>`, `<conio.h>` y `gotoxy`, la compilación finalizó con **0 errores y 0 advertencias**. La ejecución reveló que el entorno tenía `CP salida = 65001` pero `CP entrada = 850` (OEM 850), confirmando que configurar **ambas** páginas de código es indispensable. Tildes, `ñ`, signos `¡ ¿` y bordes Unicode (`┌─┐│└┘`) se renderizaron correctamente.
     - **Limitaciones documentadas en Windows:** (1) En `conhost.exe` clásico (`externalConsole: true`), el usuario debe usar una fuente TrueType Unicode (*Consolas*, *Cascadia Mono* o *Lucida Console*) y no *Raster Fonts*; (2) la entrada directa de caracteres multibyte por teclado vía `std::cin` puede comportarse de forma inconsistente en versiones antiguas de `conhost.exe`, por lo que las búsquedas priorizarán ID numérico y comparación tolerante a tildes/mayúsculas; (3) `std::setw` cuenta *bytes* y no glifos visuales en UTF-8 (`á`, `ñ` = 2 bytes; `─` = 3 bytes), problema que se resuelve posicionando cada columna con `gotoxy(x, y)`.
2. **Sección 2 — Utilidades de cadenas, entrada segura y validación:** Conversión manual C++98 (`std::stringstream` en lugar de `std::stoi`/`std::to_string`), recorte de espacios (`trim`), división por delimitador (`split`), lectura robusta de enteros/decimales sin ciclos infinitos en `std::cin` y manejo de tildes/ASCII limpio.
3. **Sección 3 — Entidades del dominio (`struct`):** `Ciudad`, `Peaje`, `TarifaPeaje`, `PerfilVehicular`, `PrecioCombustible`, `AristaVial`, `RegistroConsulta`, `ResultadoRuta`.
4. **Sección 4 — Estructuras de datos del grafo (implementación manual):**
   - `NodoArista` (nodo de lista enlazada de adyacencia con puntero `NodoArista* siguiente`).
   - `ListaAdyacencia` (encapsula inserción, búsqueda, desactivación, eliminación y liberación de memoria).
   - `ColaPrioridadMin` (montículo binario mínimo / *min-heap* manual para Dijkstra, evitando depender de `std::priority_queue` o justificando su implementación académica explícita).
   - `GrafoVial` (gestor de vértices, listas de adyacencia, indexación por ID, proyección de los 3 criterios de peso y destrucción segura).
5. **Sección 5 — Algoritmos de cálculo y optimización:**
   - Funciones de cálculo de peso por arista (`calcularPesoDistancia`, `calcularPesoTiempo`, `calcularPesoEconomico`).
   - Cálculo de combustible y peajes sin doble conteo.
   - `ejecutarDijkstra(...)` parametrizado por criterio (`CRITERIO_DISTANCIA`, `CRITERIO_TIEMPO`, `CRITERIO_COSTO`), perfil vehicular y categoría de peaje.
   - Reconstrucción de camino y verificación de conectividad (BFS/DFS auxiliar para estadísticas de componentes conexos).
6. **Sección 6 — Cliente HTTP WinHTTP, Serialización JSON y Gestión de Ciclo de Vida (`ClienteHttpWinHTTP`):**
   - **Sin acceso directo a SQLite ni persistencia CSV secundaria:** C++98 no abre archivos `.db` ni guarda copias locales paralelas en `datos_cpp/`; consume exclusivamente la API local `127.0.0.1` mediante **WinHTTP** (`WinHttpOpen`, `WinHttpConnect`, `WinHttpOpenRequest`, `WinHttpSendRequest`, `WinHttpReceiveResponse`, `WinHttpReadData`).
   - **Inicio automático del backend y manejo de `SHUTTING_DOWN`:** Al arrancar, verifica `/health`; si el backend responde `SHUTTING_DOWN` (o `503`), **no** lanza múltiples procesos en bucle ni asume que el servicio no existe, sino que espera con *backoff* acotado a que la instancia saliente libere el puerto local antes de lanzar `DLDD-MAFF-JDLA.py --api` mediante `CreateProcess`, verificar `/health == OK` y registrar `ACTIVO` vía `POST /api/aplicativos/iniciar`.
   - **Serializador y parser JSON ligero en C++98:** Implementado manualmente con biblioteca estándar C++98 para construir cuerpos JSON (`POST`/`PUT`/`DELETE`) y parsear respuestas de `GET /api/datos`, `/api/solicitudes/{id}` y `/health`.
   - **Seguimiento de escrituras (`202 Accepted`):** Al enviar una escritura, captura el `id_solicitud` devuelto y consulta periódicamente `GET /api/solicitudes/{id}` hasta obtener el resultado definitivo (`REGISTRO_EXITOSO`, `DUPLICADO`, `MODIFICACION_EXITOSA`, `ELIMINACION_EXITOSA`, `NO_ENCONTRADO`, `ELIMINACION_RESTRINGIDA` o `ERROR`). **No asume que `202 Accepted` implique datos modificados**; solo tras recibir un resultado definitivo exitoso actualiza inmediatamente sus estructuras, grafo y vistas (sin esperar el siguiente ciclo de polling).
   - **Heartbeat y cierre ordenado:** Envía señales periódicas `POST /api/aplicativos/heartbeat` para reportar actividad del aplicativo y notifica inmediatamente `INACTIVO` vía `POST /api/aplicativos/estado` al cerrar normalmente el programa.
   - **Sincronización visual periódica (`revision_datos`) y paginación completa consistente (solo en Modo con datos):** En **modo persistente**, conserva `ultima_revision_sincronizada` y consulta periódicamente `GET /api/sincronizacion/estado` mediante WinHTTP incluso mientras el usuario permanece inactivo en menús o esperando entrada por teclado. Se evaluará integrar esta comprobación dentro del mismo hilo nativo de Windows (`CreateThread`) previsto para el heartbeat manteniendo sus responsabilidades lógicas separadas. **Regla estricta de concurrencia:** el hilo auxiliar **nunca** escribe en la consola ni modifica el grafo en memoria; únicamente activa una bandera protegida (`CRITICAL_SECTION`) indicando que existen cambios pendientes, de modo que el hilo principal descargue el conjunto completo paginando `GET /api/datos` (primera página $\to$ lee `total` $\to$ solicita páginas restantes mediante `desplazamiento` $\to$ verifica que `revision_datos` no haya cambiado durante la descarga; si cambió, descarta la carga parcial/inconsistente y la repite), reconstruya el grafo solo con el conjunto completo y refresque tablas, vistas y estadísticas sin sobrescribir formularios en edición. Ante desconexión temporal del backend, conserva los datos en memoria, informa sincronización pendiente y reintenta al restablecerse la conexión.
   - **Operación en Modo sin datos (temporal en memoria) y Guardado masivo:** En **modo temporal**, C++98 carga el dataset base de Colombia desde los CSV de `datos_iniciales/` (sin cargar historial ni registros propios del usuario desde SQLite) y ejecuta todo CRUD de forma temporal solo en memoria (sin descargar registros persistentes, sin activar polling ni sincronizar cambios externos). Si el backend ya está activo al iniciar, puede realizar únicamente una **consulta puntual de metadatos** (`GET /api/sincronizacion/estado`) para capturar el entero `revision_base` (sin descargar registros ni registrarse como cliente persistente); si el backend está apagado, mantiene `revision_base = null` sin arrancarlo (sujeto a `P-10`). Habilita en el menú la opción exclusiva **Guardar datos** (inexistente en modo persistente): al ejecutarla, serializa su conjunto completo en memoria y lo envía a `POST /api/datos/lote` para transferir los cambios al backend persistente (lanzando el backend mediante `CreateProcess` si no estaba activo, esperando el resultado definitivo en `GET /api/solicitudes/{id}` y notificando `INACTIVO` al concluir el guardado). Tras un guardado exitoso o fallido, conserva intactas sus estructuras locales y **permanece en modo temporal** sin sincronizar cambios externos.
7. **Sección 7 — Motor estadístico descriptivo:** Conteos globales, conectividad, mínimo, máximo, media, desviación estándar, mediana (mediante ordenamiento manual como MergeSort o InsertionSort), top rutas consultadas y resumen de distribución de costos (combustible vs peajes), calculados sobre los **datos de la sesión activa** (en modo persistente sobre los datos obtenidos mediante la API; en modo temporal sobre las estructuras locales en memoria).
8. **Sección 8 — Capa de presentación en consola (`PaletaColores`, `ConsoleRenderer` y menús CRUD):**
   - **Separación estricta interfaz vs lógica:** Esta capa se encarga exclusivamente de presentar información, capturar entradas y gestionar la navegación. El motor de grafos, Dijkstra, CRUD, comunicación WinHTTP, cálculos de combustible/peajes y estadísticas permanecen completamente independientes de `ConsoleRenderer` y de las funciones de dibujo de consola. Todo permanece dentro del único archivo `DLDD-MAFF-JDLA.cpp` (sin `.h`, `.hpp` ni `.cpp` auxiliares).
   - **Sistema centralizado de colores (`PaletaColores`):** Gestionado mediante `SetConsoleTextAttribute` sobre el fondo claro ya preparado en la plantilla (`color F0`), definiendo una tabla cerrada de constantes `WORD` (formato `0xFT`: fondo + texto) de alto contraste pensada para legibilidad en pantalla y video de sustentación:
     - `COLOR_BASE` (`0xF0`): Fondo blanco brillante, texto negro — información general, texto de tablas y entrada de datos.
     - `COLOR_ENCABEZADO` (`0x1F`): Fondo azul oscuro, texto blanco brillante — barra superior PERA y títulos principales de pantalla.
     - `COLOR_MARCO_TITULO` (`0xF1`): Fondo blanco brillante, texto azul oscuro — marcos, separadores, subtítulos y encabezados de columnas.
     - `COLOR_MENU_CLAVE` (`0xF3`): Fondo blanco brillante, texto cian oscuro — numeración/teclas de opciones de menú (combinado con `COLOR_BASE` para la descripción).
     - `COLOR_DESTACADO` (`0x3F` para etiquetas / `0xF1` para cifras clave): Fondo cian oscuro con texto blanco brillante (etiquetas/badges de criterio óptimo) y azul oscuro sobre blanco (KPIs y totales).
     - `COLOR_EXITO` (`0xF2`): Fondo blanco brillante, texto verde oscuro — confirmaciones CRUD y operaciones exitosas.
     - `COLOR_ADVERTENCIA` (`0xE0`): Fondo amarillo claro, texto negro — advertencias, rutas `COSTO_INCOMPLETO`, tarifas `PENDIENTE_VALIDACION` y avisos de tamaño de consola.
     - `COLOR_ERROR` (`0xF4` para texto / `0x4F` para banner crítico): Fondo blanco brillante con texto rojo oscuro (errores de validación) o fondo rojo oscuro con texto blanco brillante (errores críticos de archivo/sistema).
     - `COLOR_PIE` (`0xF8`): Fondo blanco brillante, texto gris oscuro — pie de pantalla, atajos e indicaciones de navegación.
     - *Nota de verificación visual:* Dado que cada constante `0xFT` combina los 4 bits altos (color de fondo) y los 4 bits bajos (color de texto), todas las combinaciones deberán **verificarse visualmente en la consola real de Windows** durante la Etapa 3 para confirmar contraste efectivo y ajustar cualquier par si el esquema de color de la terminal lo requiere.
   - **Política obligatoria de doble restauración de color (dos mecanismos distintos):**
     1. *Restauración interna durante la ejecución (`restaurarColorBase()`):* Tras imprimir cualquier encabezado, etiqueta, panel o mensaje de éxito/advertencia/error, `ConsoleRenderer` restablece obligatoriamente el estilo visual base de PERA (`COLOR_BASE = 0xF0`, texto negro sobre fondo blanco brillante), evitando fugas de color hacia líneas, tablas o lecturas de teclado posteriores.
     2. *Restauración al finalizar el programa (`restaurarConsolaOriginal()`):* Al iniciar `main()`, `ConsoleRenderer` captura los atributos originales de la terminal del usuario mediante `GetConsoleScreenBufferInfo` (`wAttributes`) —además de las páginas de código previas— y los restaura al salir, dejando la consola en su estado original.
   - **Sistema de renderizado (`ConsoleRenderer`):** Clase lógica dentro de `DLDD-MAFF-JDLA.cpp` que centraliza y reutiliza funciones para dibujar encabezados, separadores, marcos, paneles, tablas alineadas mediante `gotoxy`, menús y mensajes diferenciados, evitando código visual repetido.
   - **Diseño consistente de pantallas:** Todas las vistas (consultas de rutas, ciudades, tramos viales, peajes, tarifas, perfiles vehiculares, combustible y estadísticas) siguen una estructura uniforme:
     1. *Encabezado:* Nombre PERA, descripción breve y estado contextual (módulo activo, **modo de sesión: `PERSISTENTE` o `TEMPORAL`** y cantidad de registros cargados).
     2. *Menús organizados:* Opciones claras y numeradas (la opción **Guardar datos** se muestra **exclusivamente** en modo temporal; en modo persistente no existe botón separado de guardar).
     3. *Área central:* Consultas, formularios, tablas alineadas y resultados.
     4. *Zona de retroalimentación:* Mensajes de éxito, advertencia o error con color diferenciado.
     5. *Pie de pantalla:* Indicaciones de navegación y acciones disponibles.
   - **Presentación de resultados de rutas:** Organizada en bloques/paneles claramente diferenciados sin saturar la pantalla, destacando: ciudad de origen y destino, criterio de optimización, secuencia de ciudades y tramos recorridos, distancia total, tiempo estimado, consumo y costo de combustible, cantidad y costo de peajes, y costo económico total (con estado `COMPLETO` / `COSTO_INCOMPLETO`).
   - **Adaptabilidad y compatibilidad:** Consulta las dimensiones actuales de la consola (`GetConsoleScreenBufferInfo`), define un tamaño mínimo recomendado de ventana (p. ej., 100 columnas × 30 filas) advirtiendo si la ventana es menor para evitar desbordamientos o textos cortados, e incluye un **modo ASCII de respaldo** (`+`, `-`, `|`) cuando los caracteres Unicode de caja no estén disponibles o presenten problemas.
   - **Control de flujo:** Todos los submenús (`menuPrincipal`, `menuCiudades`, `menuRutas`, `menuPeajes`, `menuVehiculosCombustible`, `menuCalculoViajes`, `menuEstadisticas`, `menuPersistencia`) se implementan estrictamente con `if / else if / else` y banderas `bool continuar` (cero `switch`, cero `break`, cero `continue`, cero ternarios, cero `return` prematuro en funciones `void`).
9. **Sección 9 — Función `main()`:** Inicialización de consola (`SetConsoleOutputCP(65001)`, `SetConsoleCP(65001)`, guardado de atributos originales), **selección individual del modo de operación** (**1. Modo con datos / persistente** o **2. Modo sin datos / temporal en memoria**):
   - Si elige **modo persistente**: conecta/lanza el backend local, registra `ACTIVO`, activa heartbeat y polling periódico y descarga el conjunto completo paginado vía `GET /api/datos`.
   - Si elige **modo temporal**: carga el dataset base de Colombia desde `datos_iniciales/*.csv` sin cargar historial ni registros de usuario desde SQLite, manteniendo las modificaciones de la sesión en memoria y sin activar heartbeat, polling ni sincronización externa; si el backend ya está activo, realiza únicamente una consulta puntual de metadatos (`GET /api/sincronizacion/estado`) para capturar `revision_base` (si está apagado, bajo la Opción 2A de `P-10` no inicia el backend todavía; solo lo inicia si el usuario ejecuta **Guardar datos** para transferir los cambios al backend persistente).
   - Ejecuta el menú principal, notifica `INACTIVO` al salir si estuvo conectado en modo persistente y restaura la consola original.

### Gestión de memoria y compilación en C++98
- Cada `NodoArista` asignado dinámicamente con `new` es liberado en el destructor `~GrafoVial()` (regla de tres en C++98: destructor explícito y prevención de copias accidentales declarando constructor de copia y operador de asignación como `private`).
- Se liberan sistemáticamente todos los manejadores WinHTTP (`WinHttpCloseHandle`) y de proceso (`CloseHandle`) al finalizar cada operación y al cerrar el programa.
- Se prohíben fugas de memoria al vaciar y reconstruir el grafo tras actualizaciones desde la API.
- **Compilación obligatoria en Windows (enlazando WinHTTP):**
  `g++ -std=c++98 -pedantic-errors -Wall -Wextra -g DLDD-MAFF-JDLA.cpp -o DLDD-MAFF-JDLA.exe -lwinhttp`

### Estructura de carpetas y archivos para C++98
```text
Aplicativo en C++/
├── DLDD-MAFF-JDLA.cpp          # ÚNICO archivo de código fuente C++98 (cliente consola + grafo + WinHTTP)
└── DLDD-MAFF-JDLA.exe          # Binario compilado (enlazado con -lwinhttp)
```
*(C++98 no crea ni administra archivos de persistencia propios; los datos residen en la base SQLite compartida administrada por el backend Python).*

---

## 7. Arquitectura de Python

### Restricción de archivo único, dos modos de ejecución y separación lógica
Todo el código fuente Python debe permanecer **exclusivamente** en `Aplicativo en Python/DLDD-MAFF-JDLA.py`. **No se deben crear módulos, paquetes, controladores, archivos de interfaz ni archivos auxiliares `.py`.** Para cumplir simultáneamente esta restricción y la arquitectura cliente-servidor local, el único archivo `DLDD-MAFF-JDLA.py` implementa **dos modos de ejecución independientes** seleccionados mediante argumentos de línea de comandos:

1. **Modo Servidor Backend (`python DLDD-MAFF-JDLA.py --api`):**
   - Proceso independiente que escucha exclusivamente en `127.0.0.1` y utiliza únicamente la **biblioteca estándar de Python** (`http.server` / `ThreadingHTTPServer`, `sqlite3`, `queue`, `threading`, `json`, `urllib.parse`, `csv`, `time`, `datetime`, `socket`, `sys`).
   - Contiene las clases lógicas del servicio (todas dentro del único archivo `DLDD-MAFF-JDLA.py`): `RepositorioSQLite` (único componente autorizado para acceder directamente a `Persistencia/pera.db`), `ColaEscriturasFIFO`, `TrabajadorEscritura`, `GestorSolicitudes`, `GestorSincronizacion` (dueño único del contador `revision_datos`), `GestorCicloVidaBackend` (`state_cpp`, `state_py`, heartbeat, `SHUTTING_DOWN`) y `ServidorApiPERA`.
   - Detecta al arrancar si ya existe una instancia activa (intentando enlazar el puerto local antes de abrir SQLite); si ya existe, termina silenciosamente sin levantar otro servidor.

2. **Modo Cliente Gráfico (`python DLDD-MAFF-JDLA.py`, ejecución por defecto):**
   - Al iniciar, permite al usuario elegir individualmente su **modo de operación**:
     - **Modo con datos (persistente):** Lanza el backend como proceso hijo independiente si `/health` no responde, espera su disponibilidad, se registra como `ACTIVO` (`state_py`), descarga el conjunto completo paginado vía `GET /api/datos`, ejecuta todo CRUD directamente contra la API (sin botón independiente de guardar) y activa el polling periódico de `revision_datos`.
     - **Modo sin datos (temporal en memoria):** Carga el dataset base de Colombia desde `datos_iniciales/*.csv` sin descargar registros persistentes ni cargar historial o registros propios del usuario desde SQLite, sin modificar SQLite y sin activar polling ni sincronización externa; si el backend ya está activo al iniciar, puede realizar únicamente una **consulta puntual de metadatos** (`GET /api/sincronizacion/estado`) para capturar `revision_base` sin registrarse como persistente (si el backend está apagado, `revision_base = null`, sujeto a `P-10`). Realiza todo CRUD de forma temporal exclusivamente en memoria y habilita el botón exclusivo **Guardar datos** (`POST /api/datos/lote`) para transferir los cambios al backend persistente. Tras guardar, conserva sus estructuras locales y **permanece en modo temporal** sin incorporar cambios externos.
   - **La interfaz gráfica Python tampoco accede directamente a SQLite:** toda consulta, escritura individual o guardado masivo pasa por `ClienteHTTPPython` (usando `urllib.request` de la biblioteca estándar) contra la API local `127.0.0.1`.
   - Mantiene la separación lógica estricta de responsabilidades dentro del mismo archivo:
     - `ClienteHTTPPython`: gestiona peticiones `GET`/`POST`/`PUT`/`DELETE` y `POST /api/datos/lote`, **descarga paginada completa** (`limite`/`desplazamiento` usando `total` y validando estabilidad de `revision_datos`), seguimiento de solicitudes (`202 Accepted` $\to$ `/api/solicitudes/{id}`), heartbeat periódico y consulta de versión global `GET /api/sincronizacion/estado` (activos únicamente en modo persistente).
     - `GrafoVialPERA`: construye la red vial con los datos locales en memoria (provenientes de la API en modo persistente o creados localmente en modo temporal) y ejecuta el algoritmo de Dijkstra propio.
     - `MotorEstadistico`: calcula las métricas descriptivas y series para gráficos sobre los datos de la sesión activa.
     - `GeneradorMapaFolium`: construye la visualización cartográfica únicamente a partir de los resultados entregados por el controlador (no calcula rutas).
     - `ControladorPERA`: administra el **modo individual de sesión (`PERSISTENTE` | `TEMPORAL`)**, coordina `ClienteHTTPPython`, `GrafoVialPERA`, `MotorEstadistico`, `GeneradorMapaFolium` e `InterfazPERA`, conserva `ultima_revision_sincronizada` (en modo persistente), orquesta el guardado masivo en modo temporal (preservando el estado local ante error o éxito) y garantiza que nunca se apliquen cargas parciales o inconsistentes.
     - `InterfazPERA`: presenta los datos, muestra el selector de modo al inicio, habilita **Guardar datos** únicamente en modo temporal y oculta dicho botón en modo persistente; en modo persistente dispara el polling no bloqueante (`QTimer` si se aprueba `PySide6`) refrescando tablas, dashboard y mapa y **preservando formularios que contengan datos sin guardar**.

Ningún componente del núcleo de negocio ni del backend (`RepositorioSQLite`, `ServidorApiPERA`, `ClienteHTTPPython`, `GrafoVialPERA`, `MotorEstadistico`, `GeneradorMapaFolium` ni `ControladorPERA`) debe depender de `PySide6`. Además, las importaciones de la interfaz gráfica (`PySide6`, `matplotlib`, `folium`) se cargan únicamente en modo cliente para que el modo `--api` arranque de forma rápida, ligera y sin dependencias gráficas.

#### Organización interna de secciones dentro de `DLDD-MAFF-JDLA.py`
1. **Sección 1 — Importaciones estándar, configuración global y carga diferida de dependencias UI:**
   - Biblioteca estándar (común a ambos modos): `sqlite3`, `http.server`, `socketserver`, `socket`, `queue`, `threading`, `urllib.request`, `urllib.parse`, `subprocess`, `csv`, `os`, `sys`, `math`, `json`, `time`, `datetime`, `shutil`, `pathlib`, `tempfile`, `uuid`, `heapq`.
   - Dependencias externas del modo cliente gráfico *(sujetas a validación empírica en Etapa 4)*: `PySide6` *(arquitectura candidata principal; `CustomTkinter` descartada; `Streamlit` como respaldo)*, `folium` y `matplotlib`. Se prescinde de `pandas` y de frameworks web JavaScript externos.
2. **Sección 2 — Constantes, contratos de API, validadores y utilidades:** Códigos de resultado (`REGISTRO_EXITOSO`, `DUPLICADO`, etc.), estados de solicitud, validadores de coordenadas de Colombia, fechas ISO, unidades de combustible y utilidades CSV.
3. **Sección 3 — Capa de Persistencia Exclusiva del Backend (`RepositorioSQLite`):** Resolución dinámica de `Persistencia/pera.db` a partir de la raíz del proyecto, creación automática de `Persistencia/`, creación del esquema DDL con `PRAGMA journal_mode = WAL` y `PRAGMA foreign_keys = ON`, consultas parametrizadas con filtros, transacciones de escritura individual y por lote (`procesar_lote_datos`), resolución de identidad y conflictos, importación inicial desde `datos_iniciales/*.csv` cuando la BD aún no ha sido inicializada y respaldos en `Persistencia/backups/`.
4. **Sección 4 — Servicio Backend HTTP (`GestorSolicitudes`, `ColaEscriturasFIFO`, `TrabajadorEscritura`, `GestorSincronizacion`, `GestorCicloVidaBackend` y `ServidorApiPERA`):** Instancia única en `127.0.0.1`, endpoints `/health`, `/api/aplicativos/*`, `/api/sincronizacion/estado`, `/api/datos`, `/api/datos/lote`, `/api/solicitudes/{id}` y `/api/cola/estado`, consultas `GET` concurrentes, trabajador único FIFO, retención de 5 minutos de solicitudes terminadas y apagado controlado `SHUTTING_DOWN`.
5. **Sección 5 — Cliente HTTP Local (`ClienteHTTPPython`):** Lanzamiento del subproceso `--api`, espera de `/health` (con *backoff* ante `SHUTTING_DOWN`), registro `ACTIVO`/`INACTIVO`, hilo/temporizador de heartbeat, polling periódico de `revision_datos` (solo en modo persistente), consultas `GET` paginadas, seguimiento de escrituras `202 Accepted` y envío de guardado masivo (`POST /api/datos/lote`) en modo temporal.
6. **Sección 6 — Dominio, Grafos, Estadísticas y Cartografía (`GrafoVialPERA`, `MotorEstadistico` y `GeneradorMapaFolium`):** Motor de grafos y Dijkstra equivalente a C++98, métricas/figuras Matplotlib y generación de mapas Folium/Leaflet + modo vectorial offline.
7. **Sección 7 — Coordinación y Presentación (`ControladorPERA` e `InterfazPERA`):** Gestión del modo individual de sesión (`PERSISTENTE` / `TEMPORAL`), orquestación de casos de uso y ventana principal de escritorio (espacio integrado `QSplitter`, Dashboard Matplotlib, módulos CRUD, opción exclusiva **Guardar datos** en modo temporal y utilidades de exportación).
8. **Sección 8 — Punto de entrada (`main`):** Inspecciona `sys.argv`: si recibe `--api`, inicia exclusivamente `ServidorApiPERA`; en caso contrario, inicia el cliente gráfico `InterfazPERA` solicitando al usuario su modo de operación.

### Estructura definitiva de carpetas y archivos del proyecto
```text
PERA/
├── Persistencia/
│   ├── pera.db                         # ÚNICA base de datos SQLite compartida (acceso exclusivo del backend; WAL genera pera.db-wal y pera.db-shm junto a ella)
│   └── backups/                        # Copias de seguridad manuales de SQLite
│
├── datos_iniciales/                    # Fuente CSV interoperable para importación inicial del backend
│   ├── ciudades.csv
│   ├── tramos_viales.csv
│   ├── geometrias_tramos.csv           # Polilíneas simplificadas (usada para visualización en Python)
│   ├── peajes.csv
│   ├── tarifas_peaje.csv
│   ├── tramo_peajes.csv
│   ├── perfiles_vehiculares.csv
│   └── combustibles.csv
│
├── Aplicativo en C++/
│   ├── DLDD-MAFF-JDLA.cpp              # ÚNICO archivo fuente C++98 (cliente consola + grafo + WinHTTP)
│   └── DLDD-MAFF-JDLA.exe              # Binario compilado (-lwinhttp)
│
└── Aplicativo en Python/
    ├── DLDD-MAFF-JDLA.py               # ÚNICO archivo fuente Python (modo cliente gráfico + modo --api)
    ├── requirements.txt                # Dependencias exactas fijadas
    └── README.md                       # Instrucciones de instalación, ejecución y atribución ODbL
```

### Reglas de ubicación y acceso a `Persistencia/`
- `Persistencia/` se ubica **directamente en la raíz del proyecto PERA**, al mismo nivel que `datos_iniciales/` y las carpetas de ambos aplicativos.
- El único archivo de base de datos será `Persistencia/pera.db` y las copias de seguridad manuales se guardarán en `Persistencia/backups/`.
- Los archivos auxiliares que SQLite genera al operar en modo WAL (`pera.db-wal` y `pera.db-shm`) permanecen junto al archivo principal dentro de `Persistencia/`.
- El backend Python es el **único componente autorizado** para crear, abrir, consultar, modificar, cerrar y respaldar `Persistencia/pera.db`; ni C++98 ni la interfaz gráfica Python acceden directamente al archivo SQLite.
- **Resolución dinámica de ruta (independiente de `cwd`):** `RepositorioSQLite.resolver_ruta_bd()` calcula la raíz del proyecto dinámicamente a partir de la ubicación del archivo `DLDD-MAFF-JDLA.py` (`Path(__file__).resolve().parent.parent / "Persistencia" / "pera.db"`), nunca dependiendo del directorio de trabajo actual (`cwd`) ni de rutas absolutas propias de un equipo, garantizando que el backend encuentre siempre la misma base de datos sin importar desde qué carpeta lo lance C++98 o Python.
- El backend verifica la existencia de `Persistencia/` (y `Persistencia/backups/` al respaldar) y la crea automáticamente si no existe antes de inicializar SQLite.

> [!NOTE]
> Ningún archivo dentro de `datos_iniciales/` o `Persistencia/` contiene código ejecutable. Se cumple rigurosamente la restricción de un único archivo fuente por lenguaje.

---

## 8. Arquitectura de persistencia compartida y API HTTP local

### Justificación de la arquitectura centralizada frente a persistencias independientes
Se reemplaza el enfoque inicial de persistencias independientes por una **arquitectura centralizada de persistencia compartida** compuesta por una única base de datos **SQLite** (`Persistencia/pera.db`) administrada exclusivamente por el **backend Python** y expuesta mediante una **API HTTP local en `127.0.0.1`**.

| Dimensión | Enfoque descartado (persistencias independientes) | Enfoque adoptado (SQLite única + Backend Python + API `127.0.0.1`) | Beneficio técnico y académico |
| :--- | :--- | :--- | :--- |
| **Fuente única de verdad** | Cambios en C++ no se reflejaban en Python y viceversa | Ambos aplicativos leen y escriben sobre la misma base de datos SQLite | Permite ejecutar C++98 y Python simultáneamente trabajando sobre datos vivos compartidos. |
| **Cumplimiento de C++98** | C++ requería parser/escritor CSV manual y validaciones duplicadas | C++98 usa **WinHTTP** (API nativa de Windows, sin librerías de terceros ni SQLite en C++) | Respeta estrictamente C++98 y evita enlazar `sqlite3` en C++. |
| **Integridad referencial y unicidad** | Duplicada en código C++ y en SQLite | Centralizada una sola vez en el backend + restricciones `FOREIGN KEY`, `UNIQUE` y transacciones SQLite | Elimina divergencias de reglas de validación y previene duplicados ante solicitudes simultáneas. |
| **Concurrencia** | No soportaba acceso simultáneo coordinado | Consultas `GET` concurrentes (modo WAL) + única cola FIFO de escrituras | Demuestra diseño riguroso de concurrencia y control de transacciones sin corromper SQLite. |
| **Semilla CSV inicial** | Se copiaba a dos almacenes separados | Si `Persistencia/pera.db` aún no ha sido inicializada, el backend importa `datos_iniciales/*.csv`; si ya existen datos persistidos, los conserva y utiliza directamente | Conserva la interoperabilidad del dataset real en CSV sin confundirlo con el modo temporal en memoria. |

### Modelo de interoperabilidad y modos de operación individuales

El diseño completo de PERA se rige por un principio arquitectónico único:

> [!IMPORTANT]
> **«La persistencia es compartida, pero las sesiones temporales en memoria son independientes.»**  
> No existe un modo global que obligue a ambos aplicativos a operar igual. Cada aplicativo (C++98 y Python) elige individualmente su modo al iniciar. El backend administra **exclusivamente** la persistencia compartida (`Persistencia/pera.db`) y jamás aloja, gestiona ni sincroniza las estructuras temporales en memoria de las aplicaciones.

#### 1. Modo con datos (Persistente)
- Toda operación CRUD se envía a la API del backend y se refleja directamente en `Persistencia/pera.db`.
- Al iniciar, si ya existe información persistida en SQLite, la consulta y construye sus estructuras locales; si la base de datos aún no ha sido inicializada, el backend ejecuta la importación inicial desde `datos_iniciales/*.csv`.
- **No existe botón independiente de «Guardar datos»**, pues cada operación CRUD se persiste directamente mediante la cola FIFO.
- Mantiene activo el *heartbeat* y la **sincronización periódica mediante `revision_datos`**.

#### 2. Modo sin datos (Temporal en memoria)
- Carga el **dataset base de Colombia** desde `datos_iniciales/*.csv` sin cargar historial ni registros propios del usuario desde SQLite; toda operación CRUD y modificación durante la sesión ocurre de forma temporal exclusivamente en la memoria del proceso.
- **Distinción entre metadatos y registros:** En modo temporal queda prohibido descargar registros persistentes (`GET /api/datos`), cargar información de SQLite en memoria, activar polling periódico o sincronizar cambios externos. Únicamente si el backend ya está disponible al iniciar la sesión temporal, el cliente puede realizar una **consulta puntual de metadatos** (`GET /api/sincronizacion/estado`) para obtener el entero `revision_base` sin registrarse como cliente persistente y sin arrancar el backend si estaba apagado (sujeto a `P-10`).
- Si se cierra sin guardar, la información temporal se descarta sin afectar `Persistencia/pera.db`.
- Dispone de la opción exclusiva **«Guardar datos»** (inexistente en modo persistente):
  1. Serializa el conjunto completo de datos que mantiene en memoria.
  2. Lo envía al backend como una única solicitud lógica de guardado masivo (`POST /api/datos/lote`); si el backend no estaba ejecutándose, lo inicia temporalmente, espera `/health`, envía el lote, consulta su resultado definitivo en `GET /api/solicitudes/{id}` y notifica `INACTIVO` al terminar la operación si no hay sesión persistente.
  3. El backend valida entidades, identidades y relaciones, procesa el paquete por la cola FIFO y —siempre que sea viable con el volumen de PERA— lo confirma dentro de **una única transacción SQLite** (incrementando `revision_datos` una sola vez si hubo cambios reales).
  4. Ante cualquier error de validación/integridad o conflicto bloqueante, ejecuta `ROLLBACK` completo y la aplicación **conserva intactas sus estructuras en memoria** para corregir y reintentar.
  5. Si el guardado es exitoso, la aplicación conserva sus datos locales y **continúa trabajando en modo temporal** (**guardar datos jamás cambia automáticamente la aplicación a modo persistente** ni activa sincronización contra SQLite).

#### 3. Matriz de interoperabilidad: ejecución simultánea (4 escenarios) y ejecución individual (2 casos)

| Escenario / Caso | Estado de aplicativos | Comportamiento de persistencia y sincronización |
| :--- | :--- | :--- |
| **Escenario A (Simultáneo)** | **Python temporal + C++ persistente** | Python trabaja solo en memoria (invisible para C++). Al pulsar **Guardar datos** en Python, el backend confirma el lote en SQLite e incrementa `revision_datos`. C++ detecta la nueva revisión mediante su polling periódico y actualiza sus estructuras, vistas y grafos. Python sigue en modo temporal y **no** incorpora cambios posteriores que realice C++. |
| **Escenario B (Simultáneo)** | **C++ temporal + Python persistente** | Inverso exacto al Escenario A: los cambios temporales de C++ no son visibles para Python hasta que C++ ejecuta **Guardar datos**; tras el `COMMIT` e incremento de `revision_datos`, Python detecta el cambio y actualiza sus tablas, grafo, dashboard y mapa. C++ permanece en modo temporal. |
| **Escenario C (Simultáneo)** | **Ambos en modo temporal** | Cada proceso mantiene sus propias estructuras independientes en memoria. Si Python (o C++) ejecuta **Guardar datos**, sus datos pasan a `Persistencia/pera.db`, pero el otro aplicativo temporal **no** los incorpora automáticamente. **Guardar en SQLite no equivale a sincronizar sesiones temporales.** |
| **Escenario D (Simultáneo)** | **Ambos en modo persistente** | Ambos trabajan sobre `Persistencia/pera.db` vía API. Cada escritura CRUD confirmada actualiza `revision_datos`, y el otro aplicativo detecta el cambio bidireccionalmente mediante polling periódico y descarga paginada consistente. |
| **Caso Individual A** | **Una sola app en modo temporal** | Carga el dataset base de Colombia desde los CSV sin cargar historial ni registros de usuario y sin depender del otro aplicativo. Al usar **Guardar datos**, envía el lote al backend (levantándolo temporalmente si estaba apagado), transfiere los cambios a SQLite, permanece en modo temporal y **no** sincroniza automáticamente contra SQLite tras guardar. |
| **Caso Individual B** | **Una sola app en modo persistente** | Trabaja completamente contra SQLite vía backend sin requerir que el otro aplicativo esté abierto; todo CRUD persiste directamente sin botón separado de guardar, y el mecanismo de `revision_datos` sigue operativo con normalidad. |

### Identidad de entidades, colisiones de identificadores y conflictos durante el guardado masivo

El guardado masivo **nunca reemplaza indiscriminadamente toda la base de datos**: integra registros nuevos, modificaciones legítimas y registros idénticos respetando las relaciones entre las 8 colecciones de la Sección 11.

1. **Identidad acotada por tabla y clave lógica de negocio:**
   - La identidad se evalúa dentro de cada tabla de forma independiente (dos entidades de tipos distintos pueden compartir el mismo número de ID sin conflicto).
   - No basta comparar atributos sueltos ni confiar ciegamente en la PK numérica para saber si dos registros representan la misma entidad lógica. Cada una de las 8 tablas combina su PK numérica con una **clave lógica de negocio estable** basada en el esquema de la Sección 11:
     - `ciudades`: `(nombre normalizado, departamento normalizado)` (o código oficial DIVIPOLA cuando se use como `id_ciudad`).
     - `tramos_viales`: `(id_origen_resuelto, id_destino_resuelto, nombre_corredor normalizado)` (coherente con su restricción `UNIQUE`).
     - `peajes`: `(nombre normalizado, departamento normalizado)`.
     - `tarifas_peaje`: `(id_peaje_resuelto, categoria)` (coherente con `UNIQUE(id_peaje, categoria)`).
     - `tramo_peajes`: clave compuesta `(id_tramo_resuelto, id_peaje_resuelto)`.
     - `combustibles`: `(nombre normalizado)`.
     - `perfiles_vehiculares`: `(nombre normalizado)`.
     - `historial_consultas`: registros históricos inmutables (*append-only*) que siempre se insertan con nuevo ID sin sobrescribir consultas previas.
2. **Prevención de colisiones de IDs generados en sesiones temporales:**
   - Para evitar que una sesión temporal (que opera en memoria sobre el dataset base CSV sin descargar registros propios del usuario desde SQLite) genere IDs consecutivos que colisionen artificialmente con registros existentes en SQLite, se propone como estrategia candidata asignar en memoria **IDs temporales negativos (`-1, -2, -3...`)** a los registros nuevos creados sin código oficial explícito. Al procesar `POST /api/datos/lote` en orden topológico (`combustibles` $\to$ `perfiles_vehiculares` $\to$ `ciudades` $\to$ `tramos_viales` $\to$ `peajes` $\to$ `tarifas_peaje` $\to$ `tramo_peajes` $\to$ `historial_consultas`), el backend asigna nuevos IDs positivos libres y **remapea automáticamente todas las claves foráneas internas del lote** antes de insertar. *(La confirmación definitiva de esta estrategia frente a exigir siempre IDs manuales o UUIDs queda registrada como decisión pendiente `P-10` en la Sección 32).*
3. **Clasificación de cada registro durante `POST /api/datos/lote`:**
   - **Insertado:** No existe ni por clave lógica ni por PK en la tabla $\to$ `INSERT`.
   - **Idéntico:** Coincide la misma entidad lógica y todos sus atributos son idénticos al registro en SQLite $\to$ no se duplica ni se ejecuta `UPDATE` innecesario (tampoco incrementa `revision_datos` si todo el lote resultó idéntico).
   - **Actualizado:** Coincide la misma entidad lógica y existen cambios legítimos sin conflicto concurrente $\to$ `UPDATE`.
   - **Conflicto de identidad (`CONFLICTO_IDENTIDAD`):** El ID numérico positivo coincide con un registro persistido de la misma tabla que representa una **entidad lógica diferente** (p. ej. mismo `id_ciudad`, distinta ciudad/departamento) $\to$ **jamás se sobrescribe silenciosamente**; se reporta explícitamente como conflicto.
   - **Conflicto concurrente (`CONFLICTO_CONCURRENTE` y `CONFLICTO_ELIMINACION_CONCURRENTE`) — Evaluación de alternativas para sesiones temporales:** Dado que una sesión temporal inicia sin descargar registros de SQLite, deben resolverse tanto las **modificaciones concurrentes** como las **eliminaciones físicas concurrentes** sobre una misma entidad lógica (p. ej. ruta A–B):
     - **Alternativa A *(Recomendada — pendiente de aprobación en `P-10`)*: Consulta puntual de `revision_base` (si el backend está activo) + `ultima_revision_modificacion` por registro + tabla de *tombstones* (`registro_eliminaciones`) en SQLite.**
       - *Modificaciones concurrentes:* Al iniciar en modo temporal, si el backend ya está activo, el cliente consulta únicamente el entero `revision_base` en `GET /api/sincronizacion/estado` (metadato puntual, sin descargar registros ni activar polling). Cada fila en SQLite guarda `ultima_revision_modificacion` (actualizada en cada `INSERT`/`UPDATE` confirmado). Al procesar `POST /api/datos/lote`, para cada entidad lógica coincidente se evalúa **por registro** si `registro_bd.ultima_revision_modificacion > revision_base`: detecta conflictos reales sobre A–B sin falsos positivos cuando otra entidad C–D cambió.
       - *Eliminaciones concurrentes (prevención de resurrección fantasma):* Cuando un cliente persistente ejecuta un `DELETE` físico confirmado, `RepositorioSQLite` registra en la misma transacción un *tombstone* en la tabla interna `registro_eliminaciones` (`entidad`, `clave_logica`, `id_registro_original`, `revision_eliminacion`, `fecha_hora`). Al procesar `POST /api/datos/lote`, si una entidad no existe en la tabla principal pero tiene un *tombstone* con `revision_eliminacion > revision_base` (o coincide su ID positivo original eliminado), el backend **no la reinserta silenciosamente como nueva**, sino que reporta **`CONFLICTO_ELIMINACION_CONCURRENTE`**.
       - *Evaluación para `revision_base = null` (backend apagado al iniciar sesión temporal):* Se comparan dos sub-opciones pendientes de aprobación en `P-10`:
         - **Opción 2A *(Recomendada como base)* — Mantener `revision_base = null` sin arrancar el backend al iniciar:** preserva la independencia total del modo temporal, evita ciclos innecesarios de arranque/gracia/`SHUTTING_DOWN` si el usuario no llega a guardar y minimiza complejidad; su limitación es que, ante entidades lógicas ya existentes con atributos distintos, aplica política conservadora de conflicto (no sobrescribe silenciosamente).
         - **Opción 2B — Arranque efímero del backend al iniciar sesión temporal solo para consultar `revision_datos`:** elimina el caso `revision_base = null` y permite actualizar entidades existentes sin falsos conflictos cuando nadie las modificó, a cambio de introducir complejidad de arranque en el inicio temporal y dejar el backend abierto durante la ventana de gracia inicial aunque el usuario nunca guarde.
       - *Impacto en contrato:* `POST /api/datos/lote` ya contempla `revision_base: int | null`; solo añade la columna interna `ultima_revision_modificacion` y la tabla interna `registro_eliminaciones` en `Persistencia/pera.db`.
     - **Alternativa B: Política de última escritura (*Last-Write-Wins*).** Toda entidad lógica coincidente en el lote sobrescribe los atributos en SQLite sin verificar cambios ni eliminaciones concurrentes. *Ventaja:* implementación mínima. *Limitación:* permite sobrescrituras silenciosas y resurrección de registros eliminados.
     - **Alternativa C: Confirmación en dos fases (*dry-run* / previsualización de diferencias).** El cliente solicita primero un resumen de diferencias contra SQLite y luego confirma qué registros sobrescribir. *Ventaja:* no depende de `revision_base` al inicio. *Limitación:* añade flujo interactivo de dos pasos en C++98 y Python y requiere revalidar concurrencia entre fases.
     - **Justificación de la recomendación:** La **Alternativa A (con Opción 2A como base y *tombstones* en `registro_eliminaciones`)** ofrece el mejor equilibrio para PERA: detecta tanto modificaciones como eliminaciones concurrentes por registro sin falsos positivos ni descarga de datos en modo temporal. Su adopción definitiva (así como la elección entre Opción 2A y Opción 2B) permanece **pendiente de aprobación del equipo (`P-10`)**.
4. **Respuesta detallada del guardado masivo:** El resultado en `GET /api/solicitudes/{id}` entrega obligatoriamente el resumen cuantitativo y detallado de `insertados`, `actualizados`, `identicos` y `conflictos` / `rechazados`. Si existen errores de integridad referencial o conflictos bloqueantes según la política transaccional definida en `P-10`, se ejecuta `ROLLBACK` total y el cliente temporal conserva intactos sus datos en memoria.

### Administración del ciclo de vida del backend (`DLDD-MAFF-JDLA.py --api`)
El backend se ejecuta como un **proceso independiente** que administra su propio ciclo de vida (sin depender de qué aplicativo se cierre al final y **sin exponer un endpoint de apagado**).

#### 1. Inicio, prevención de instancias duplicadas y ventana de gracia inicial
1. Al abrir cualquiera de los aplicativos (C++98 mediante `CreateProcess` o Python mediante subproceso hijo independiente), el cliente consulta `GET /health`.
   - Si recibe `SHUTTING_DOWN` (`503`), **no** asume que el servicio simplemente no existe ni genera lanzamientos descontrolados: espera con *backoff* acotado a que la instancia saliente termine de drenar y libere el puerto local, y solo entonces intenta iniciar una nueva instancia.
   - Si el puerto no responde, intenta iniciar `DLDD-MAFF-JDLA.py --api`.
2. La instancia del backend intenta **adquirir/enlazar el puerto local en `127.0.0.1` antes de inicializar SQLite** como mecanismo atómico de instancia única.
3. Si el puerto está libre, inicializa `Persistencia/pera.db` (en modo WAL), carga `revision_datos` desde `metadatos_sistema` y levanta el servidor HTTP en estado inicial **`INICIANDO_GRACIA`**, abriendo una **ventana de gracia inicial configurable** (duración definida en Etapa 0, `P-01`) para que los clientes puedan completar su registro.
4. Si el puerto ya está ocupado por una instancia activa, la nueva instancia auxiliar no levanta otro servidor ni abre SQLite y finaliza inmediatamente.
5. Durante la ventana de gracia inicial, aunque `state_cpp` y `state_py` inicien en `INACTIVO`, `evaluar_cierre_backend()` **no** dispara `SHUTTING_DOWN` de forma prematura.
6. En cuanto el primer aplicativo se registra como `ACTIVO` vía `POST /api/aplicativos/iniciar` (o al vencer la ventana de gracia sin ningún registro), el backend pasa al régimen normal de supervisión.

#### 2. Supervisión de actividad (*heartbeat*)
- El backend mantiene dos estados independientes: **`state_cpp`** y **`state_py`**, junto con la marca de tiempo de la última señal recibida de cada uno.
- Cada aplicativo envía señales periódicas (*heartbeat*) mediante `POST /api/aplicativos/heartbeat` mientras permanece abierto.
- **Cierre normal:** Al cerrarse ordenadamente, el aplicativo envía de inmediato `INACTIVO` a `POST /api/aplicativos/estado`.
- **Cierre inesperado:** Si un aplicativo falla o es terminado abruptamente sin notificar su cierre, el hilo supervisor del backend detecta el vencimiento del intervalo de *heartbeat* (parámetros de intervalo y timeout definidos en Etapa 0) y marca automáticamente su estado como `INACTIVO`.

#### 3. Apagado controlado (`SHUTTING_DOWN`)
Cuando el supervisor detecta que **ambos aplicativos están inactivos** (`state_cpp == INACTIVO` y `state_py == INACTIVO`):
1. El backend transita al estado `SHUTTING_DOWN`.
2. Deja de aceptar nuevas operaciones de escritura o consultas nuevas (rechazando nuevas solicitudes entrantes de forma controlada).
3. Termina todas las solicitudes de escritura ya aceptadas que permanecen en la cola FIFO.
4. Espera la finalización de las consultas y operaciones activas.
5. Finaliza y confirma/revierte cualquier transacción SQLite pendiente.
6. Cierra todas las conexiones SQLite abiertas.
7. Detiene el servidor HTTP, los hilos de trabajo y los procesos auxiliares iniciados por él.
8. Finaliza ordenadamente su ejecución.

### Mecanismo dual de procesamiento: Consultas concurrentes vs Cola FIFO de escrituras

#### A. Consultas (`GET`) — Procesamiento concurrente
- Las peticiones `GET` se atienden **directamente**, sin pasar por la cola FIFO.
- Pueden ejecutarse **concurrentemente** desde C++98 y Python al mismo tiempo.
- Cada hilo de atención utiliza su propia **conexión SQLite independiente**.
- La base de datos opera en **modo WAL (`PRAGMA journal_mode = WAL`)** para permitir lectores concurrentes mientras el trabajador de escritura ejecuta transacciones.
- Admiten **filtros por entidad y atributos** en el servidor, evitando descargar toda la base de datos para filtrar en la interfaz.

#### B. Operaciones de escritura (`POST`, `PUT`, `DELETE`) — Cola FIFO centralizada
- Toda escritura ingresa a una **única cola FIFO centralizada**, recibe un **identificador único (`id_solicitud`)** y responde inmediatamente al cliente con **HTTP `202 Accepted`** incluyendo dicho identificador.
- Un **único trabajador de escritura** consume la cola de una en una respetando estrictamente el orden de recepción, ejecutando cada operación dentro de una **transacción SQLite** (`COMMIT` o `ROLLBACK`).
- **Validación e integridad durante el procesamiento:** El trabajador verifica duplicados **en el momento del procesamiento** (no solo al encolar), respaldado por restricciones `UNIQUE` en SQLite, validación de claves foráneas, verificación de existencia previa en `PUT`/`DELETE` y bloqueo de eliminaciones que comprometan la integridad referencial. Un duplicado nunca se confunde con un error técnico.
- **Códigos de resultado de negocio devueltos al cliente solicitante:**
  - `REGISTRO_EXITOSO`
  - `DUPLICADO`
  - `MODIFICACION_EXITOSA`
  - `ELIMINACION_EXITOSA`
  - `NO_ENCONTRADO`
  - `ELIMINACION_RESTRINGIDA`
  - `ERROR`
- **Ciclo de estados y conservación temporal de solicitudes:**
  - Estados posibles: `PENDIENTE` $\to$ `PROCESANDO` $\to$ (`COMPLETADA` | `DUPLICADA` | `ERROR`).
  - Los registros temporales de seguimiento de solicitudes terminadas se conservan durante **5 minutos desde su finalización** para permitir que el cliente consulte su resultado en `/api/solicitudes/{id}`.
  - Las solicitudes en estado `PENDIENTE` o `PROCESANDO` **nunca caducan** por este mecanismo.
  - Al vencer los 5 minutos, la purga elimina únicamente los registros temporales de seguimiento en memoria, **nunca** los datos persistentes almacenados en SQLite.

### Sincronización visual entre clientes (`revision_datos` atómico y polling periódico)
Compartir una única base de datos SQLite garantiza consistencia en disco, pero no actualiza automáticamente los datos ya cargados en memoria por cada interfaz. Para resolver la **simultaneidad visual real** entre C++98 y Python sin cerrar ni reabrir las aplicaciones, se adopta una estrategia de **polling periódico con control de versión global atómico**:

1. `GestorSincronizacion` es el **único propietario** del contador global `revision_datos` (cargado al inicio desde `metadatos_sistema` y cacheado en memoria). El trabajador de escritura no mantiene ningún contador independiente.
2. **Secuencia atómica de actualización de `revision_datos` por transacción:**
   - (a) `TrabajadorEscritura` inicia una transacción SQLite sobre su conexión.
   - (b) Ejecuta la operación de escritura sobre la entidad (`POST`/`PUT`/`DELETE`).
   - (c) Si la operación es válida y produce una modificación real, solicita a `GestorSincronizacion.preparar_siguiente_revision()` el siguiente número de versión (sin alterar aún la caché en memoria).
   - (d) Persiste ese nuevo valor en `metadatos_sistema` (`clave = 'revision_datos'`) **dentro de la misma conexión y transacción** de la operación de dominio.
   - (e) Ejecuta **un único `COMMIT`** que confirma simultáneamente los datos y el incremento de revisión.
   - (f) **Únicamente después del `COMMIT` exitoso**, invoca `GestorSincronizacion.confirmar_revision(nueva_revision)` para actualizar la caché en memoria y exponerla en `/api/sincronizacion/estado`.
   - (g) Si ocurre cualquier error, duplicado, inexistencia o restricción referencial, se ejecuta `ROLLBACK` y la revisión en memoria y en disco permanece intacta.
3. El backend expone el endpoint `GET /api/sincronizacion/estado`, que lee instantáneamente la caché en memoria de `GestorSincronizacion`.
4. Cada aplicativo cliente en **modo persistente** mantiene su propia variable `ultima_revision_sincronizada` y consulta periódicamente `GET /api/sincronizacion/estado` (con un **intervalo de polling configurable en Etapa 0**, evaluando inicialmente **1 a 2 segundos** sujeto a validación técnica). **Los aplicativos en modo temporal nunca consultan `revision_datos` para sincronizar sus estructuras ni incorporan cambios externos**, ni siquiera después de haber ejecutado «Guardar datos».
5. Si un cliente persistente detecta `revision_datos != ultima_revision_sincronizada` (ya sea por un CRUD individual o por un guardado masivo exitoso `POST /api/datos/lote` desde un cliente temporal), solicita los datos actualizados mediante descarga paginada completa y consistente en `GET /api/datos`, actualiza sus estructuras en memoria, reconstruye el grafo cuando corresponda, refresca tablas, estadísticas, dashboard y mapa dependientes, y actualiza `ultima_revision_sincronizada = revision_datos`.

#### Reglas obligatorias de consistencia visual y separación de responsabilidades
- **Diferencia frente al *heartbeat*:** El *heartbeat* (`POST /api/aplicativos/heartbeat`) supervisa únicamente si el aplicativo sigue vivo; la sincronización (`GET /api/sincronizacion/estado`) supervisa únicamente la actualidad de los datos.
- **Actualización inmediata del autor:** El aplicativo que originó una escritura actualiza sus propias vistas **inmediatamente tras recibir el resultado definitivo exitoso** en `GET /api/solicitudes/{id}` (no espera al siguiente ciclo de polling).
- **Semántica estricta de `202 Accepted`:** Recibir HTTP `202 Accepted` únicamente indica que la solicitud fue encolada; **nunca** dispara refresco visual ni asume que los datos ya cambiaron.
- **Protección de formularios en edición:** Si el usuario tiene un formulario abierto con datos sin guardar, la sincronización **no** borra ni sobrescribe silenciosamente sus campos; conserva la edición en curso y notifica/aplica el refresco sobre vistas no conflictivas.
- **Seguridad frente a condiciones de carrera:** Se impide que dos procesos de actualización corran simultáneamente sobre el grafo o las tablas en memoria; si cambia la topología o costos, el grafo se reconstruye de forma atómica/sincronizada antes de ejecutar nuevos cálculos de Dijkstra.
- **Tolerancia a desconexión temporal:** Si falla temporalmente la comunicación con el backend, cada cliente conserva sus datos actuales en memoria, muestra el estado "sincronización pendiente" y reintenta automáticamente al restablecerse la conexión.

### Contrato funcional interno del Backend Python

Todas las clases y métodos detallados a continuación constituyen **divisiones lógicas dentro del único archivo fuente `Aplicativo en Python/DLDD-MAFF-JDLA.py`** (modo `--api`); no se crearán módulos `.py` auxiliares.

#### 8.1. `RepositorioSQLite` (acceso exclusivo a `Persistencia/pera.db`)
Todas las consultas utilizan **parámetros SQL (`?`)** y validan estrictamente tanto el nombre de entidad como cada nombre de campo filtro contra **listas blancas cerradas** derivadas exclusivamente del modelo de datos de la Sección 11; queda prohibido concatenar identificadores de tablas, columnas o fragmentos SQL recibidos del usuario.

| Componente / Clase | Función / Método | Parámetros de entrada | Responsabilidad | Resultado / Valor de retorno |
| :--- | :--- | :--- | :--- | :--- |
| `RepositorioSQLite` | `resolver_ruta_bd()` | Ninguno | Determina la ruta `Persistencia/pera.db` a partir de la raíz del proyecto (`__file__`), sin depender de `cwd` ni de rutas absolutas del equipo. | `Path` absoluto a `Persistencia/pera.db`. |
| `RepositorioSQLite` | `inicializar_base_datos()` | Ninguno | Verifica/crea `Persistencia/`, abre SQLite, configura `PRAGMA journal_mode = WAL` y `PRAGMA foreign_keys = ON`, crea el esquema e importa `datos_iniciales/*.csv` únicamente si la BD todavía no ha sido inicializada (`semilla_importada != 1` en `metadatos_sistema`). | `dict` con estado de inicialización y ruta resuelta. |
| `RepositorioSQLite` | `obtener_conexion()` | Ninguno | Crea y configura una conexión SQLite independiente para el hilo solicitante (con `foreign_keys = ON` y `row_factory`). | Objeto `sqlite3.Connection`. |
| `RepositorioSQLite` | `crear_esquema()` | `conexion` | Crea las 8 tablas principales del dominio, la tabla cartográfica auxiliar `geometrias_tramos` (`1:0..1` con `tramos_viales`, `ON DELETE CASCADE`) y `metadatos_sistema`, con claves primarias, foráneas (`ON DELETE RESTRICT` en tablas principales), `UNIQUE`, `CHECK` e índices. | `bool` (`True` si el esquema quedó listo). |
| `RepositorioSQLite` | `importar_semilla_csv()` | `ruta_semilla: Path` | Importa `datos_iniciales/*.csv` validando columnas, rangos, unicidad de peajes por sentido e integridad referencial, evitando duplicados. | `dict` con conteos importados y lista de advertencias. |
| `RepositorioSQLite` | `consultar_registros(entidad, filtros, limite, desplazamiento)` | `entidad: str`, `filtros: dict`, `limite: int`, `desplazamiento: int` | Ejecuta `SELECT` parametrizado (`?`) sobre entidad y campos previamente validados en lista blanca, aplicando `LIMIT ? OFFSET ?` dentro del tope configurable. | `list[dict]` con los registros encontrados. |
| `RepositorioSQLite` | `insertar_registro(entidad, datos, conexion)` | `entidad: str`, `datos: dict`, `conexion` | Valida reglas de negocio e inserta un registro dentro de la transacción activa; detecta violaciones `UNIQUE` como `DUPLICADO`. | Tupla `(codigo_resultado, detalle_dict)`. |
| `RepositorioSQLite` | `actualizar_registro(entidad, identificador, datos, conexion)` | `entidad: str`, `identificador`, `datos: dict`, `conexion` | Verifica existencia previa, valida integridad y actualiza el registro dentro de la transacción activa. | Tupla `(codigo_resultado, detalle_dict)` (`MODIFICACION_EXITOSA` / `NO_ENCONTRADO` / `DUPLICADO` / `ERROR`). |
| `RepositorioSQLite` | `eliminar_registro(entidad, identificador, conexion)` | `entidad: str`, `identificador`, `conexion` | Verifica existencia y dependencias referenciales; ejecuta `DELETE` físico o bloquea si existen registros dependientes. | Tupla `(codigo_resultado, detalle_dict)` (`ELIMINACION_EXITOSA` / `NO_ENCONTRADO` / `ELIMINACION_RESTRINGIDA`). |
| `RepositorioSQLite` | `procesar_lote_datos(paquete, revision_base, conexion)` | `paquete: dict`, `revision_base: int \| None`, `conexion` | Procesa en orden topológico de dependencias las entidades de un guardado masivo dentro de la transacción activa: remapea IDs temporales si aplica, evalúa clave lógica/PK, clasifica cada registro (`insertado`, `actualizado`, `identico`, `conflicto`), valida FKs e integridad y reporta si hubo cambios reales. | Tupla `(confirmable: bool, hubo_cambios: bool, resumen_lote: dict)`. |
| `RepositorioSQLite` | `validar_integridad(entidad, datos, conexion)` | `entidad: str`, `datos: dict`, `conexion` | Comprueba campos obligatorios, tipos, rangos geográficos/positivos, unicidad de peajes por sentido y claves foráneas. | Tupla `(es_valido: bool, codigo_o_mensaje: str)`. |
| `RepositorioSQLite` | `leer_metadato_revision(conexion)` | `conexion` | Lee el valor persistido de `revision_datos` en `metadatos_sistema` al arrancar el backend (inicializando en `0` si no existe). | `int` (`revision_datos` inicial). |
| `RepositorioSQLite` | `actualizar_metadato_revision(nueva_revision, conexion)` | `nueva_revision: int`, `conexion` | Persiste `revision_datos` en `metadatos_sistema` **usando la misma conexión y transacción activa** antes del `COMMIT` único. | `None`. |
| `RepositorioSQLite` | `crear_respaldo()` | Ninguno | Verifica/crea `Persistencia/backups/` y genera una copia consistente de `Persistencia/pera.db` usando `sqlite3.Connection.backup()`. | `Path` del archivo de respaldo generado. |
| `RepositorioSQLite` | `cerrar_conexiones()` | Ninguno | Cierra ordenadamente las conexiones SQLite registradas y administradas por el backend durante el apagado. | `None`. |

##### Lista blanca de campos filtrables por entidad (`GET /api/datos`)
Utiliza **exclusivamente** los atributos formalizados en el diccionario de datos de la Sección 11 (más los parámetros opcionales de paginación `limite` y `desplazamiento`, validados como enteros $\ge 0$ con límite máximo configurable en Etapa 0):

| Entidad permitida | Campos permitidos como filtro (lista blanca estricta) |
| :--- | :--- |
| `ciudades` | `id_ciudad`, `nombre`, `departamento`, `tipo_vertice`, `estado_conectividad`, `fuente_coordenadas`, `activo` |
| `tramos_viales` | `id_tramo`, `id_origen`, `id_destino`, `nombre_corredor`, `tipo_via`, `fuente_datos`, `estado_dato`, `activo` |
| `peajes` | `id_peaje`, `nombre`, `departamento`, `corredor_vial`, `concesion`, `sentido_cobro`, `fuente`, `estado_dato`, `activo` |
| `tarifas_peaje` | `id_tarifa`, `id_peaje`, `categoria`, `fecha_vigencia`, `fuente` |
| `tramo_peajes` | `id_tramo`, `id_peaje`, `orden_en_tramo` |
| `combustibles` | `id_combustible`, `nombre`, `unidad_origen`, `fecha_actualizacion`, `fuente`, `estado_dato` |
| `perfiles_vehiculares` | `id_perfil`, `nombre`, `id_combustible`, `categoria_peaje_sugerida`, `fuente_rendimiento`, `activo` |
| `historial_consultas` | `id_consulta`, `fecha_hora`, `id_origen`, `id_destino`, `criterio`, `id_perfil`, `categoria_peaje` |
| `geometrias_tramos` *(auxiliar cartográfica — solo lectura vía `GET`)* | `id_tramo`, `fuente_geometria` |

Cualquier parámetro de filtro cuyo nombre no figure en la lista blanca de la entidad solicitada es rechazado inmediatamente con HTTP `400 Bad Request`.

#### 8.2. `ColaEscriturasFIFO` (con admisión atómica coordinada)
Para impedir que una solicitud quede registrada como `PENDIENTE` huérfana en `GestorSolicitudes` cuando el backend cierra la admisión durante `SHUTTING_DOWN`, el registro y el encolamiento se ejecutan como **una única operación atómica protegida por `Lock`**.

| Componente / Clase | Función / Método | Parámetros de entrada | Responsabilidad | Resultado / Valor de retorno |
| :--- | :--- | :--- | :--- | :--- |
| `ColaEscriturasFIFO` | `admitir_solicitud(solicitud, gestor_solicitudes)` | `solicitud: dict`, `gestor_solicitudes` | Bajo el `Lock` de admisión: verifica `admision_abierta`; si está cerrada, rechaza sin registrar nada (`503`); si está abierta, asigna `id_solicitud`, invoca `gestor_solicitudes.registrar_solicitud(...)` y encola en FIFO atómicamente. | Tupla `(admitida: bool, id_solicitud: str \| None)`. |
| `ColaEscriturasFIFO` | `obtener_siguiente(timeout)` | `timeout: float` | Extrae la siguiente solicitud respetando estrictamente el orden FIFO (espera controlada sin bloqueo infinito). | `dict` de solicitud o `None` si venció el timeout. |
| `ColaEscriturasFIFO` | `consultar_cantidad_pendiente()` | Ninguno | Devuelve la cantidad de solicitudes pendientes en la cola en ese instante. | `int` ($\ge 0$). |
| `ColaEscriturasFIFO` | `obtener_estado_cola()` | Ninguno | Construye el resumen del estado general de la cola (pendientes, en proceso, admisión abierta y estado del trabajador). | `dict` serializable a JSON. |
| `ColaEscriturasFIFO` | `cerrar_admision()` | Ninguno | Bajo el **mismo `Lock` de admisión**, marca `admision_abierta = False` durante `SHUTTING_DOWN`, bloqueando nuevas entradas sin afectar las solicitudes ya admitidas para drenado. | `None`. |

#### 8.3. `TrabajadorEscritura`
| Componente / Clase | Función / Método | Parámetros de entrada | Responsabilidad | Resultado / Valor de retorno |
| :--- | :--- | :--- | :--- | :--- |
| `TrabajadorEscritura` | `ejecutar()` | Ninguno | Ejecuta el bucle secuencial de consumo de `ColaEscriturasFIFO` hasta recibir señal de cierre y vaciar la cola drenada. | `None`. |
| `TrabajadorEscritura` | `procesar_solicitud(solicitud)` | `solicitud: dict` | Marca estado `PROCESANDO` en `GestorSolicitudes`, invoca `ejecutar_transaccion` y registra el estado/resultado definitivo. | `dict` con resultado definitivo de negocio. |
| `TrabajadorEscritura` | `ejecutar_transaccion(solicitud)` | `solicitud: dict` | Inicia transacción SQLite, ejecuta la escritura individual o el guardado masivo (`procesar_lote_datos`) en `RepositorioSQLite`; si la operación es válida y produjo modificaciones reales, pide a `GestorSincronizacion.preparar_siguiente_revision()`, escribe `revision_datos` en `metadatos_sistema` en la **misma transacción**, ejecuta un único `COMMIT` y solo tras éxito invoca `GestorSincronizacion.confirmar_revision(nueva_rev)`. Si todos los registros de un lote fueron idénticos (cero cambios reales), confirma sin incrementar `revision_datos`. Ante error, conflicto bloqueante o fallo de integridad ejecuta `ROLLBACK` completo sin tocar la revisión. | Tupla `(confirmada: bool, codigo_resultado: str, detalle: dict)`. |
| `TrabajadorEscritura` | `finalizar_trabajador()` | Ninguno | Señaliza el cierre ordenado para que el hilo termine solo cuando la cola FIFO esté completamente drenada. | `None`. |

#### 8.4. `GestorSolicitudes`
Las solicitudes en estado `PENDIENTE` o `PROCESANDO` nunca caducan; la purga de 5 minutos elimina exclusivamente registros temporales en memoria y jamás altera `Persistencia/pera.db`.

| Componente / Clase | Función / Método | Parámetros de entrada | Responsabilidad | Resultado / Valor de retorno |
| :--- | :--- | :--- | :--- | :--- |
| `GestorSolicitudes` | `registrar_solicitud(solicitud)` | `solicitud: dict` | Invocado exclusivamente desde `ColaEscriturasFIFO.admitir_solicitud(...)` bajo exclusión mutua para registrar `id_solicitud`, operación, entidad y estado inicial `PENDIENTE` sin huérfanas. | `dict` con metadatos iniciales de seguimiento. |
| `GestorSolicitudes` | `actualizar_estado(id_solicitud, estado, resultado)` | `id_solicitud: str`, `estado: str`, `resultado: dict` | Actualiza el estado (`PROCESANDO`, `COMPLETADA`, `DUPLICADA`, `ERROR`), resultado detallado y `timestamp_fin` al finalizar. | `bool` (`True` si existía el registro). |
| `GestorSolicitudes` | `consultar_solicitud(id_solicitud)` | `id_solicitud: str` | Recupera el estado actual y el resultado detallado de una solicitud por su identificador. | `dict` con seguimiento o `None` si no existe/expiró. |
| `GestorSolicitudes` | `purgar_solicitudes_vencidas()` | Ninguno | Elimina únicamente registros temporales finalizados que superen los **5 minutos** desde `timestamp_fin` (ignora `PENDIENTE` y `PROCESANDO`). | `int` (cantidad de registros temporales purgados). |

#### 8.5. `GestorSincronizacion`
**Propietario único y atomicidad con SQLite:** `GestorSincronizacion` es el **único propietario** de la lógica de versionamiento (`revision_datos`), protegido por `Lock`. Al arrancar, carga su valor desde `metadatos_sistema`. Durante cada escritura exitosa, `TrabajadorEscritura` solicita `preparar_siguiente_revision()` (sin mutar la caché), persiste ese número en `metadatos_sistema` dentro de la misma transacción y ejecuta un único `COMMIT`; solo después del `COMMIT` exitoso llama a `confirmar_revision(nueva_revision)` para actualizar la caché en memoria. Ante `ROLLBACK`, la caché permanece intacta y jamás hay doble incremento.

| Componente / Clase | Función / Método | Parámetros de entrada | Responsabilidad | Resultado / Valor de retorno |
| :--- | :--- | :--- | :--- | :--- |
| `GestorSincronizacion` | `obtener_revision()` | Ninguno | Devuelve el valor entero actual de `revision_datos` confirmado en caché de memoria protegida por `Lock`. | `int` (`revision_datos`). |
| `GestorSincronizacion` | `preparar_siguiente_revision()` | Ninguno | Calcula el siguiente número de versión (`revision_actual + 1`) para persistirlo dentro de la transacción SQLite activa, **sin modificar todavía la caché en memoria**. | `int` (valor candidato a persistir antes del `COMMIT`). |
| `GestorSincronizacion` | `confirmar_revision(nueva_revision)` | `nueva_revision: int` | Actualiza la caché en memoria de `revision_datos` **únicamente tras confirmarse el `COMMIT` único en SQLite**. | `int` (`revision_datos` confirmada). |
| `GestorSincronizacion` | `obtener_estado_sincronizacion()` | Ninguno | Construye la carga JSON estándar que consumen ambos clientes en el endpoint de sincronización. | `dict` (`{"revision_datos": int, "timestamp": str}`). |

#### 8.6. `GestorCicloVidaBackend`
Conserva la regla de autonomía: **no existe endpoint de apagado manual**, e incorpora la **ventana de gracia inicial (`INICIANDO_GRACIA`)** para evitar el apagado prematuro al arrancar.

| Componente / Clase | Función / Método | Parámetros de entrada | Responsabilidad | Resultado / Valor de retorno |
| :--- | :--- | :--- | :--- | :--- |
| `GestorCicloVidaBackend` | `registrar_aplicativo(tipo)` | `tipo: str` (`"cpp"` \| `"py"`) | Establece `state_cpp` o `state_py` en `ACTIVO`, registra la marca temporal inicial y concluye la fase `INICIANDO_GRACIA` pasando a supervisión normal. | `dict` con estado actualizado del aplicativo. |
| `GestorCicloVidaBackend` | `actualizar_estado_aplicativo(tipo, estado)` | `tipo: str`, `estado: str` (`"ACTIVO"` \| `"INACTIVO"`) | Actualiza explícitamente el estado del cliente (p. ej. cierre normal) y evalúa si procede iniciar apagado. | `dict` con estados globales. |
| `GestorCicloVidaBackend` | `registrar_heartbeat(tipo)` | `tipo: str` | Renueva la marca temporal de última actividad del cliente indicado. | `dict` con confirmación y marca temporal. |
| `GestorCicloVidaBackend` | `verificar_timeouts()` | Ninguno | Comprueba periódicamente si algún cliente activo superó el intervalo de timeout sin heartbeat y lo pasa a `INACTIVO`. | `list[str]` de clientes marcados inactivos. |
| `GestorCicloVidaBackend` | `evaluar_cierre_backend()` | Ninguno | Si sigue dentro de la ventana de gracia inicial sin que ningún cliente se haya registrado, **no** cierra. Superada la gracia (o tras registrarse al menos un cliente), verifica si `state_cpp == INACTIVO` y `state_py == INACTIVO` para iniciar apagado. | `bool` (`True` si corresponde iniciar apagado). |
| `GestorCicloVidaBackend` | `iniciar_apagado_controlado()` | Ninguno | Activa `SHUTTING_DOWN`, invoca `ColaEscriturasFIFO.cerrar_admision()`, drena las solicitudes ya aceptadas, espera consultas activas, cierra conexiones SQLite y detiene hilos/servidor HTTP. | `None`. |

#### 8.7. `ServidorApiPERA`
Las funciones de validación, lectura JSON y formateo de respuesta pueden implementarse en el `HTTPHandler` o delegarse a métodos auxiliares internos de `ServidorApiPERA` dentro del mismo archivo `DLDD-MAFF-JDLA.py`.

| Componente / Clase | Función / Método | Parámetros de entrada | Responsabilidad | Resultado / Valor de retorno |
| :--- | :--- | :--- | :--- | :--- |
| `ServidorApiPERA` | `do_GET()` | Petición HTTP entrante | Enruta consultas `GET`: `/health`, `/api/sincronizacion/estado`, `/api/datos`, `/api/solicitudes/{id}` y `/api/cola/estado`. | Respuesta HTTP JSON enviada al cliente. |
| `ServidorApiPERA` | `do_POST()` | Petición HTTP entrante | Enruta `POST`: `/api/aplicativos/iniciar`, `/api/aplicativos/estado`, `/api/aplicativos/heartbeat`, admisión atómica de inserción individual en `/api/datos` y admisión atómica de guardado masivo en `/api/datos/lote` (validando tamaño máximo de payload). | Respuesta HTTP JSON (`200`, `202`, `400`, `413` o `503`). |
| `ServidorApiPERA` | `do_PUT()` | Petición HTTP entrante | Valida y solicita admisión atómica de modificaciones en `/api/datos` hacia `ColaEscriturasFIFO`. | Respuesta HTTP `202 Accepted` o `503`. |
| `ServidorApiPERA` | `do_DELETE()` | Petición HTTP entrante | Valida y solicita admisión atómica de eliminaciones físicas en `/api/datos` hacia `ColaEscriturasFIFO`. | Respuesta HTTP `202 Accepted` o `503`. |
| `ServidorApiPERA` | `leer_cuerpo_json()` | Flujo de entrada HTTP | Lee `Content-Length`, decodifica UTF-8 y parsea JSON validando estructura básica (`400 Bad Request` si es inválido). | `dict` parseado o error de validación. |
| `ServidorApiPERA` | `enviar_respuesta_json(codigo_http, datos)` | `codigo_http: int`, `datos: dict` | Serializa `datos` a JSON UTF-8 con cabecera `Content-Type: application/json; charset=utf-8` y envía la respuesta. | `None`. |
| `ServidorApiPERA` | `validar_entidad(entidad)` | `entidad: str` | Comprueba que `entidad` pertenezca a la lista blanca exacta del modelo de la Sección 11 (o a alias formalmente aprobados en el contrato). | `bool` (`True` si es válida). |
| `ServidorApiPERA` | `validar_filtros(entidad, filtros, limite, desplazamiento)` | `entidad: str`, `filtros: dict`, `limite`, `desplazamiento` | Comprueba que cada campo filtro pertenezca a la lista blanca de la entidad y que `limite`/`desplazamiento` sean enteros válidos dentro del tope configurable (`400` si falla). | Tupla `(valido: bool, filtros_limpios: dict, limite_int: int, offset_int: int)`. |

---

### Contrato técnico formalizado de Endpoints HTTP (`127.0.0.1`)

**Reglas transversales del contrato:**
- **Entidades y campos admitidos en `/api/datos`:** Exactamente las 8 tablas principales del dominio para CRUD y guardado masivo (`POST /api/datos/lote`), más la tabla cartográfica auxiliar `geometrias_tramos` habilitada **exclusivamente para lectura (`GET /api/datos?entidad=geometrias_tramos`)** desde el cliente Python, con sus listas blancas estrictas de campos filtrables de la Sección 8.1 (derivadas de la Sección 11). No se habilitan alias redundantes.
- **Paginación y límite en `GET /api/datos`:** Acepta parámetros opcionales `limite` (con valor por defecto y tope máximo configurables en Etapa 0) y `desplazamiento` (`offset`, por defecto `0`), parametrizados con `?`. El campo `total` devuelto en la respuesta JSON representa siempre la **cantidad total de registros que coinciden con los filtros antes de aplicar `limite` y `desplazamiento`**.
- **Procedimiento obligatorio de descarga paginada completa en clientes (C++98 y Python):** Cuando una consulta puede superar el tamaño de una página, ambos clientes aplican el mismo protocolo conceptual: (1) leer `revision_datos` inicial; (2) solicitar la primera página (`desplazamiento=0`) y obtener `total`; (3) solicitar las páginas restantes incrementando `desplazamiento` hasta reunir todos los registros; (4) volver a verificar `revision_datos` al terminar; si cambió durante la descarga, descartar el conjunto inconsistente y repetir la descarga; (5) solo con el conjunto completo y consistente reconstruir el grafo o refrescar vistas, evitando presentar jamás una carga parcial como si fuera completa.
- **Estado `SHUTTING_DOWN`:** Cuando el backend inicia el apagado controlado, rechaza nuevas solicitudes de datos con HTTP `503 Service Unavailable` sin crear registros huérfanos en `GestorSolicitudes`.
- **Errores comunes de validación:** Entidad o campo filtro no permitido, `limite`/`desplazamiento` inválidos, JSON malformado o parámetros obligatorios ausentes devuelven HTTP `400 Bad Request` con `{"estado": "ERROR", "mensaje": "..."}`.
- **Justificación del endpoint específico `POST /api/datos/lote` (guardado masivo desde modo temporal):** Los endpoints CRUD individuales (`/api/datos`) operan sobre un único registro por solicitud FIFO. Enviar un paquete completo de sesión temporal mediante decenas de `POST /api/datos` individuales rompería la atomicidad transaccional (un fallo en un tramo dejaría ciudades confirmadas a medias en SQLite), multiplicaría incrementos innecesarios de `revision_datos` y dispararía múltiples recargas en el cliente persistente. Por ello se justifica incorporar `POST /api/datos/lote` como **una única solicitud lógica en la cola FIFO**, ejecutada dentro de **una única transacción SQLite** en orden topológico de dependencias. Dado el volumen acotado de PERA (red vial macro de decenas de vértices y cientos de tramos/peajes), un paquete completo cabe sobradamente en una sola transacción local; no obstante, se define un límite máximo configurable de tamaño HTTP (`413 Payload Too Large` si se excede en escenarios extremos) y la posibilidad documentada de validar el tope en Etapa 0.
- **No se crean otros endpoints sin justificación:** No existe endpoint de apagado manual, el backend no almacena sesiones temporales ni reenvía mensajes directos entre clientes, y eventuales acciones administrativas de reinicialización permanecen sujetas a `P-09`.

| Método HTTP | Ruta | Parámetros de consulta / Cuerpo JSON | Componente interno responsable | Comportamiento | Respuesta HTTP inicial | Resultado / Estructura JSON esperada y errores |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Sin parámetros | `ServidorApiPERA` $\to$ `GestorCicloVidaBackend` | Concurrente (lectura en memoria) | `200 OK` (o `503` si `SHUTTING_DOWN`) | `{"estado": "INICIANDO_GRACIA" \| "OK" \| "SHUTTING_DOWN", "state_cpp": "...", "state_py": "..."}` |
| `POST` | `/api/aplicativos/iniciar` | Cuerpo JSON obligatorio: `{"aplicativo": "cpp" \| "py"}` | `ServidorApiPERA` $\to$ `GestorCicloVidaBackend` | Concurrente (protegido por `Lock`) | `200 OK` (`400` si aplicativo inválido; `503` si `SHUTTING_DOWN`) | `{"estado": "OK", "aplicativo": "...", "estado_aplicativo": "ACTIVO"}` |
| `POST` | `/api/aplicativos/estado` | Cuerpo JSON obligatorio: `{"aplicativo": "cpp" \| "py", "estado": "ACTIVO" \| "INACTIVO"}` | `ServidorApiPERA` $\to$ `GestorCicloVidaBackend` | Concurrente (protegido por `Lock`) | `200 OK` (`400` si campos inválidos) | `{"estado": "OK", "aplicativo": "...", "estado_aplicativo": "..."}` |
| `POST` | `/api/aplicativos/heartbeat` | Cuerpo JSON obligatorio: `{"aplicativo": "cpp" \| "py"}` | `ServidorApiPERA` $\to$ `GestorCicloVidaBackend` | Concurrente (protegido por `Lock`) | `200 OK` (`400` si aplicativo inválido) | `{"estado": "OK", "aplicativo": "...", "timestamp": "ISO-8601"}` |
| `GET` | `/api/sincronizacion/estado` | Sin parámetros | `ServidorApiPERA` $\to$ `GestorSincronizacion` | Concurrente (lectura de caché confirmada tras `COMMIT` único) | `200 OK` | `{"revision_datos": <entero>, "timestamp": "ISO-8601"}` |
| `GET` | `/api/datos` | Query obligatorio: `entidad=<tabla>`. Opcionales: filtros en lista blanca de la entidad, `limite=<int>`, `desplazamiento=<int>` | `ServidorApiPERA` $\to$ `RepositorioSQLite` | Concurrente (conexión SQLite WAL independiente, sin FIFO) | `200 OK` (`400` si entidad/campo/paginación inválidos; `503` si `SHUTTING_DOWN`) | `{"entidad": "...", "total": <int>, "limite": <int>, "desplazamiento": <int>, "registros": [ {...}, ... ]}` |
| `POST` | `/api/datos` | Cuerpo JSON obligatorio: `{"entidad": "<tabla>", "datos": {...}}` | `ServidorApiPERA` $\to$ `ColaEscriturasFIFO` + `GestorSolicitudes` (admisión atómica; procesa `TrabajadorEscritura`) | **Cola FIFO** (asíncrona secuencial) | `202 Accepted` solo si admitida (`400` si inválida; `503` si admisión cerrada) | `{"id_solicitud": "<uuid>", "estado": "PENDIENTE", "operacion": "POST"}` |
| `PUT` | `/api/datos` | Cuerpo JSON obligatorio: `{"entidad": "<tabla>", "id": <clave>, "datos": {...}}` | `ServidorApiPERA` $\to$ `ColaEscriturasFIFO` + `GestorSolicitudes` (admisión atómica; procesa `TrabajadorEscritura`) | **Cola FIFO** (asíncrona secuencial) | `202 Accepted` solo si admitida (`400` si falta `id`/entidad; `503` si admisión cerrada) | `{"id_solicitud": "<uuid>", "estado": "PENDIENTE", "operacion": "PUT"}` |
| `DELETE` | `/api/datos` | Query o cuerpo JSON obligatorio: `entidad=<tabla>` e `id=<clave>` | `ServidorApiPERA` $\to$ `ColaEscriturasFIFO` + `GestorSolicitudes` (admisión atómica; procesa `TrabajadorEscritura`) | **Cola FIFO** (asíncrona secuencial) | `202 Accepted` solo si admitida (`400` si falta `id`/entidad; `503` si admisión cerrada) | `{"id_solicitud": "<uuid>", "estado": "PENDIENTE", "operacion": "DELETE"}` |
| `POST` | `/api/datos/lote` | Cuerpo JSON obligatorio: `{"revision_base": <int\|null>, "colecciones": {"combustibles": [...], "perfiles_vehiculares": [...], "ciudades": [...], "tramos_viales": [...], "peajes": [...], "tarifas_peaje": [...], "tramo_peajes": [...], "historial_consultas": [...]}}` | `ServidorApiPERA` $\to$ `ColaEscriturasFIFO` + `GestorSolicitudes` (admisión atómica; procesa `TrabajadorEscritura` + `RepositorioSQLite.procesar_lote_datos`) | **Cola FIFO** (unidad lógica en transacción SQLite única) | `202 Accepted` solo si admitida (`400` si JSON/entidad inválida; `413` si excede tamaño máximo; `503` si admisión cerrada) | Inicial: `{"id_solicitud": "<uuid>", "estado": "PENDIENTE", "operacion": "POST_LOTE"}`. Final en `/api/solicitudes/{id}`: incluye `insertados`, `actualizados`, `identicos`, `conflictos`, `errores` y `revision_datos` si hubo cambios confirmados. |
| `GET` | `/api/solicitudes/{id}` | Parámetro de ruta obligatorio: `{id}` (`id_solicitud`) | `ServidorApiPERA` $\to$ `GestorSolicitudes` | Concurrente (lectura en memoria; retención 5 min tras fin) | `200 OK` (`404 Not Found` si no existe o ya expiró tras 5 min) | `{"id_solicitud": "...", "operacion": "POST\|PUT\|DELETE", "entidad": "...", "estado": "PENDIENTE\|PROCESANDO\|COMPLETADA\|DUPLICADA\|ERROR", "resultado": "REGISTRO_EXITOSO\|DUPLICADO\|MODIFICACION_EXITOSA\|ELIMINACION_EXITOSA\|NO_ENCONTRADO\|ELIMINACION_RESTRINGIDA\|ERROR", "detalle": {...}}` |
| `GET` | `/api/cola/estado` | Sin parámetros | `ServidorApiPERA` $\to$ `ColaEscriturasFIFO` | Concurrente (lectura en memoria) | `200 OK` | `{"pendientes": <int>, "en_proceso": <int>, "estado_trabajador": "ACTIVO\|DRENANDO\|DETENIDO", "admision_abierta": <bool>}` |

Ejemplos de consulta `GET /api/datos`:
- `GET /api/datos?entidad=ciudades&tipo_vertice=CAPITAL`
- `GET /api/datos?entidad=ciudades&nombre=Valledupar`
- `GET /api/datos?entidad=tramos_viales&id_origen=10&id_destino=20&limite=50&desplazamiento=0`
- `GET /api/datos?entidad=peajes&departamento=Cesar`

---

### Matriz de relación entre endpoints y funciones internas

| Endpoint | Componentes involucrados | Secuencia de funciones internas ejecutadas |
| :--- | :--- | :--- |
| `GET /health` | `ServidorApiPERA`, `GestorCicloVidaBackend` | `do_GET()` $\to$ consulta estado (`INICIANDO_GRACIA` / `OK` / `SHUTTING_DOWN`) en `GestorCicloVidaBackend` $\to$ `enviar_respuesta_json()` |
| `POST /api/aplicativos/iniciar` | `ServidorApiPERA`, `GestorCicloVidaBackend` | `do_POST()` $\to$ `leer_cuerpo_json()` $\to$ `registrar_aplicativo(tipo)` $\to$ `enviar_respuesta_json()` |
| `POST /api/aplicativos/estado` | `ServidorApiPERA`, `GestorCicloVidaBackend` | `do_POST()` $\to$ `leer_cuerpo_json()` $\to$ `actualizar_estado_aplicativo(tipo, estado)` $\to$ `evaluar_cierre_backend()` $\to$ `enviar_respuesta_json()` |
| `POST /api/aplicativos/heartbeat` | `ServidorApiPERA`, `GestorCicloVidaBackend` | `do_POST()` $\to$ `leer_cuerpo_json()` $\to$ `registrar_heartbeat(tipo)` $\to$ `enviar_respuesta_json()` |
| `GET /api/sincronizacion/estado` | `ServidorApiPERA`, `GestorSincronizacion` | `do_GET()` $\to$ `obtener_estado_sincronizacion()` (`obtener_revision()`) $\to$ `enviar_respuesta_json()` |
| `GET /api/datos` | `ServidorApiPERA`, `RepositorioSQLite` | `do_GET()` $\to$ `validar_entidad(entidad)` $\to$ `validar_filtros(entidad, filtros, limite, desplazamiento)` $\to$ `obtener_conexion()` $\to$ `consultar_registros(entidad, filtros, limite, desplazamiento)` $\to$ `enviar_respuesta_json()` |
| `POST /api/datos` | `ServidorApiPERA`, `ColaEscriturasFIFO`, `GestorSolicitudes` *(y asincrónicamente `TrabajadorEscritura`, `RepositorioSQLite`, `GestorSincronizacion`)* | `do_POST()` $\to$ `leer_cuerpo_json()` $\to$ `validar_entidad()` $\to$ `admitir_solicitud(solicitud, gestor_solicitudes)` (bajo `Lock`: verifica admisión, llama `registrar_solicitud()` y encola) $\to$ `enviar_respuesta_json(202)` o `503`. En segundo plano: `procesar_solicitud()` $\to$ `ejecutar_transaccion()` (inicia TX $\to$ `validar_integridad()` + `insertar_registro()` $\to$ si modifica: `preparar_siguiente_revision()` + `actualizar_metadato_revision()` $\to$ `COMMIT` único $\to$ `confirmar_revision()`; si falla: `ROLLBACK`) $\to$ `actualizar_estado()`. |
| `PUT /api/datos` | `ServidorApiPERA`, `ColaEscriturasFIFO`, `GestorSolicitudes` *(y asincrónicamente `TrabajadorEscritura`, `RepositorioSQLite`, `GestorSincronizacion`)* | `do_PUT()` $\to$ `leer_cuerpo_json()` $\to$ `validar_entidad()` $\to$ `admitir_solicitud(solicitud, gestor_solicitudes)` $\to$ `enviar_respuesta_json(202)` o `503`. En segundo plano: `procesar_solicitud()` $\to$ `ejecutar_transaccion()` (TX $\to$ `validar_integridad()` + `actualizar_registro()` $\to$ si modifica: `preparar_siguiente_revision()` + `actualizar_metadato_revision()` $\to$ `COMMIT` único $\to$ `confirmar_revision()`; si falla: `ROLLBACK`) $\to$ `actualizar_estado()`. |
| `DELETE /api/datos` | `ServidorApiPERA`, `ColaEscriturasFIFO`, `GestorSolicitudes` *(y asincrónicamente `TrabajadorEscritura`, `RepositorioSQLite`, `GestorSincronizacion`)* | `do_DELETE()` $\to$ `validar_entidad()` $\to$ `admitir_solicitud(solicitud, gestor_solicitudes)` $\to$ `enviar_respuesta_json(202)` o `503`. En segundo plano: `procesar_solicitud()` $\to$ `ejecutar_transaccion()` (TX $\to$ `eliminar_registro()` $\to$ si modifica: `preparar_siguiente_revision()` + `actualizar_metadato_revision()` $\to$ `COMMIT` único $\to$ `confirmar_revision()`; si falla: `ROLLBACK`) $\to$ `actualizar_estado()`. |
| `POST /api/datos/lote` | `ServidorApiPERA`, `ColaEscriturasFIFO`, `GestorSolicitudes` *(y asincrónicamente `TrabajadorEscritura`, `RepositorioSQLite`, `GestorSincronizacion`)* | `do_POST()` $\to$ `leer_cuerpo_json()` (valida tamaño y colecciones en lista blanca) $\to$ `admitir_solicitud(solicitud, gestor_solicitudes)` $\to$ `enviar_respuesta_json(202)` o `503`. En segundo plano: `procesar_solicitud()` $\to$ `ejecutar_transaccion()` (TX única $\to$ `procesar_lote_datos()` en orden topológico $\to$ si es confirmable y hubo cambios reales: `preparar_siguiente_revision()` + `actualizar_metadato_revision()` $\to$ `COMMIT` único $\to$ `confirmar_revision()`; si hay error de integridad/conflicto bloqueante: `ROLLBACK` total) $\to$ `actualizar_estado()` con conteos/detalles de `insertados`, `actualizados`, `identicos` y `conflictos`. |
| `GET /api/solicitudes/{id}` | `ServidorApiPERA`, `GestorSolicitudes` | `do_GET()` $\to$ `consultar_solicitud(id_solicitud)` $\to$ `enviar_respuesta_json()` |
| `GET /api/cola/estado` | `ServidorApiPERA`, `ColaEscriturasFIFO` | `do_GET()` $\to$ `obtener_estado_cola()` (`consultar_cantidad_pendiente()`) $\to$ `enviar_respuesta_json()` |

### Papel conservado del dataset inicial CSV (`datos_iniciales/*.csv`)
Los archivos CSV de `datos_iniciales/` siguen siendo la **fuente interoperable de carga inicial** que el backend Python importa hacia `Persistencia/pera.db`:
1. **Formato:** UTF-8 sin BOM, delimitador punto y coma (`;`), punto (`.`) como separador decimal, salto de línea `\n` y cabecera obligatoria en línea 1.
2. **Sanitización y validación:** Al importar CSV hacia SQLite, el backend valida número de columnas, rangos geográficos, valores positivos, unicidad de claves, unicidad de peajes por sentido y claves foráneas, reportando líneas inválidas sin corromper la base de datos.
3. **Identificadores estables:** Todas las entidades conservan IDs determinísticos desde la semilla, garantizando que el grafo reconstruido por C++98 y el reconstruido por Python desde la misma SQLite produzcan resultados idénticos.

---

## 9. Diseño de estructuras de datos

### Evaluación arquitectónica: Alternativa A vs Alternativa B

| Criterio de evaluación | Alternativa A: Tres grafos físicamente independientes ($G_d, G_t, G_c$ separados) | Alternativa B: Topología vial común con tres criterios de ponderación ($G = (V, E)$ + $w_d, w_t, w_c$) |
| :--- | :--- | :--- |
| **Fidelidad a la recomendación de 3 grafos** | Literal en memoria: tres objetos `Grafo` separados. | Matemática y conceptualmente rigurosa: representa los tres grafos ponderados $G_d=(V,E,w_d)$, $G_t=(V,E,w_t)$ y $G_c=(V,E,w_c)$ compartiendo $(V,E)$ con vistas/funciones de peso separadas. |
| **Mantenimiento en operaciones CRUD** | Alto riesgo de inconsistencia: crear, desactivar o eliminar una ciudad o tramo obliga a replicar la operación en 3 estructuras. | Fuente única de verdad: una modificación en un vértice, tramo o peaje se refleja automáticamente en los 3 criterios. |
| **Costo económico dinámico (vehículo + categoría peaje)** | Problemático: el peso de $G_c$ cambia cada vez que el usuario cambia de vehículo, precio de combustible o categoría de peaje; habría que reconstruir el grafo completo en cada consulta. | Natural y eficiente: $w_c(e, \text{vehículo}, \text{cat\_peaje})$ se evalúa dinámicamente usando la distancia y los peajes asociados a la arista $e$. |
| **Uso de memoria y duplicación** | Triplica vértices, nodos de adyacencia y punteros en C++98. | Minimiza memoria y simplifica destructores en C++98. |
| **Claridad para sustentación** | Fácil de señalar "aquí hay 3 variables grafo", pero difícil de defender cuando el docente pregunte por qué se duplica la red vial y cómo cambia el costo al cambiar de vehículo. | Muy defendible: se explica formalmente la tupla $G_k = (V, E, w_k)$ para $k \in \{d, t, c\}$ y se demuestra diseño limpio sin redundancia. |

### Propuesta seleccionada y justificación
Se selecciona la **Alternativa B (Topología vial común con tres grafos ponderados proyectados: $G_d$, $G_t$, $G_c$)**.  
Además, para hacer explícita la recomendación docente de tres grafos sin caer en duplicación de datos, el diseño puede exponer una **interfaz de proyección** (ej. método `obtenerPesoArista(arista, criterio, perfil, categoriaPeaje)` o tres descriptores de criterio que actúan como los tres grafos lógicos: *Grafo de Distancia*, *Grafo de Tiempo* y *Grafo de Costo Económico*). Así se cumplen simultáneamente rigor matemático, cero redundancia CRUD y soporte real a múltiples vehículos y tarifas de peaje.

### Decisiones detalladas de representación del grafo

1. **Representación mediante listas de adyacencia:**
   - La red vial colombiana es un **grafo disperso** (cada capital o intersección troncal se conecta directamente con entre 1 y 6 vecinos inmediatos, no con las otras 31 capitales; $|E| \ll |V|^2$).
   - Por tanto, las **listas de adyacencia** ($O(|V| + |E|)$ en espacio) son estrictamente superiores a una matriz de adyacencia ($O(|V|^2)$), tanto en eficiencia como en idoneidad académica.
   - En C++98 se implementan mediante un arreglo dinámico (`std::vector<Vertice>` o arreglo redimensionable) donde cada vértice apunta a la cabeza de una **lista enlazada manual** de `NodoArista`. En Python se implementa mediante un diccionario de adyacencia (`dict[int, list[Arista]]`) gestionado por nuestra propia clase `GrafoVialPERA`.

2. **Tipos de vértices (capitales e intersecciones auxiliares):**
   - No basta con tener solo 32/33 vértices si dos rutas se bifurcan en un cruce troncal alejado de una capital (por ejemplo, cruces como La Línea, Honda, Bosconia, Caucasia, La Pintada o El Crucero — casos que se definirán exactamente al validar la red vial).
   - Por ello, cada vértice tiene un atributo `tipo_vertice`:
     - `CAPITAL`: Capital departamental o Bogotá D.C. (seleccionable como origen/destino principal).
     - `INTERSECCION`: Nodo vial auxiliar donde convergen o se bifurcan troncales nacionales (permite modelar la topología real sin crear aristas falsas entre capitales no adyacentes).

3. **Grafo dirigido con soporte a bidireccionalidad:**
   - Se modela como **grafo dirigido**. Una carretera bidireccional entre $u$ y $v$ se almacena como dos aristas dirigidas: $(u \to v)$ y $(v \to u)$.
   - **Justificación técnica:** En Colombia existen peajes de cobro en un solo sentido, tramos con tiempos asimétricos (ascenso vs descenso en cordillera) y eventuales cierres en un único sentido. Cuando una vía es simétrica, el CRUD crea/edita ambas direcciones automáticamente de forma opcional.

4. **Atributos de vértices y aristas:**
   - **Vértice:** `id_vertice`, `nombre`, `departamento`, `tipo_vertice`, `latitud`, `longitud`, `estado_conectividad`, `activo`.
   - **Arista dirigida:** `id_arista`, `id_origen`, `id_destino`, `nombre_corredor`, `tipo_via` (`troncal`, `secundaria`, `terciaria`), `distancia_km` ($\ge 0$), `tiempo_min` ($\ge 0$), `fuente_datos`, `estado_dato`, `lista_ids_peajes`, `activo`.

5. **Conexiones inexistentes, rutas desconectadas y costos no disponibles:**
   - **Conexión inexistente:** Simplemente no existe arista entre ambos vértices; nunca se agrega una arista ficticia.
   - **Rutas desconectadas:** Capitales insulares o sin enlace terrestre (p. ej. casos bajo verificación como San Andrés o Leticia) existen como vértices con grado 0 (o en componentes conexos aislados) y `estado_conectividad` explícito. Dijkstra detecta `dist[destino] == INF` e informa el motivo exacto al usuario.
   - **Costos no disponibles (tarifas pendientes de validación):** Si un peaje asociado a una arista carece de tarifa vigente para la categoría seleccionada (`valor_cop < 0` / `PENDIENTE_VALIDACION`), **nunca** se asume silenciosamente `0 COP` ni se certifica la ruta como económicamente óptima. Al consultar por criterio `COSTO`, el usuario puede elegir entre: (a) **Modo estricto (por defecto recomendado):** excluir aristas con peajes sin tarifa para garantizar un óptimo real sobre datos completos; o (b) **Modo exploratorio con advertencia:** permitir el paso marcando explícitamente el resultado como `COSTO_INCOMPLETO` y reportando el subtotal parcial más la lista exacta de peajes sin tarifa.

6. **Alcance y límites de la optimización vial:**
   - El grafo PERA modela una **red vial macro simplificada** compuesta por las capitales departamentales y un conjunto seleccionado de **intersecciones troncales auxiliares** (cruces donde se bifurcan corredores nacionales principales de INVÍAS/ANI).
   - Por tanto, **Dijkstra garantiza encontrar la ruta óptima dentro de la red vial modelada en el grafo PERA**, pero **no** debe afirmarse que necesariamente halle el óptimo absoluto de toda la red vial colombiana (que incluye miles de vías secundarias, terciarias y variantes urbanas no modeladas).
   - Las cifras orientativas de tamaño del grafo mencionadas en este documento (estimación de diseño: $|V| \approx 32\text{–}90$ vértices y $|E| \approx 100\text{–}300$ aristas dirigidas) son **estimaciones preliminares de diseño** y no datos reales confirmados; los valores exactos surgirán al cerrar la Etapa 1.

7. **Actualización dinámica de pesos:**
   - Modificar la distancia, el tiempo, el estado `activo` de una arista/vértice, el precio del combustible o una tarifa de peaje impacta inmediatamente el siguiente cálculo de Dijkstra sin reconstruir tablas redundantes.

### Diagrama de estructura del grafo (Listas de adyacencia multi-peso)

```mermaid
classDiagram
    class GrafoVial {
        -vertices: Lista de Vertice
        -adyacencia: ListaEnlazada de NodoArista por vertice
        +agregarVertice(v)
        +agregarArista(a)
        +desactivarVertice(id)
        +desactivarArista(id)
        +obtenerPeso(arista, criterio, perfil, catPeaje)
        +ejecutarDijkstra(origen, destino, criterio, perfil, catPeaje)
    }
    class Vertice {
        +id: int
        +nombre: string
        +departamento: string
        +tipo: string
        +latitud: double
        +longitud: double
        +conectividad: string
        +activo: bool
    }
    class NodoArista {
        +arista: AristaVial
        +siguiente: NodoArista*
    }
    class AristaVial {
        +id: int
        +origenId: int
        +destinoId: int
        +distanciaKm: double
        +tiempoMin: double
        +idsPeajes: Lista de int
        +activo: bool
    }
    GrafoVial "1" *-- "0..*" Vertice : contiene
    GrafoVial "1" *-- "0..*" NodoArista : listas de adyacencia
    NodoArista "1" *-- "1" AristaVial : almacena
    NodoArista "0..1" --> "0..1" NodoArista : siguiente
```

### Pseudocódigo de Dijkstra estructurado (sin `break`, `continue`, ternarios ni `return` prematuro)

```text
FUNCION ejecutarDijkstra(grafo, idOrigen, idDestino, criterio, perfil, catPeaje) -> ResultadoRuta:
    resultado <- crearResultadoVacio()
    idxOrigen <- buscarIndiceVertice(grafo, idOrigen)
    idxDestino <- buscarIndiceVertice(grafo, idDestino)

    SI idxOrigen == -1 O idxDestino == -1 O NO grafo.vertices[idxOrigen].activo O NO grafo.vertices[idxDestino].activo ENTONCES
        resultado.valido <- FALSO
        resultado.mensaje <- "Origen o destino inexistente o inactivo"
    SINO
        N <- cantidadVertices(grafo)
        dist[0..N-1] <- INFINITO
        visitado[0..N-1] <- FALSO
        prevVertice[0..N-1] <- -1
        prevArista[0..N-1] <- NULO

        dist[idxOrigen] <- 0.0
        cola <- crearColaPrioridadMin()
        insertar(cola, idxOrigen, 0.0)

        continuarBusqueda <- VERDADERO
        MIENTRAS NO estaVacia(cola) Y continuarBusqueda HACER
            actual <- extraerMinimo(cola)
            u <- actual.indiceVertice

            SI u == idxDestino ENTONCES
                continuarBusqueda <- FALSO
            SINO
                SI NO visitado[u] ENTONCES
                    visitado[u] <- VERDADERO
                    nodo <- grafo.adyacencia[u]

                    MIENTRAS nodo != NULO HACER
                        arista <- nodo.arista
                        v <- buscarIndiceVertice(grafo, arista.destinoId)

                        SI arista.activo Y v != -1 Y grafo.vertices[v].activo Y NO visitado[v] ENTONCES
                            peso <- obtenerPesoArista(grafo, arista, criterio, perfil, catPeaje)
                            SI peso >= 0.0 Y (dist[u] + peso < dist[v]) ENTONCES
                                dist[v] <- dist[u] + peso
                                prevVertice[v] <- u
                                prevArista[v] <- arista
                                insertar(cola, v, dist[v])
                            FIN SI
                        FIN SI
                        nodo <- nodo.siguiente
                    FIN MIENTRAS
                FIN SI
            FIN SI
        FIN MIENTRAS

        SI dist[idxDestino] < INFINITO ENTONCES
            resultado <- reconstruirYCalcularDesglose(grafo, prevVertice, prevArista, idxOrigen, idxDestino, perfil, catPeaje)
        SINO
            resultado.valido <- FALSO
            resultado.mensaje <- "No existe ruta terrestre disponible entre las ciudades seleccionadas"
        FIN SI
    FIN SI

    RETORNAR resultado
FIN FUNCION
```

> [!TIP]
> Observe que el pseudocódigo cumple desde el diseño con todas las reglas del curso: controla la parada temprana cuando se extrae `idxDestino` mediante la bandera `continuarBusqueda`, omite nodos ya visitados mediante `SI NO visitado[u]` en lugar de `continue`, y posee un único punto de salida `RETORNAR resultado`.

---

## 10. Algoritmos

Sea $V$ el conjunto de vértices (estimación de diseño: $|V| \approx 32\text{–}90$ incluyendo intersecciones troncales), $E$ el conjunto de aristas dirigidas (estimación de diseño: $|E| \approx 100\text{–}300$) y $P$ el conjunto de peajes.

| Algoritmo | Objetivo | Funcionamiento resumido | Complejidad Temporal | Complejidad Espacial | Justificación académica y técnica |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Construcción del grafo** | Cargar vértices, aristas y peajes en listas de adyacencia | Inserta vértices en tabla/vector indexado, valida extremos de cada arista, valida unicidad de peajes por sentido y enlaza cada `NodoArista` en la lista del origen. | $O(\|V\| + \|E\| + \|P\|)$ | $O(\|V\| + \|E\|)$ | Lineal respecto al tamaño de la red; ideal para grafos viales dispersos. |
| **2. Camino mínimo (Dijkstra con min-heap)** | Encontrar la ruta óptima **dentro de la red modelada** según distancia, tiempo o costo económico | Relajación voraz de aristas salientes desde el nodo no visitado de menor acumulado en un montículo binario mínimo. | $O((\|V\| + \|E\|) \log \|V\|)$ | $O(\|V\| + \|E\|)$ | Óptimo y exacto para grafos con pesos no negativos ($w(e) \ge 0$) y aditivos. |
| **3. Verificación de conectividad (BFS)** | Detectar capitales desconectadas y componentes conexos | Recorrido en anchura desde una capital troncal (ej. Bogotá) o conteo de componentes conexos sobre la red activa. | $O(\|V\| + \|E\|)$ | $O(\|V\|)$ | Permite reportar estadísticas reales de cobertura vial y detectar islas tras desactivar tramos. |
| **4. Cálculo de distancia de ruta** | Sumar kilómetros totales del camino reconstruido | Recorre la secuencia de aristas $[e_1, \dots, e_k]$ del camino y acumula $d = \sum d(e_i)$. | $O(k) \le O(\|V\|)$ | $O(k)$ | Determinístico, exacto y lineal en el número de tramos del viaje. |
| **5. Cálculo de tiempo de ruta** | Sumar minutos estimados del camino | Acumula $t = \sum t(e_i)$ y formatea en horas y minutos. | $O(k) \le O(\|V\|)$ | $O(k)$ | Consistente con el criterio $G_t$ y fácil de auditar tramo por tramo. |
| **6. Cálculo de costo económico y combustible** | Calcular costo de combustible, peajes y total | Combustible: $(d / r) \times p_L$. Peajes: suma aditiva de tarifas por arista. Total = combustible + peajes (marcando `COSTO_INCOMPLETO` si faltan tarifas). | $O(k + P_{\text{ruta}})$ | $O(P_{\text{ruta}})$ | Separa claramente el componente variable por kilómetro del componente discreto por peaje. |
| **7. Validación de unicidad de peajes por sentido** | Garantizar aditividad exacta dentro de Dijkstra (cero doble conteo) | Impide en carga CSV y en CRUD asociar un mismo `id_peaje` a más de una arista dirigida en el mismo sentido de cobro. | $O(\|E\| + \|P\|)$ en carga / $O(\|E\|)$ en CRUD | $O(\|P\|)$ | Corrige el riesgo de distorsión en Dijkstra: cada estación física se suma una única vez **durante** la relajación de aristas, no solo al final. |
| **8. Estadísticas descriptivas** | Calcular media, min, max, mediana, desv. estándar y frecuencias | Barrido de aristas/rutas/peajes activos; ordenamiento manual (MergeSort $O(n \log n)$) para mediana y percentiles/histogramas. | $O(n \log n)$ | $O(n)$ | Permite calcular mediana exacta e histogramas sin depender de librerías externas en C++98. |
| **9. Operaciones CRUD sobre el grafo** | Insertar, consultar, modificar, desactivar y eliminar nodos/aristas/peajes | Búsqueda por ID, actualización de campos, conmutación de bandera `activo` (borrado lógico) o desenlazado y `delete` de `NodoArista` (eliminación física con validación de referencias). | $O(\|V\| + \text{grado}(u))$ | $O(1)$ auxiliar | Protege integridad referencial y la invariante de unicidad de peajes. |

### Garantía de no negatividad y aditividad exacta en Dijkstra
- **Pesos no negativos:** Toda distancia ($d \ge 0$), tiempo ($t \ge 0$), costo de combustible ($\ge 0$) y tarifa de peaje confirmada ($\ge 0$) satisface estrictamente $w(e) \ge 0$, validando matemáticamente el uso de Dijkstra.
- **Invariante estructural de aditividad de peajes:** Eliminar peajes duplicados *únicamente después* de reconstruir la ruta no evita que Dijkstra tome decisiones incorrectas durante la búsqueda si un peaje se sumó en dos aristas distintas. Para garantizar que el peso económico $w_c(e)$ sea estrictamente aditivo **durante Dijkstra**, se establece la siguiente regla obligatoria de modelado y validación:
  - Cada estación física de peaje pertenece a **una única arista dirigida por sentido de cobro** (si es `UNIDIRECCIONAL`, se asocia a 1 sola arista dirigida; si es `BIDIRECCIONAL`, se asocia a 1 arista de ida $(u \to v)$ y 1 arista de vuelta $(v \to u)$).
  - Si una caseta está próxima a una intersección, se asigna exclusivamente al tramo exacto donde se ubica físicamente la caseta, nunca a dos tramos consecutivos del mismo sentido.
  - El validador de carga CSV y el CRUD bloquean cualquier asociación que viole esta unicidad. Con ello, en cualquier camino simple hallado por Dijkstra, cada peaje se contabiliza **exactamente una vez** tanto durante la optimización como en el desglose final.
- **Tarifas pendientes en $G_c$:** Si un peaje tiene tarifa `PENDIENTE_VALIDACION` (`valor_cop < 0`), el motor en **modo estricto** (por defecto en $G_c$) no relaja esa arista para no declarar falsamente como óptima una ruta con costo desconocido; en **modo exploratorio**, permite evaluarla pero etiqueta obligatoriamente la salida como `COSTO_INCOMPLETO (no certificada como óptima)` listando los peajes sin tarifa.

---

## 11. Modelo de datos

### Entidades y relaciones conceptuales

```mermaid
erDiagram
    CIUDADES ||--o{ TRAMOS_VIALES : "es origen de"
    CIUDADES ||--o{ TRAMOS_VIALES : "es destino de"
    TRAMOS_VIALES ||--o{ TRAMO_PEAJES : "contiene"
    PEAJES ||--o{ TRAMO_PEAJES : "se ubica en"
    PEAJES ||--o{ TARIFAS_PEAJE : "tiene tarifas"
    COMBUSTIBLES ||--o{ PERFILES_VEHICULARES : "usa tipo"
    CIUDADES ||--o{ HISTORIAL_CONSULTAS : "origen consulta"
    CIUDADES ||--o{ HISTORIAL_CONSULTAS : "destino consulta"
    PERFILES_VEHICULARES ||--o{ HISTORIAL_CONSULTAS : "perfil usado"
```

### Diccionario de datos resumido

| Entidad | Atributo | Tipo lógico | Oblig. | Validación / Restricción |
| :--- | :--- | :--- | :--- | :--- |
| **CIUDADES** (Vértices) | `id_ciudad` | Entero (PK) | Sí | Único, $> 0$ (código DIVIPOLA o ID estable) |
| | `nombre` | Texto(80) | Sí | No vacío |
| | `departamento` | Texto(80) | Sí | No vacío |
| | `tipo_vertice` | Enum Texto | Sí | `CAPITAL` o `INTERSECCION` |
| | `latitud` / `longitud` | Real | Sí | Lat $[-4.5, 13.8]$, Lon $[-82.0, -66.5]$ (rango Colombia) |
| | `estado_conectividad` | Enum Texto | Sí | `CONECTADA_TRONCAL`, `CONEXION_SECUNDARIA`, `CONEXION_PARCIAL`, `SIN_CONEXION_TERRESTRE`, `PENDIENTE_VERIFICACION` |
| | `fuente_coordenadas` | Texto(100) | Sí | Ej. `IGAC`, `DANE`, `OSM`, `PENDIENTE_VALIDACION` |
| | `activo` | Booleano | Sí | `1` activo, `0` desactivado |
| **TRAMOS_VIALES** (Aristas) | `id_tramo` | Entero (PK) | Sí | Único, $> 0$ |
| | `id_origen` / `id_destino` | Entero (FK) | Sí | Existen en `CIUDADES`, `id_origen != id_destino` |
| | `nombre_corredor` | Texto(120) | Sí | Ej. `Ruta Nacional 45 - Troncal del Magdalena` |
| | `tipo_via` | Enum Texto | Sí | `TRONCAL`, `SECUNDARIA`, `TERCIARIA` |
| | `distancia_km` | Real | Sí | $> 0.0$ |
| | `tiempo_estimado_min` | Real | Sí | $> 0.0$ |
| | `fuente_datos` / `estado_dato` | Texto(80) | Sí | `OFICIAL`, `CARTOGRAFICO_OSM`, `ESTIMACION_TECNICA`, `PENDIENTE_VALIDACION` |
| | `activo` | Booleano | Sí | `1` o `0` |
| **GEOMETRIAS_TRAMOS** *(Auxiliar cartográfica, 1:0..1 con `TRAMOS_VIALES`)* | `id_tramo` | Entero (PK, FK) | Sí | Referencia a `TRAMOS_VIALES(id_tramo)` (`ON UPDATE CASCADE ON DELETE CASCADE`) |
| | `geometria_json` | Texto | Sí | Arreglo JSON `[[lat, lon], ...]` simplificado (consumido solo por Python vía `GET /api/datos?entidad=geometrias_tramos`) |
| | `fuente_geometria` | Texto(120) | Sí | Atribución y método cartográfico (ej. `OpenStreetMap / OSRM + Douglas-Peucker`) |
| **PEAJES** | `id_peaje` | Entero (PK) | Sí | Único, $> 0$ |
| | `nombre` | Texto(100) | Sí | No vacío |
| | `departamento` | Texto(80) | Sí | No vacío |
| | `corredor_vial` | Texto(120) | No | Referencia vial |
| | `concesion` | Texto(120) | No | Concesionario o `INVIAS` |
| | `latitud` / `longitud` | Real | No | Rango Colombia (opcional en C++, requerida para marcador en mapa Python) |
| | `sentido_cobro` | Enum Texto | Sí | `BIDIRECCIONAL`, `UNIDIRECCIONAL` *(operativo; cuando `estado_dato = PENDIENTE_VALIDACION`, indica sentido provisional pendiente de ratificación contractual)* |
| | `fuente` / `estado_dato` | Texto(80) | Sí | Fuente documental + `OFICIAL`, `CARTOGRAFICO_OSM`, `ESTIMACION_TECNICA`, `PENDIENTE_VALIDACION` |
| | `activo` | Booleano | Sí | `1` o `0` |
| **TARIFAS_PEAJE** | `id_tarifa` | Entero (PK) | Sí | Único |
| | `id_peaje` | Entero (FK) | Sí | Existe en `PEAJES` |
| | `categoria` | Texto(10) | Sí | Etiqueta oficial exacta de la concesión (`I..V`, `I..VII` o `I, IIA, IIB, IIC, III..V`; único junto con `id_peaje`) |
| | `valor_cop` | Real | Sí | $\ge 0.0$ (`-1` solo si estado es `PENDIENTE_VALIDACION`) |
| | `fecha_vigencia` | Fecha ISO | Sí | `YYYY-MM-DD` |
| | `fuente` | Texto(120) | Sí | Resolución o concesionario |
| **TRAMO_PEAJES** | `id_tramo` / `id_peaje` | Entero (PK, FK) | Sí | Asocia un peaje a la arista dirigida en la que se cobra |
| | `orden_en_tramo` | Entero | Sí | $\ge 1$ (orden secuencial desde origen a destino) |
| **COMBUSTIBLES** | `id_combustible` | Entero (PK) | Sí | Único |
| | `nombre` | Texto(50) | Sí | `Gasolina Corriente`, `Gasolina Extra`, `ACPM / Diesel` |
| | `precio_cop_litro` | Real | Sí | $> 0.0$ (unidad canónica obligatoria: COP/L) |
| | `unidad_origen` | Texto(20) | Sí | `GALON_US` o `LITRO` (para trazabilidad de conversión) |
| | `fecha_actualizacion` | Fecha ISO | Sí | `YYYY-MM-DD` |
| | `fuente` / `estado_dato` | Texto(100) | Sí | `CREG / MinMinas`, `OFICIAL`, `PENDIENTE_VALIDACION` |
| **PERFILES_VEHICULARES** | `id_perfil` | Entero (PK) | Sí | Único |
| | `nombre` | Texto(80) | Sí | Ej. `Automovil promedio de gasolina` |
| | `id_combustible` | Entero (FK) | Sí | Existe en `COMBUSTIBLES` |
| | `rendimiento_km_l` | Real | Sí | $> 0.0$ (`ESTIMACION_TECNICA` documentada) |
| | `categoria_peaje_sugerida` | Texto(30) | Sí | Código de clase física (`LIVIANO_2E`, `BUS_2E`) o `SELECCION_OBLIGATORIA` para perfiles genéricos de carga |
| | `fuente_rendimiento` | Texto(120) | Sí | Ficha técnica / metodología / `ESTIMACION_TECNICA` |
| | `activo` | Booleano | Sí | `1` o `0` |
| **HISTORIAL_CONSULTAS** | `id_consulta` | Entero (PK) | Sí | Autoincremental |
| | `fecha_hora` | Texto ISO | Sí | `YYYY-MM-DD HH:MM:SS` |
| | `id_origen` / `id_destino` | Entero (FK) | Sí | Ciudades consultadas |
| | `criterio` | Texto(20) | Sí | `DISTANCIA`, `TIEMPO`, `COSTO` |
| | `id_perfil` / `categoria_peaje` | Entero / Texto(30) | Sí | Perfil energético y código de clase física aplicada en el cálculo |
| | `distancia_km`, `tiempo_min`, `costo_comb_cop`, `costo_peajes_cop`, `costo_total_cop` | Real | Sí | Resultados registrados para estadísticas |

### Esquema relacional SQLite compartido (`Persistencia/pera.db`)
`RepositorioSQLite` (accedido exclusivamente desde el modo servidor `--api` del backend Python) administrará las **8 tablas principales del dominio** más la **tabla cartográfica auxiliar `geometrias_tramos`** (Alternativa A — persistencia en SQLite: clave primaria y foránea `id_tramo` 1:0..1 hacia `tramos_viales(id_tramo)` con `ON UPDATE CASCADE ON DELETE CASCADE`, importada desde `datos_iniciales/geometrias_tramos.csv` durante `importar_semilla_csv()`, consultable únicamente por Python mediante `GET /api/datos?entidad=geometrias_tramos` y excluida de `POST /api/datos/lote`; cuando un tramo manual no posee fila en `geometrias_tramos`, el visor Python traza un segmento directo de respaldo entre origen y destino) en `Persistencia/pera.db` en modo **WAL (`PRAGMA journal_mode = WAL`)** con `PRAGMA foreign_keys = ON`, claves primarias, claves foráneas con `ON UPDATE CASCADE` y `ON DELETE RESTRICT` en las 8 tablas principales (impidiendo eliminaciones que comprometan la integridad referencial y devolviendo `ELIMINACION_RESTRINGIDA`), restricciones `CHECK` sobre positividad de distancias/tiempos/tarifas y restricciones `UNIQUE` (`UNIQUE(id_peaje, categoria)`, `UNIQUE(id_origen, id_destino, nombre_corredor)` y validación de unicidad de peajes por sentido en `tramo_peajes`). Se incluirá obligatoriamente la tabla `metadatos_sistema` (`clave`, `valor`) para registrar la versión del esquema, la fecha de última importación inicial y la persistencia obligatoria de `revision_datos` (actualizada atómicamente en el mismo `COMMIT` de cada escritura confirmada). Asimismo, si el equipo aprueba la Alternativa A (`P-10`), las tablas de dominio incorporarán la columna interna `ultima_revision_modificacion` y la tabla auxiliar interna **`registro_eliminaciones`** (*tombstones*: `id_eliminacion`, `entidad`, `clave_logica`, `id_registro_original`, `revision_eliminacion`, `fecha_hora`) actualizada en el mismo `COMMIT` de cada `DELETE` físico para detectar eliminaciones concurrentes.

### Estructuras temporales del backend y archivos CSV de importación inicial
- **Seguimiento en memoria del backend (no persistente en tablas del dominio):** El backend mantiene estructuras en memoria protegidas por exclusión mutua para el registro temporal de solicitudes FIFO (`id_solicitud`, `estado`, `resultado`, `detalle`, `timestamp_fin`, con purga automática a los **5 minutos de finalización**) y el estado de los aplicativos clientes (`state_cpp`, `state_py`, `ultimo_heartbeat_cpp`, `ultimo_heartbeat_py`).
- **Fuente CSV de inicialización (`datos_iniciales/*.csv`):** Conserva los 8 archivos planos CSV delimitados por `;` en UTF-8 sin BOM (`ciudades.csv`, `tramos_viales.csv`, `geometrias_tramos.csv`, `peajes.csv`, `tarifas_peaje.csv`, `tramo_peajes.csv`, `combustibles.csv`, `perfiles_vehiculares.csv`) utilizados durante la inicialización inicial del backend hacia `Persistencia/pera.db`, así como para exportación de respaldos legibles. Si un archivo inicial falta o contiene líneas corruptas, el backend reporta las advertencias y conserva íntegra la base de datos. Cualquier operación futura de reinicialización o importación solicitada por el usuario desde los aplicativos permanece sujeta a la decisión pendiente `P-09`.

---

# PARTE III. DATOS REALES Y CARTOGRAFÍA

## 12. Dataset geográfico

### Alcance territorial de Colombia
Colombia se organiza en **32 departamentos y Bogotá, Distrito Capital**. Es fundamental precisar una particularidad político-administrativa: **Bogotá D.C. es simultáneamente el Distrito Capital y la capital del departamento de Cundinamarca**. Por lo tanto:
- Existen **32 capitales departamentales únicas** (incluyendo Bogotá D.C. como capital de Cundinamarca y Distrito Capital).
- No deben crearse dos vértices duplicados ("Bogotá D.C." y "Bogotá - Cundinamarca"); se representa como **un único vértice** con atributo descriptivo `Cundinamarca / Bogotá D.C.` para evitar rutas de longitud 0 o distorsión en estadísticas.

### Criterios de validación de coordenadas y conectividad
1. **Fuente de coordenadas:** Priorizar centroides urbanos oficiales de cabeceras municipales del **DANE (DIVIPOLA)** o **IGAC**, validados contra la red vial de OpenStreetMap (punto sobre vía principal urbana para que el enrutamiento no caiga en ríos o áreas no transitables).
2. **Estado consolidado (Cierre Etapa 1 — `2026-11-22`):** Las **32 capitales departamentales** (códigos DIVIPOLA enteros `5001`–`99001`, incluyendo correcciones verificadas de Arauca y Medellín) y las **2 intersecciones auxiliares troncales** (`100001` Cruce Bosconia RN 45/RN 80 y `100002` Ye de Ciénaga RN 45/RN 90, extraídas vía Overpass API ODbL) se encuentran consolidadas y validadas en `datos_iniciales/ciudades.csv` (`34` vértices totales, 100 % dentro del rango geográfico de Colombia). Se clasificaron `24` capitales y `2` intersecciones como `CONECTADA_TRONCAL`, `3` capitales como `CONEXION_SECUNDARIA` (Quibdó, Mocoa y San José del Guaviare) y `5` capitales como `SIN_CONEXION_TERRESTRE` con grado cero obligatorio (San Andrés, Leticia, Inírida, Mitú y Puerto Carreño).
3. **Clasificación obligatoria de conectividad terrestre:** Cada capital debe llevar un estado verificado antes de construir aristas:
   - `CONECTADA_TRONCAL`: Conectada de forma permanente a la Red Vial Nacional pavimentada/troncal.
   - `CONEXION_SECUNDARIA`: Conectada por vías secundarias, terciarias o de transitabilidad estacional/restringida.
   - `CONEXION_PARCIAL`: Solo posee red vial interna o tramos locales desconectados del resto de la red nacional.
   - `SIN_CONEXION_TERRESTRE`: Acceso exclusivamente aéreo, marítimo o fluvial hacia el resto del país.
   - `PENDIENTE_VERIFICACION`: Aún sin verificación cartográfica definitiva.

### Casos geográficos especiales que requieren verificación obligatoria
Sin afirmar de antemano su estado definitivo sin validación cartográfica formal, las siguientes capitales deben auditarse de forma prioritaria en la Etapa 1 (contrastando INVÍAS, IGAC y OpenStreetMap):
- **San Andrés** (Archipiélago de San Andrés, Providencia y Santa Catalina): Caso insular — verificar clasificación como `SIN_CONEXION_TERRESTRE` con la red continental.
- **Leticia** (Amazonas): Caso amazónico fronterizo — verificar aislamiento terrestre respecto a la red nacional y acceso predominante aéreo/fluvial.
- **Mitú** (Vaupés): Caso amazónico — verificar ausencia o carácter puramente local de red vial terrestre.
- **Inírida** (Guainía): Caso amazónico/orinoquense — verificar acceso predominantemente fluvial/aéreo frente a eventuales trochas no troncales.
- **Puerto Carreño** (Vichada): Caso orinoquense — verificar transitabilidad real (vías terciarias/trochas estacionales sin pavimentar vs acceso fluvial/aéreo) y decidir con criterio documentado si se clasifica como `CONEXION_SECUNDARIA` estacional o `SIN_CONEXION_TERRESTRE` para automóvil particular.
- **Otros casos fronterizos/periféricos a revisar:** Quibdó, Mocoa, Florencia, San José del Guaviare, Arauca y Yopal (verificar estado de corredores troncales reales y posibles limitaciones cartográficas en OSM).

---

## 13. Red vial y enrutamiento

### Separación estricta de los 6 componentes cartográficos
Para evitar confusiones arquitectónicas y poder defender el proyecto con claridad, PERA distingue explícitamente:

1. **Datos cartográficos:** Cartografía base de carreteras, nodos y límites geográficos (fuente: OpenStreetMap vía extracto Colombia de Geofabrik).
2. **Visualizador de mapas:** Biblioteca que dibuja el mapa base (*tiles*), marcadores y polilíneas en pantalla (tecnología: Folium generando Leaflet HTML/JS).
3. **Motor de enrutamiento:** Software especializado que calcula trayectos sobre los millones de segmentos microscópicos de OSM (ej. OSRM o GraphHopper).
4. **Grafo académico PERA:** Estructura de datos propia (estimación de diseño: $|V| \approx 32\text{–}90$ nodos entre capitales e intersecciones troncales y sus tramos viales reales) sobre la cual corre **nuestro Dijkstra** en C++98 y Python. Dijkstra calcula la ruta óptima **dentro de esta red vial modelada**, la cual representa de forma razonable los corredores nacionales principales sin pretender abarcar cada vía terciaria o variante urbana del país.
5. **Geometría de ruta:** Secuencia simplificada de coordenadas `(lat, lon)` asociada a cada arista del grafo PERA para dibujar curvas reales de carretera sobre el mapa.
6. **Datos de peajes:** Catálogo tabular independiente (ANI/INVÍAS/concesiones) asociado a aristas dirigidas.

### Cómo se construye el grafo académico con datos viales reales
1. **Identificación de topología macro:** A partir del mapa de la Red Vial Nacional (INVÍAS) y OSM, se seleccionan las capitales conectadas y los **nodos de intersección troncal** donde se bifurcan rutas importantes (evitando aristas "directas" artificiales que oculten bifurcaciones reales).
2. **Extracción tramo a tramo (offline):** Por cada par de nodos adyacentes $(u, v)$ en la red macro, se consulta una sola vez el motor de enrutamiento sobre la red vial de Colombia para obtener:
   - Distancia real por carretera (`distancia_km`).
   - Tiempo base estimado por carretera (`tiempo_estimado_min`).
   - Geometría real del tramo, simplificada con algoritmo Douglas-Peucker para reducir peso sin perder fidelidad visual a escala nacional (`geometrias_tramos.csv`).
3. **Ejecución autónoma en PERA:** Una vez poblado `datos_iniciales/`, **ni C++98 ni Python necesitan llamar a una API de enrutamiento para decidir la ruta óptima**. Dijkstra decide qué secuencia de tramos minimiza distancia, tiempo o costo económico, y Python concatena las geometrías locales de los tramos ganadores para trazar la ruta completa en Folium.
4. **Consolidación piloto y limitación cartográfica documentada (Cierre Etapa 1 — `2026-11-22`):** Se extrajeron homogéneamente mediante OSRM (`router.project-osrm.org`, perfil `driving`, atribución `OpenStreetMap / OSRM (ODbL, 2026-11-22)`) los **20 tramos dirigidos** (`id_tramo = 1..20`, dos subredes piloto: Centro–Orinoquía y Caribe) en `datos_iniciales/tramos_viales.csv` (`estado_dato = CARTOGRAFICO_OSM`) y sus **20 geometrías simplificadas** (Douglas–Peucker `epsilon = 0.001°`) en `datos_iniciales/geometrias_tramos.csv`. **Anomalía cartográfica OSM documentada sin alteración manual:** en el tramo `12` (`Ye de Ciénaga -> Cruce Bosconia`, RN 45 sentido sur), OpenStreetMap presenta un corte/etiquetado `oneway` en la calzada sur a la altura del sector Algarrobo / Loma del Bálsamo (entre `10.3911, -74.1110` y `10.2980, -74.0391`), obligando a OSRM a un desvío rural de `8,76 km` (`153.97 km / 159.4 min` frente a `137.64 km / 121.2 min` en el tramo `11`, asimetría `11,9 %`). Conforme al principio de no inventar ni forzar simetría artificialmente, se conservan exactamente los resultados devueltos por OSRM dejando registrada esta limitación cartográfica.

---

## 14. Comparación cartográfica

| Tecnología | Rol real | Integración Python | Cobertura Colombia / Calidad vial | Geometrías de ruta | Peajes / Tarifas | Costo y límites | Licencia | Uso offline | Complejidad | Adecuación PERA |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **OpenStreetMap + Geofabrik** | Datos cartográficos | Indirecta (extracto `.osm.pbf`) | Muy buena en troncales nacionales; variable en vías terciarias | Provee la red base para generarlas | Etiquetas `barrier=toll_booth` incompletas; **no trae tarifas oficiales** | Gratuito (respetar políticas de descarga) | ODbL (requiere atribución) | Total (extracto local) | Baja–Media | **Excelente** como fuente base de red vial |
| **Folium / Leaflet** | Visualizador de mapas | Nativa en Python (`folium`) | Usa *tiles* OSM/CartoDB con buena cobertura de Colombia | **No calcula rutas**; solo dibuja polilíneas recibidas | Solo dibuja marcadores si se le entregan datos | Gratuito (sin sobrecargar servidores públicos de tiles) | MIT (Folium) / BSD-2 (Leaflet) | Parcial (geometrías offline; tiles requieren red o caché) | Muy baja | **Excelente** (mencionada en el enunciado) |
| **OSRM** | Motor de enrutamiento | Vía API HTTP local/remota (`requests` en preproceso) | Basado en OSM; alta velocidad | Sí (GeoJSON / Polyline) | No provee tarifas de peajes | Gratuito (self-hosted); demo pública no apta para producción | BSD-2 | Total en instancia local (Docker) | Media (Docker local) | **Muy buena** para preprocesamiento tramo a tramo |
| **GraphHopper** | Motor de enrutamiento | Vía API HTTP local o nube (plan gratuito limitado) | Basado en OSM; soporta perfiles de vehículo personalizables | Sí (GeoJSON / Polyline) | Detecta tags de peaje OSM si existen, sin tarifas COP | Open source local gratis; API nube con límite diario | Apache 2.0 | Total en instancia local (Java) | Media (requiere Java) | **Muy buena** alternativa a OSRM |
| **Valhalla** | Motor de enrutamiento | Vía API HTTP local | Basado en OSM; buen modelado de elevación/costos | Sí | Sin tarifas oficiales de Colombia | Gratuito (self-hosted) | MIT | Total local | Media–Alta (compilación/Docker más exigente) | Sobredimensionado para 3.er semestre |
| **openrouteservice (ORS)** | Servicio / motor de enrutamiento | SDK Python o API REST | Basado en OSM | Sí | Etiqueta `tollways` parcial, sin tarifas COP | Plan gratuito con cuota diaria de solicitudes; requiere API key | GPL-3 / Términos de uso API | Requiere internet (salvo despliegue propio complejo) | Baja (API) | **Buena** como alternativa rápida sin Docker para preprocesar los ~100–200 tramos iniciales |
| **Google Maps Platform** | Datos + Motor + Visualizador comercial | API REST (`googlemaps`) / JS | Excelente cobertura vial y tiempos con tráfico histórico | Sí (restricciones estrictas de almacenamiento en caché!) | Algunas rutas muestran peajes estimados, cobertura limitada/no auditable | De pago tras crédito mensual; requiere tarjeta de crédito y cuenta de facturación | Propietaria (prohíbe almacenar geometrías/datos permanentemente en BD propia) | Nulo (prohibido cachear datos) | Media (facturación + cuotas) | **No recomendada**: viola requisitos de offline, almacenamiento local en grafo propio y presupuesto estudiantil |

### Recomendación final cartográfica
- **Stack seleccionado:** **OpenStreetMap (atribución ODbL)** como fuente vial + **openrouteservice (API gratuita en fase de preprocesamiento de tramos)** u **OSRM local vía Docker** para extraer una única vez las distancias, tiempos base y geometrías simplificadas de cada arista de la red macro + **Folium/Leaflet** como visualizador interactivo en Python.
- **Justificación contra Google Maps:** Google Maps Platform exige tarjeta de crédito y sus términos de servicio prohíben almacenar de forma persistente distancias y geometrías en una base de datos propia para alimentar un motor propio. OpenStreetMap + Folium + preprocesamiento con OSRM/ORS es 100 % legal bajo ODbL (con atribución visible), gratuito, reproducible y mantiene al grafo académico PERA como el verdadero motor de optimización.

---

## 15. Modelo de peajes

### Estructura de datos y modelo definitivo de clasificación física (Opción 2 — Aprobado en Cierre Etapa 1)
El modelo separa la **estación de peaje** (`PEAJES`) de sus **tarifas oficiales exactas por etiqueta** (`TARIFAS_PEAJE`) y de su **ubicación en la red dirigida** (`TRAMO_PEAJES`). Debido a que en Colombia coexisten tres esquemas tarifarios incompatibles entre concesiones (`5 categorías I..V`, `7 categorías I..VII` y `7 categorías con subcategorías IIA/IIB/IIC`), PERA adopta formalmente la **separación en tres capas**:
1. **Perfil energético (`PERFILES_VEHICULARES`):** define exclusivamente combustible y rendimiento (`km/L`).
2. **Clase física del vehículo (catálogo cerrado MVP):** describe la configuración física del vehículo, independiente de la numeración romana particular de cada concesión:

| Código de clase física | Definición física (MVP) |
| :--- | :--- |
| `LIVIANO_2E` | Automóvil, campero o camioneta |
| `BUS_2E` | Bus o buseta convencional de 2 ejes |
| `CAMION_2E_PEQUENO` | Camión rígido de 2 ejes, PBV menor a `10,1 t` |
| `CAMION_2E_GRANDE` | Camión rígido de 2 ejes, PBV igual o superior a `10,1 t` |
| `CARGA_3_4E` | Vehículo de carga de 3 o 4 ejes *(incluye buses de 3 o 4 ejes cuando la definición tarifaria de la concesión así lo establezca, ej. Yuma)* |
| `CARGA_5E` | Vehículo de carga de 5 ejes |
| `CARGA_6E` | Vehículo de carga de exactamente 6 ejes |

3. **Esquema tarifario por estación (`ESQUEMA_5_CAT`, `ESQUEMA_7_CAT`, `ESQUEMA_7_SUB_II`):** deducido determinísticamente del conjunto exacto de etiquetas presentes en `tarifas_peaje.csv` para cada `id_peaje` (sin modificar las etiquetas oficiales de las concesiones ni los encabezados congelados).
   - **Nota sobre el umbral `10,1 t`:** verificado literalmente en fuente oficial primaria para **Coviandina** y **Covioriente** (`III = C2p < 10,1 t`, `IV = C2G >= 10,1 t`), y **adoptado como referencia operativa del MVP** para distinguir camión pequeño vs grande de 2 ejes en concesiones cuyas páginas web no publican dicho umbral numérico (**Ruta Costera** `III`/`IV` y **Ruta Magdalena Sierra Mar** `IIB`/`IIC`).
   - **Exclusiones expresas del MVP:** motocicletas, vehículos de residentes, tarifas especiales diferenciales (`IE`–`VIIE`), descuentos de telepeaje y cobro por eje adicional (`EA` para 7+ ejes).

### Matriz tarifaria final y nivel de evidencia por concesión (corte `2026-11-22`)

Estados de evidencia obligatorios:
- **`VERIFICADA_OFICIAL`:** correspondencia respaldada directamente por página, tabla o resolución oficial primaria.
- **`ADOPTADA_MVP`:** equivalencia adoptada expresamente por el equipo para el MVP por coherencia con el esquema de la concesión, sin confirmación textual específica en el portal consultado.
- **`NO_VERIFICADA`:** evidencia oficial insuficiente o contradictoria en prensa secundaria.

| Concesión (peajes piloto) | Esquema | `LIVIANO_2E` | `BUS_2E` | `CAMION_2E_PEQUENO` | `CAMION_2E_GRANDE` | `CARGA_3_4E` | `CARGA_5E` | `CARGA_6E` | Fuente oficial / vigencia |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Autovía BTS** (`9..11`) | `5_CAT` | `I` *(VO)* | `II` *(VO)* | `II` *(VO)* | `II` *(VO)* | `III` *(VO)* | `IV` *(VO)* | `V` *(VO)* | `autoviabts.com/peajes/` (`2026-01-16`) |
| **Yuma** (`12..14`) | `5_CAT` | `I` *(VO)* | `II` *(VO)* | `II` *(VO)* | `II` *(VO)* | `III` *(VO)* | `IV` *(VO)* | `V` *(VO)* | `yuma.com.co/peajes-y-tarifas/` (`2026-01-20`) |
| **Autopistas del Caribe** (`20..21`) | `5_CAT` | `I` *(VO)* | `II` *(VO)* | `II` *(VO)* | `II` *(VO)* | `III` *(VO)* | `IV` *(VO)* | `V` *(VO)* | Clasif. física: Res. MinTransporte `20263040027835/2026`; montos `2026-01-10`: corte ANI/prensa |
| **Ruta Costera** (`17..19`) | `7_CAT` | `I` *(VO)* | `II` *(VO)* | `III` *(VO/AM\*)* | `IV` *(VO/AM\*)* | `V` *(VO)* | `VI` *(VO)* | `VII` *(VO)* | `rutacostera.co/peajes/` (`2026-01-16` a `2027-01-15`) |
| **Ruta Magdalena Sierra Mar** (`15..16`) | `7_SUB_II` | `I` *(VO)* | `IIA` *(VO)* | `IIB` *(VO/AM\*)* | `IIC` *(VO/AM\*)* | `III` *(VO)* | `IV` *(VO)* | `V` *(VO)* | `rmsierramar.com.co/servicios/peajes/` (`2026-01-09`) |
| **Covioriente** (`4..6`) | `7_CAT` | `I` *(VO)* | `II` *(VO)* | `III` *(VO)* | `IV` *(VO)* | `V` *(AM)* | `VI` *(AM)* | `VII` *(AM)* | `covioriente.co/tarifas-peajes-2026/` y ABC TED Res. `1070/2015` (2026) |
| **Coviandina** (`1..3`) | `7_CAT` | `I` *(AM)* | `II` *(AM)* | `III` *(VO)* | `IV` *(VO)* | `V` *(AM)* | `VI` *(AM)* | `VII` *(AM)* | `coviandina.com/ubicacion-y-tarifas` (`2026-01-16`) |
| **Accenorte** (`7..8`) | `7_CAT` | `I` *(AM)* | `II` *(NV)* | `III` *(NV)* | `IV` *(NV)* | `V` *(NV)* | `VI` *(NV)* | `VII` *(NV)* | `accenorte.com/peajes`, Res. `20253040016965/2025`, ANI (`2026-07-01`); sin texto de clasif. física `II..VII` |

*Convenciones de celda:* **`VO`** = `VERIFICADA_OFICIAL`; **`AM`** = `ADOPTADA_MVP`; **`VO/AM*`** = etiqueta verificada oficialmente en la concesión, umbral `10,1 t` (y precisión de 2 ejes en Sierra Mar) adoptado como referencia MVP; **`NV`** = `NO_VERIFICADA`.

### Regla obligatoria de protección contra correspondencias `NO_VERIFICADA` y tarifas pendientes
- **Ninguna correspondencia en estado `NO_VERIFICADA` puede utilizarse silenciosamente para calcular costos** (en el piloto actual: categorías `II` a `VII` en **Accenorte — `7` Andes y `8` Unisabana**).
- **Nunca** se sustituye una categoría faltante o no verificada por otra de menor valor.
- En el criterio económico $G_c$:
  - **Modo estricto (por defecto):** si cualquier estación asociada a la arista tiene correspondencia `NO_VERIFICADA`, `ESQUEMA_NO_RECONOCIDO` o tarifa ausente (`valor_cop < 0`) para la clase física consultada, la arista se **bloquea** (no se relaja) para impedir certificar falsamente una ruta como óptima.
  - **Modo exploratorio:** permite evaluar la arista pero etiqueta obligatoriamente el resultado como **`COSTO_INCOMPLETO`**, identificando expresamente la estación (`id_peaje`, `nombre`) y la correspondencia pendiente.

### Metodología de asociación peaje–ruta y garantía de aditividad en Dijkstra
1. **Invariante de unicidad por sentido (garantía dentro de Dijkstra):** Durante la construcción del dataset y en toda operación CRUD, cada estación física de peaje se vincula en `tramo_peajes` a **una única arista dirigida por sentido de cobro**. Si el peaje es bidireccional, se vincula a 1 única arista de ida $(u \to v)$ y 1 única arista de vuelta $(v \to u)$; si es unidireccional, se vincula únicamente a la arista del sentido en que cobra. Nunca se asocia el mismo `id_peaje` a dos tramos consecutivos del mismo sentido, asegurando que el peso económico $w_c(e)$ sea estrictamente aditivo **durante la ejecución de Dijkstra** y evitando distorsiones al comparar rutas.
2. **Validación geométrica (en preparación de datos):** Para los 10 peajes georreferenciados del Caribe (`12..21`), se verificó proximidad real $\le 2{,}3\text{ km}$ contra las polilíneas OSRM de sus corredores (incluyendo desambiguación de `Galapa (La Cordialidad)` frente a la Circunvalar de la Prosperidad). `Papiros` (`17`) permanece en el catálogo pero excluido de los tramos interurbanos `17`/`18` por el beneficio oficial de paso libre por 12 h tras pagar `Puerto Colombia` (`18`).
3. **Consolidación y pendientes aceptados (Cierre Etapa 1 — `2026-11-22`):**
   - `datos_iniciales/peajes.csv` (`21` estaciones), `tarifas_peaje.csv` (`131` tarifas vigentes 2026) y `tramo_peajes.csv` (`36` asociaciones dirigidas) se encuentran validados con 0 errores de integridad.
   - **Coordenadas pendientes (aceptadas hasta Etapa 5):** las 11 estaciones de Centro–Orinoquía (`1..11`) conservan `latitud` y `longitud` vacías (`NULL` en SQLite; opcionales en C++98) por *timeout* en servidores públicos de Overpass; su extracción queda programada como actividad obligatoria antes del cierre de la **Etapa 5**.
   - **Sentidos de cobro en `PENDIENTE_VALIDACION` (`18/21` estaciones):** Covioriente (`4, 5, 6`) tiene sentido bidireccional confirmado como `OFICIAL`; las 18 estaciones restantes conservan su sentido operativo provisional en `sentido_cobro` (coherente con `tramo_peajes.csv`) marcado con `estado_dato = PENDIENTE_VALIDACION` hasta su ratificación en anexos contractuales (antes del cierre de la **Etapa 6**).

---

## 16. Modelo de combustible y vehículos

### Fórmula base y disciplina estricta de unidades
$$\text{Costo}_{\text{combustible}} = \left(\frac{\text{Distancia}_{\text{km}}}{\text{Rendimiento}_{\text{km/L}}}\right) \times \text{Precio}_{\text{COP/L}}$$

- **Regla de unidades:** El núcleo de cálculo de ambos programas opera **exclusivamente en litros** (`km/L` y `COP/L`).
- En Colombia los precios de referencia oficiales (Ministerio de Minas y Energía / CREG) suelen publicarse en **COP por galón estadounidense (US gal)**. Por tanto, el sistema incluirá un conversor explícito y documentado únicamente en el módulo de registro/actualización de precios:
  $$\text{Precio}_{\text{COP/L}} = \frac{\text{Precio}_{\text{COP/galón\_US}}}{3.785411784}$$
- Todo precio de combustible almacena obligatoriamente `fecha_actualizacion`, `fuente` y `estado_dato`. **Ningún precio sin validar se presenta como cifra oficial.**

- **Precios consolidados (`datos_iniciales/combustibles.csv`, vigencia `2026-11-01`, `OFICIAL` — CREG / MinMinas promedio PVP 13 ciudades):**
  - `1` **Gasolina Corriente:** `15.886 COP/galón US` $\to$ **`4196.64 COP/L`**.
  - `2` **ACPM / Diésel:** `11.320 COP/galón US` $\to$ **`2990.43 COP/L`**.

### Perfiles vehiculares consolidados (Cierre Etapa 1 — `datos_iniciales/perfiles_vehiculares.csv`)
Los **4 perfiles vehiculares** conservan su función exclusiva de definir combustible y rendimiento energético (`ESTIMACION_TECNICA`, no mediciones oficiales gubernamentales), acoplados con el catálogo de clases físicas de la Sección 15:

| ID | Perfil vehicular | Combustible | Rendimiento (`km/L`) | Tipo de dato | Clase física asociada (`categoria_peaje_sugerida`) | Regla de selección en consulta `G_c` |
| :---: | :--- | :--- | :---: | :---: | :--- | :--- |
| `1` | Automóvil promedio de gasolina | Gasolina Corriente (`1`) | `13.5` | `ESTIMACION_TECNICA` | `LIVIANO_2E` | Asignación automática (EPA/ICCT autopista 12–15 km/L). |
| `2` | Camioneta/SUV de gasolina | Gasolina Corriente (`1`) | `10.0` | `ESTIMACION_TECNICA` | `LIVIANO_2E` | Asignación automática (EPA/ICCT autopista 8–12 km/L). |
| `3` | Bus intermunicipal diésel (2 ejes) | ACPM / Diésel (`2`) | `5.0` | `ESTIMACION_TECNICA` | `BUS_2E` | Asignación automática, delimitado expresamente como **bus intermunicipal estándar de 2 ejes** (~5 km/L autopista). |
| `4` | Camión de carga diésel | ACPM / Diésel (`2`) | `4.5` | `ESTIMACION_TECNICA` | `SELECCION_OBLIGATORIA` | **Selección obligatoria del usuario** entre las 5 clases de carga (`CAMION_2E_PEQUENO`, `CAMION_2E_GRANDE`, `CARGA_3_4E`, `CARGA_5E`, `CARGA_6E`); jamás se asume una categoría por defecto. |

### Separación entre perfil energético, clase física y esquema tarifario
El perfil vehicular define exclusivamente el **consumo y tipo de combustible**, mientras que la **clase física** define la configuración vehicular que el motor traduce determinísticamente a la categoría tarifaria de cada estación según su esquema y estado de evidencia (Sección 15). Los cuatro rendimientos (`13.5`, `10.0`, `5.0`, `4.5 km/L`) se presentan siempre como **`ESTIMACION_TECNICA`** de referencia en autopista (no consideran pendiente, altitud, carga exacta ni tráfico).

---

## 17. Modelo de tiempos de viaje

### Diferenciación conceptual obligatoria
PERA distingue explícitamente cuatro tipos de tiempo de viaje:
1. **Tiempo calculado por motor de enrutamiento (Base de PERA):** Tiempo estimado a partir de las velocidades de diseño/límites y jerarquía vial codificada en OpenStreetMap mediante OSRM/GraphHopper/ORS.
2. **Tiempo estimado por velocidad promedio según tipo de vía (Respaldo CRUD):** Calculado determinísticamente como $t_{\text{min}} = \left(\frac{d_{\text{km}}}{v_{\text{km/h}}}\right) \times 60$ cuando un usuario agrega manualmente un tramo nuevo sin motor de enrutamiento.
3. **Tiempo histórico observado:** Promedios estadísticos medidos por telemetría real de vehículos en distintos horarios (no disponible en fuentes abiertas de Colombia).
4. **Tiempo con tráfico en vivo:** Estimación dinámica en tiempo real con congestión, accidentes y clima (**NO soportado por PERA**; jamás se afirmará que existe tráfico en tiempo real).

### Metodología adoptada y limitaciones
- **Para el dataset inicial:** Cada tramo almacena el `tiempo_estimado_min` entregado por el motor de enrutamiento sobre OSM (etiquetado `CARTOGRAFICO_OSM`), revisable y editable por el usuario en CRUD si desea calibrar tramos montañosos complejos.
- **Para nuevos tramos creados manualmente:** Si el usuario no ingresa un tiempo manual, se ofrece una estimación auxiliar basada en velocidades promedio referenciales por tipo de vía (`TRONCAL: 70 km/h`, `SECUNDARIA: 50 km/h`, `TERCIARIA: 30 km/h`, etiquetadas como `ESTIMACION_TECNICA`, referencia Manual de Diseño Geométrico de Carreteras INVÍAS), documentando sus supuestos (no considera paradas de descanso, fila en peajes, congestión urbana, derrumbes ni condiciones climáticas).

---

## 18. Visualización geográfica

### Flujo de interacción del espacio integrado de exploración en Python (Folium/Leaflet embebido)
El mapa no opera como una ventana aislada ni abre un navegador externo; forma parte de un **espacio integrado de exploración de rutas** compuesto por un panel analítico lateral y el visor cartográfico embebido dentro de la propia ventana de PERA:

1. El usuario abre la vista **Explorador de Rutas y Mapa**.
2. En el área cartográfica derecha se muestra Colombia con todas las capitales diferenciadas visualmente según su estado de conectividad (verde: conectada troncal; amarillo: conexión secundaria/parcial; rojo/gris: sin conexión terrestre).
3. En el panel de control izquierdo el usuario selecciona **Ciudad de Origen**, **Ciudad de Destino**, **Criterio de optimización** (Distancia, Tiempo, Costo económico o **Comparar los 3**), **Perfil vehicular**, **Categoría de peaje** y política ante tarifas pendientes (estricto o exploratorio).
4. Al presionar **Calcular Ruta**, `ControladorPERA` invoca a `GrafoVialPERA` (Dijkstra propio) y actualiza simultáneamente el panel analítico y el visor cartográfico embebido.
5. Si no existe conexión terrestre, ambos paneles reflejan explícitamente el estado de desconexión resaltando origen y destino sin inventar conexiones.
6. Si existe ruta, el espacio integrado presenta de forma coordinada:
   - **Tarjetas resumen:** Distancia total (`km`), tiempo estimado (`h min`), consumo y costo de combustible (`L` y `COP`), cantidad y costo total de peajes (`COP`), costo total y estado de completitud (`COMPLETO` / `COSTO_INCOMPLETO`).
   - **Tabla comparativa de los 3 criterios:** Comparación directa entre la ruta más corta ($G_d$), más rápida ($G_t$) y más económica ($G_c$), permitiendo activar/enfocar cualquiera de ellas en el mapa.
   - **Panel de detalle del recorrido:** Secuencia ordenada de ciudades/intersecciones intermedias, listado de tramos viales (corredor, tipo de vía, distancia y tiempo por segmento) y tabla de peajes atravesados (concesión, sentido de cobro, tarifa aplicada y vigencia).
   - **Mapa interactivo embebido:** Marcadores de origen/destino/nodos intermedios, **geometría real** de la(s) ruta(s) (concatenación de polilíneas locales), capa de peajes con popups enriquecidos y control de capas (`LayerControl`).

### Priorización para el MVP vs Complementario
- **En el MVP:** Espacio integrado en una sola ventana con selectores, tarjetas resumen, detalle paso a paso de tramos/peajes, comparativa tabular de los 3 criterios y mapa embebido con geometría real, peajes y popups (más respaldo vectorial offline Matplotlib).
- **En Complementario:** Superposición simultánea de las 3 rutas con `LayerControl`, interacción bidireccional mapa $\to$ panel (clic en tramo o peaje del mapa para resaltar su fila en el panel lateral vía `QWebChannel`) y exportación del reporte del viaje a CSV.

---

## 19. Funcionamiento offline

Es crucial diferenciar la **disponibilidad local de datos y algoritmos** de la **disponibilidad de los mapas base (*tiles* de imagen)** que Leaflet descarga de servidores externos. Tener Folium instalado **no** proporciona cartografía offline por sí solo.

### Clasificación de funcionalidades por conectividad

| Funcionalidad | Programa | Clasificación | Comportamiento sin internet |
| :--- | :--- | :--- | :--- |
| Carga/guardado de datos vía Backend HTTP local (`127.0.0.1`) y SQLite compartida | C++98 y Python | **Offline completa** | Opera 100 % en loopback local sin requerir internet |
| Operaciones CRUD (ciudades, rutas, peajes, tarifas, perfiles) | C++98 y Python | **Offline completa** | Opera 100 % local |
| Cálculo de rutas óptimas con Dijkstra (3 criterios) | C++98 y Python | **Offline completa** | Opera 100 % local usando el grafo cargado |
| Cálculo de combustible, peajes sin doble conteo y tiempos | C++98 y Python | **Offline completa** | Opera 100 % local |
| Estadísticas descriptivas (consola C++ y Dashboard Matplotlib Python) | C++98 y Python | **Offline completa** | Opera 100 % local |
| Exportación e importación CSV | C++98 y Python | **Offline completa** | Opera 100 % local |
| Visualización de rutas y peajes sobre mapa interactivo Folium/Leaflet | Python | **Offline parcial** | Las geometrías, marcadores y popups son locales, pero los *tiles* del fondo cartográfico de OSM/CartoDB requieren internet (sin internet, el fondo se ve gris aunque las líneas y marcadores se rendericen si los scripts JS de Leaflet se cargan en caché o locales). |
| Modo respaldo de mapa vectorial (Matplotlib con coordenadas y rutas) | Python | **Offline completa** | Permite visualizar nodos, red vial, ruta óptima y peajes completamente sin internet. |
| Preprocesamiento inicial de nuevos tramos vía ORS/OSM remoto | Preparación | **Requiere conexión** (o instancia OSRM/Docker local) | Solo ocurre antes de la ejecución del usuario final. |

### Estrategia offline realista
No se descargará la pirámide completa de *tiles* de Colombia (exigiría gigabytes de almacenamiento y violaría la política de descarga masiva de *tiles* de OpenStreetMap). En su lugar:
1. Toda la lógica central (grafos, geometrías de aristas, peajes, CRUD y dashboard) es **100 % offline**.
2. El mapa Folium funciona con *tiles* en línea cuando hay internet (cumpliendo atribución ODbL), y Python incluye un **interruptor "Modo Mapa Offline (Vectorial)"** que renderiza las coordenadas reales de capitales, tramos, ruta óptima y peajes con Matplotlib sin requerir conexión alguna.

---

# PARTE IV. EXPERIENCIA DE USUARIO Y FUNCIONALIDADES

## 20. Diseño de interfaz

> [!WARNING]
> **Estado de esta arquitectura:** La propuesta de interfaz gráfica de Python detallada en esta sección constituye una **recomendación técnica pendiente de revisión y aprobación del equipo**. No es todavía una decisión definitiva y se validará mediante una Prueba de Concepto (PoC) al iniciar la Etapa 4, **únicamente después** de completar, probar, auditar y aprobar formalmente la versión C++98.

### Evaluación arquitectónica de alternativas para Python

Considerando la preferencia inicial por una **aplicación de escritorio**, el rechazo a **abrir un navegador externo únicamente para ver el mapa**, la meta de ofrecer un **espacio integrado de exploración de rutas**, las restricciones de **archivo único (`DLDD-MAFF-JDLA.py`)** y **cero construcciones sintácticas prohibidas**, la compatibilidad en **Windows** y la necesidad de conservar **SQLite + Matplotlib + Folium/Leaflet**, se evalúan 8 alternativas reales:

| Alternativa | Tipo | Mapa dentro de la misma ventana | Comunicación Python ↔ JS | Compatibilidad Windows / Instalación | Ajuste a 1 archivo `.py` y 3.er sem. | Diagnóstico técnico |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. `Tkinter` / `CustomTkinter` + `webbrowser`** | Escritorio | **No** (abre navegador externo para Folium) | Nula | Excelente / liviana | Bueno | Incumple la expectativa de mapa integrado dentro de la aplicación. |
| **2. `CustomTkinter` / `Tkinter` + `pywebview`** | Escritorio híbrido | **Problemático** (dos bucles GUI independientes; requiere ventanas separadas o hacks Win32 `SetParent`) | Parcial y frágil | Inestable al mezclar `mainloop()` con `webview.start()` + dependencia `pythonnet` | Malo (alta fragilidad) | **Trampa arquitectónica descartada:** no integra limpiamente el visor web dentro de un `Frame` de Tkinter en Windows. |
| **3. `CustomTkinter` / `Tkinter` + `tkintermapview`** | Escritorio | Sí (canvas de *tiles* propio) | No aplica (sin Leaflet/JS) | Buena / liviana | Bueno | **Descarta Folium/Leaflet**; popups HTML limitados y menor riqueza cartográfica para capas de rutas y peajes. |
| **4. `pywebview` como contenedor único (HTML/CSS/JS + Edge WebView2)** | Escritorio híbrido | Sí (ventana nativa única con Edge WebView2 preinstalado en Windows 10/11) | **Excelente** (`js_api` nativo bidireccional) | Media (requiere `pythonnet`, con roces frecuentes en versiones recientes de Python) | **Complejo** (obliga a escribir toda la UI CRUD, tablas y estilos en HTML/CSS/JS incrustado dentro del `.py`) | Gran estética, pero multiplica lenguajes (Python + SQL + HTML + CSS + JS) dentro de un único archivo `.py`; excesivo para 3.er semestre. |
| **5. `PySide6` (Qt 6) + `QWebEngineView` *(Arquitectura candidata principal)*** | **Escritorio nativo** | **Sí, nativo y real** (`QWebEngineView` embebido dentro de `QSplitter`) | **Nativa**: HTML local/memoria en MVP; `QWebChannel` bidireccional oficial si se requiere JS $\to$ Python | Buena en Windows sobre versiones con *wheels* oficiales disponibles (instalación **no liviana**: peso de disco y RAM por QtWebEngine son aproximaciones pendientes de medición empírica) | **Bueno** (100 % Python OO en un único archivo; más verboso que Streamlit pero sin mezclar HTML/JS para CRUD) | **Mejor equilibrio** para escritorio real, mapa embebido, espacio de exploración integrado y separación lógica limpia 100 % en Python. |
| **6. `Streamlit` *(Alternativa de respaldo)*** | Web local (`localhost`) | Sí, unificado en la misma pantalla de la app (pero **toda la app corre en el navegador**) | Unidireccional en MVP (`st.components.v1.html`); bidireccional requiere `streamlit-folium` | Buena sobre versiones con *wheels* compatibles en Windows | **Excelente** (mínimo código, alta rapidez de desarrollo) | No es escritorio nativo y re-ejecuta el script en cada clic, pero es el **respaldo más seguro y productivo** si la PoC de `PySide6` no resulta satisfactoria. |
| **7. `Dash` (Plotly)** | Web local | Sí (vía iframe) | Mediante callbacks HTTP | Buena | Medio | Orientado a analítica web; CRUD de formularios más verboso que Streamlit y no es escritorio. |
| **8. `Flask` + HTML/CSS/JS** | Web local | Sí | REST / Fetch | Liviana | **Malo** en archivo único (mezcla servidor HTTP, plantillas HTML y JS) | Complejidad web innecesaria para un aplicativo académico de archivo único. |

---

### Papel de `CustomTkinter` (alternativa evaluada y descartada)
Se deja constancia expresa de que **`CustomTkinter` deja de ser la propuesta principal** para la interfaz Python y **queda descartada para esta arquitectura**:
- Se sustituye por **`PySide6`** debido a que `PySide6` ofrece integración nativa con `QWebEngineView`, permitiendo visualizar mapas **Folium/Leaflet** directamente dentro de la propia ventana de PERA sin abrir un navegador externo ni enfrentar conflictos de doble bucle de eventos.
- **No se conservará `CustomTkinter` como dependencia adicional** ni se combinarán ambos frameworks en el proyecto.
- Se mantiene **`Streamlit`** como alternativa de respaldo en caso de que la Prueba de Concepto de `PySide6` en la Etapa 4 no resulte satisfactoria.

### Arquitectura candidata principal (Pendiente de validación empírica): `PySide6` + `QWebEngineView`

#### Tecnologías propuestas
- **Framework de escritorio y visor web integrado:** `PySide6` (Qt 6 oficial para Python, licencia LGPLv3), utilizando `QMainWindow`, `QTabWidget`, `QSplitter`, `QTableWidget` y `QWebEngineView`. **No se trata de una solución liviana**, ya que incorpora el motor `QtWebEngine`.
- **Visualizador cartográfico:** `Folium` (generador Python de mapas **Leaflet**) cargado en `QWebEngineView` mediante archivo HTML temporal local (`QUrl.fromLocalFile(...)`) —evitando abrir un navegador externo y superando el límite de tamaño de `setHtml` en rutas largas—.
- **Dashboard estadístico y respaldo offline:** `Matplotlib` integrado nativamente en Qt mediante `FigureCanvasQTAgg` (sin abrir ventanas emergentes ni exportar imágenes intermedias).
- **Persistencia:** `sqlite3` (biblioteca estándar de Python).
- **Selección de versión de Python (en Etapa 4):** La versión exacta de Python no se impone anticipadamente; se seleccionará al iniciar la Etapa 4 comprobando la compatibilidad real de `PySide6`, `QtWebEngine`, `Matplotlib` y `Folium`, la disponibilidad de paquetes precompilados (*wheels*) para Windows y la compatibilidad con la versión instalada en el equipo. La creación de un entorno virtual se adopta como buena práctica de aislamiento y organización de dependencias, no como requisito funcional obligatorio.

#### Justificación técnica
1. **Responde directamente al problema real:** Permite una verdadera aplicación de escritorio en Windows donde el mapa interactivo Folium/Leaflet vive **dentro de la propia ventana de PERA**, sin abrir Chrome/Edge externo y sin sufrir los bloqueos de doble bucle GUI de `CustomTkinter + pywebview`.
2. **Mantiene el desarrollo 100 % en Python y en archivo único:** A diferencia de `pywebview` puro o `Flask`, los formularios CRUD, tablas, filtros, diálogos y el dashboard se programan íntegramente en Python orientado a objetos mediante clases lógicas dentro del único archivo `DLDD-MAFF-JDLA.py` (sin módulos `.py` auxiliares), facilitando la auditoría frente a las restricciones sintácticas del curso.
3. **Permite un espacio de exploración fluido sin recargas completas:** Al no re-ejecutar el script completo en cada clic (como ocurre en Streamlit), el usuario puede inspeccionar tablas de tramos, cambiar pestañas de detalle o alternar entre los 3 criterios sin perder fluidez visual.

#### Qué se pierde o complica con esta elección (evaluación honesta)
- **Peso de instalación (solución no liviana):** `PySide6` con `QtWebEngine` implica una descarga e instalación considerablemente mayor que Tkinter o Streamlit (del orden aproximado de cientos de MB en disco; **estimación pendiente de medición empírica en la PoC**).
- **Mayor volumen de código de interfaz:** Construir layouts, tablas y formularios en Qt requiere más líneas de código de presentación que en Streamlit, exigiendo disciplina de encapsulación por clases dentro de `DLDD-MAFF-JDLA.py`.
- **Consumo de memoria RAM:** El proceso embebido de `QtWebEngine` incrementa el uso de memoria respecto a una interfaz básica (**consumo exacto pendiente de medición empírica en la PoC**).
- **Dependencia de *wheels* compatibles en Windows:** Exige verificar compatibilidad real con la versión de Python instalada en los equipos antes de confirmar su adopción en la Etapa 4.

---

### Espacio integrado de exploración y arquitectura de comunicación

En lugar de tratar el mapa como un botón aislado, la pestaña principal (**Explorador de Rutas y Mapa**) utiliza un **`QSplitter` horizontal redimensionable**:
- **Panel izquierdo (Análisis y Control — ~38 % del ancho):**
  - Selectores de Origen, Destino, Perfil Vehicular, Categoría de Peaje, Criterio(s) y política de tarifas pendientes.
  - Tarjetas KPI inmediatas (Distancia, Tiempo, Combustible, Peajes, Costo Total y estado `COMPLETO`/`COSTO_INCOMPLETO`).
  - Sub-pestañas compactas: **(1) Comparativa de 3 criterios** ($G_d$ vs $G_t$ vs $G_c$ con selector de ruta resaltada), **(2) Ciudades intermedias y tramos** (detalle tramo a tramo), **(3) Peajes del recorrido** (concesión, sentido, tarifa, vigencia y fuente).
- **Panel derecho (Visor Cartográfico Integrado — ~62 % del ancho):**
  - `QWebEngineView` embebido mostrando el mapa Folium/Leaflet interactivo (geometrías reales, marcadores de capitales por conectividad, peajes con popups y control de capas), con conmutador instantáneo al **Visor Vectorial Offline (`FigureCanvasQTAgg` de Matplotlib)** cuando no hay conexión a internet.

#### Comunicación entre capas (separación lógica estricta dentro de `DLDD-MAFF-JDLA.py`)

```mermaid
flowchart LR
    UI["InterfazPERA (PySide6: Paneles, CRUD, QSplitter)"]
    CTRL["ControladorPERA (Coordinacion de Capas)"]
    GRAPH["GrafoVialPERA (Listas Adyacencia + Dijkstra)"]
    HTTP["ClienteHTTPPython (127.0.0.1 + Heartbeat)"]
    API["Backend Python --api (Servidor HTTP + Cola FIFO + WAL)"]
    DAO["RepositorioSQLite (Acceso exclusivo a SQLite)"]
    DB[("Persistencia/pera.db")]
    MAPGEN["GeneradorMapaFolium (HTML/Leaflet local)"]
    WEB["QWebEngineView (Visor embebido en Ventana)"]
    STAT["MotorEstadistico + Matplotlib"]

    UI -- "Eventos / Solicitudes" --> CTRL
    CTRL -- "Consultas GET / Escrituras FIFO" --> HTTP
    HTTP <--> |"HTTP Local 127.0.0.1 (JSON)"| API
    API <--> DAO
    DAO <--> DB
    CTRL -- "Recarga / Dijkstra (Gd, Gt, Gc)" --> GRAPH
    GRAPH -- "Ruta + Geometrias + Peajes" --> CTRL
    CTRL -- "Resultados de Ruta para Visualizar" --> MAPGEN
    MAPGEN -- "Archivo HTML temporal local" --> WEB
    CTRL -- "Datos para Metricas" --> STAT
    STAT -- "Metricas y Figuras" --> CTRL
    CTRL -- "DTOs / Resultados / Figuras" --> UI
    WEB -. "Opcional (Fase 2): QWebChannel JS -> Python" .-> CTRL
```

- **Regla de responsabilidades y desacoplamiento:**
  - `InterfazPERA` presenta los datos y recibe las interacciones del usuario; **no ejecuta Dijkstra directamente ni accede a SQLite**.
  - `ControladorPERA` coordina las operaciones entre `ClienteHTTPPython`, `GrafoVialPERA`, `MotorEstadistico`, `GeneradorMapaFolium` e `InterfazPERA`.
  - `ClienteHTTPPython` encapsula toda comunicación con la API local (`127.0.0.1`), incluyendo seguimiento de solicitudes `202 Accepted` y heartbeat; la interfaz Python **nunca** accede directamente a `RepositorioSQLite`.
  - `GeneradorMapaFolium` **no calcula rutas**; recibe del controlador la ruta calculada, sus geometrías, los peajes y los resultados correspondientes para construir el HTML cartográfico.
  - **Ningún componente del núcleo de negocio ni del backend depende de `PySide6`.** Si la PoC determina activar el respaldo (`Streamlit`), el 100 % del backend (`--api`), `ClienteHTTPPython`, `GrafoVialPERA`, `MotorEstadistico`, `GeneradorMapaFolium` y `ControladorPERA` se reutiliza sin cambios.
- **Comunicación Python ↔ JavaScript:**
  - **En el MVP (simple y sin JS manual):** Flujo unidireccional controlado: `ControladorPERA` obtiene el resultado de `GrafoVialPERA` $\to$ lo entrega a `GeneradorMapaFolium` $\to$ se genera el HTML de Leaflet en un archivo temporal local $\to$ `QWebEngineView.load(QUrl.fromLocalFile(...))` lo renderiza dentro de la ventana.
  - **En fase complementaria (opcional):** Si se desea interactividad Mapa $\to$ Python (clic en marcador o tramo para resaltar en el panel izquierdo), se habilita `QWebChannel` de `PySide6`.

### Módulos y navegación de la ventana principal (`InterfazPERA`)
Al arrancar, un diálogo inicial permite elegir individualmente el **modo de operación de esta sesión**: **Modo con datos (persistente)** o **Modo sin datos (temporal en memoria)**. La ventana principal (`QMainWindow`) organizará 5 pestañas principales claras (más barra de estado inferior indicando explícitamente el modo activo `PERSISTENTE` o `TEMPORAL`, conteos de red, estado de conexión con el backend y sincronización en modo persistente, y modo Online/Offline del mapa):
1. **Explorador de Rutas y Mapa:** Espacio integrado (`QSplitter`) descrito arriba; en modo persistente refresca automáticamente el grafo y el mapa cuando cambia `revision_datos`; en modo temporal opera únicamente sobre los datos en memoria.
2. **Dashboard Estadístico:** Filtros por departamento/categoría + tarjetas KPI + lienzos `FigureCanvasQTAgg` de Matplotlib con histogramas y diagramas de barras (Sección 22), alimentados por los datos activos de la sesión.
3. **Gestión CRUD — Red Vial:** Sub-pestañas para **Ciudades/Intersecciones** y **Tramos Viales** (`QTableWidget` + formulario lateral: en modo persistente persiste directamente vía API FIFO sin botón separado de guardar y protegiendo formularios con cambios sin guardar; en modo temporal modifica únicamente las estructuras en memoria).
4. **Gestión CRUD — Costos:** Sub-pestañas para **Peajes**, **Tarifas por Categoría**, **Asociación Tramo–Peaje**, **Perfiles Vehiculares** y **Combustibles** (con conversor galón US $\to$ litro), operando según el modo activo de la sesión.
5. **Datos, Sincronización y Estado del Servicio:**
   - **En modo persistente:** Muestra el estado de la cola FIFO (`/api/cola/estado`), la versión sincronizada (`ultima_revision_sincronizada` vs `revision_datos`) y exportación de reportes a CSV. **No muestra botón de «Guardar datos».**
   - **En modo temporal:** Habilita el botón exclusivo **«Guardar datos»** (`POST /api/datos/lote`), presentando tras finalizar el resumen detallado (`insertados`, `actualizados`, `identicos` y `conflictos`/errores) y conservando siempre la sesión en modo temporal sin sincronizar cambios externos. *(Cualquier acción futura de reinicialización de la BD permanece sujeta a `P-09`).*

---

### Alternativa de respaldo: `Streamlit` (Web Local en `localhost`)
Si la Prueba de Concepto de `PySide6 + QWebEngineView` en la Etapa 4 no resulta satisfactoria (por compatibilidad de *wheels*, rendimiento, renderizado o complejidad en los equipos disponibles), se evaluará y activará la alternativa de respaldo:
- **Stack de respaldo:** `Streamlit` + `Folium` (`st.components.v1.html`) + `Matplotlib` (`st.pyplot`) + `ClienteHTTPPython` (consumiendo el mismo backend `--api`).
- **Ventaja:** Reutiliza intactos el backend `--api` (`RepositorioSQLite` + FIFO), `ClienteHTTPPython`, `GrafoVialPERA`, `ControladorPERA`, `MotorEstadistico` y `GeneradorMapaFolium`, reduciendo el volumen de código de interfaz y manteniendo el mapa embebido dentro de la misma pantalla (ejecutándose en el navegador local en `localhost`).

### Riesgos y limitaciones de la arquitectura candidata `PySide6 + QWebEngineView`
1. **Compatibilidad con la versión instalada de Python (`Python 3.15.0`):** Debe comprobarse en la Etapa 4 si existen *wheels* precompilados oficiales de `PySide6` y `QtWebEngine` para Windows; si no existen, se seleccionará una versión estable compatible de Python.
2. **Peso de instalación y consumo de recursos:** `QtWebEngine` no es liviano en disco ni en RAM (cifras exactas pendientes de medición en la PoC); por ello no se empaquetará como `.exe` monolítico, sino mediante `requirements.txt` e instrucciones claras en `README.md`.
3. **Renderizado OpenGL/GPU en `QWebEngineView`:** Algunos equipos Windows con controladores gráficos básicos pueden mostrar pantalla en blanco si no se configura respaldo por software (`QTWEBENGINE_CHROMIUM_FLAGS="--disable-gpu"`), aspecto que se validará explícitamente en la PoC.
4. **Extensión del archivo único:** Al residir tanto el modo `--api` como el cliente gráfico en `DLDD-MAFF-JDLA.py`, `InterfazPERA` debe mantenerse sobria, bien estructurada en clases y libre de construcciones sintácticas prohibidas.

### Prueba de Concepto (PoC) futura y criterios de aceptación (Etapa 4)
Antes de adoptar definitivamente `PySide6` —y **estrictamente después** de completar, probar, auditar y aprobar formalmente la versión C++98 (Etapa 3)— se ejecutará en la Etapa 4 una **Prueba de Concepto representativa** que compruebe la integración real de los 5 elementos obligatorios:

1. **Ventana principal de `PySide6` en Windows:** Arranque estable, redimensionamiento limpio y ausencia de errores de inicialización en los equipos disponibles del grupo.
2. **Mapa Folium/Leaflet dentro de `QWebEngineView`:** Carga correcta del mapa con marcadores y **geometrías locales** (polilíneas) dentro de la propia ventana, sin abrir un navegador externo y con renderizado estable (sin pantalla en blanco).
3. **Interfaz con controles y tablas interactivas:** Controles de selección y tablas que permitan interactuar con los datos y refrescar dinámicamente el visor cartográfico sin congelar la aplicación.
4. **Gráfico `Matplotlib` integrado en la misma ventana:** Renderizado y redimensionamiento correcto de un gráfico (histograma/barras) mediante `FigureCanvasQTAgg`, incluyendo verificación del modo vectorial offline sin conexión.
5. **Integración funcional con la API local (`127.0.0.1`) y SQLite compartida:** Lectura concurrente (`GET`) y escritura FIFO (`202 Accepted` + seguimiento) coordinadas mediante `ControladorPERA` y `ClienteHTTPPython` hacia el backend `--api` y SQLite compartida (sin acceso directo a SQLite desde la UI).
6. **Evaluación de viabilidad integral (Go / No-Go):** Además de los 5 elementos anteriores, se medirá el **consumo real de disco y memoria RAM**, la estabilidad del renderizado y la facilidad de instalación de dependencias en los equipos disponibles. **No se declarará aprobada la arquitectura únicamente porque las bibliotecas se instalen o porque se consiga abrir una ventana de prueba.** Si falla algún criterio importante, se evaluará e implementará `Streamlit` como alternativa de respaldo.

---

## 21. Funcionalidades detalladas

| Módulo / Caso de uso | Capacidades en C++98 (Consola) | Capacidades en Python (Interfaz Gráfica) |
| :--- | :--- | :--- |
| **1. Gestión de ciudades** | Crear, listar (todas/activas), buscar por ID/nombre, editar coordenadas y conectividad, desactivar/reactivar (borrado lógico) y eliminar (bloqueado si tiene tramos activos salvo confirmación de limpieza). | Igual que C++98 + filtros por departamento/tipo/conectividad, formulario con validación visual inmediata y tabla ordenable. |
| **2. Gestión de rutas (tramos)** | Crear arista dirigida (con opción de crear inverso bidireccional automático), listar adyacencias de un vértice, editar distancia/tiempo/corredor, desactivar/reactivar y eliminar. | Igual que C++98 + opción de editar/visualizar si el tramo dispone de geometría cartográfica real o polilínea directa. |
| **3. Gestión de peajes** | Crear peaje, asociar/desasociar peajes a tramos dirigidos, gestionar tarifas por categoría con fecha de vigencia y fuente, desactivar/reactivar y eliminar. | Igual que C++98 + vista tabular de tarifas por categoría y visualización de ubicación en el mapa. |
| **4. Gestión de perfiles vehiculares y combustible** | Crear/editar/desactivar perfiles vehiculares (`km/L`), actualizar precios de combustible (`COP/L` o ingresando `COP/galón US` con conversión automática) y categoría sugerida. | Igual que C++98 + calculadora inmediata de costo por kilómetro por perfil. |
| **5. Consulta de rutas** | Seleccionar origen, destino, criterio (`1: Distancia`, `2: Tiempo`, `3: Costo`, `4: Comparar los 3`), perfil y categoría de peaje; ejecuta Dijkstra y detecta desconexiones. | Igual que C++98 + selección asistida por lista desplegable y tabla comparativa simultánea de los 3 criterios. |
| **6. Cálculo de viajes** | Desglose en consola de secuencia de nodos, tramos, distancia (`km`), tiempo (`h min`), combustible (`L` y `COP`), listado deduplicado de peajes (`COP`), advertencias de tarifas faltantes y costo total. | Igual que C++98 + tarjetas KPI, detalle expansible por tramo y registro automático en `historial_consultas`. |
| **7. Visualización de mapas** | No aplica (fuera del alcance de consola C++98). | Mapa interactivo Folium/Leaflet con capitales, geometría real de la(s) ruta(s), marcadores de peajes con popups y modo respaldo vectorial offline (Matplotlib). |
| **8. Estadísticas** | Reporte estructurado en consola: conteos, conectividad, min/max/media/mediana/desv. estándar de distancias, tiempos y costos, peajes más costosos y top rutas consultadas. | Dashboard visual completo con KPIs, histogramas, diagramas de barras y gráficos comparativos (Sección 22). |
| **9. Modos de sesión, guardado y sincronización** | Elige individualmente al iniciar **Modo con datos** (conecta vía WinHTTP, descarga paginada consistente, sincronización periódica de `revision_datos` y CRUD directo sin botón de guardar) o **Modo sin datos** (precarga el dataset base de Colombia desde CSV sin historial ni registros de usuario, modificaciones temporales en memoria sin polling ni sincronización externa, con opción exclusiva **Guardar datos** vía `POST /api/datos/lote` para transferir los cambios al backend persistente permaneciendo en modo temporal). | Igual elección individual al iniciar (**Modo con datos** vs **Modo sin datos**); en modo temporal ofrece botón exclusivo **Guardar datos** (`POST /api/datos/lote`) mostrando resumen de insertados/actualizados/idénticos/conflictos sin cambiar a modo persistente, más exportación de reportes a CSV. |

---

## 22. Dashboard estadístico

El dashboard de Python (y su contraparte numérica en C++98) solo calcula métricas alimentadas por datos reales existentes en la sesión activa. Cuando el aplicativo inicia en modo temporal sin datos o sin historial de consultas, cada panel muestra un estado vacío informativo sin errores.

| Visualización / Elemento | Tipo de gráfico | Datos que lo alimentan | Pregunta que responde |
| :--- | :--- | :--- | :--- |
| **Panel de Indicadores Clave (KPIs)** | Tarjetas numéricas | Conteos de `ciudades` (capitales vs intersecciones, conectadas vs desconectadas), `tramos_viales` activos, `peajes` activos y `historial_consultas` | ¿Cuál es la cobertura y tamaño actual de la red modelada? |
| **Distribución de longitudes de tramos** | Histograma (Matplotlib) | `tramos_viales.distancia_km` (tramos activos) | ¿Cómo se distribuyen las distancias entre nodos viales adyacentes? |
| **Distribución de tiempos estimados** | Histograma (Matplotlib) | `tramos_viales.tiempo_estimado_min` (tramos activos) | ¿Cuál es el comportamiento de los tiempos de recorrido por tramo? |
| **Tarifas de peajes por categoría** | Histograma + Diagrama de barras (Top 10 más altos) | `tarifas_peaje.valor_cop` filtrado por categoría seleccionada (excluyendo pendientes) | ¿Qué tan dispersas son las tarifas y cuáles son los peajes más costosos? |
| **Peajes por departamento / concesión** | Diagrama de barras horizontales | `peajes.departamento` y `peajes.concesion` (activos) | ¿Qué departamentos o concesiones concentran mayor cantidad de peajes? |
| **Desglose de costos en rutas consultadas** | Barras apiladas (Combustible vs Peajes) | `historial_consultas` (`costo_comb_cop` vs `costo_peajes_cop`) | ¿Qué pesa más en el costo total de un viaje: combustible o peajes? |
| **Distribución de costos totales y distancias de viajes** | Histograma (Matplotlib) | `historial_consultas.costo_total_cop` y `distancia_km` | ¿En qué rangos se ubican los viajes consultados por los usuarios? |
| **Top rutas más consultadas y conectividad** | Diagrama de barras | `historial_consultas` agrupado por `(origen, destino)` + conteo por `estado_conectividad` de `ciudades` | ¿Qué corredores se consultan más y cuántas capitales tienen acceso terrestre? |

---

# PARTE V. PLAN DE IMPLEMENTACIÓN

## 23. Plan por etapas

El desarrollo conserva la **separación estrictamente secuencial** del equipo: primero se prepara el proyecto general, el contrato de la API y el dataset común; luego se desarrolla, prueba, audita y **aprueba definitivamente la aplicación C++98** (validándola contra un backend de prueba o implementación de referencia, sin adelantar la interfaz Python); y **únicamente después de aprobar C++98** se desarrolla el backend completo, el cliente HTTP y la interfaz gráfica de Python, cerrando con pruebas integrales de ejecución simultánea de ambos aplicativos.

> [!CAUTION]
> **Protocolo obligatorio de cierre de etapa (Etapas 2 a 6):** Ninguna etapa de código puede darse por terminada hasta completar satisfactoriamente dos auditorías:
> 1. **Auditoría de archivo único:** Verificar que todo el código C++ esté únicamente en `Aplicativo en C++/DLDD-MAFF-JDLA.cpp` y todo el código Python (tanto el modo cliente como el modo servidor `--api`) esté únicamente en `Aplicativo en Python/DLDD-MAFF-JDLA.py`, sin archivos `.h`, `.hpp`, `.cpp` ni `.py` auxiliares permanentes.
> 2. **Auditoría de restricciones sintácticas:** Inspeccionar el código real (distinguiendo comentarios y cadenas de texto) para confirmar **cero apariciones** de: `break`, `continue`, `switch` (C++), operadores ternarios (`?:` en C++), expresiones condicionales de una línea (`valor_si_verdadero if condicion else valor_si_falso` en Python) y `return` prematuro dentro de funciones `void` de C++ o procedimientos sin valor de retorno en Python. Si se encuentra una infracción, se corrige la lógica, se repiten las pruebas y se vuelve a ejecutar la auditoría completa hasta lograr **0 infracciones**. Emitir el **Informe de cumplimiento** al cierre de cada etapa.

### Etapa 0 — Preparación general, contrato de API/JSON y entorno C++98 (sin interfaz Python) *(ESTADO: `ETAPA_CERRADA_CON_SALVEDADES` — `2026-11-22`)*
- **Objetivo:** Congelar el contrato de datos, los formatos JSON, los endpoints de la API local (`127.0.0.1`), las cabeceras CSV semilla y el entorno de compilación C++98 estricto con WinHTTP. **No se instalan dependencias de la interfaz gráfica Python en esta etapa.**
- **Actividades:**
  1. Ajustar [.vscode/tasks.json](file:///c:/Users/ASUS/Desktop/Estructura%20de%20Datos/PERA/.vscode/tasks.json) cambiando `-std=c++17` por `-std=c++98 -pedantic-errors -Wall -Wextra` e incorporar el enlace con **`-lwinhttp`**. *(Completado).*
  2. Congelar el **Contrato de API Local y JSON** en [contrato_api_pera.md](file:///c:/Users/ASUS/Desktop/Estructura%20de%20Datos/PERA/contrato_api_pera.md): puerto local en `127.0.0.1`, estructura exacta de peticiones/respuestas de los **12 endpoints**, listas blancas (incluida `geometrias_tramos` solo lectura), paginación, límite provisional de `10 MB` sujeto a ratificación en `P-10`, intervalo de heartbeat, timeout de desconexión, ventana de gracia inicial, *backoff* ante `SHUTTING_DOWN` e intervalo configurable de polling. *(Completado; parámetros de `P-10` permanecen como pendiente independiente de Etapa 4A).*
  3. Definir plantillas de cabeceras y reglas de validación de `datos_iniciales/*.csv`. *(Completado).*
  4. Verificar que `<windows.h>`, `<conio.h>` y `<winhttp.h>` compilan limpiamente con `-std=c++98 -pedantic-errors -Wall -Wextra -lwinhttp`. *(Salvedad: la configuración de `.vscode/tasks.json` está preparada, pero la acreditación reproducible dentro del repositorio/entregable queda documentada en la Sección 6 de `contrato_api_pera.md` para ejecutarse y registrarse al inicio de la Etapa 2 sin crear archivos `.cpp` paralelos).*
- **Archivos involucrados:** `.vscode/tasks.json`, `.vscode/c_cpp_properties.json`, `contrato_api_pera.md`, plantillas CSV en `datos_iniciales/`.
- **Criterios de aceptación:** Configuración C++98 + WinHTTP lista y contrato API/JSON congelado; salvedades documentadas (acreditación reproducible de WinHTTP al iniciar Etapa 2 y ratificación de límite provisional `10 MB` en `P-10`) no bloquean las etapas siguientes.
- **Dependencias:** Ninguna.

### Etapa 1 — Consolidación y validación del dataset inicial común de Colombia *(ESTADO: `ETAPA_CERRADA_CON_SALVEDADES` — `2026-11-22`, lista para autorización de Etapa 2)*
- **Objetivo:** Construir el conjunto de datos iniciales verificables en `datos_iniciales/*.csv` que el backend Python importará a la base SQLite compartida (`Persistencia/pera.db`).
- **Actividades completadas:**
  1. Recopiladas y verificadas las **32 capitales** (Bogotá D.C. sin duplicar, códigos DIVIPOLA enteros `5001`–`99001`, correcciones de Arauca y Medellín) más las **2 intersecciones auxiliares** (`100001` Cruce Bosconia, `100002` Ye de Ciénaga) en `ciudades.csv` (`34` vértices), clasificando explícitamente conectividad (`26` `CONECTADA_TRONCAL`, `3` `CONEXION_SECUNDARIA`, `5` `SIN_CONEXION_TERRESTRE`).
  2. Consolidados **20 tramos dirigidos** (`tramos_viales.csv`) y **20 geometrías simplificadas** (`geometrias_tramos.csv`, Douglas–Peucker, persistidas en tabla auxiliar SQLite `geometrias_tramos` según Alternativa A) mediante extracción homogénea OSRM/OSM (ODbL, `2026-11-22`), documentando sin alteración manual la anomalía cartográfica OSM en el tramo `12` (sector Algarrobo RN 45).
  3. Consolidado el inventario de **21 peajes** (`peajes.csv`: `10/21` con coordenadas OSM verificadas en Caribe; `11/21` de Centro–Orinoquía pendientes en `P-05A` hasta antes del cierre de Etapa 5), **131 tarifas 2026** (`tarifas_peaje.csv`), **36 asociaciones dirigidas** (`tramo_peajes.csv` con unicidad por sentido) y el modelo definitivo de **clases físicas tarifarias (Opción 2)** con matriz de evidencias (`VERIFICADA_OFICIAL`, `ADOPTADA_MVP`, `NO_VERIFICADA`) y protección obligatoria contra correspondencias `NO_VERIFICADA`.
  4. Consolidados precios oficiales CREG (`2026-11-01`) convertidos a `COP/L` en `combustibles.csv` (`2` filas) y los **4 perfiles vehiculares** (`ESTIMACION_TECNICA`) en `perfiles_vehiculares.csv`.
- **Decisiones cerradas:** Códigos DIVIPOLA enteros + rango `100001+` para intersecciones; separación perfil energético / 7 clases físicas / 3 esquemas tarifarios; Alternativa A de persistencia para `geometrias_tramos` en SQLite (solo lectura vía `GET /api/datos`); exclusión de Papiros en tramos `17/18` (paso libre 12 h desde Puerto Colombia); exclusión en MVP de motocicletas, tarifas diferenciales de residentes y eje adicional (`EA`).
- **Archivos involucrados:** `datos_iniciales/*.csv` (8 archivos validados con `0` errores bloqueantes), `plan_maestro_pera.md` y `contrato_api_pera.md`.
- **Pendientes aceptados y diferidos con trazabilidad (salvedades no bloqueantes):** (a) `P-05A`: 11 coordenadas de peajes `1..11` (Centro–Orinoquía, responsable: Integrante C / Equipo) — obligatorio antes del cierre de **Etapa 5**; (b) `P-05B`: ratificación contractual de 18 sentidos de cobro (`estado_dato = PENDIENTE_VALIDACION`) y de correspondencias `NO_VERIFICADA` (Accenorte `II..VII`) / `ADOPTADA_MVP` (Coviandina `I,II,V..VII`, Covioriente `V..VII`) — antes del cierre de **Etapa 6** (protegidas en motor desde Etapa 2); (c) `P-05C`: anomalía cartográfica OSM en tramo `12` — limitación documentada del piloto.
- **Criterios de aceptación verificados:**
  - Cero errores bloqueantes de integridad referencial entre los 8 CSV y cumplimiento estricto de unicidad de peajes por sentido.
  - **Criterio geográfico verificado con precisión:** el **100 % de las coordenadas no nulas** (`34` vértices en `ciudades.csv`, `10` peajes georreferenciados en `peajes.csv` y todos los puntos de las `20` polilíneas en `geometrias_tramos.csv`) se encuentra dentro del rango geográfico colombiano (`lat [-4.5, 13.8]`, `lon [-82.0, -66.5]`); los `11` registros sin coordenadas (`peajes.csv` IDs `1..11`) constan expresamente identificados como pendiente aceptado (`P-05A`, responsable: Integrante C / Equipo, etapa límite: antes del cierre de Etapa 5) y **no** fueron reemplazados por estimaciones inventadas.
  - Trazabilidad completa de fuente/fecha/vigencia y consistencia total entre plan maestro, contrato API y los 8 CSV.
- **Dependencias:** Etapa 0 *(cerrada con salvedades)*. **Lista para que el equipo autorice formalmente el inicio de la Etapa 2 (C++98).**

### Etapa 2 — Núcleo de grafos, Dijkstra y Cliente HTTP WinHTTP en C++98
- **Objetivo:** Implementar en `DLDD-MAFF-JDLA.cpp` las estructuras de datos manuales, Dijkstra multi-criterio, serialización JSON ligera C++98 y la capa completa de comunicación WinHTTP con ciclo de vida hacia el backend local (sin acceder a SQLite ni crear persistencia CSV secundaria).
- **Actividades:**
  1. Implementar Secciones 1 a 5 dentro de `Aplicativo en C++/DLDD-MAFF-JDLA.cpp`: listas de adyacencia manuales, min-heap, Dijkstra (`G_d`, `G_t`, `G_c`), manejo de tarifas pendientes y gestión manual de memoria (`new`/`delete`).
  2. Implementar Sección 6 (`ClienteHttpWinHTTP`): comunicación HTTP local hacia `127.0.0.1` mediante `<winhttp.h>`, parser/serializador JSON ligero en C++98 puro, lanzamiento del backend mediante `CreateProcess`, verificación de disponibilidad en `/health` y registro `POST /api/aplicativos/iniciar`.
  3. Implementar ambos modos de sesión individuales en `DLDD-MAFF-JDLA.cpp`: **Modo con datos (persistente)** con CRUD directo vía API, descarga paginada consistente y polling periódico de `revision_datos` (sin opción separada de guardar); y **Modo sin datos (temporal en memoria)** cargando el dataset base de Colombia desde los CSV (sin historial ni registros de usuario), con CRUD temporal solo en memoria, sin polling ni sincronización externa, y opción exclusiva **Guardar datos** serializando el lote completo hacia `POST /api/datos/lote` para transferir los cambios al backend persistente (conservando la sesión en modo temporal tras guardar o ante rollback).
  4. Implementar envío periódico de `POST /api/aplicativos/heartbeat`, notificación inmediata de `INACTIVO` a `POST /api/aplicativos/estado` al cerrar normalmente (solo cuando esté conectado al backend), y polling periódico de `GET /api/sincronizacion/estado` (solo en modo persistente) en `CreateThread` con bandera protegida (`CRITICAL_SECTION`).
- **Decisiones necesarias:** Integración segura del heartbeat y el polling de `revision_datos` dentro de `CreateThread` sin acceso directo a consola/grafo desde el hilo auxiliar, y regla determinística de desempate en Dijkstra (menor ID de vértice).
- **Archivos involucrados:** `Aplicativo en C++/DLDD-MAFF-JDLA.cpp`.
- **Resultado esperado:** Núcleo de grafos y cliente HTTP WinHTTP compilando sin advertencias en C++98 estricto.
- **Criterios de aceptación:** Compilación limpia `-std=c++98 -pedantic-errors -Wall -Wextra -lwinhttp`, liberación correcta de manejadores WinHTTP/memoria y 0 infracciones en auditoría sintáctica y de archivo único.
- **Dependencias:** Etapas 0 y 1.
- **Riesgos:** Errores en parseo manual de JSON con caracteres UTF-8 o fugas de manejadores WinHTTP.

### Etapa 3 — CRUD vía API, identidad visual (`ConsoleRenderer`), pruebas contra backend de referencia y aprobación definitiva de C++98 *(ESTADO: `APROBADA Y CERRADA` — `2026-11-22`; C++98 congelado respecto al alcance de Etapa 3)*
- **Objetivo:** Completar el Programa A (C++98) con su identidad visual en consola y todos sus módulos CRUD consumiendo la API local, probarlo integralmente contra un **backend de prueba o implementación de referencia** (sin desarrollar todavía la interfaz gráfica Python) y obtener la **aprobación formal de C++98** como requisito bloqueante antes de la Etapa 4.
- **Actividades:**
  1. Implementar `PaletaColores` (`SetConsoleTextAttribute` con verificación visual en consola real de Windows y doble restauración `restaurarColorBase()` / `restaurarConsolaOriginal()`), `ConsoleRenderer` (`gotoxy`, `GetConsoleScreenBufferInfo`, modo Unicode/ASCII) y todos los menús CRUD en `Aplicativo en C++/DLDD-MAFF-JDLA.cpp`.
  2. Integrar los módulos de consulta de rutas, CRUD (mostrando resultados diferenciados: `REGISTRO_EXITOSO`, `DUPLICADO`, `NO_ENCONTRADO`, `ELIMINACION_RESTRINGIDA`, etc.), estadísticas descriptivas por consola (MergeSort manual) y recarga del grafo desde la API.
  3. Probar completamente C++98 contra un **backend de prueba / implementación de referencia** (cubriendo tanto **Modo con datos** como **Modo sin datos / temporal en memoria** con opción exclusiva **Guardar datos** vía `POST /api/datos/lote`, capitales desconectadas, tarifas pendientes, seguimiento `202 Accepted`, heartbeat, cierre normal y desconexión).
  4. Ejecutar auditoría definitiva de archivo único, C++98 estricto (`-lwinhttp`, sin librerías de terceros ni acceso a SQLite) y 0 infracciones sintácticas; aprobar formalmente C++98.
- **Decisiones necesarias:** Aprobación grupal de cierre definitivo de C++98.
- **Archivos involucrados:** `Aplicativo en C++/DLDD-MAFF-JDLA.cpp`.
- **Resultado esperado:** Aplicación C++98 100 % terminada, visualmente organizada, probada frente a la API y congelada.
- **Criterios de aceptación (funcionales, visuales, comunicación y normativos):**
  - 100 % de casos de prueba C++98 aprobados e Informe de Cumplimiento con 0 infracciones sintácticas y de archivo único.
  - Compila estrictamente en C++98 con `-lwinhttp`, sin librerías externas de terceros y sin acceso directo a SQLite ni persistencia local secundaria.
  - Paleta de colores centralizada verificada en consola real, doble restauración de color, alineación con `gotoxy`, paneles claros de resultados de rutas, soporte Unicode/ASCII y desacoplamiento interfaz/lógica.
  - Comunicación completa (inicio/health, `GET` con filtros, `POST`/`PUT`/`DELETE` con `202` + seguimiento, heartbeat y cierre `INACTIVO`) validada.
- **Dependencias:** Etapa 2. **Esta etapa es condición bloqueante obligatoria para iniciar la Etapa 4.**
- **Riesgos:** Diferencias de comportamiento entre el backend de prueba y el backend definitivo (mitigado respetando fielmente el contrato JSON congelado en Etapa 0).

### Etapa 4 — Backend Python (`--api`), SQLite compartida, PoC UI y núcleo cliente Python *(ESTADO: `FASE 4A APROBADA Y CERRADA` — `2026-11-23`; `FASE 4B NO INICIADA / PENDIENTE DE AUTORIZACIÓN`)*
- **Objetivo:** *(Solo tras aprobar C++98)* Implementar en el único archivo `DLDD-MAFF-JDLA.py` (sin crear módulos `.py` auxiliares) el **backend HTTP local definitivo (`--api`)** siguiendo estrictamente el contrato funcional interno de la Sección 8 sobre `Persistencia/pera.db`; y **solo tras completar y probar satisfactoriamente la Fase 4A**, ejecutar la Fase 4B (validación UI / PoC y núcleo cliente Python).
- **Actividades — Fase 4A (Backend HTTP `--api` y SQLite compartida — solo biblioteca estándar Python, orden obligatorio de construcción) *(ESTADO: `APROBADA Y CERRADA` — `2026-11-23`)*:**
  1. **Resolución de rutas y preparación de `Persistencia/`:** Implementar `resolver_ruta_bd()` a partir de la raíz del proyecto (independiente de `cwd`) y creación automática de `Persistencia/` y `Persistencia/backups/`.
  2. **Implementación de `RepositorioSQLite` y esquema de base de datos:** Implementar `inicializar_base_datos()` (importando `datos_iniciales/*.csv` solo si la BD aún no ha sido inicializada), `obtener_conexion()`, `crear_esquema()` (`PRAGMA journal_mode = WAL`, `PRAGMA foreign_keys = ON`, `UNIQUE`, `CHECK`), `consultar_registros()` (con lista blanca de entidades y campos filtrables, parámetros SQL `?` y `limite`/`desplazamiento`), `insertar_registro()`, `actualizar_registro()`, `eliminar_registro()`, **`procesar_lote_datos()`** (orden topológico, claves lógicas, remapeo/colisiones y conflictos), `validar_integridad()`, `leer_metadato_revision()`, `actualizar_metadato_revision()`, `crear_respaldo()` y `cerrar_conexiones()`.
  3. **Implementación de importación inicial de semilla:** Implementar `importar_semilla_csv()` con validación de columnas, unicidad de peajes por sentido, reporte de advertencias y marca `semilla_importada = 1` en `metadatos_sistema` para no sobrescribir datos ya persistidos.
  4. **Implementación de `GestorSolicitudes`:** Implementar `registrar_solicitud()` (invocado exclusivamente desde admisión atómica), `actualizar_estado()`, `consultar_solicitud()` y `purgar_solicitudes_vencidas()` (5 minutos desde finalización, sin caducar `PENDIENTE`/`PROCESANDO` ni tocar SQLite).
  5. **Implementación de `ColaEscriturasFIFO`:** Implementar `admitir_solicitud(solicitud, gestor_solicitudes)` y `cerrar_admision()` bajo el **mismo `Lock` de admisión** (evitando solicitudes `PENDIENTE` huérfanas), más `obtener_siguiente()`, `consultar_cantidad_pendiente()` y `obtener_estado_cola()`.
  6. **Implementación de `TrabajadorEscritura` y transacciones atómicas:** Implementar `ejecutar()`, `procesar_solicitud()`, `ejecutar_transaccion()` (TX única tanto para escrituras individuales como para `POST /api/datos/lote`: escribe datos y `revision_datos` en `metadatos_sistema` antes de un único `COMMIT` solo si hubo cambios reales, o ejecuta `ROLLBACK` total sin tocar revisión) y `finalizar_trabajador()`.
  7. **Implementación de `GestorSincronizacion`:** Implementar `obtener_revision()`, `preparar_siguiente_revision()`, `confirmar_revision(nueva_revision)` (actualizando la caché en memoria solo tras `COMMIT` único) y `obtener_estado_sincronizacion()`.
  8. **Implementación de `GestorCicloVidaBackend`:** Implementar estado inicial `INICIANDO_GRACIA` con ventana de gracia configurable, `registrar_aplicativo()`, `actualizar_estado_aplicativo()`, `registrar_heartbeat()`, `verificar_timeouts()`, `evaluar_cierre_backend()` (sin cierre prematuro en arranque) e `iniciar_apagado_controlado()` (`SHUTTING_DOWN` en 8 pasos, sin endpoint de apagado).
  9. **Implementación de `ServidorApiPERA` y los 12 endpoints:** Enlace exclusivo en `127.0.0.1` con prevención de instancias duplicadas antes de abrir SQLite; implementar `do_GET()`, `do_POST()` (incluyendo `POST /api/datos/lote` con límite de payload `413`), `do_PUT()`, `do_DELETE()`, `leer_cuerpo_json()`, `enviar_respuesta_json()`, `validar_entidad()` y `validar_filtros()`.
  10. **Pruebas individuales de funciones internas:** Verificar cada método de las 7 clases del backend (resolución de ruta desde distintos `cwd`, WAL, listas blancas de entidades/campos, paginación, admisión atómica FIFO sin huérfanas, `procesar_lote_datos()` con insertados/actualizados/idénticos/conflictos/rollback, atomicidad de `revision_datos` con `COMMIT`/`ROLLBACK`, purga de 5 min, ventana de gracia inicial y timeouts).
  11. **Pruebas de contrato HTTP y JSON:** Verificar códigos HTTP (`200`, `202`, `400`, `404`, `413`, `503`), payloads JSON, rechazo `400` ante filtros no permitidos, `503` sin huérfanas durante `SHUTTING_DOWN`, respuestas detalladas de `POST /api/datos/lote` y comportamiento de clientes ante `SHUTTING_DOWN`.
  12. **Pruebas de integración del backend con C++98 (y cliente de prueba Python):** Validar que el binario aprobado `DLDD-MAFF-JDLA.exe` opera tanto en modo persistente como en modo temporal (guardando lotes en `POST /api/datos/lote`) contra el backend real antes de abrir la Fase 4B.
- **Criterios de aceptación verificables por componente de la Fase 4A (puerta obligatoria para iniciar Fase 4B):**
  - `RepositorioSQLite`: Resuelve siempre `Persistencia/pera.db` desde cualquier `cwd`, crea `Persistencia/` automáticamente, importa semilla solo si no había inicialización previa, opera en WAL con `foreign_keys = ON`, rechaza entidades y campos filtro fuera de lista blanca (`400`), aplica `limite`/`desplazamiento`, resuelve `procesar_lote_datos()` respetando claves lógicas/FKs/conflictos y crea respaldos válidos en `Persistencia/backups/`.
  - `GestorSolicitudes` y `ColaEscriturasFIFO`: Admisión atómica verificada (cero solicitudes `PENDIENTE` huérfanas cuando `cerrar_admision()` se ejecuta en paralelo), orden FIFO estricto, `202` solo si fue admitida y `503` si está en `SHUTTING_DOWN`, y purga únicamente de finalizadas > 5 min.
  - `TrabajadorEscritura` y `GestorSincronizacion`: Datos (individuales o lote) y `revision_datos` en `metadatos_sistema` se confirman en **un único `COMMIT`** solo cuando hubo cambios reales; la caché se actualiza únicamente tras ese `COMMIT`, y ante `ROLLBACK`/lote idéntico/duplicado/conflicto/error la revisión permanece inalterada.
  - `GestorCicloVidaBackend` y `ServidorApiPERA`: Ventana de gracia inicial impide apagado prematuro al arrancar, instancia única verificada, los **12 endpoints** conformes al contrato HTTP/JSON y apagado autónomo `SHUTTING_DOWN` drenando la cola y liberando recursos.
  - Archivo único y restricciones: Todo reside lógicamente en `DLDD-MAFF-JDLA.py` (0 archivos `.py` auxiliares, 0 infracciones sintácticas).
- **Registro formal de cierre de Fase 4A (`2026-11-23` — `APROBADA Y CERRADA`):**
  - **Evidencia de pruebas:** Suite ampliada y separada en dos niveles aprobada con **`22/22 OK`** tanto desde `Aplicativo en Python/DLDD-MAFF-JDLA.py` como desde el binario congelado `PERA.exe` (PyInstaller 6.22.3 / Python 3.15.0): **Nivel 1 (Pruebas Aisladas) `12/12 OK`** y **Nivel 2 (Aceptación Nacional sobre los 8 CSV reales) `10/10 OK`**, conservando las dos correcciones históricas (`A`: Prueba #8 lote; `B`: Prueba #1 `resolver_ruta_bd()` con `sys.frozen`).
  - **Correcciones técnicas validadas en la auditoría complementaria:** **H-01** (importación atómica de los 8 CSV obligatorios con `ROLLBACK` total y reintento limpio preservando `valor_cop = -1` y coordenadas `NULL` en peajes), **H-N1** (estabilidad de claves lógicas, *tombstones* con IDs temporales negativos + `ROLLBACK` y deduplicación segura de `historial_consultas`), **H-N2** (rechazo `503 SHUTTING_DOWN` ante reactivación `ACTIVO`), **H-N3** (drenado por bloques `64 KB` con `read1()`, timeout dinámico acotado al presupuesto operativo de `3.0 s` verificado contra cliente *Slowloris* en `3.00–3.01 s`, aborto inmediato ante fallo de `settimeout()` sin `read`/`read1`, `HTTP 413` real en `10.7 MB` y `22 MB` con `FIFO = 0`), **H-N4** (trazabilidad de inicialización) y **H-N5** (snapshot único WAL `BEGIN DEFERRED` para `total` + `registros` en `GET /api/datos`, `60/60` lecturas concurrentes consistentes).
  - **Integración real C++98 y persistencia:** Validada contra `DLDD-MAFF-JDLA.exe` sin modificar C++98 (`CreateProcessA`, WinHTTP, paginación, CRUD FIFO, lote y apagado autónomo). Bajo coexistencia operativa con un cliente Python externo en estado `ACTIVO` + heartbeats, la **Prueba #8 (modo temporal)** pasó `[OK]` (`12/15` en `--test-etapa3`, correspondiendo los 3 fallos restantes exclusivamente a ganchos artificiales del mock de Etapa 3). `Persistencia/pera.db` íntegra (`PRAGMA integrity_check = ok`, `FK = 0`), puerto `18450` libre, `0` infracciones AST (`Break=0`, `Continue=0`, `IfExp=0`, `Match=0`, `NonStdlib=0`, `VoidPrematureReturn=0`) y 13 archivos protegidos verificados por SHA-256.
  - **Pendientes conservados explícitamente abiertos (no ratificados con este cierre):** **`P-10`** (pendiente de ratificación grupal en sus 5 puntos), **`P-09`** (pendiente de definición) y **Fase 4B** (**no iniciada**, sujeta a autorización independiente).
- **Actividades — Fase 4B (Entorno UI, PoC y núcleo cliente Python — `NO INICIADA / PENDIENTE DE AUTORIZACIÓN`):**
  13. Comprobar compatibilidad real de `PySide6`, `QtWebEngine`, `Matplotlib` y `Folium` (*wheels* Windows) frente a la versión de Python disponible y ejecutar la **Prueba de Concepto (PoC) representativa** de la Sección 20 integrada ya contra el backend `--api`.
  14. Fijar las versiones exactas aprobadas en `Aplicativo en Python/requirements.txt`.
  15. Implementar en el mismo `DLDD-MAFF-JDLA.py` las clases lógicas `ClienteHTTPPython` (lanzamiento de subproceso `--api`, `/health`, heartbeat, `GET`, seguimiento FIFO y consulta `GET /api/sincronizacion/estado`), `GrafoVialPERA` (Dijkstra equivalente a C++98 con reconstrucción segura) y `ControladorPERA` (`ultima_revision_sincronizada`, sin acceso directo a SQLite ni dependencia de `PySide6`).
- **Decisiones necesarias:** Aprobación Go/No-Go de la interfaz Python (`PySide6 + QWebEngineView` vs respaldo `Streamlit`) basada en la PoC representativa y versión de Python validada.
- **Archivos involucrados:** `Aplicativo en Python/DLDD-MAFF-JDLA.py`, `Aplicativo en Python/requirements.txt`, `Persistencia/pera.db`.
- **Resultado esperado:** Backend `--api` completamente funcional y probado sobre `Persistencia/pera.db`, arquitectura UI confirmada empíricamente y núcleo cliente Python validado contra la API.
- **Criterios de aceptación de cierre de Etapa 4:** Todos los criterios de Fase 4A aprobados antes de iniciar Fase 4B; PoC aprobada con todos los criterios de la Sección 20 (o transición a `Streamlit`); 0 infracciones en auditoría sintáctica y de archivo único.
- **Dependencias:** **Etapa 3 aprobada definitivamente (bloqueante obligatorio).**
- **Riesgos:** Bloqueos en SQLite bajo carga simultánea (mitigado con modo WAL + único trabajador FIFO + transacciones cortas) o falta de *wheels* para la versión instalada de Python.

### Etapa 5 — Interfaz gráfica, CRUD vía API, Dashboard y Mapa Interactivo en Python
- **Objetivo:** Completar el modo cliente gráfico de `DLDD-MAFF-JDLA.py` integrando `InterfazPERA`, CRUD consumiendo exclusivamente la API local, `MotorEstadistico` (Dashboard Matplotlib) y `GeneradorMapaFolium` (+ respaldo vectorial offline).
- **Actividades:**
  1. Implementar `InterfazPERA`, `MotorEstadistico` y `GeneradorMapaFolium` dentro del único archivo `Aplicativo en Python/DLDD-MAFF-JDLA.py`.
  2. Conectar todos los formularios CRUD de la interfaz exclusivamente a través de `ControladorPERA` $\to$ `ClienteHTTPPython` $\to$ API `127.0.0.1` (actualización inmediata tras resultado definitivo exitoso, nunca al recibir `202 Accepted`, y **protección de formularios con datos sin guardar** durante la sincronización).
  3. Integrar la **sincronización visual periódica no bloqueante** (`QTimer` + consulta HTTP fuera del hilo principal UI en `PySide6`, o mecanismo equivalente en respaldo) para refrescar automáticamente tablas, grafo, Dashboard Matplotlib y mapa Folium cuando cambie `revision_datos`, conservando datos y reportando estado pendiente ante desconexión temporal.
  4. Integrar el Dashboard Estadístico (KPIs, histogramas y diagramas de barras en Matplotlib) y el espacio de exploración de rutas con Folium/Leaflet + respaldo vectorial offline alimentados únicamente con datos consultados a la API.
  5. Documentar instalación, ejecución (cliente y modo `--api`), requisitos y atribución ODbL en `Aplicativo en Python/README.md`.
- **Decisiones necesarias:** Esquema visual de colores para diferenciar rutas de distancia, tiempo y costo en el mapa.
- **Archivos involucrados:** `Aplicativo en Python/DLDD-MAFF-JDLA.py`, `Aplicativo en Python/requirements.txt`, `Aplicativo en Python/README.md`.
- **Resultado esperado:** Aplicación Python completa (modo cliente gráfico + modo `--api`) en un único archivo fuente.
- **Criterios de aceptación:** Flujo completo origen–destino–mapa–peajes funcional, cero accesos directos a SQLite desde la interfaz, dashboard reactivo a cambios vía API, modo offline operativo y 0 infracciones en auditoría sintáctica y de archivo único.
- **Dependencias:** Etapa 4.
- **Riesgos:** Uso involuntario de expresiones condicionales de una línea (`a if cond else b`) en la capa UI o consultas lentas sin filtros en `/api/datos`.

### Etapa 6 — Pruebas integrales simultáneas (C++98 + Python + Backend) y congelamiento final
- **Objetivo:** Ejecutar las pruebas completas de integración concurrente entre ambos aplicativos ejecutándose simultáneamente o de forma individual sobre el mismo backend y la única SQLite compartida, verificar los **21 criterios de aceptación obligatorios** y congelar el código definitivo.
- **Actividades:**
  1. Ejecutar la batería completa de **15 escenarios de integración simultánea (`I-01` a `I-15`)**, las **11 pruebas específicas de sincronización visual (`S-01` a `S-11`)** y la **matriz obligatoria de interoperabilidad y guardado masivo: 15 grupos conceptuales / 19 casos verificables (`M-01` a `M-15`, incluyendo `M-12A` a `M-12E`)** de la Sección 25.
  2. Ejecutar al menos 15 consultas idénticas de Dijkstra en C++98 y Python sobre la misma base compartida confirmando paridad exacta ($< 0.01\text{ COP}$).
  3. Verificar arranque limpio en máquina de prueba tanto en **Modo con datos (persistente)** (inicializando desde `datos_iniciales/` o reutilizando `Persistencia/pera.db` existente) como en **Modo sin datos (temporal en memoria)** de forma individual por aplicativo.
  4. Realizar la auditoría final definitiva de archivo único, C++98 estricto (`-lwinhttp`) y 0 construcciones prohibidas en ambos archivos.
- **Decisiones necesarias:** Aprobación grupal de congelamiento (*code freeze*) y ajuste definitivo del intervalo de polling de sincronización según resultados empíricos.
- **Archivos involucrados:** `DLDD-MAFF-JDLA.cpp`, `DLDD-MAFF-JDLA.py`, `datos_iniciales/*.csv`, `Persistencia/pera.db`, `requirements.txt`, `README.md`.
- **Resultado esperado:** Sistema completo verificado bajo ejecución simultánea e individual en ambos modos con guardado masivo atómico y congelado sin fallos bloqueantes.
- **Criterios de aceptación obligatorios de cierre técnico (21 verificaciones):**
  1. Existe una sola base de datos SQLite (`Persistencia/pera.db`) utilizada por ambos programas.
  2. Ningún aplicativo cliente (ni C++98 ni la interfaz Python) accede directamente a SQLite.
  3. Ambos aplicativos trabajan simultáneamente o de forma individual, eligiendo cada uno su propio modo de operación (**Modo con datos** vs **Modo sin datos**) sin modo global obligatorio.
  4. No se levantan instancias duplicadas del backend al abrir uno o ambos aplicativos.
  5. Las consultas `GET` se atienden concurrentemente (sin pasar por la cola FIFO).
  6. Las escrituras (`POST`/`PUT`/`DELETE /api/datos` y `POST /api/datos/lote`) se procesan secuencialmente mediante la única cola FIFO.
  7. No se producen duplicados incluso ante solicitudes simultáneas desde C++98 y Python.
  8. Las modificaciones y eliminaciones preservan estrictamente la integridad referencial.
  9. Cada aplicativo recibe el resultado exacto de su propia solicitud vía `/api/solicitudes/{id}`.
  10. Los resultados temporales de solicitudes finalizadas se conservan 5 minutos después de terminar (y nunca caducan las pendientes/en proceso ni se borran datos persistentes).
  11. El backend detecta clientes desconectados inesperadamente mediante el intervalo de *heartbeat*.
  12. El backend no se cierra mientras existan operaciones aceptadas pendientes en la cola FIFO o activas.
  13. El apagado controlado (`SHUTTING_DOWN`) finaliza ordenadamente transacciones, conexiones SQLite, servidor HTTP, hilos y procesos auxiliares.
  14. C++98 compila limpiamente sin abandonar el estándar C++98 ni incorporar bibliotecas externas de terceros, y ambos archivos registran **0 infracciones** en el Informe de Cumplimiento.
  15. Los datos modificados (individuales o por lote) y `revision_datos` en `metadatos_sistema` se confirman en **un único `COMMIT`**, la caché en memoria de `GestorSincronizacion` se actualiza únicamente tras ese `COMMIT` exitoso (nunca en operaciones fallidas, duplicadas, lotes idénticos o revertidas) y se expone en `GET /api/sincronizacion/estado`.
  16. Los cambios confirmados desde cualquier aplicativo (incluyendo un guardado masivo exitoso desde modo temporal) se reflejan automáticamente en los aplicativos en **modo persistente** sin reiniciar ni pulsar botón manual; los aplicativos en **modo temporal** nunca sincronizan cambios externos ni cambian automáticamente a modo persistente tras guardar.
  17. La sincronización no bloquea la UI Python, no modifica consola/grafo desde el hilo auxiliar en C++98, no sobrescribe formularios con datos sin guardar y no genera condiciones de carrera.
  18. Ante pérdida temporal de conexión con el backend, los clientes persistentes conservan sus datos actuales, informan sincronización pendiente y recuperan los cambios al restablecerse la conexión.
  19. La ventana de gracia inicial (`INICIANDO_GRACIA`) impide el apagado prematuro al arrancar, los clientes gestionan `SHUTTING_DOWN` con *backoff* acotado, la admisión FIFO atómica impide solicitudes `PENDIENTE` huérfanas, y `GET /api/datos` valida listas blancas de entidades y campos filtrables con paginación parametrizada (`?`).
  20. La opción **Guardar datos** existe exclusivamente en modo temporal, ejecuta `POST /api/datos/lote` en una transacción única con resumen de `insertados`/`actualizados`/`identicos`/`conflictos`, aplica `ROLLBACK` total ante error conservando intacta la memoria local del cliente, y mantiene la sesión en modo temporal tras guardar.
  21. El backend administra exclusivamente la persistencia compartida y jamás aloja ni sincroniza las sesiones temporales en memoria de C++98 o Python.
- **Dependencias:** Etapas 3 y 5.
- **Riesgos:** Condiciones de carrera en cierre simultáneo de ambos aplicativos o fugas de hilos en el backend (verificados explícitamente en pruebas).

### Etapa 7 — Documentación académica, diagramas UML y video de sustentación
- **Objetivo:** Producir todos los entregables documentales y audiovisuales exigidos por el Parcial 3 reflejando la arquitectura de persistencia compartida mediante API local.
- **Actividades:**
  1. Redactar el documento Word de especificación técnica completo (Sección 26).
  2. Elaborar diagramas UML (casos de uso, secuencia —incluyendo comunicación HTTP/FIFO/heartbeat— y estados —incluyendo ciclo de vida del backend y solicitudes—; Sección 27).
  3. Crear archivo TXT de identificación de integrantes y verificar empaquetado de entregables (Sección 28).
  4. Grabar, editar y revisar el video de sustentación de ~10 minutos (Sección 29) mostrando la ejecución simultánea de C++98 y Python con los tres integrantes visibles e identidad institucional UPC.
- **Decisiones necesarias:** Reparto de guion y demostración en vivo de simultaneidad.
- **Archivos involucrados:** Documento Word, diagramas UML, `identificacion_estudiantes.txt`, video final.
- **Resultado esperado:** Paquete de entrega completo verificado contra la checklist final (Sección 30).
- **Criterios de aceptación:** Checklist 100 % marcada.
- **Dependencias:** Etapa 6.
- **Riesgos:** Subestimar tiempo de edición del video y diagramación UML (reservar al menos 3–4 días dedicados).

---

## 24. Cronograma y distribución del trabajo

Se propone un horizonte realista de **4 semanas (28 días)** para un grupo de **3 estudiantes (Integrante A, Integrante B, Integrante C)** respetando la **secuencialidad estricta (C++98 terminado y aprobado antes de desarrollar Python)** y aplicando revisión cruzada obligatoria:

| Semana | Etapas | Integrante A (Líder Núcleo y C++98) | Integrante B (Líder API, Persistencia y UI) | Integrante C (Líder Datos Reales, Cartografía y QA) | Punto de integración grupal |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Semana 1** | Etapas 0 y 1 | Configura C++98 estricto (`-std=c++98 -lwinhttp`), valida consola `gotoxy`/UTF-8 y diseña structs/listas de adyacencia | Congela contrato de API HTTP/JSON, esquemas SQLite y contratos CSV semilla; prepara backend de prueba de referencia | Consolida capitales (DANE/IGAC), extrae red vial y geometrías (OSM/OSRM-ORS), recopila peajes y combustibles | **Hito 1 (Día 7):** Congelamiento de `datos_iniciales/*.csv`, contrato API/JSON y entorno C++98 |
| **Semana 2** | Etapas 2 y 3 (Solo C++98) | Implementa grafo manual, min-heap, Dijkstra, parser JSON y `ClienteHttpWinHTTP` en `DLDD-MAFF-JDLA.cpp` | Implementa `PaletaColores`, `ConsoleRenderer`, menús CRUD vía API y estadísticas en `DLDD-MAFF-JDLA.cpp` | Ejecuta suite completa de pruebas C++98 contra backend de prueba, casos límite y auditoría sintáctica/archivo único | **Hito 2 (Día 15):** **Aprobación definitiva de C++98** (puerta obligatoria para iniciar Python) |
| **Semana 3** | Etapas 4 y 5 (Backend `--api` y Cliente Python) | Implementa `GrafoVialPERA`, Dijkstra, `MotorEstadistico` y `ClienteHTTPPython` en `DLDD-MAFF-JDLA.py` | Implementa modo `--api` (`RepositorioSQLite` WAL, FIFO, ciclo de vida/heartbeat), ejecuta PoC UI e implementa `ControladorPERA` e `InterfazPERA` | Implementa `GeneradorMapaFolium` + modo offline vectorial y ejecuta auditoría sintáctica Python | **Hito 3 (Día 23):** Backend `--api` y aplicación Python completos y auditados |
| **Semana 4** | Etapas 6 y 7 | Ejecuta pruebas de integración simultánea C++ + Python, redacta secciones de grafos/algoritmos/C++ en Word y graba demo C++ | Corrige hallazgos de concurrencia/ciclo de vida, redacta arquitectura API/SQLite/Python/UML en Word y graba demo Python + simultaneidad | Ejecuta los 21 criterios de aceptación y auditoría final, redacta datos/cartografía/pruebas y edita video | **Hito 4 (Día 28):** Checklist al 100 % y entrega formal del Parcial 3 |

### Regla anti-cuello de botella
Durante la Semana 2 todo el equipo se enfoca en cerrar y aprobar C++98, y en la Semana 3 en el backend `--api` y cliente Python, garantizando revisión cruzada constante: **B revisa el núcleo C++ y WinHTTP de A**, **A revisa el backend FIFO/WAL y la UI de B**, y **C audita sintaxis, archivo único, datos reales y las pruebas de concurrencia e integración de ambos**.

---

## 25. Estrategia de pruebas

### Niveles de prueba
1. **Pruebas unitarias (por componente):** Validación de parser JSON C++98, conversor `galón US -> litro`, cálculo de combustible, min-heap, relajación de Dijkstra, unicidad de peajes por sentido, cola FIFO, purga temporal de 5 minutos y cálculo de mediana/desviación estándar.
2. **Pruebas de comunicación API y concurrencia (Backend `--api`):** Instancia única en `127.0.0.1`, lecturas `GET` concurrentes con filtros bajo WAL, procesamiento secuencial FIFO (`202 Accepted` + `/api/solicitudes/{id}`), validaciones de duplicados/integridad referencial, detección por heartbeat y apagado `SHUTTING_DOWN`.
3. **Pruebas funcionales y de interfaz:** Navegación completa en C++98 (`ConsoleRenderer`, Unicode/ASCII) y en Python (espacio de exploración, Dashboard, mapa Folium y modo offline), tanto en **Modo con datos (persistente)** como en **sesión temporal sin registros**.
4. **Pruebas de integración simultánea y consistencia cruzada (C++98 + Python abiertos al tiempo):** Verificación de paridad exacta de Dijkstra ($< 0.01\text{ COP}$ en 15 rutas) y ejecución de la matriz completa de escenarios concurrentes.

### Matriz de casos especiales del dominio (C++98 y Python)

| # | Caso especial | Escenario de prueba | Comportamiento esperado en C++98 y Python |
| :--- | :--- | :--- | :--- |
| 1 | **Capitales sin conexión terrestre** | Consultar ruta Bogotá $\to$ San Andrés o Bogotá $\to$ Leticia | Dijkstra retorna inalcanzable; muestra mensaje claro indicando el `estado_conectividad` de la ciudad sin inventar conexiones. |
| 2 | **Rutas inexistentes (por desactivación)** | Desactivar todos los tramos incidentes a una capital conectada y consultar ruta hacia ella | Detecta desconexión dinámica del grafo activo e informa que no existe ruta terrestre disponible actualmente. |
| 3 | **Peajes sin tarifa vigente** | Consultar una ruta por criterio `COSTO` que pasa por un peaje con categoría II en estado `PENDIENTE_VALIDACION` (`-1`) | Nunca asume `0 COP` ni la certifica como óptima: en modo estricto excluye la arista; en modo exploratorio la etiqueta `COSTO_INCOMPLETO` y lista los peajes sin tarifa. |
| 4 | **Datos incompletos (grafo vacío o sesión temporal sin historial)** | Evaluar el motor sobre un grafo vacío (`0` ciudades) o iniciar en **Modo sin datos (temporal)** (dataset base de Colombia sin historial de usuario) y abrir estadísticas/historial | Muestra mensajes informativos controlados ("No hay datos suficientes" / "Sin consultas registradas"), sin divisiones por cero ni cierres abruptos y sin afectar `Persistencia/pera.db`. |
| 5 | **CSV semilla dañado o faltante** | Corromper una línea en `datos_iniciales/tramos_viales.csv` o borrar el archivo al solicitar importación al backend | El backend rechaza únicamente los registros corruptos reportando líneas omitidas y mantiene íntegra la base SQLite. |
| 6 | **Registros duplicados y unicidad de peajes** | Intentar insertar ID/clave duplicada o asociar un mismo `id_peaje` a dos aristas del mismo sentido | El trabajador FIFO devuelve `DUPLICADO` (sin confundirlo con `ERROR`), preservando `UNIQUE` y la aditividad exacta en Dijkstra. |
| 7 | **Costos nulos** | Ruta por corredor sin peajes (`0` peajes, `0 COP`) o tramo con peaje exento (`0 COP`) | Calcula correctamente combustible + `0 COP` de peajes; muestra "0 peajes en este recorrido". |
| 8 | **Distancias o tiempos inválidos** | Intentar crear/editar tramo con `distancia_km <= 0`, `tiempo_min <= 0` o `origen == destino` (bucle) | Bloqueado tanto en validación cliente como en el backend/restricciones `CHECK` de SQLite. |
| 9 | **Modificación de datos en vivo** | Duplicar el precio de un combustible o una tarifa clave desde un cliente y recalcular por criterio `COSTO` en el otro | El cambio persiste vía FIFO y, al sincronizar, Dijkstra en ambos aplicativos selecciona la nueva ruta óptima. |
| 10 | **Consistencia cruzada C++98 vs Python** | Comparar salida de 15 viajes idénticos consultados sobre la misma SQLite compartida | Misma secuencia de vértices, misma distancia, mismo tiempo, mismos peajes y diferencia de costo $< 0.01\text{ COP}$. |

### Matriz de pruebas de integración simultánea, concurrencia y ciclo de vida (Etapa 6)

| # | Escenario de integración | Acción de prueba | Resultado esperado verificable |
| :--- | :--- | :--- | :--- |
| I-01 | **Apertura simultánea e instancia única** | Abrir C++98 y Python al mismo tiempo (o lanzar dos intentos casi simultáneos) | Solo existe **una** instancia activa del backend en `127.0.0.1`; `state_cpp == ACTIVO` y `state_py == ACTIVO`. |
| I-02 | **Registro en C++ $\to$ consulta en Python** | C++98 registra una ciudad/peaje (`POST /api/datos`) y Python consulta (`GET /api/datos`) | C++98 recibe `REGISTRO_EXITOSO` vía `/api/solicitudes/{id}` y Python visualiza inmediatamente el registro. |
| I-03 | **Registro en Python $\to$ consulta en C++** | Python registra un tramo/tarifa y C++98 consulta con filtros | Python recibe `REGISTRO_EXITOSO` y C++98 obtiene el nuevo registro sin reiniciar. |
| I-04 | **Colisión de registro duplicado simultáneo** | C++98 y Python envían casi simultáneamente el mismo registro con clave única | La cola FIFO los procesa secuencialmente: el primero recibe `REGISTRO_EXITOSO` y el segundo `DUPLICADO`; en SQLite queda exactamente 1 registro. |
| I-05 | **Modificaciones casi simultáneas** | Ambos clientes envían `PUT /api/datos` sobre el mismo registro casi al tiempo | Se procesan en orden estricto FIFO mediante transacciones SQLite; ambos reciben `MODIFICACION_EXITOSA` sin corrupción ni bloqueo. |
| I-06 | **Consultas concurrentes durante escritura** | Lanzar múltiples `GET /api/datos` filtrados mientras el trabajador FIFO procesa un lote de escrituras | Las consultas se atienden concurrentemente bajo modo WAL sin esperar a que se vacíe la cola FIFO. |
| I-07 | **Eliminación con registros dependientes** | Intentar `DELETE /api/datos` de una ciudad con tramos asociados o peaje con tarifas/tramos dependientes | El backend bloquea la operación, revierte la transacción y responde `ELIMINACION_RESTRINGIDA`. |
| I-08 | **Cierre normal de un aplicativo** | Cerrar ordenadamente C++98 mientras Python sigue abierto (y probar el caso inverso) | El aplicativo cerrado envía `INACTIVO`; el backend permanece activo atendiendo al cliente restante. |
| I-09 | **Cierre inesperado de un aplicativo** | Terminar abruptamente el proceso de C++98 o Python (Administrador de tareas) sin enviar `INACTIVO` | El supervisor detecta la ausencia de *heartbeat* al vencer el timeout y actualiza su estado a `INACTIVO`. |
| I-10 | **Cierre de ambos aplicativos** | Cerrar ambos aplicativos (normal o abruptamente) | Cuando ambos pasan a `INACTIVO`, el backend entra en `SHUTTING_DOWN`, libera recursos y finaliza ordenadamente su proceso. |
| I-11 | **Apagado con solicitudes pendientes en cola** | Encolar varias escrituras y cerrar ambos clientes inmediatamente después | El backend entra en `SHUTTING_DOWN`, rechaza nuevas operaciones, **termina todas las escrituras ya aceptadas en FIFO** y solo entonces cierra SQLite y finaliza. |
| I-12 | **Reinicio del backend y retención de 5 min** | Verificar consulta de `/api/solicitudes/{id}` antes y después de 5 minutos, luego cerrar y reabrir un aplicativo | El seguimiento temporal caduca tras 5 minutos sin afectar datos persistentes; al reabrir, el backend levanta leyendo intacta `Persistencia/pera.db` y su `revision_datos` persistida. |
| I-13 | **Ventana de gracia inicial y colisión con `SHUTTING_DOWN`** | (a) Arrancar el backend y tardar unos segundos antes de registrar el primer cliente; (b) Abrir un cliente justo cuando el backend está en `SHUTTING_DOWN` | (a) El backend no se apaga prematuramente durante la ventana de gracia inicial; (b) el cliente detecta `SHUTTING_DOWN` (`503`), espera con *backoff* acotado la liberación del puerto y arranca una nueva instancia limpia sin bucles descontrolados. |
| I-14 | **Admisión atómica FIFO durante cierre** | Enviar `POST /api/datos` concurrentemente con el disparo de `iniciar_apagado_controlado()` / `cerrar_admision()` | Ninguna solicitud rechazada con `503` queda registrada como `PENDIENTE` huérfana en `GestorSolicitudes`; toda solicitud que recibió `202` se drena y completa antes del cierre. |
| I-15 | **Seguridad de filtros y atomicidad de `revision_datos`** | (a) Enviar `GET /api/datos?entidad=ciudades&campo_invalido=1` o inyección SQL; (b) Forzar `ROLLBACK` en una escritura | (a) Rechazo inmediato `400 Bad Request` por lista blanca de campos; (b) `revision_datos` permanece idéntico tanto en caché en memoria como en `metadatos_sistema`. |

### Matriz de pruebas específicas de sincronización visual (Etapa 6)

| # | Prueba de sincronización | Escenario verificable | Resultado esperado |
| :--- | :--- | :--- | :--- |
| S-01 | **Registro en C++98 $\to$ actualización automática en Python** | Con ambos abiertos, C++98 registra una ciudad/tramo/peaje (`POST`) y confirma resultado definitivo exitoso | C++98 actualiza sus vistas al instante; Python detecta el incremento de `revision_datos` por polling y muestra el nuevo registro sin reiniciar ni pulsar botón manual. |
| S-02 | **Registro en Python $\to$ actualización automática en C++98** | Con ambos abiertos, Python registra un elemento vía CRUD | Python refresca al instante tras el resultado definitivo FIFO; el hilo auxiliar de C++98 activa la bandera de cambio y el hilo principal actualiza sus listas/tablas de forma segura. |
| S-03 | **Modificación cruzada entre aplicaciones** | Editar tarifa de peaje, precio de combustible o distancia de un tramo desde cualquiera de los dos aplicativos | El otro aplicativo refleja los valores actualizados automáticamente tras detectar el cambio en `GET /api/sincronizacion/estado`. |
| S-04 | **Eliminación cruzada entre aplicaciones** | Eliminar un registro válido sin dependencias desde C++98 o desde Python | El registro desaparece automáticamente de las tablas y vistas del otro aplicativo sin requerir reinicio. |
| S-05 | **Actualización de grafo y recálculo de rutas** | Modificar o desactivar un tramo vial clave desde una aplicación y ejecutar Dijkstra en la otra | La otra aplicación reconstruye su grafo de forma segura antes de calcular, reflejando la nueva ruta óptima (o desconexión). |
| S-06 | **Actualización de estadísticas y dashboard** | Registrar/modificar tramos, peajes o consultas desde una aplicación mientras la otra muestra estadísticas/dashboard | Los resúmenes en consola (C++98) y los KPIs, histogramas, barras y mapa (Python) se actualizan reflejando los datos vigentes. |
| S-07 | **Conservación de formularios sin guardar** | Dejar un formulario CRUD abierto con campos escritos sin guardar mientras el otro aplicativo confirma una escritura | La sincronización no borra ni sobrescribe los campos en edición; preserva el trabajo del usuario y refresca de forma no intrusiva. |
| S-08 | **Recuperación tras desconexión temporal del backend** | Interrumpir temporalmente la comunicación con el backend, confirmar un cambio al restablecerlo y observar el cliente | Durante el corte, el cliente conserva sus datos en memoria e informa sincronización pendiente; al reconectar, detecta la nueva versión y sincroniza automáticamente. |
| S-09 | **Ausencia de condiciones de carrera locales** | Disparar sincronización automática mientras el hilo principal calcula Dijkstra o navega menús/vistas | No se producen corrupciones de memoria, caídas de interfaz ni lecturas parciales del grafo; las actualizaciones se ejecutan secuencialmente y sincronizadas. |
| S-10 | **Cero falsos refrescos en solicitudes fallidas o duplicadas** | Enviar una escritura duplicada (`DUPLICADO`), inválida (`ERROR`) o restringida (`ELIMINACION_RESTRINGIDA`) | `revision_datos` **no** se incrementa, no se dispara recarga innecesaria en el otro aplicativo y no se refresca con `202 Accepted` antes del resultado definitivo. |
| S-11 | **Paginación completa y detección de cambio de `revision_datos` durante descarga** | Consultar una entidad con más registros que `limite` (varias páginas) y confirmar una escritura desde el otro cliente a mitad de la descarga paginada | El cliente lee `total` (antes de paginación), recorre todas las páginas mediante `desplazamiento`, detecta que `revision_datos` cambió durante la descarga, descarta el lote inconsistente, repite la descarga completa y solo reconstruye el grafo/vistas con un conjunto íntegro. |

### Matriz de pruebas obligatorias de interoperabilidad, modos individuales y guardado masivo (Etapa 6)

| # | Escenario de prueba | Acción verificable | Resultado esperado |
| :--- | :--- | :--- | :--- |
| M-01 | **Python temporal + C++ persistente** | Crear/modificar registros en Python temporal y pulsar **Guardar datos** (`POST /api/datos/lote`) | El backend confirma el lote e incrementa `revision_datos`; C++ detecta la nueva revisión y actualiza sus estructuras, vistas y grafos. Python sigue en modo temporal. |
| M-02 | **C++ temporal + Python persistente** | Crear/modificar registros en C++ temporal y ejecutar **Guardar datos** (`POST /api/datos/lote`) | El backend confirma el lote e incrementa `revision_datos`; Python detecta el cambio y actualiza tablas, grafo, dashboard y mapa. C++ sigue en modo temporal. |
| M-03 | **Python temporal + C++ temporal (guardado desde Python)** | Guardar datos desde Python mientras C++ permanece en modo temporal | Los datos de Python pasan a `Persistencia/pera.db`, pero C++ **no** modifica ni sincroniza su sesión temporal en memoria. |
| M-04 | **Python temporal + C++ temporal (guardado desde C++)** | Guardar datos desde C++ mientras Python permanece en modo temporal | Los datos de C++ pasan a `Persistencia/pera.db`, pero Python **no** modifica ni sincroniza su sesión temporal en memoria. |
| M-05 | **Python persistente + C++ persistente (cambio en Python)** | Modificar un registro vía CRUD desde Python | Se persiste vía FIFO, incrementa `revision_datos` y C++ actualiza automáticamente sus vistas y grafo. |
| M-06 | **Python persistente + C++ persistente (cambio en C++)** | Modificar un registro vía CRUD desde C++ | Se persiste vía FIFO, incrementa `revision_datos` y Python actualiza automáticamente tablas, grafo, dashboard y mapa. |
| M-07 | **Única aplicación abierta en modo temporal** | Abrir solo C++ (o solo Python) en modo sin datos, realizar CRUD, pulsar **Guardar datos** y seguir trabajando | Carga el dataset base de Colombia desde CSV (sin historial ni registros de usuario), guarda correctamente los cambios en `Persistencia/pera.db`, permanece en modo temporal y **no** cambia a modo persistente ni sincroniza contra SQLite. |
| M-08 | **Única aplicación abierta en modo persistente** | Abrir solo C++ (o solo Python) en modo con datos y ejecutar CRUD y consultas | Opera al 100 % sin depender del otro aplicativo, sin botón separado de guardar y reflejando cambios directamente en SQLite. |
| M-09 | **Guardado masivo mixto (nuevos, modificados e idénticos)** | Enviar un lote que contenga registros nuevos, modificaciones legítimas sobre entidades existentes y registros idénticos | El backend integra los cambios en una única transacción, devuelve el conteo exacto de `insertados`, `actualizados` e `identicos` sin duplicar ni ejecutar `UPDATE` sobre idénticos, e incrementa `revision_datos` una sola vez. |
| M-10 | **Guardado masivo con colisión de IDs y conflicto de identidad** | Enviar un lote con un ID positivo que ya pertenece a una entidad lógica distinta en la misma tabla | El backend detecta `CONFLICTO_IDENTIDAD`, **no** sobrescribe la entidad persistida y reporta el conflicto explícitamente. |
| M-11 | **Guardado masivo con relaciones inválidas (rollback completo)** | Enviar un lote con un tramo o tarifa apuntando a una ciudad/peaje inexistente | Se ejecuta `ROLLBACK` total en SQLite (ningún registro del lote queda a medias), `revision_datos` no cambia y la aplicación temporal conserva intactas sus estructuras en memoria. |
| M-12A | **Concurrencia temporal con backend activo al iniciar (misma entidad modificada)** | Con el backend activo, iniciar sesión temporal (captura puntual de `revision_base` sin descargar registros), modificar entidad A–B en memoria mientras el otro cliente persistente modifica A–B en SQLite y ejecutar **Guardar datos** | El backend detecta `ultima_revision_modificacion(A–B) > revision_base`, reporta `CONFLICTO_CONCURRENTE` y evita sobrescritura silenciosa. |
| M-12B | **Concurrencia temporal con entidad diferente modificada (cero falsos conflictos)** | Con `revision_base` capturada, modificar A–B en sesión temporal mientras el cliente persistente modifica otra entidad distinta C–D en SQLite y ejecutar **Guardar datos** | El backend verifica que `ultima_revision_modificacion(A–B) <= revision_base` y confirma la actualización legítima de A–B sin falsos conflictos. |
| M-12C | **Concurrencia temporal con backend apagado al iniciar (`revision_base = null`)** | Iniciar sesión temporal con el backend apagado, preparar registros nuevos y una modificación sobre una entidad ya existente en SQLite y ejecutar **Guardar datos** | Los registros nuevos se procesan normalmente; ante la entidad existente con atributos distintos se aplica la política aprobada en `P-10` (conflicto conservador en Opción 2A, sin sobrescritura silenciosa). |
| M-12D | **Eliminación concurrente (*tombstone*) de entidad modificada en sesión temporal** | Con `revision_base` capturada, modificar entidad A–B en sesión temporal mientras un cliente persistente la elimina físicamente en SQLite (registrando *tombstone* en `registro_eliminaciones`) y ejecutar **Guardar datos** | El backend detecta `revision_eliminacion > revision_base` en `registro_eliminaciones`, reporta **`CONFLICTO_ELIMINACION_CONCURRENTE`** y **no** reinserta silenciosamente A–B como si fuera nueva. |
| M-12E | **Guardado de entidad existente sin cambios concurrentes** | Con `revision_base` capturada y sin modificaciones ni eliminaciones concurrentes sobre A–B en SQLite, guardar una actualización legítima de A–B desde sesión temporal | El backend confirma `actualizados = 1`, incrementa `revision_datos` en un único `COMMIT` y notifica el nuevo estado sin conflictos. |
| M-13 | **Cierre de aplicación temporal sin guardar** | Crear datos en sesión temporal y cerrar la aplicación sin usar **Guardar datos** | Ningún cambio temporal pasa a `Persistencia/pera.db` y `revision_datos` permanece igual. |
| M-14 | **Guardado exitoso y posterior cierre de sesión temporal** | Ejecutar **Guardar datos** exitosamente en modo temporal, cerrar la aplicación y abrir un cliente en modo persistente | Los datos guardados permanecen intactos en `Persistencia/pera.db` y aparecen al consultar en modo persistente. |
| M-15 | **Aislamiento persistente de sesión temporal tras guardar** | Después de guardar desde una sesión temporal, realizar cambios desde otro aplicativo en modo persistente | La aplicación temporal **no** incorpora los cambios externos ni activa polling, aunque haya guardado anteriormente. |

---

# PARTE VI. DOCUMENTACIÓN Y ENTREGA

## 26. Documento de especificación técnica

El documento Word académico seguirá normas institucionales de la Universidad Popular del Cesar y se estructurará en 12 capítulos claros:
1. **Portada, tabla de contenido e introducción:** Contexto de la red vial colombiana y motivación académica de PERA.
2. **Objetivos:** Objetivo general y objetivos específicos (grafos, optimización, persistencia compartida vía API HTTP local, visualización y estadística).
3. **Alcance y limitaciones:** Qué resuelve PERA, manejo de capitales sin conexión terrestre, ausencia de tráfico en vivo y clasificación de fuentes de datos.
4. **Especificación de requerimientos:** Matriz de requisitos funcionales, no funcionales y restricciones (C++98 + WinHTTP, archivo único, programación estructurada, API local `127.0.0.1`).
5. **Arquitectura del sistema:** Arquitectura cliente-servidor local, arquitectura interna de C++98 (cliente WinHTTP) y Python (modo `--api` + modo cliente gráfico), justificación de persistencia compartida, cola FIFO y ciclo de vida.
6. **Diseño de estructuras de datos y grafos:** Justificación de listas de adyacencia, topología común con 3 grafos ponderados ($G_d, G_t, G_c$), nodos auxiliares y unicidad estructural de peajes por sentido.
7. **Diseño de algoritmos y análisis de complejidad:** Explicación formal, pseudocódigo estructurado y complejidad temporal/espacial de Dijkstra, BFS, MergeSort y cálculos de costos.
8. **Modelo de datos, persistencia compartida y API HTTP local:** Diccionario de datos, diagrama entidad-relación, esquema SQLite compartido (modo WAL), catálogo formalizado de los 12 endpoints (`/health`, `/api/aplicativos/*`, `/api/sincronizacion/estado`, `/api/datos`, `/api/datos/lote`, `/api/solicitudes/{id}`, `/api/cola/estado`), modos de operación individuales y formato CSV inicial.
9. **Selección tecnológica y cartografía:** Comparativa justificada (OSM, Folium/Leaflet, OSRM/ORS vs Google Maps, PySide6 vs Streamlit, WinHTTP en C++98) y licencias (ODbL).
10. **Estrategia y resultados de pruebas:** Evidencia (capturas y tablas) de pruebas unitarias, casos especiales, ejecución simultánea e individual (4 escenarios + 2 casos individuales), guardado masivo (`POST /api/datos/lote`), concurrencia FIFO/WAL, sincronización visual, ciclo de vida/apagado controlado y reporte de cumplimiento de restricciones de código.
11. **Manual de usuario resumido:** Compilación C++98 (`-lwinhttp`), entorno Python (`requirements.txt`), inicio automático del backend (`--api`), elección individual de **Modo con datos (persistente)** o **Modo sin datos (temporal en memoria con Guardar datos)** y guía de uso de ambos aplicativos.
12. **Diagramas UML, conclusiones y referencias:** Inclusión de los diagramas UML de la Sección 27, conclusiones técnicas y referencias oficiales (DANE, IGAC, ANI, INVÍAS, MinMinas, OSM).

---

## 27. Diagramas UML

| Tipo de diagrama UML | Procesos que debe representar | Actores / Entidades participantes |
| :--- | :--- | :--- |
| **1. Diagrama de Casos de Uso (General)** | Visión global de interacción en ambos aplicativos: elegir modo individual al iniciar (**Modo con datos** vs **Modo sin datos**), gestionar ciudades/tramos/peajes/tarifas/perfiles/combustibles, calcular ruta óptima (3 criterios), visualizar mapa interactivo (Python), consultar estadísticas/dashboard, ejecutar **Guardar datos** (exclusivo en modo temporal vía `POST /api/datos/lote`) y supervisión automática del servicio local *(inicialización inicial desde semilla CSV realizada por el backend si la BD no ha sido inicializada)*. | **Usuario / Viajero**, **Administrador de Red Vial**, **Backend Python (`--api`) / SQLite Compartida** (actor secundario). |
| **2. Diagrama de Secuencia — Cálculo de Ruta Óptima** | Flujo desde selección de origen, destino, criterio, perfil y categoría $\to$ obtención de datos locales (en modo temporal desde memoria; en modo persistente sincronizados vía `GET /api/datos` paginado) $\to$ ejecución de Dijkstra local sobre `GrafoVial` $\to$ cálculo de combustible y peajes $\to$ registro en historial (en memoria si temporal o vía `POST /api/datos` si persistente) $\to$ renderizado de resultados (consola en C++ / paneles + mapa Folium en Python). | `Usuario`, `Interfaz (Consola/UI)`, `Controlador`, `GrafoVial`, `ClienteHTTP (WinHTTP/Python)`, `ServidorApiPERA`, `RepositorioSQLite`, `GeneradorMapa (Python)`. |
| **3. Diagrama de Secuencia — Escritura Individual / Guardado Masivo (`POST /api/datos/lote`), Sincronización Visual y Ciclo de Vida** | Flujo de escritura `POST`/`PUT`/`DELETE /api/datos` o guardado masivo `POST /api/datos/lote` desde un cliente $\to$ admisión atómica `admitir_solicitud()` (`202 Accepted` o `503` sin huérfanas) $\to$ `TrabajadorEscritura` inicia TX SQLite única, ejecuta la operación o `procesar_lote_datos()` en orden topológico con resolución de identidad/conflictos, solicita `preparar_siguiente_revision()`, persiste `revision_datos` en `metadatos_sistema` y ejecuta un único `COMMIT` (solo si hubo cambios reales) $\to$ tras `COMMIT` invoca `confirmar_revision()` (o `ROLLBACK` total sin alterar revisión ni borrar memoria temporal) $\to$ clientes en **modo persistente** sincronizan vía polling `GET /api/sincronizacion/estado` mientras clientes en **modo temporal** permanecen aislados; incluye flujo separado de heartbeat y apagado `SHUTTING_DOWN`. | `Cliente Autor (C++/Python)`, `Otro Cliente (Persistente / Temporal)`, `ServidorApiPERA`, `ColaEscriturasFIFO`, `GestorSolicitudes`, `TrabajadorEscritura`, `GestorSincronizacion`, `GestorCicloVidaBackend`, `RepositorioSQLite`. |
| **4. Diagrama de Estados — Ciclo de vida de Solicitud FIFO y del Backend** | (a) Solicitud: `PENDIENTE` $\to$ `PROCESANDO` $\to$ (`COMPLETADA` / `DUPLICADA` / `ERROR`) $\to$ `Purgada (tras 5 min)`. (b) Backend: `Iniciando (adquiriendo puerto)` $\to$ `INICIANDO_GRACIA (ventana inicial sin cierre prematuro)` $\to$ `ACTIVO (atendiendo clientes)` $\to$ `SHUTTING_DOWN (cerrando admisión, drenando FIFO y cerrando recursos)` $\to$ `Finalizado`. | Entidades `SolicitudEscritura` y `BackendPERA`. |
| **5. Diagrama de Estados — Ciclo de vida de un Tramo Vial / Consulta de Ruta** | Estados de tramo: `No registrado` $\to$ `Activo` $\leftrightarrow$ `Inactivo (desactivado lógicamente)` $\to$ `Eliminado` (o rechazado con `ELIMINACION_RESTRINGIDA`). Estados de consulta: `Inicio` $\to$ `Validando nodos` $\to$ `Ejecutando Dijkstra` $\to$ (`Inalcanzable` / `COSTO_INCOMPLETO` / `Ruta completa`). | Entidades `AristaVial` y `ConsultaRuta`. |

---

## 28. Estructura final de entregables

```text
ENTREGA_PARCIAL3_PERA_DLDD-MAFF-JDLA/
├── identificacion_estudiantes.txt              # Nombres completos, códigos, programa, asignatura y docente
├── Especificacion_Tecnica_PERA.docx            # Documento Word técnico completo (incluye UML embebidos)
├── Diagramas_UML/                              # Exportaciones en alta resolución (PNG/SVG) de Casos de Uso, Secuencia y Estados
├── Video_Sustentacion/                         # Enlace o archivo del video (~10 min) y guion de apoyo
├── datos_iniciales/                            # Fuente CSV interoperable para importación inicial del backend
│   ├── ciudades.csv
│   ├── tramos_viales.csv
│   ├── geometrias_tramos.csv
│   ├── peajes.csv
│   ├── tarifas_peaje.csv
│   ├── tramo_peajes.csv
│   ├── combustibles.csv
│   └── perfiles_vehiculares.csv
├── Persistencia/                               # Persistencia compartida única en la raíz del proyecto (acceso exclusivo del backend Python)
│   ├── pera.db                                 # Base de datos SQLite compartida (modo WAL; archivos -wal/-shm junto a ella)
│   └── backups/                                # Copias de seguridad manuales de SQLite
├── Aplicativo en C++/
│   └── DLDD-MAFF-JDLA.cpp                      # ÚNICO archivo fuente C++98 (cliente consola + grafo + WinHTTP)
└── Aplicativo en Python/
    ├── DLDD-MAFF-JDLA.py                       # ÚNICO archivo fuente Python (modo cliente gráfico + modo servidor --api)
    ├── requirements.txt                        # Versiones exactas de dependencias
    └── README.md                               # Guía de compilación (-lwinhttp), ejecución, API local y atribución ODbL
```

---

## 29. Preparación de la sustentación

### Guion estructurado para el video explicativo (~10 minutos)
Los tres integrantes deben aparecer visibles en cámara (recuadro o alternancia cuidada), portando o mostrando adecuadamente la **identidad institucional de la Universidad Popular del Cesar** (portada con escudo/colores institucionales, nombre de facultad, asignatura y docente) y audio claro.

| Bloque | Duración aprox. | Responsable sugerido | Contenido clave a presentar |
| :--- | :--- | :--- | :--- |
| **1. Presentación e introducción al problema** | 0:55 min | Integrante C | Saludo institucional UPC, presentación de los 3 integrantes, qué es PERA y qué problema real de rutas intermunicipales en Colombia resuelve. |
| **2. Arquitectura compartida y API local** | 1:25 min | Integrante B | Dos clientes equivalentes en archivo único, persistencia centralizada en SQLite compartida vía backend Python (`--api`, `127.0.0.1`), WinHTTP en C++98, consultas concurrentes WAL, cola FIFO de escrituras, heartbeat y apagado controlado. |
| **3. Estructuras de datos y algoritmos** | 1:40 min | Integrante A | Explicación de la topología común con los 3 grafos ponderados ($G_d, G_t, G_c$), listas de adyacencia manuales, Dijkstra ($O((\|V\|+\|E\|)\log \|V\|)$), manejo de capitales sin conexión terrestre y unicidad estructural de peajes por sentido. |
| **4. Demostración en vivo — C++98** | 2:00 min | Integrante A | Compilación con `-std=c++98 -lwinhttp`, arranque automático del backend, interfaz `ConsoleRenderer`/`gotoxy`, consulta comparativa de una ruta real (distancia/tiempo/costo), operación CRUD vía FIFO y resúmenes estadísticos por consola. |
| **5. Demostración en vivo — Python, Simultaneidad, Sincronización Visual, Dashboard y Mapa** | 2:45 min | Integrantes B y C | Apertura simultánea junto a C++98 demostrando **sincronización visual automática** (`revision_datos`: un cambio en C++ actualiza tablas, grafo, dashboard y mapa en Python sin reiniciar ni recargar manualmente, y viceversa), consulta idéntica verificando paridad, mapa Folium embebido con geometría real y peajes, capital sin conexión terrestre y cierre ordenado del backend. |
| **6. Resultados, aprendizajes y conclusiones** | 1:15 min | Todos (cierre conjunto) | Equivalencia verificada entre ambos lenguajes, concurrencia segura sin duplicados, limitaciones honestas del modelo (sin tráfico en vivo, vigencia de tarifas) y cierre institucional. |

---

## 30. Lista de verificación final

### Cumplimiento normativo y de código
- [ ] Todo el código C++ reside únicamente en `Aplicativo en C++/DLDD-MAFF-JDLA.cpp` (cero `.h`, `.hpp` u otros `.cpp`).
- [ ] Todo el código Python (modo cliente gráfico y modo backend `--api`) reside únicamente en `Aplicativo en Python/DLDD-MAFF-JDLA.py` (cero `.py` auxiliares).
- [ ] `DLDD-MAFF-JDLA.cpp` compila limpio con `g++ -std=c++98 -pedantic-errors -Wall -Wextra -lwinhttp` sin bibliotecas externas de terceros ni SQLite enlazado.
- [ ] Auditoría sintáctica aprobada con **0 infracciones** en ambos archivos (`break`, `continue`, `switch`, operadores ternarios, expresiones condicionales de una línea en Python y `return` prematuro en funciones `void`/procedimientos).

### Cumplimiento funcional, de concurrencia y de datos
- [ ] Existe una única base de datos SQLite compartida (`Persistencia/pera.db`) accedida exclusivamente por el backend Python (`--api` en `127.0.0.1`); ningún aplicativo cliente accede directamente a SQLite.
- [ ] Ambos programas pueden ejecutarse individualmente o simultáneamente sin levantar instancias duplicadas del backend, permitiendo elegir individualmente al iniciar **Modo con datos (persistente)** o **Modo sin datos (temporal en memoria)** sin modo global obligatorio.
- [ ] La opción **Guardar datos** (`POST /api/datos/lote`) existe únicamente en modo temporal, opera en transacción única FIFO con resolución de identidad/conflictos y rollback completo ante fallo, mantiene la sesión en modo temporal tras guardar y dispara actualización en clientes persistentes vía `revision_datos`.
- [ ] Consultas `GET` concurrentes (WAL), escrituras secuenciales por cola FIFO (`202 Accepted` + seguimiento `/api/solicitudes/{id}`), prevención de duplicados, integridad referencial, retención de 5 minutos, heartbeat y apagado `SHUTTING_DOWN` verificados.
- [ ] Sincronización visual automática (`revision_datos` + `GET /api/sincronizacion/estado` + polling no bloqueante en modo persistente) y reglas de interoperabilidad verificadas con las **11 pruebas de sincronización (`S-01` a `S-11`)** y los **15 grupos conceptuales / 19 casos verificables de interoperabilidad y guardado masivo (`M-01` a `M-15`, incluyendo `M-12A` a `M-12E`)** (sin falsos refrescos, protegiendo formularios sin guardar y reconstruyendo el grafo de forma segura).
- [ ] Los 3 criterios de optimización (distancia, tiempo, costo económico) operan sobre nuestro propio algoritmo de Dijkstra en ambos lenguajes.
- [ ] Operaciones CRUD completas (crear, consultar, modificar, desactivar y eliminar) respetando estrictamente el modo activo de cada sesión: en **modo persistente** se ejecutan mediante la API directamente sobre SQLite (sin botón de guardar); en **modo temporal** se ejecutan exclusivamente sobre las estructuras locales en memoria, persistiendo únicamente cuando el usuario ejecuta la opción exclusiva **Guardar datos** (`POST /api/datos/lote`).
- [ ] Capitales sin conexión terrestre manejadas explícitamente sin inventar aristas.
- [ ] Ningún dato faltante fue inventado; tarifas y combustibles conservan fecha de vigencia, fuente y unidad clara (`COP/L`).
- [ ] Pruebas cruzadas C++98 vs Python coinciden en ruta, distancia, tiempo, peajes y costos sobre la base compartida.
- [ ] Estadísticas descriptivas en consola (C++98) con identidad visual (`ConsoleRenderer`, paleta centralizada, doble restauración de color, paneles alineados y modo Unicode/ASCII) y Dashboard con histogramas y diagramas de barras (Python) operativos.
- [ ] Mapa interactivo Folium/Leaflet con rutas reales y peajes funcionando (más respaldo vectorial offline y atribución ODbL).

### Cumplimiento de entregables académicos
- [ ] `requirements.txt` (versiones exactas) y `README.md` probados en instalación limpia.
- [ ] Documento Word completo con diagramas UML de Casos de Uso, Secuencia y Estados.
- [ ] Archivo `identificacion_estudiantes.txt` completo.
- [ ] Video de ~10 minutos verificado (audio, video, 3 integrantes visibles, identidad institucional UPC).

---

# PARTE VII. DECISIONES FINALES

## 31. Matriz de decisiones arquitectónicas

| # | Decisión | Alternativas evaluadas | Alternativa recomendada | Justificación técnica y académica | Nivel de certeza | Consecuencias |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Topología de grafos** | (A) 3 grafos físicamente separados; (B) Topología vial común dirigida con 3 criterios de ponderación ($G_d, G_t, G_c$) | **Alternativa B (Topología común dirigida + 3 funciones de peso)** | Evita desincronización CRUD, soporta costos dinámicos por vehículo/categoría de peaje y cumple formalmente los 3 grafos ponderados sobre $(V,E)$. | Alta | Requiere una función de peso bien estructurada y listas de adyacencia con aristas dirigidas. |
| 2 | **Algoritmo de rutas** | BFS, Bellman-Ford, Floyd-Warshall, Dijkstra con arreglo lineal, Dijkstra con min-heap | **Dijkstra con montículo binario mínimo (min-heap)** | Todos los pesos son no negativos ($\ge 0$); ofrece complejidad óptima $O((\|V\|+\|E\|)\log \|V\|)$ y alto valor pedagógico en C++98. | Alta | Exige validar estrictamente distancias, tiempos y tarifas $\ge 0$ en CRUD y carga de archivos. |
| 3 | **Persistencia y concurrencia (C++98 y Python)** | Persistencias independientes (CSV + SQLite), SQLite enlazado en C++, **SQLite única compartida administrada por Backend Python (`--api`) vía API HTTP local `127.0.0.1`** | **Persistencia compartida centralizada (SQLite única en modo WAL + Backend `--api` + Consultas `GET` concurrentes + Cola FIFO de escrituras)** | Permite ejecución simultánea de C++98 y Python sobre una fuente única de verdad con integridad referencial, sin enlazar SQLite en C++ y manteniendo ambos archivos fuente únicos. | Alta (ratificada) | Ningún cliente accede directamente a SQLite; el backend administra su propio ciclo de vida (`state_cpp`, `state_py`, heartbeat, `SHUTTING_DOWN`) y retiene resultados FIFO 5 minutos. |
| 4 | **Comunicación cliente C++98 con el backend** | Librerías externas (libcurl/cpp-httplib), sockets manuales crudos, **WinHTTP (`<winhttp.h>`) + `CreateProcess`** | **WinHTTP (API nativa de Windows, `-lwinhttp`) + `CreateProcess` + parser JSON ligero C++98** | No introduce librerías externas de terceros ni abandona el estándar C++98; soporta HTTP local en `127.0.0.1` y lanzamiento controlado del proceso `--api`. | Alta (ratificada) | Requiere enlazar `-lwinhttp` en compilación Windows y congelar un contrato JSON simple y determinístico en Etapa 0. |
| 5 | **Formato de datos iniciales** | JSON, SQL dump, CSV interoperable (`;` UTF-8) | **CSV interoperable (`datos_iniciales/*.csv`) importado por el backend** | Mantiene trazabilidad, auditabilidad en hoja de cálculo y carga inicial limpia hacia `Persistencia/pera.db` cuando la base aún no ha sido inicializada (sin interferir con las sesiones en modo temporal en memoria). | Alta | El backend valida columnas, unicidad y referencias al importar la semilla CSV hacia SQLite. |
| 6 | **Interfaz Python** | Tkinter, CustomTkinter *(descartada)*, CustomTkinter + pywebview, tkintermapview, pywebview único (HTML/JS), **PySide6 + QWebEngineView**, Streamlit, Dash, Flask | **Arquitectura candidata principal (pendiente de validación empírica): Escritorio nativo con `PySide6` + `QWebEngineView`** *(Respaldo: `Streamlit` web local)* | Sustituye a `CustomTkinter` (descartada y no conservada) por la integración nativa de `QWebEngineView` para mostrar Folium/Leaflet dentro de la ventana de PERA, Matplotlib nativo (`FigureCanvasQTAgg`) y separación lógica en 1 único archivo `.py`. | Media–Alta *(pendiente de PoC representativa en Etapa 4)* | No es una solución liviana (peso/RAM pendientes de medición en PoC); requiere verificar compatibilidad real de versión de Python y *wheels* en Windows en la Etapa 4. |
| 7 | **Cartografía y visualización** | Google Maps Platform, OpenStreetMap + Folium/Leaflet | **OpenStreetMap (ODbL) + Folium/Leaflet** | Gratuito, sin tarjeta de crédito, permite almacenar localmente geometrías simplificadas respetando licencia ODbL y el enunciado sugiere Folium. | Alta | Requiere atribución visible de OSM y estrategia de respaldo para el mapa base sin internet. |
| 8 | **Motor de enrutamiento** | Google Directions API, OSRM, GraphHopper, Valhalla, openrouteservice | **Preprocesamiento offline tramo a tramo con openrouteservice (cuota gratuita) u OSRM local** | Extrae distancias, tiempos base y polilíneas reales sin reemplazar el algoritmo de Dijkstra en tiempo de ejecución. | Alta | El usuario final no depende de cuotas de API para calcular rutas sobre los tramos cargados. |
| 9 | **Estrategia offline** | Solo online, descarga masiva de *tiles*, núcleo 100 % offline + respaldo vectorial Matplotlib | **Núcleo/geometrías/dashboard 100 % offline + Folium online + modo mapa vectorial offline** | Realista en almacenamiento, legal frente a políticas de *tiles* de OSM y garantiza demostración incluso sin conexión a internet. | Alta | El fondo cartográfico detallado de Folium solo aparece con internet; sin red opera el mapa vectorial. |
| 10 | **Modelo de peajes y clasificación física (Opción 2)** | Selección manual de categoría romana única, homologación ciega `IIA -> II`, **separación en 3 capas (perfil energético / 7 clases físicas / 3 esquemas tarifarios) + matriz de evidencias con protección *fail-closed*** | **Catálogo normalizado + invariante de 1 peaje por arista dirigida y sentido + Opción 2 (7 clases físicas + 3 esquemas + bloqueo/aviso `COSTO_INCOMPLETO` para correspondencias `NO_VERIFICADA`)** | Garantiza aditividad exacta **dentro de Dijkstra**, evita cobros cruzados incorrectos entre concesiones de 5 y 7 categorías (`I..V`, `I..VII`, `IIA..IIC`) e impide usar silenciosamente equivalencias sin respaldo oficial (Accenorte `II..VII`). | Alta (aprobada en Cierre Etapa 1) | Exige selección obligatoria de clase de carga en Perfil 4, conservar intactas las etiquetas en `tarifas_peaje.csv` y aplicar bloqueo estricto / `COSTO_INCOMPLETO` en `G_c` para cualquier correspondencia `NO_VERIFICADA`. |
| 11 | **Modelo de combustible y vehículos** | Valor libre por consulta, catálogo amplio de modelos, 4 perfiles vehiculares en `km/L` + `COP/L` independientes de categoría de peaje | **4 perfiles vehiculares + unidad interna `COP/L` (conversor desde `galón US`) + categoría de peaje desacoplada** | Equilibrio entre realismo y simplicidad explicable; evita mezclar galones con litros y respeta que consumo y peaje son dimensiones distintas. | Alta | Rendimientos y precios deben quedar documentados con fuente, fecha y estado de validación. |
| 12 | **Consola C++98, `ConsoleRenderer`, `gotoxy` y UTF-8** | Eliminar `<windows.h>`/`<conio.h>` vs conservar `gotoxy`, `ConsoleRenderer` y activar UTF-8 en consola Windows | **Conservar `gotoxy`, `PaletaColores`, `ConsoleRenderer` (`<windows.h>`, `<conio.h>`) bajo `-std=c++98 -lwinhttp` + UTF-8 (`65001`) + respaldo ASCII** | Distingue estándar del lenguaje C++98 de APIs nativas de Windows; verificado bajo `-std=c++98 -pedantic-errors` y garantiza presentación estructurada con doble restauración de color. | Alta (ratificada) | Acopla la consola y WinHTTP a Windows (entorno oficial del proyecto); requiere verificación visual de paleta en consola real. |
| 13 | **Orden de desarrollo** | Desarrollo paralelo C++ y Python vs desarrollo estrictamente secuencial | **Secuencial estricto: C++98 completo, probado (frente a backend de prueba/referencia) y aprobado ANTES de desarrollar la interfaz Python** | Evita dispersión, consolida C++98 como referencia verificada y evita adelantar prematuramente la interfaz gráfica Python. | Alta (ratificada) | Exige congelar el contrato API/JSON en Etapa 0 y definir el backend de prueba temporal para validar C++98 en Etapa 3. |
| 14 | **Sincronización visual entre clientes simultáneos** | Recarga manual por botón, WebSockets/SSE, **polling periódico de versión global (`revision_datos` + `GET /api/sincronizacion/estado`)** | **Polling periódico con contador global `revision_datos` (activo únicamente en modo persistente; incrementado en el mismo `COMMIT` de CRUD o `POST /api/datos/lote`)** | Compatible con WinHTTP en C++98 sin librerías de terceros; actualiza clientes persistentes ante cambios de otro cliente persistente o tras un guardado masivo desde modo temporal, manteniendo aisladas las sesiones temporales. | Alta (ratificada; intervalo sujeto a ajuste técnico) | Requiere `QTimer`/consulta no bloqueante en Python, bandera sincronizada con `CreateThread`/`CRITICAL_SECTION` en C++98 y protección de formularios con datos sin guardar. |
| 15 | **Modos de operación e interoperabilidad de sesiones** | Modo global compartido, sincronización de sesiones temporales en backend, **modos individuales por aplicativo (`PERSISTENTE` vs `TEMPORAL`) + `POST /api/datos/lote`** | **Persistencia compartida, sesiones temporales independientes en memoria + guardado masivo atómico (`POST /api/datos/lote`)** | Respeta la independencia de cada aplicativo en C++98 y Python (ejecución individual o simultánea en los 4 escenarios), evita acoplar memoria temporal al backend y preserva atomicidad transaccional al guardar desde modo temporal. | Alta (ratificada; detalles finos de identidad en `P-10`) | Exige botón exclusivo **Guardar datos** solo en modo temporal, resolución de claves lógicas/colisiones/conflictos en `procesar_lote_datos()` y no cambiar automáticamente a modo persistente tras guardar. |
| 16 | **Concurrencia y eliminaciones en guardado masivo desde modo temporal** | (A) Consulta puntual de `revision_base` (si backend activo) + `ultima_revision_modificacion` por registro + *tombstones* (`registro_eliminaciones`) [sub-opciones 2A: `revision_base = null` si apagado vs 2B: arranque efímero]; (B) Última escritura (*Last-Write-Wins*); (C) Confirmación en dos fases (*dry-run*) | **Propuesta recomendada (pendiente de aprobación): Alternativa A (Opción 2A como base + *tombstones* en `registro_eliminaciones`)** | Detecta modificaciones y eliminaciones concurrentes reales por registro sin falsos positivos ni descarga de registros en modo temporal, evita resurrección fantasma y no dispara ciclos innecesarios de arranque/gracia del backend. | Media–Alta *(pendiente de aprobación del equipo en `P-10`)* | Añade columna interna `ultima_revision_modificacion` y tabla interna `registro_eliminaciones` en SQLite; mantiene intacto el contrato de `POST /api/datos/lote`. |

---

## 32. Información pendiente

### Bloqueantes antes de iniciar la Etapa 2 (Codificación del núcleo C++98)
*Todos los bloqueantes previos a la Etapa 2 fueron cerrados en la Etapa 0 (`P-01` congelado en `contrato_api_pera.md`) y en el cierre formal de la Etapa 1 (`P-02`, `P-03`, `P-06`, `P-07` y `P-08` consolidados en `datos_iniciales/*.csv` y Secciones 12–17).*

### Pendientes aceptados y resolubles en etapas posteriores (no bloquean el arranque de C++98)
| # | Dato o decisión pendiente | Responsable | Por qué es necesario y protección vigente | Fuente oficial / técnica a consultar | Etapa límite |
| :--- | :--- | :--- | :--- | :--- | :--- |
| P-04 | **Validación empírica (PoC) de la arquitectura candidata Python (`PySide6 + QWebEngineView` vs respaldo `Streamlit`) y selección de versión compatible de Python** | Integrante B / Equipo | Confirma compatibilidad real de *wheels* en Windows, consumo de recursos, estabilidad de renderizado y viabilidad integral antes de construir `InterfazPERA` en `DLDD-MAFF-JDLA.py`. | PoC representativa en Etapa 4 según criterios de la Sección 20 | Etapa 4B (tras aprobar C++98) |
| P-05A | **Coordenadas WGS84 de las 11 estaciones de peaje de Centro–Orinoquía (`id_peaje = 1..11`)** | Integrante C / Equipo | Opcionales en C++98 (`latitud`/`longitud` vacías admitidas por contrato), pero obligatorias para renderizar marcadores completos de peajes en el mapa interactivo Folium/Leaflet de Python. | Extracto local `colombia-latest.osm.pbf` (Geofabrik) o consulta puntual Overpass (`barrier=toll_booth`) | **Antes del cierre de Etapa 5** |
| P-05B | **Ratificación documental de sentido de cobro en 18 peajes (`estado_dato = PENDIENTE_VALIDACION`) y de correspondencias `NO_VERIFICADA` (Accenorte `II..VII`) / `ADOPTADA_MVP` (Coviandina `I,II,V..VII`, Covioriente `V..VII`)** | Integrante C / Equipo | Las 18 estaciones conservan su sentido operativo provisional trazado como `PENDIENTE_VALIDACION`; las correspondencias `NO_VERIFICADA` quedan protegidas desde Etapa 2 mediante bloqueo en modo estricto y `COSTO_INCOMPLETO` en modo exploratorio (cero uso silencioso). | Resoluciones históricas MinTransporte (`0937/1994`, `05640/1996`, `00005/2000`, `003084/2000`) y anexos contractuales ANI/concesiones | **Antes del cierre de Etapa 6** |
| P-05C | **Limitación cartográfica OSM en tramo `12` (`Ye de Ciénaga -> Bosconia`, sector Algarrobo RN 45)** | Integrante C / Equipo | Se conserva el dato exacto OSRM (`153.97 km / 159.4 min`) sin forzar simetría; actualizable solo si se reprocesa contra cartografía OSM corregida o motor alterno (ORS/Valhalla). | Extracto OSM actualizado o openrouteservice | Opcional en Etapa 5 / 6 |
| P-09 | **Eventuales acciones administrativas posteriores de reinicialización desde los aplicativos** | Equipo completo | El **Modo sin datos** ya está resuelto como sesión temporal independiente en memoria, y la inicialización inicial desde `datos_iniciales/` ocurre automáticamente cuando `Persistencia/pera.db` aún no ha sido inicializada (`semilla_importada != 1`). Solo permanece pendiente definir si en el futuro se permitirá o no alguna acción controlada de reinicialización administrativa (sin exponer endpoints destructivos sin acuerdo previo). | Acuerdo técnico del equipo | Etapa 4A |
| P-10 | **Política exacta de identidad, colisiones de IDs temporales, `revision_base = null` y conflictos/eliminaciones concurrentes en `POST /api/datos/lote`** *(pendiente independiente del cierre del dataset)* | Equipo completo | Definir definitivamente: (1) uso de IDs temporales negativos (`-1, -2...`) con remapeo automático de FKs frente a IDs manuales; (2) aprobación de la **Alternativa A** (`ultima_revision_modificacion` + tabla *tombstones* `registro_eliminaciones` para evitar resurrección de eliminados) frente a B o C; (3) elección entre **Opción 2A** (`revision_base = null` sin arrancar backend al iniciar sesión temporal) vs **Opción 2B** (arranque efímero solo para leer `revision_datos`); (4) política transaccional ante `CONFLICTO_IDENTIDAD`, `CONFLICTO_CONCURRENTE` o `CONFLICTO_ELIMINACION_CONCURRENTE` (`ROLLBACK` total vs reporte); y (5) ratificación formal del límite provisional de payload de **`10 MB` (`10485760` bytes)** para `POST /api/datos/lote` (`413`). | Acuerdo técnico del equipo (validación en Etapa 4A) | Etapa 4A |

---

## 33. Recomendación final

### Arquitectura recomendada consolidada
Construir PERA como **dos aplicaciones cliente autónomas de archivo único** (`DLDD-MAFF-JDLA.cpp` en C++98 con consola Windows `ConsoleRenderer`/`gotoxy`/UTF-8 y cliente HTTP nativo **WinHTTP**, y `DLDD-MAFF-JDLA.py` en Python con modo servidor `--api` y modo cliente gráfico) regidas por el principio **«La persistencia es compartida, pero las sesiones temporales en memoria son independientes»**. Ambos aplicativos comparten una **única base de datos SQLite (`Persistencia/pera.db`, modo WAL)** administrada exclusivamente por el **backend Python en `127.0.0.1`**, pero cada uno elige individualmente al iniciar entre **Modo con datos (persistente)** (CRUD directo vía API, sin botón de guardar y con **sincronización visual automática** mediante `revision_datos` en `GET /api/sincronizacion/estado` y paginación consistente) o **Modo sin datos (temporal en memoria)** (precarga el dataset base de Colombia desde `datos_iniciales/*.csv` sin historial ni registros de usuario, modificaciones temporales en memoria sin sincronización externa y opción exclusiva **Guardar datos** mediante `POST /api/datos/lote` en transacción única FIFO para transferir los cambios al backend persistente, permaneciendo en modo temporal tras guardar). Ambos conservan su **núcleo algorítmico propio** (grafo dirigido con listas de adyacencia, 3 criterios de ponderación, Dijkstra con min-heap, unicidad de peajes por sentido, manejo de tarifas pendientes y cero construcciones sintácticas prohibidas), utilizando `datos_iniciales/*.csv` tanto para la inicialización inicial de `Persistencia/pera.db` como para la precarga base de solo lectura en modo temporal.

### Secuencia concreta y estrictamente secuencial para iniciar el desarrollo
1. **Aprobar formalmente este plan maestro** y cerrar las definiciones del contrato API/JSON (puerto local, intervalos de heartbeat/timeout y backend de prueba para Etapa 3).
2. **Etapa 0:** Ajustar `.vscode/tasks.json` a `-std=c++98 -pedantic-errors -Wall -Wextra -lwinhttp`, congelar el contrato API/JSON y las cabeceras de `datos_iniciales/*.csv` (sin instalar dependencias gráficas de Python).
3. **Etapa 1:** Consolidar el dataset inicial común verificado de Colombia (32 capitales, tramos reales, peajes con unicidad por sentido y combustibles/perfiles).
4. **Etapas 2 y 3 (Solo C++98):** Desarrollar `DLDD-MAFF-JDLA.cpp` (grafo, Dijkstra, `ClienteHttpWinHTTP`, `CreateProcess`, heartbeat, `ConsoleRenderer`/`PaletaColores`), probarlo íntegramente contra el backend de prueba/referencia, auditar (0 infracciones sintácticas y archivo único) y **aprobar definitivamente C++98**.
5. **Etapas 4 y 5 (Backend `--api` y Cliente Gráfico Python, tras aprobar C++98):** Implementar el backend definitivo (`--api`) con SQLite compartida (WAL), FIFO, retención de 5 min y apagado controlado; validar la arquitectura candidata `PySide6 + QWebEngineView` mediante PoC representativa (o activar respaldo `Streamlit`); y completar `DLDD-MAFF-JDLA.py` consumiendo exclusivamente la API local.
6. **Etapas 6 y 7:** Ejecutar los **15 escenarios de integración (`I-01` a `I-15`)**, las **11 pruebas de sincronización (`S-01` a `S-11`)**, los **15 grupos / 19 casos verificables de interoperabilidad y guardado masivo (`M-01` a `M-15`, incluyendo `M-12A` a `M-12E`)** y los **21 criterios de aceptación**, congelar código con 0 infracciones y producir el documento Word, diagramas UML y video de sustentación de 10 minutos.
