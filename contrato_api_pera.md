# CONTRATO DE API HTTP LOCAL Y JSON — PROYECTO PERA (ETAPA 0)

> **Propósito:** Especificación técnica congelada en la **Etapa 0** para garantizar interoperabilidad exacta entre el cliente C++98 (`DLDD-MAFF-JDLA.cpp`, vía WinHTTP), el cliente gráfico Python (`DLDD-MAFF-JDLA.py`) y el backend local (`DLDD-MAFF-JDLA.py --api`).

---

## 1. Parámetros globales de red, temporización y límites

| Parámetro | Valor inicial propuesto (configurable) | Notas de contrato |
| :--- | :--- | :--- |
| **Host de escucha** | `127.0.0.1` (obligatorio) | Exclusivamente loopback local; nunca remoto ni público. |
| **Puerto local** | `18450` | Puerto no privilegiado; el backend lo adquiere atómicamente antes de abrir `Persistencia/pera.db` (instancia única). |
| **Base de datos** | `Persistencia/pera.db` | Resuelta dinámicamente desde la raíz del proyecto (independiente de `cwd`). Modo WAL + `foreign_keys = ON`. |
| **Codificación** | `UTF-8` sin BOM | `Content-Type: application/json; charset=utf-8` en todas las peticiones y respuestas. |
| **Intervalo de heartbeat** | `5 s` | Enviado por clientes en modo persistente a `POST /api/aplicativos/heartbeat`. |
| **Timeout de desconexión** | `15 s` | Si un cliente activo supera 15 s sin heartbeat, `verificar_timeouts()` lo pasa a `INACTIVO`. |
| **Ventana de gracia inicial (`INICIANDO_GRACIA`)** | `15 s` | Impide que `evaluar_cierre_backend()` dispare `SHUTTING_DOWN` antes de que el primer cliente se registre. |
| **Backoff de clientes ante `SHUTTING_DOWN` (`503`)** | Hasta `10` reintentos con pausa de `500 ms` | El cliente espera a que el backend saliente libere el puerto antes de intentar iniciar una nueva instancia. |
| **Intervalo de polling de sincronización** | `1500 ms` (evaluable entre `1000 ms` y `2000 ms`) | Solo clientes en modo persistente consultan `GET /api/sincronizacion/estado`. Ajustable en pruebas técnicas (Etapa 6). |
| **Retención temporal de solicitudes FIFO** | `300 s` (5 minutos) | Contados desde `timestamp_fin`. Las solicitudes `PENDIENTE` o `PROCESANDO` nunca caducan. |
| **Paginación `GET /api/datos`** | `limite` por defecto: `200` / tope máximo: `1000` / `desplazamiento` por defecto: `0` | `total` indica siempre el total de registros que cumplen los filtros **antes** de aplicar `limite` y `desplazamiento`. |
| **Tamaño máximo de payload (`POST /api/datos/lote`)** | `10 MB` (`10485760` bytes) *(valor inicial provisional)* | Valor provisional sujeto a ratificación formal dentro de `P-10` (Etapa 4A). Si se excede, el servidor responde `413 Payload Too Large`. |

---

## 2. Entidades admitidas y listas blancas de campos filtrables (`GET /api/datos`)

Todo nombre de entidad y todo nombre de campo filtro se valida contra estas listas blancas estrictas (derivadas exclusivamente de la Sección 11 de `plan_maestro_pera.md`). Cualquier valor fuera de lista devuelve `400 Bad Request`.

| Entidad (tabla exacta) | Clave primaria | Campos permitidos como filtro en query string |
| :--- | :--- | :--- |
| `ciudades` | `id_ciudad` | `id_ciudad`, `nombre`, `departamento`, `tipo_vertice`, `estado_conectividad`, `fuente_coordenadas`, `activo` |
| `tramos_viales` | `id_tramo` | `id_tramo`, `id_origen`, `id_destino`, `nombre_corredor`, `tipo_via`, `fuente_datos`, `estado_dato`, `activo` |
| `peajes` | `id_peaje` | `id_peaje`, `nombre`, `departamento`, `corredor_vial`, `concesion`, `sentido_cobro`, `fuente`, `estado_dato`, `activo` |
| `tarifas_peaje` | `id_tarifa` | `id_tarifa`, `id_peaje`, `categoria`, `fecha_vigencia`, `fuente` |
| `tramo_peajes` | `(id_tramo, id_peaje)` | `id_tramo`, `id_peaje`, `orden_en_tramo` |
| `combustibles` | `id_combustible` | `id_combustible`, `nombre`, `unidad_origen`, `fecha_actualizacion`, `fuente`, `estado_dato` |
| `perfiles_vehiculares` | `id_perfil` | `id_perfil`, `nombre`, `id_combustible`, `categoria_peaje_sugerida`, `fuente_rendimiento`, `activo` |
| `historial_consultas` | `id_consulta` | `id_consulta`, `fecha_hora`, `id_origen`, `id_destino`, `criterio`, `id_perfil`, `categoria_peaje` |
| `geometrias_tramos` *(tabla cartográfica auxiliar — solo lectura vía `GET`)* | `id_tramo` (`FK` 1:0..1 $\to$ `tramos_viales`) | `id_tramo`, `fuente_geometria` |

*Nota sobre alias y persistencia de geometrías (Alternativa A — SQLite):* Para máxima simplicidad y cero ambigüedad en el parser C++98, el contrato congela exclusivamente los nombres exactos de tabla anteriores (sin alias redundantes). La tabla auxiliar `geometrias_tramos` (`id_tramo` PK/FK a `tramos_viales(id_tramo)` con `ON UPDATE CASCADE ON DELETE CASCADE`, `geometria_json` `TEXT NOT NULL`, `fuente_geometria` `TEXT NOT NULL`) se puebla en `Persistencia/pera.db` durante `importar_semilla_csv()` desde `datos_iniciales/geometrias_tramos.csv` y se consulta exclusivamente mediante `GET /api/datos?entidad=geometrias_tramos` desde el cliente Python (`ClienteHTTPPython`), manteniendo liviana la entidad `tramos_viales` para C++98 y **sin incorporarla** a `POST /api/datos/lote`. Para tramos nuevos sin polilínea registrada en `geometrias_tramos`, el visor Python traza un segmento directo de respaldo entre origen y destino indicando visualmente la ausencia de geometría detallada.

---

## 3. Catálogo de los 12 endpoints y formatos JSON exactos

### 3.1. Administración y ciclo de vida

1. **`GET /health`**
   - **Respuesta `200 OK` (activo o en gracia) / `503 Service Unavailable` (apagándose):**
     ```json
     {"estado": "INICIANDO_GRACIA", "state_cpp": "INACTIVO", "state_py": "INACTIVO"}
     ```
     *(Valores de `estado`: `"INICIANDO_GRACIA"`, `"OK"`, `"SHUTTING_DOWN"`).*

2. **`POST /api/aplicativos/iniciar`**
   - **Petición:** `{"aplicativo": "cpp"}` *(o `"py"`)*
   - **Respuesta `200 OK`:** `{"estado": "OK", "aplicativo": "cpp", "estado_aplicativo": "ACTIVO"}`
   - **Errores:** `400 Bad Request` si `aplicativo` no es `"cpp"` ni `"py"`; `503` si está en `SHUTTING_DOWN`.

3. **`POST /api/aplicativos/estado`**
   - **Petición:** `{"aplicativo": "cpp", "estado": "INACTIVO"}`
   - **Respuesta `200 OK`:** `{"estado": "OK", "aplicativo": "cpp", "estado_aplicativo": "INACTIVO"}`

4. **`POST /api/aplicativos/heartbeat`**
   - **Petición:** `{"aplicativo": "cpp"}`
   - **Respuesta `200 OK`:** `{"estado": "OK", "aplicativo": "cpp", "timestamp": "2026-11-22T13:45:00"}`

### 3.2. Sincronización de versión global

5. **`GET /api/sincronizacion/estado`**
   - **Respuesta `200 OK`:**
     ```json
     {"revision_datos": 12, "timestamp": "2026-11-22T13:45:00"}
     ```

### 3.3. Persistencia CRUD y guardado masivo

6. **`GET /api/datos?entidad=<tabla>&<filtro>=<valor>&limite=200&desplazamiento=0`**
   - **Respuesta `200 OK`:**
     ```json
     {
       "entidad": "ciudades",
       "total": 32,
       "limite": 200,
       "desplazamiento": 0,
       "registros": [
         {"id_ciudad": 20001, "nombre": "Valledupar", "departamento": "Cesar", "tipo_vertice": "CAPITAL", "latitud": 0.0, "longitud": 0.0, "estado_conectividad": "PENDIENTE_VERIFICACION", "fuente_coordenadas": "PENDIENTE_VALIDACION", "activo": 1}
       ]
     }
     ```
   - **Protocolo de paginación completa consistente (clientes):** leer `revision_datos` $\to$ pedir `desplazamiento=0` y leer `total` $\to$ pedir páginas restantes hasta reunir `total` registros $\to$ volver a leer `revision_datos`; si cambió durante la descarga, descartar el lote parcial y reintentar.

7. **`POST /api/datos`** (encolado atómico FIFO)
   - **Petición:** `{"entidad": "ciudades", "datos": {...}}`
   - **Respuesta `202 Accepted`:** `{"id_solicitud": "req-...", "estado": "PENDIENTE", "operacion": "POST"}`

8. **`PUT /api/datos`** (encolado atómico FIFO)
   - **Petición:** `{"entidad": "ciudades", "id": 20001, "datos": {...}}`
   - **Respuesta `202 Accepted`:** `{"id_solicitud": "req-...", "estado": "PENDIENTE", "operacion": "PUT"}`

9. **`DELETE /api/datos?entidad=<tabla>&id=<clave>`** *(o cuerpo JSON `{"entidad": "...", "id": ...}`; para `tramo_peajes` usar `id_tramo` e `id_peaje`)*
   - **Respuesta `202 Accepted`:** `{"id_solicitud": "req-...", "estado": "PENDIENTE", "operacion": "DELETE"}`

10. **`POST /api/datos/lote`** (guardado masivo desde modo temporal — una sola solicitud FIFO y transacción única)
    - **Petición:**
      ```json
      {
        "revision_base": 12,
        "colecciones": {
          "combustibles": [],
          "perfiles_vehiculares": [],
          "ciudades": [],
          "tramos_viales": [],
          "peajes": [],
          "tarifas_peaje": [],
          "tramo_peajes": [],
          "historial_consultas": []
        }
      }
      ```
      *(El campo `revision_base` admite entero o `null` cuando el backend estaba apagado al iniciar la sesión temporal).*
    - **Respuesta `202 Accepted`:** `{"id_solicitud": "req-...", "estado": "PENDIENTE", "operacion": "POST_LOTE"}`
    - **Errores inmediatos:** `400 Bad Request`, `413 Payload Too Large`, `503 Service Unavailable`.

### 3.4. Seguimiento de solicitudes y estado de la cola

11. **`GET /api/solicitudes/{id}`**
    - **Respuesta `200 OK` (operación individual):**
      ```json
      {
        "id_solicitud": "req-...",
        "operacion": "POST",
        "entidad": "ciudades",
        "estado": "COMPLETADA",
        "resultado": "REGISTRO_EXITOSO",
        "revision_datos": 13,
        "detalle": {"id": 20001}
      }
      ```
    - **Respuesta `200 OK` (operación `POST_LOTE`):**
      ```json
      {
        "id_solicitud": "req-...",
        "operacion": "POST_LOTE",
        "entidad": "lote",
        "estado": "COMPLETADA",
        "resultado": "REGISTRO_EXITOSO",
        "revision_datos": 14,
        "detalle": {
          "insertados": 5,
          "actualizados": 2,
          "identicos": 1,
          "conflictos": [],
          "errores": []
        }
      }
      ```
    - **Códigos de `estado`:** `"PENDIENTE"`, `"PROCESANDO"`, `"COMPLETADA"`, `"DUPLICADA"`, `"ERROR"`.
    - **Códigos de `resultado`:** `"REGISTRO_EXITOSO"`, `"DUPLICADO"`, `"MODIFICACION_EXITOSA"`, `"ELIMINACION_EXITOSA"`, `"NO_ENCONTRADO"`, `"ELIMINACION_RESTRINGIDA"`, `"CONFLICTO_IDENTIDAD"`, `"CONFLICTO_CONCURRENTE"`, `"CONFLICTO_ELIMINACION_CONCURRENTE"`, `"ERROR"`.
    - **Error:** `404 Not Found` si el `id` no existe o ya expiró tras 5 minutos de finalizar.

12. **`GET /api/cola/estado`**
    - **Respuesta `200 OK`:**
      ```json
      {"pendientes": 0, "en_proceso": 0, "estado_trabajador": "ACTIVO", "admision_abierta": true}
      ```

### 3.5. Formato uniforme de errores HTTP (`400`, `404`, `413`, `503`)
```json
{"estado": "ERROR", "codigo": "SOLICITUD_INVALIDA", "mensaje": "Descripcion legible del error"}
```

---

## 4. Plantillas CSV semilla congeladas (`datos_iniciales/*.csv`)

Reglas obligatorias: codificación **UTF-8 sin BOM**, delimitador `;`, separador decimal `.`, salto de línea `\n`, cabecera obligatoria en línea 1:

1. `ciudades.csv`: `id_ciudad;nombre;departamento;tipo_vertice;latitud;longitud;estado_conectividad;fuente_coordenadas;activo`
2. `tramos_viales.csv`: `id_tramo;id_origen;id_destino;nombre_corredor;tipo_via;distancia_km;tiempo_estimado_min;fuente_datos;estado_dato;activo`
3. `geometrias_tramos.csv`: `id_tramo;geometria_json;fuente_geometria`
4. `peajes.csv`: `id_peaje;nombre;departamento;corredor_vial;concesion;latitud;longitud;sentido_cobro;fuente;estado_dato;activo`
5. `tarifas_peaje.csv`: `id_tarifa;id_peaje;categoria;valor_cop;fecha_vigencia;fuente`
6. `tramo_peajes.csv`: `id_tramo;id_peaje;orden_en_tramo`
7. `combustibles.csv`: `id_combustible;nombre;precio_cop_litro;unidad_origen;fecha_actualizacion;fuente;estado_dato`
8. `perfiles_vehiculares.csv`: `id_perfil;nombre;id_combustible;rendimiento_km_l;categoria_peaje_sugerida;fuente_rendimiento;activo`

### 4.1. Reglas contractuales de clases físicas, resolución tarifaria y costos incompletos (Cierre Etapa 1)

Sin alterar las cabeceras congeladas de los ocho CSV ni las etiquetas tarifarias originales de `tarifas_peaje.csv`, ambos aplicativos (C++98 y Python) y el backend (`--api`) adoptan el modelo de separación entre **perfil energético** (`perfiles_vehiculares`), **clase física del vehículo** y **esquema tarifario por estación**:

1. **Catálogo cerrado de clases físicas (MVP):**
   - `LIVIANO_2E`: Automóvil, campero o camioneta.
   - `BUS_2E`: Bus o buseta convencional de 2 ejes.
   - `CAMION_2E_PEQUENO`: Camión rígido de 2 ejes, PBV menor a `10,1 t`.
   - `CAMION_2E_GRANDE`: Camión rígido de 2 ejes, PBV igual o superior a `10,1 t`.
   - `CARGA_3_4E`: Vehículo de carga de 3 o 4 ejes (y buses de 3 o 4 ejes donde la concesión así lo establezca).
   - `CARGA_5E`: Vehículo de carga de 5 ejes.
   - `CARGA_6E`: Vehículo de carga de exactamente 6 ejes.
   - Quedan excluidos del MVP: motocicletas, tarifas diferenciales de residentes, categorías especiales y cobro por eje adicional (`EA`).
2. **Longitud y valores de campos de categoría en perfiles e historial:**
   - `perfiles_vehiculares.categoria_peaje_sugerida` y `historial_consultas.categoria_peaje` admiten `Texto(30)` para almacenar el código de clase física (o el marcador `SELECCION_OBLIGATORIA` en el perfil genérico de carga `id_perfil = 4`, que obliga al usuario a elegir una de las cinco clases `CAMION_2E_PEQUENO`, `CAMION_2E_GRANDE`, `CARGA_3_4E`, `CARGA_5E` o `CARGA_6E` antes de ejecutar `G_c`).
3. **Resolución determinística de esquema tarifario por estación:**
   - A partir del conjunto exacto de categorías activas en `tarifas_peaje` para cada `id_peaje`:
     - `{"I","II","III","IV","V"}` $\to$ `ESQUEMA_5_CAT`.
     - `{"I","II","III","IV","V","VI","VII"}` $\to$ `ESQUEMA_7_CAT`.
     - `{"I","IIA","IIB","IIC","III","IV","V"}` $\to$ `ESQUEMA_7_SUB_II`.
     - Cualquier otro conjunto incompleto o no reconocido $\to$ `ESQUEMA_NO_RECONOCIDO`.
4. **Estados de evidencia y regla obligatoria de protección (*fail-closed*):**
   - Toda correspondencia `(estación/concesión, clase_fisica) -> categoria_tarifaria` se clasifica en uno de tres estados: `VERIFICADA_OFICIAL`, `ADOPTADA_MVP` o `NO_VERIFICADA` (matriz oficial en Sección 15 de `plan_maestro_pera.md`).
   - **Prohibición absoluta de uso silencioso de correspondencias `NO_VERIFICADA`:** ninguna correspondencia en estado `NO_VERIFICADA` ni tarifa ausente (`valor_cop < 0`) puede utilizarse silenciosamente para calcular costos ni sustituirse por otra categoría de menor valor.
   - Cuando una estación de una arista presente correspondencia `NO_VERIFICADA`, `ESQUEMA_NO_RECONOCIDO` o tarifa ausente para la clase física consultada:
     - **Modo estricto (`G_c` por defecto):** bloquea (no relaja) la arista.
     - **Modo exploratorio (`G_c`):** permite evaluar la ruta marcando obligatoriamente el resultado como **`COSTO_INCOMPLETO`** e identificando explícitamente la estación (`id_peaje`, `nombre`) y la correspondencia pendiente.
5. **Trazabilidad de `peajes.csv` para pendientes aceptados:**
   - `latitud` y `longitud` vacías en `peajes.csv` se importan como `NULL` en SQLite (permitido por el contrato; obligatorio completarlas antes del cierre de la Etapa 5 para marcadores del mapa Python).
   - `sentido_cobro` conserva el dominio cerrado `BIDIRECCIONAL` | `UNIDIRECCIONAL` (coherente con `tramo_peajes.csv`), mientras `estado_dato = PENDIENTE_VALIDACION` indica explícitamente que el sentido de cobro es operativo provisional y está pendiente de ratificación contractual.

---

## 5. Aspectos que permanecen sujetos a ratificación del equipo (`P-10` / Etapa 4A)
- Confirmación de **Alternativa A** (`ultima_revision_modificacion` + *tombstones* `registro_eliminaciones`) y elección entre **Opción 2A** (`revision_base = null` sin arrancar backend al iniciar modo temporal) vs **Opción 2B**.
- Uso de IDs temporales negativos (`-1, -2...`) con remapeo automático de FKs en `POST /api/datos/lote`.
- Política ante conflictos dentro de un lote (`ROLLBACK` total vs reporte).
- Ratificación formal del límite máximo provisional de payload de **`10 MB` (`10485760` bytes)** para `POST /api/datos/lote` (`413 Payload Too Large`).

---

## 6. Procedimiento reproducible de verificación de compilación C++98 + WinHTTP (Salvedad Etapa 0)

La configuración de compilación en `.vscode/tasks.json` (`-g -std=c++98 -pedantic-errors -Wall -Wextra ... -lwinhttp`) se encuentra preparada, pero dentro del repositorio del proyecto no existe un archivo ni registro acreditado de la compilación de `<winhttp.h>` (para preservar la regla de archivo fuente único en `Aplicativo en C++/DLDD-MAFF-JDLA.cpp`). Antes o al inicio de la **Etapa 2**, el equipo deberá acreditar esta compilación ejecutando el siguiente procedimiento reproducible en una carpeta temporal fuera del directorio fuente y eliminando los temporales al concluir:

1. Crear temporalmente `verificacion_winhttp.cpp` (fuera de `Aplicativo en C++/`) con `#include <windows.h>`, `#include <conio.h>`, `#include <winhttp.h>`, configuración `SetConsoleOutputCP(65001)` / `SetConsoleCP(65001)` (con restauración al salir), `gotoxy` y apertura/cierre de sesión `WinHttpOpen` + `WinHttpCloseHandle`.
2. Compilar con exactamente los mismos flags de `.vscode/tasks.json`:
   ```powershell
   g++ -g -std=c++98 -pedantic-errors -Wall -Wextra verificacion_winhttp.cpp -o verificacion_winhttp.exe -lwinhttp
   ```
3. Verificar código de salida `0` (`0` errores, `0` advertencias), ejecutar `.\verificacion_winhttp.exe` comprobando la creación válida del manejador WinHTTP y la salida UTF-8, registrar el resultado en el acta de inicio de Etapa 2 y eliminar ambos archivos temporales.
