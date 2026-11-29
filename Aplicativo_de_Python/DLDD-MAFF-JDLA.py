# -*- coding: utf-8 -*-
"""
PERA - Programa Estadistico de Rutas de Automoviles (Colombia)
Archivo unico fuente en Python (Aplicativo_de_Python/DLDD-MAFF-JDLA.py)

Etapa 4 - Fase 4A (APROBADA Y CERRADA): Backend HTTP local definitivo (--api)
y SQLite compartida (Persistencia/pera.db), solo biblioteca estandar Python.
Etapa 4 - Fase 4B: Nucleo cliente Python (ClienteHTTPPython, GrafoVialPERA,
ControladorPERA — sin SQLite ni PySide6) y Prueba de Concepto representativa
(--poc / --test-fase4b) con PySide6 + QWebEngineView + Folium + Matplotlib.
Sin construcciones prohibidas (cero break, cero continue, cero expresiones
condicionales de una linea, cero match/case y cero return prematuros en
procedimientos void).
"""

# ============================================================================
# SECCION 1: IMPORTACIONES ESTANDAR, CONSTANTES GLOBALES Y UTILIDADES
# ============================================================================

import copy
import csv
import ctypes
import datetime
import html
import http.server
import importlib
import io
import json
import math
import os
import re
from pathlib import Path
import queue
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import urllib.error
import uuid
import zipfile


HOST_LOCAL = "127.0.0.1"
PUERTO_LOCAL_DEFECTO = 18450
VENTANA_GRACIA_DEFECTO_SEG = 15.0
TIMEOUT_HEARTBEAT_DEFECTO_SEG = 15.0
INTERVALO_SUPERVISION_SEG = 1.0
RETENCION_SOLICITUDES_SEG = 300.0
LIMITE_PAGINACION_DEFECTO = 200
LIMITE_PAGINACION_MAX = 1000
MAX_LOTE_BYTES_DEFECTO = 10485760
CHUNK_DESCARTE_BYTES = 65536
TIMEOUT_LECTURA_DESCARTE_SEG = 1.0
PRESUPUESTO_DRENADO_413_SEG = 3.0

ARCHIVOS_SEMILLA_OBLIGATORIOS = (
    ("combustibles.csv", "combustibles"),
    ("perfiles_vehiculares.csv", "perfiles_vehiculares"),
    ("ciudades.csv", "ciudades"),
    ("tramos_viales.csv", "tramos_viales"),
    ("geometrias_tramos.csv", "geometrias_tramos"),
    ("peajes.csv", "peajes"),
    ("tarifas_peaje.csv", "tarifas_peaje"),
    ("tramo_peajes.csv", "tramo_peajes"),
)

ORDEN_TOPOLOGICO_LOTE = (
    "combustibles",
    "perfiles_vehiculares",
    "ciudades",
    "tramos_viales",
    "peajes",
    "tarifas_peaje",
    "tramo_peajes",
    "historial_consultas",
)

LISTA_BLANCA_ENTIDADES_LECTURA = (
    "ciudades",
    "tramos_viales",
    "peajes",
    "tarifas_peaje",
    "tramo_peajes",
    "combustibles",
    "perfiles_vehiculares",
    "historial_consultas",
    "geometrias_tramos",
)

LISTA_BLANCA_ENTIDADES_ESCRITURA = (
    "ciudades",
    "tramos_viales",
    "peajes",
    "tarifas_peaje",
    "tramo_peajes",
    "combustibles",
    "perfiles_vehiculares",
    "historial_consultas",
)

LISTA_BLANCA_FILTROS = {
    "ciudades": (
        "id_ciudad",
        "nombre",
        "departamento",
        "tipo_vertice",
        "estado_conectividad",
        "fuente_coordenadas",
        "activo",
    ),
    "tramos_viales": (
        "id_tramo",
        "id_origen",
        "id_destino",
        "nombre_corredor",
        "tipo_via",
        "fuente_datos",
        "estado_dato",
        "activo",
    ),
    "peajes": (
        "id_peaje",
        "nombre",
        "departamento",
        "corredor_vial",
        "concesion",
        "sentido_cobro",
        "fuente",
        "estado_dato",
        "activo",
    ),
    "tarifas_peaje": (
        "id_tarifa",
        "id_peaje",
        "categoria",
        "fecha_vigencia",
        "fuente",
    ),
    "tramo_peajes": (
        "id_tramo",
        "id_peaje",
        "orden_en_tramo",
    ),
    "combustibles": (
        "id_combustible",
        "nombre",
        "unidad_origen",
        "fecha_actualizacion",
        "fuente",
        "estado_dato",
    ),
    "perfiles_vehiculares": (
        "id_perfil",
        "nombre",
        "id_combustible",
        "categoria_peaje_sugerida",
        "fuente_rendimiento",
        "activo",
    ),
    "historial_consultas": (
        "id_consulta",
        "fecha_hora",
        "id_origen",
        "id_destino",
        "criterio",
        "id_perfil",
        "categoria_peaje",
    ),
    "geometrias_tramos": (
        "id_tramo",
        "fuente_geometria",
    ),
}

COLUMNAS_PUBLICAS = {
    "ciudades": (
        "id_ciudad",
        "nombre",
        "departamento",
        "tipo_vertice",
        "latitud",
        "longitud",
        "estado_conectividad",
        "fuente_coordenadas",
        "activo",
    ),
    "tramos_viales": (
        "id_tramo",
        "id_origen",
        "id_destino",
        "nombre_corredor",
        "tipo_via",
        "distancia_km",
        "tiempo_estimado_min",
        "fuente_datos",
        "estado_dato",
        "activo",
    ),
    "peajes": (
        "id_peaje",
        "nombre",
        "departamento",
        "corredor_vial",
        "concesion",
        "latitud",
        "longitud",
        "sentido_cobro",
        "fuente",
        "estado_dato",
        "activo",
    ),
    "tarifas_peaje": (
        "id_tarifa",
        "id_peaje",
        "categoria",
        "valor_cop",
        "fecha_vigencia",
        "fuente",
    ),
    "tramo_peajes": (
        "id_tramo",
        "id_peaje",
        "orden_en_tramo",
    ),
    "combustibles": (
        "id_combustible",
        "nombre",
        "precio_cop_litro",
        "unidad_origen",
        "fecha_actualizacion",
        "fuente",
        "estado_dato",
    ),
    "perfiles_vehiculares": (
        "id_perfil",
        "nombre",
        "id_combustible",
        "rendimiento_km_l",
        "categoria_peaje_sugerida",
        "fuente_rendimiento",
        "activo",
    ),
    "historial_consultas": (
        "id_consulta",
        "fecha_hora",
        "id_origen",
        "id_destino",
        "criterio",
        "id_perfil",
        "categoria_peaje",
        "distancia_km",
        "tiempo_min",
        "costo_comb_cop",
        "costo_peajes_cop",
        "costo_total_cop",
    ),
    "geometrias_tramos": (
        "id_tramo",
        "geometria_json",
        "fuente_geometria",
    ),
}

PK_SIMPLE_ENTIDAD = {
    "ciudades": "id_ciudad",
    "tramos_viales": "id_tramo",
    "peajes": "id_peaje",
    "tarifas_peaje": "id_tarifa",
    "combustibles": "id_combustible",
    "perfiles_vehiculares": "id_perfil",
    "historial_consultas": "id_consulta",
    "geometrias_tramos": "id_tramo",
}

ENUM_TIPO_VERTICE = ("CAPITAL", "INTERSECCION")
ENUM_CONECTIVIDAD = (
    "CONECTADA_TRONCAL",
    "CONEXION_SECUNDARIA",
    "CONEXION_PARCIAL",
    "SIN_CONEXION_TERRESTRE",
    "PENDIENTE_VERIFICACION",
)
ENUM_TIPO_VIA = ("TRONCAL", "SECUNDARIA", "TERCIARIA")
ENUM_SENTIDO_COBRO = ("BIDIRECCIONAL", "UNIDIRECCIONAL")
ENUM_ESTADO_DATO = (
    "OFICIAL",
    "CARTOGRAFICO_OSM",
    "ESTIMACION_TECNICA",
    "PENDIENTE_VALIDACION",
)
ENUM_UNIDAD_ORIGEN = ("GALON_US", "LITRO")
ENUM_CRITERIO = ("DISTANCIA", "TIEMPO", "COSTO")
ENUM_APLICATIVOS = ("cpp", "py")
ENUM_ESTADOS_APP = ("ACTIVO", "INACTIVO")


def obtener_timestamp_iso():
    """Devuelve la marca de tiempo local actual en formato ISO-8601."""
    return datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def normalizar_texto_clave(texto):
    """Normaliza texto en minusculas sin tildes ni espacios redundantes."""
    resultado = ""
    if texto is not None:
        base = str(texto).strip().lower()
        descomp = unicodedata.normalize("NFD", base)
        partes = []
        for ch in descomp:
            if unicodedata.category(ch) != "Mn":
                partes.append(ch)
        limpio = "".join(partes)
        resultado = " ".join(limpio.split())
    return resultado


def convertir_entero_estricto(valor):
    """Convierte a entero validando ausencia de booleanos. Devuelve (ok, int)."""
    ok = False
    entero = 0
    if not isinstance(valor, bool) and valor is not None:
        try:
            entero = int(valor)
            if isinstance(valor, float):
                if float(entero) == valor:
                    ok = True
            else:
                ok = True
        except (ValueError, TypeError):
            ok = False
    return (ok, entero)


def convertir_flotante_estricto(valor):
    """Convierte a flotante finito. Devuelve (ok, float)."""
    ok = False
    numero = 0.0
    if not isinstance(valor, bool) and valor is not None:
        try:
            numero = float(valor)
            if numero == numero and numero != float("inf") and numero != float("-inf"):
                ok = True
        except (ValueError, TypeError):
            ok = False
    return (ok, numero)


def es_coordenada_colombia(latitud, longitud):
    """Verifica que las coordenadas esten dentro del rango oficial de Colombia."""
    lat_ok = (latitud >= -4.5) and (latitud <= 13.8)
    lon_ok = (longitud >= -82.0) and (longitud <= -66.5)
    return lat_ok and lon_ok


def _normalizar_id_clave(valor):
    """Normaliza un identificador entero para garantizar estabilidad en claves logicas."""
    texto = ""
    ok, entero = convertir_entero_estricto(valor)
    if ok:
        texto = str(entero)
    elif valor is not None:
        texto = str(valor).strip()
    return texto


def calcular_clave_logica(entidad, datos):
    """Construye la clave logica de negocio estable para cada entidad."""
    clave = ""
    if entidad == "ciudades":
        clave = (
            normalizar_texto_clave(datos.get("nombre", ""))
            + "|"
            + normalizar_texto_clave(datos.get("departamento", ""))
        )
    elif entidad == "tramos_viales":
        clave = (
            _normalizar_id_clave(datos.get("id_origen"))
            + "|"
            + _normalizar_id_clave(datos.get("id_destino"))
            + "|"
            + normalizar_texto_clave(datos.get("nombre_corredor", ""))
        )
    elif entidad == "peajes":
        clave = (
            normalizar_texto_clave(datos.get("nombre", ""))
            + "|"
            + normalizar_texto_clave(datos.get("departamento", ""))
        )
    elif entidad == "tarifas_peaje":
        clave = (
            _normalizar_id_clave(datos.get("id_peaje"))
            + "|"
            + str(datos.get("categoria", "")).strip().upper()
        )
    elif entidad == "tramo_peajes":
        clave = (
            _normalizar_id_clave(datos.get("id_tramo"))
            + "|"
            + _normalizar_id_clave(datos.get("id_peaje"))
        )
    elif entidad == "combustibles":
        clave = normalizar_texto_clave(datos.get("nombre", ""))
    elif entidad == "perfiles_vehiculares":
        clave = normalizar_texto_clave(datos.get("nombre", ""))
    elif entidad == "historial_consultas":
        clave = (
            str(datos.get("fecha_hora", "")).strip()
            + "|"
            + _normalizar_id_clave(datos.get("id_origen"))
            + "|"
            + _normalizar_id_clave(datos.get("id_destino"))
            + "|"
            + str(datos.get("criterio", "")).strip()
        )
    return clave


def valores_atributos_iguales(val_bd, val_entrada):
    """Compara atributos normalizando diferencias int/float/None."""
    iguales = False
    if val_bd is None and val_entrada is None:
        iguales = True
    elif val_bd is None or val_entrada is None:
        iguales = False
    elif isinstance(val_bd, (int, float)) or isinstance(val_entrada, (int, float)):
        ok_a, num_a = convertir_flotante_estricto(val_bd)
        ok_b, num_b = convertir_flotante_estricto(val_entrada)
        if ok_a and ok_b:
            iguales = abs(num_a - num_b) < 1e-6
        else:
            iguales = str(val_bd) == str(val_entrada)
    else:
        iguales = str(val_bd) == str(val_entrada)
    return iguales


# ============================================================================
# SECCION 2: REPOSITORIO SQLITE (Persistencia/pera.db — ACCESO EXCLUSIVO)
# ============================================================================

def resolver_raiz_proyecto():
    """Resuelve la raiz del proyecto PERA tanto en script .py como en PERA.exe (PyInstaller)."""
    es_congelado = bool(getattr(sys, "frozen", False))
    if es_congelado:
        candidata = Path(sys.executable).resolve().parent
        if (candidata / "datos_iniciales").exists():
            raiz = candidata
        elif (candidata.parent / "datos_iniciales").exists():
            raiz = candidata.parent
        else:
            raiz = candidata
    else:
        raiz = Path(__file__).resolve().parent.parent
    return raiz


class RepositorioSQLite:
    """Administra exclusivamente Persistencia/pera.db en modo WAL con FK ON."""

    def __init__(self, ruta_bd_personalizada=None, ruta_semilla_personalizada=None):
        self._ruta_bd_personalizada = ruta_bd_personalizada
        self._ruta_semilla_personalizada = ruta_semilla_personalizada
        self._conexiones_lock = threading.Lock()
        self._conexiones_activas = []
        self._ruta_bd = self.resolver_ruta_bd()

    def resolver_ruta_bd(self):
        """Determina Persistencia/pera.db desde la raiz del proyecto sin depender de cwd."""
        ruta = None
        if self._ruta_bd_personalizada is not None:
            ruta = Path(self._ruta_bd_personalizada).resolve()
        else:
            raiz_proyecto = resolver_raiz_proyecto()
            ruta = raiz_proyecto / "Persistencia" / "pera.db"
        return ruta

    def resolver_ruta_semilla(self):
        """Determina la carpeta datos_iniciales/ desde la raiz del proyecto."""
        ruta = None
        if self._ruta_semilla_personalizada is not None:
            ruta = Path(self._ruta_semilla_personalizada).resolve()
        else:
            raiz_proyecto = resolver_raiz_proyecto()
            ruta = raiz_proyecto / "datos_iniciales"
        return ruta

    def obtener_conexion(self):
        """Crea una conexion SQLite independiente con WAL, FK ON y Row."""
        carpeta = self._ruta_bd.parent
        carpeta.mkdir(parents=True, exist_ok=True)
        conexion = sqlite3.connect(
            str(self._ruta_bd),
            timeout=15.0,
            isolation_level=None,
            check_same_thread=False,
        )
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA foreign_keys = ON;")
        conexion.execute("PRAGMA busy_timeout = 10000;")
        with self._conexiones_lock:
            self._conexiones_activas.append(conexion)
        return conexion

    def cerrar_conexion_individual(self, conexion):
        """Cierra una conexion puntual y la retira del registro interno."""
        if conexion is not None:
            with self._conexiones_lock:
                if conexion in self._conexiones_activas:
                    self._conexiones_activas.remove(conexion)
            try:
                conexion.close()
            except sqlite3.Error:
                pass

    def cerrar_conexiones(self):
        """Cierra ordenadamente todas las conexiones SQLite administradas."""
        with self._conexiones_lock:
            pendientes = list(self._conexiones_activas)
            self._conexiones_activas = []
        for conn in pendientes:
            try:
                conn.close()
            except sqlite3.Error:
                pass

    def crear_esquema(self, conexion):
        """Crea las 8 tablas de dominio, geometrias_tramos, metadatos y tombstones."""
        ddl_sentencias = (
            """
            CREATE TABLE IF NOT EXISTS metadatos_sistema (
                clave TEXT PRIMARY KEY,
                valor TEXT NOT NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS registro_eliminaciones (
                id_eliminacion INTEGER PRIMARY KEY AUTOINCREMENT,
                entidad TEXT NOT NULL,
                clave_logica TEXT NOT NULL,
                id_registro_original TEXT NOT NULL,
                revision_eliminacion INTEGER NOT NULL,
                fecha_hora TEXT NOT NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS combustibles (
                id_combustible INTEGER PRIMARY KEY CHECK (id_combustible > 0),
                nombre TEXT NOT NULL UNIQUE,
                precio_cop_litro REAL NOT NULL CHECK (precio_cop_litro > 0),
                unidad_origen TEXT NOT NULL CHECK (unidad_origen IN ('GALON_US', 'LITRO')),
                fecha_actualizacion TEXT NOT NULL,
                fuente TEXT NOT NULL,
                estado_dato TEXT NOT NULL CHECK (estado_dato IN ('OFICIAL', 'CARTOGRAFICO_OSM', 'ESTIMACION_TECNICA', 'PENDIENTE_VALIDACION')),
                ultima_revision_modificacion INTEGER NOT NULL DEFAULT 1
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS perfiles_vehiculares (
                id_perfil INTEGER PRIMARY KEY CHECK (id_perfil > 0),
                nombre TEXT NOT NULL UNIQUE,
                id_combustible INTEGER NOT NULL REFERENCES combustibles(id_combustible) ON UPDATE CASCADE ON DELETE RESTRICT,
                rendimiento_km_l REAL NOT NULL CHECK (rendimiento_km_l > 0),
                categoria_peaje_sugerida TEXT NOT NULL,
                fuente_rendimiento TEXT NOT NULL,
                activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
                ultima_revision_modificacion INTEGER NOT NULL DEFAULT 1
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS ciudades (
                id_ciudad INTEGER PRIMARY KEY CHECK (id_ciudad > 0),
                nombre TEXT NOT NULL,
                departamento TEXT NOT NULL,
                tipo_vertice TEXT NOT NULL CHECK (tipo_vertice IN ('CAPITAL', 'INTERSECCION')),
                latitud REAL NOT NULL CHECK (latitud >= -4.5 AND latitud <= 13.8),
                longitud REAL NOT NULL CHECK (longitud >= -82.0 AND longitud <= -66.5),
                estado_conectividad TEXT NOT NULL CHECK (estado_conectividad IN ('CONECTADA_TRONCAL', 'CONEXION_SECUNDARIA', 'CONEXION_PARCIAL', 'SIN_CONEXION_TERRESTRE', 'PENDIENTE_VERIFICACION')),
                fuente_coordenadas TEXT NOT NULL,
                activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
                ultima_revision_modificacion INTEGER NOT NULL DEFAULT 1
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS tramos_viales (
                id_tramo INTEGER PRIMARY KEY CHECK (id_tramo > 0),
                id_origen INTEGER NOT NULL REFERENCES ciudades(id_ciudad) ON UPDATE CASCADE ON DELETE RESTRICT,
                id_destino INTEGER NOT NULL REFERENCES ciudades(id_ciudad) ON UPDATE CASCADE ON DELETE RESTRICT,
                nombre_corredor TEXT NOT NULL,
                tipo_via TEXT NOT NULL CHECK (tipo_via IN ('TRONCAL', 'SECUNDARIA', 'TERCIARIA')),
                distancia_km REAL NOT NULL CHECK (distancia_km > 0),
                tiempo_estimado_min REAL NOT NULL CHECK (tiempo_estimado_min > 0),
                fuente_datos TEXT NOT NULL,
                estado_dato TEXT NOT NULL CHECK (estado_dato IN ('OFICIAL', 'CARTOGRAFICO_OSM', 'ESTIMACION_TECNICA', 'PENDIENTE_VALIDACION')),
                activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
                ultima_revision_modificacion INTEGER NOT NULL DEFAULT 1,
                CHECK (id_origen != id_destino),
                UNIQUE (id_origen, id_destino, nombre_corredor)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS geometrias_tramos (
                id_tramo INTEGER PRIMARY KEY REFERENCES tramos_viales(id_tramo) ON UPDATE CASCADE ON DELETE CASCADE,
                geometria_json TEXT NOT NULL,
                fuente_geometria TEXT NOT NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS peajes (
                id_peaje INTEGER PRIMARY KEY CHECK (id_peaje > 0),
                nombre TEXT NOT NULL,
                departamento TEXT NOT NULL,
                corredor_vial TEXT NOT NULL DEFAULT '',
                concesion TEXT NOT NULL DEFAULT '',
                latitud REAL CHECK (latitud IS NULL OR (latitud >= -4.5 AND latitud <= 13.8)),
                longitud REAL CHECK (longitud IS NULL OR (longitud >= -82.0 AND longitud <= -66.5)),
                sentido_cobro TEXT NOT NULL CHECK (sentido_cobro IN ('BIDIRECCIONAL', 'UNIDIRECCIONAL')),
                fuente TEXT NOT NULL,
                estado_dato TEXT NOT NULL CHECK (estado_dato IN ('OFICIAL', 'CARTOGRAFICO_OSM', 'ESTIMACION_TECNICA', 'PENDIENTE_VALIDACION')),
                activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
                ultima_revision_modificacion INTEGER NOT NULL DEFAULT 1
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS tarifas_peaje (
                id_tarifa INTEGER PRIMARY KEY CHECK (id_tarifa > 0),
                id_peaje INTEGER NOT NULL REFERENCES peajes(id_peaje) ON UPDATE CASCADE ON DELETE RESTRICT,
                categoria TEXT NOT NULL,
                valor_cop REAL NOT NULL CHECK (valor_cop >= 0 OR valor_cop = -1),
                fecha_vigencia TEXT NOT NULL,
                fuente TEXT NOT NULL,
                ultima_revision_modificacion INTEGER NOT NULL DEFAULT 1,
                UNIQUE (id_peaje, categoria)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS tramo_peajes (
                id_tramo INTEGER NOT NULL REFERENCES tramos_viales(id_tramo) ON UPDATE CASCADE ON DELETE RESTRICT,
                id_peaje INTEGER NOT NULL REFERENCES peajes(id_peaje) ON UPDATE CASCADE ON DELETE RESTRICT,
                orden_en_tramo INTEGER NOT NULL CHECK (orden_en_tramo >= 1),
                ultima_revision_modificacion INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (id_tramo, id_peaje)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS historial_consultas (
                id_consulta INTEGER PRIMARY KEY CHECK (id_consulta > 0),
                fecha_hora TEXT NOT NULL,
                id_origen INTEGER NOT NULL REFERENCES ciudades(id_ciudad) ON UPDATE CASCADE ON DELETE RESTRICT,
                id_destino INTEGER NOT NULL REFERENCES ciudades(id_ciudad) ON UPDATE CASCADE ON DELETE RESTRICT,
                criterio TEXT NOT NULL CHECK (criterio IN ('DISTANCIA', 'TIEMPO', 'COSTO')),
                id_perfil INTEGER NOT NULL REFERENCES perfiles_vehiculares(id_perfil) ON UPDATE CASCADE ON DELETE RESTRICT,
                categoria_peaje TEXT NOT NULL,
                distancia_km REAL NOT NULL CHECK (distancia_km >= 0),
                tiempo_min REAL NOT NULL CHECK (tiempo_min >= 0),
                costo_comb_cop REAL NOT NULL CHECK (costo_comb_cop >= 0),
                costo_peajes_cop REAL NOT NULL CHECK (costo_peajes_cop >= 0),
                costo_total_cop REAL NOT NULL CHECK (costo_total_cop >= 0),
                ultima_revision_modificacion INTEGER NOT NULL DEFAULT 1
            );
            """,
            "CREATE INDEX IF NOT EXISTS idx_tramos_origen ON tramos_viales(id_origen);",
            "CREATE INDEX IF NOT EXISTS idx_tramos_destino ON tramos_viales(id_destino);",
            "CREATE INDEX IF NOT EXISTS idx_tarifas_peaje ON tarifas_peaje(id_peaje);",
            "CREATE INDEX IF NOT EXISTS idx_tramo_peajes_peaje ON tramo_peajes(id_peaje);",
            "CREATE INDEX IF NOT EXISTS idx_eliminaciones_entidad ON registro_eliminaciones(entidad, clave_logica);",
        )
        cur = conexion.cursor()
        for sql in ddl_sentencias:
            cur.execute(sql)
        return True

    def inicializar_base_datos(self):
        """Prepara Persistencia/, configura WAL, crea esquema e importa semilla si falta."""
        self._ruta_bd.parent.mkdir(parents=True, exist_ok=True)
        conexion = self.obtener_conexion()
        resumen_semilla = {
            "importada": False,
            "conteos": {},
            "advertencias": [],
            "errores": [],
        }
        modo_wal = ""
        try:
            fila_wal = conexion.execute("PRAGMA journal_mode = WAL;").fetchone()
            if fila_wal is not None:
                modo_wal = str(fila_wal[0]).upper()
            self.crear_esquema(conexion)

            fila_flag = conexion.execute(
                "SELECT valor FROM metadatos_sistema WHERE clave = ?",
                ("semilla_importada",),
            ).fetchone()
            ya_importada = fila_flag is not None and str(fila_flag["valor"]) == "1"

            if not ya_importada:
                ruta_semilla = self.resolver_ruta_semilla()
                resumen_semilla = self.importar_semilla_csv(ruta_semilla)
            else:
                self.leer_metadato_revision(conexion)
        finally:
            self.cerrar_conexion_individual(conexion)

        return {
            "ruta_bd": str(self._ruta_bd),
            "modo_journal": modo_wal,
            "semilla": resumen_semilla,
        }

    def leer_metadato_revision(self, conexion):
        """Lee revision_datos desde metadatos_sistema (inicializa en 0 si no existe)."""
        fila = conexion.execute(
            "SELECT valor FROM metadatos_sistema WHERE clave = ?",
            ("revision_datos",),
        ).fetchone()
        revision = 0
        if fila is None:
            conexion.execute(
                "INSERT OR IGNORE INTO metadatos_sistema(clave, valor) VALUES (?, ?)",
                ("revision_datos", "0"),
            )
            revision = 0
        else:
            ok, valor_int = convertir_entero_estricto(fila["valor"])
            if ok and valor_int >= 0:
                revision = valor_int
        return revision

    def actualizar_metadato_revision(self, nueva_revision, conexion):
        """Persiste revision_datos dentro de la conexion y transaccion activa."""
        conexion.execute(
            "INSERT INTO metadatos_sistema(clave, valor) VALUES (?, ?) "
            "ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
            ("revision_datos", str(int(nueva_revision))),
        )

    def _leer_csv_semilla(self, ruta_archivo, columnas_esperadas, advertencias, errores):
        """Lee un archivo CSV UTF-8 delimitado por ';' distinguiendo errores fatales."""
        filas = []
        _ = advertencias
        if not ruta_archivo.exists() or not ruta_archivo.is_file():
            errores.append("Archivo semilla ausente: " + str(ruta_archivo.name))
        else:
            try:
                with open(str(ruta_archivo), "r", encoding="utf-8-sig", newline="") as arch:
                    lector = csv.DictReader(arch, delimiter=";")
                    encabezados = lector.fieldnames
                    if encabezados is None or len(encabezados) == 0:
                        errores.append("Archivo semilla vacio: " + str(ruta_archivo.name))
                    else:
                        faltantes = []
                        for col in columnas_esperadas:
                            if col not in encabezados:
                                faltantes.append(col)
                        excedentes_cab = []
                        for col in encabezados:
                            if col not in columnas_esperadas:
                                excedentes_cab.append(str(col))
                        duplicadas_cab = len(encabezados) != len(set(encabezados))

                        if faltantes or excedentes_cab or duplicadas_cab:
                            partes_err = []
                            if faltantes:
                                partes_err.append("faltan=" + ",".join(faltantes))
                            if excedentes_cab:
                                partes_err.append("inesperadas=" + ",".join(excedentes_cab))
                            if duplicadas_cab:
                                partes_err.append("columnas_duplicadas")
                            errores.append(
                                "Cabecera invalida en "
                                + str(ruta_archivo.name)
                                + ": "
                                + "; ".join(partes_err)
                            )
                        else:
                            num_linea = 1
                            for fila in lector:
                                num_linea = num_linea + 1
                                if None in fila:
                                    errores.append(
                                        str(ruta_archivo.name)
                                        + " linea "
                                        + str(num_linea)
                                        + ": columnas excedentes"
                                    )
                                else:
                                    faltan_valores = False
                                    for col in columnas_esperadas:
                                        if fila.get(col) is None:
                                            faltan_valores = True
                                    if faltan_valores:
                                        errores.append(
                                            str(ruta_archivo.name)
                                            + " linea "
                                            + str(num_linea)
                                            + ": columnas faltantes"
                                        )
                                    else:
                                        filas.append((num_linea, fila))
            except (OSError, UnicodeDecodeError, csv.Error) as exc:
                errores.append(
                    "Error leyendo " + str(ruta_archivo.name) + ": " + str(exc)
                )
        return filas

    def _validar_unicidad_peaje_sentido(self, cur, id_tramo, id_peaje):
        """Garantiza unicidad de peajes por sentido en tramo_peajes."""
        es_valido = False
        mensaje = ""
        peaje = cur.execute(
            "SELECT sentido_cobro FROM peajes WHERE id_peaje = ?",
            (id_peaje,),
        ).fetchone()
        tramo = cur.execute(
            "SELECT id_origen, id_destino FROM tramos_viales WHERE id_tramo = ?",
            (id_tramo,),
        ).fetchone()

        if peaje is None or tramo is None:
            mensaje = "Tramo o peaje referenciado no existe"
        else:
            asociaciones = cur.execute(
                "SELECT tp.id_tramo, t.id_origen, t.id_destino "
                "FROM tramo_peajes tp "
                "JOIN tramos_viales t ON tp.id_tramo = t.id_tramo "
                "WHERE tp.id_peaje = ?",
                (id_peaje,),
            ).fetchall()
            ya_asociado = False
            for row in asociaciones:
                if int(row["id_tramo"]) == id_tramo:
                    ya_asociado = True

            if ya_asociado:
                mensaje = "DUPLICADO"
            else:
                sentido = str(peaje["sentido_cobro"])
                if sentido == "UNIDIRECCIONAL":
                    if len(asociaciones) >= 1:
                        mensaje = "Peaje UNIDIRECCIONAL ya asociado a otra arista dirigida"
                    else:
                        es_valido = True
                elif sentido == "BIDIRECCIONAL":
                    if len(asociaciones) >= 2:
                        mensaje = "Peaje BIDIRECCIONAL ya asociado a ambos sentidos"
                    elif len(asociaciones) == 1:
                        prev = asociaciones[0]
                        es_inverso = (
                            int(prev["id_origen"]) == int(tramo["id_destino"])
                            and int(prev["id_destino"]) == int(tramo["id_origen"])
                        )
                        if es_inverso:
                            es_valido = True
                        else:
                            mensaje = (
                                "Peaje BIDIRECCIONAL solo puede asociarse al sentido inverso exacto"
                            )
                    else:
                        es_valido = True
                else:
                    mensaje = "sentido_cobro invalido"
        return (es_valido, mensaje)

    def _es_geometria_valida_colombia(self, geom_txt):
        """Valida que geometria_json sea una lista de >=2 pares [lat, lon] dentro de Colombia."""
        valida = False
        try:
            puntos = json.loads(geom_txt)
            if isinstance(puntos, list) and len(puntos) >= 2:
                todos_ok = True
                for pt in puntos:
                    if not isinstance(pt, list) or len(pt) != 2:
                        todos_ok = False
                    else:
                        ok_la, lat_v = convertir_flotante_estricto(pt[0])
                        ok_lo, lon_v = convertir_flotante_estricto(pt[1])
                        if not ok_la or not ok_lo or not es_coordenada_colombia(lat_v, lon_v):
                            todos_ok = False
                valida = todos_ok
        except ValueError:
            valida = False
        return valida

    def importar_semilla_csv(self, ruta_semilla):
        """Importa atomicamente los 8 CSV obligatorios; hace ROLLBACK ante cualquier error."""
        ruta_dir = Path(ruta_semilla)
        advertencias = []
        errores = []
        importada = False
        conteos = {
            "combustibles": 0,
            "perfiles_vehiculares": 0,
            "ciudades": 0,
            "tramos_viales": 0,
            "geometrias_tramos": 0,
            "peajes": 0,
            "tarifas_peaje": 0,
            "tramo_peajes": 0,
        }

        # Paso 1: Verificar presencia de los 8 CSV obligatorios antes de iniciar transaccion
        for nombre_arch, _ in ARCHIVOS_SEMILLA_OBLIGATORIOS:
            ruta_arch = ruta_dir / nombre_arch
            if not ruta_arch.exists() or not ruta_arch.is_file():
                errores.append("Archivo semilla obligatorio ausente: " + nombre_arch)

        if len(errores) == 0:
            conexion = self.obtener_conexion()
            try:
                conexion.execute("BEGIN IMMEDIATE;")
                cur = conexion.cursor()

                # 1. combustibles.csv
                filas_comb = self._leer_csv_semilla(
                    ruta_dir / "combustibles.csv",
                    COLUMNAS_PUBLICAS["combustibles"],
                    advertencias,
                    errores,
                )
                for num_linea, r in filas_comb:
                    datos = {
                        "id_combustible": r.get("id_combustible"),
                        "nombre": r.get("nombre"),
                        "precio_cop_litro": r.get("precio_cop_litro"),
                        "unidad_origen": r.get("unidad_origen"),
                        "fecha_actualizacion": r.get("fecha_actualizacion"),
                        "fuente": r.get("fuente"),
                        "estado_dato": r.get("estado_dato"),
                    }
                    valido, msg = self.validar_integridad("combustibles", datos, conexion)
                    if valido:
                        cod, _ = self.insertar_registro("combustibles", datos, conexion, 1)
                        if cod == "REGISTRO_EXITOSO":
                            conteos["combustibles"] = conteos["combustibles"] + 1
                        else:
                            errores.append("combustibles.csv L" + str(num_linea) + ": " + cod)
                    else:
                        errores.append("combustibles.csv L" + str(num_linea) + ": " + msg)

                # 2. perfiles_vehiculares.csv
                filas_perf = self._leer_csv_semilla(
                    ruta_dir / "perfiles_vehiculares.csv",
                    COLUMNAS_PUBLICAS["perfiles_vehiculares"],
                    advertencias,
                    errores,
                )
                for num_linea, r in filas_perf:
                    datos = {
                        "id_perfil": r.get("id_perfil"),
                        "nombre": r.get("nombre"),
                        "id_combustible": r.get("id_combustible"),
                        "rendimiento_km_l": r.get("rendimiento_km_l"),
                        "categoria_peaje_sugerida": r.get("categoria_peaje_sugerida"),
                        "fuente_rendimiento": r.get("fuente_rendimiento"),
                        "activo": r.get("activo"),
                    }
                    valido, msg = self.validar_integridad("perfiles_vehiculares", datos, conexion)
                    if valido:
                        cod, _ = self.insertar_registro("perfiles_vehiculares", datos, conexion, 1)
                        if cod == "REGISTRO_EXITOSO":
                            conteos["perfiles_vehiculares"] = conteos["perfiles_vehiculares"] + 1
                        else:
                            errores.append(
                                "perfiles_vehiculares.csv L" + str(num_linea) + ": " + cod
                            )
                    else:
                        errores.append("perfiles_vehiculares.csv L" + str(num_linea) + ": " + msg)

                # 3. ciudades.csv
                filas_ciu = self._leer_csv_semilla(
                    ruta_dir / "ciudades.csv",
                    COLUMNAS_PUBLICAS["ciudades"],
                    advertencias,
                    errores,
                )
                for num_linea, r in filas_ciu:
                    datos = {
                        "id_ciudad": r.get("id_ciudad"),
                        "nombre": r.get("nombre"),
                        "departamento": r.get("departamento"),
                        "tipo_vertice": r.get("tipo_vertice"),
                        "latitud": r.get("latitud"),
                        "longitud": r.get("longitud"),
                        "estado_conectividad": r.get("estado_conectividad"),
                        "fuente_coordenadas": r.get("fuente_coordenadas"),
                        "activo": r.get("activo"),
                    }
                    valido, msg = self.validar_integridad("ciudades", datos, conexion)
                    if valido:
                        cod, _ = self.insertar_registro("ciudades", datos, conexion, 1)
                        if cod == "REGISTRO_EXITOSO":
                            conteos["ciudades"] = conteos["ciudades"] + 1
                        else:
                            errores.append("ciudades.csv L" + str(num_linea) + ": " + cod)
                    else:
                        errores.append("ciudades.csv L" + str(num_linea) + ": " + msg)

                # 4. tramos_viales.csv
                filas_tr = self._leer_csv_semilla(
                    ruta_dir / "tramos_viales.csv",
                    COLUMNAS_PUBLICAS["tramos_viales"],
                    advertencias,
                    errores,
                )
                for num_linea, r in filas_tr:
                    datos = {
                        "id_tramo": r.get("id_tramo"),
                        "id_origen": r.get("id_origen"),
                        "id_destino": r.get("id_destino"),
                        "nombre_corredor": r.get("nombre_corredor"),
                        "tipo_via": r.get("tipo_via"),
                        "distancia_km": r.get("distancia_km"),
                        "tiempo_estimado_min": r.get("tiempo_estimado_min"),
                        "fuente_datos": r.get("fuente_datos"),
                        "estado_dato": r.get("estado_dato"),
                        "activo": r.get("activo"),
                    }
                    valido, msg = self.validar_integridad("tramos_viales", datos, conexion)
                    if valido:
                        cod, _ = self.insertar_registro("tramos_viales", datos, conexion, 1)
                        if cod == "REGISTRO_EXITOSO":
                            conteos["tramos_viales"] = conteos["tramos_viales"] + 1
                        else:
                            errores.append("tramos_viales.csv L" + str(num_linea) + ": " + cod)
                    else:
                        errores.append("tramos_viales.csv L" + str(num_linea) + ": " + msg)

                # 5. geometrias_tramos.csv (1:0..1 respecto a tramos_viales)
                filas_geo = self._leer_csv_semilla(
                    ruta_dir / "geometrias_tramos.csv",
                    COLUMNAS_PUBLICAS["geometrias_tramos"],
                    advertencias,
                    errores,
                )
                for num_linea, r in filas_geo:
                    ok_id, id_tramo = convertir_entero_estricto(r.get("id_tramo"))
                    geom_txt = str(r.get("geometria_json", "")).strip()
                    fuente_g = str(r.get("fuente_geometria", "")).strip()
                    geom_valida = (
                        ok_id
                        and id_tramo > 0
                        and bool(geom_txt)
                        and bool(fuente_g)
                        and self._es_geometria_valida_colombia(geom_txt)
                    )
                    if geom_valida:
                        try:
                            cur.execute(
                                "INSERT INTO geometrias_tramos(id_tramo, geometria_json, fuente_geometria) "
                                "VALUES (?, ?, ?)",
                                (id_tramo, geom_txt, fuente_g),
                            )
                            conteos["geometrias_tramos"] = conteos["geometrias_tramos"] + 1
                        except sqlite3.IntegrityError as exc:
                            errores.append(
                                "geometrias_tramos.csv L" + str(num_linea) + ": " + str(exc)
                            )
                    else:
                        errores.append(
                            "geometrias_tramos.csv L" + str(num_linea) + ": geometria invalida"
                        )

                # 6. peajes.csv (latitud/longitud vacias -> NULL validas segun contrato)
                filas_pj = self._leer_csv_semilla(
                    ruta_dir / "peajes.csv",
                    COLUMNAS_PUBLICAS["peajes"],
                    advertencias,
                    errores,
                )
                for num_linea, r in filas_pj:
                    lat_raw = str(r.get("latitud", "")).strip()
                    lon_raw = str(r.get("longitud", "")).strip()
                    lat_val = None
                    lon_val = None
                    if lat_raw != "":
                        lat_val = lat_raw
                    if lon_raw != "":
                        lon_val = lon_raw
                    datos = {
                        "id_peaje": r.get("id_peaje"),
                        "nombre": r.get("nombre"),
                        "departamento": r.get("departamento"),
                        "corredor_vial": r.get("corredor_vial", ""),
                        "concesion": r.get("concesion", ""),
                        "latitud": lat_val,
                        "longitud": lon_val,
                        "sentido_cobro": r.get("sentido_cobro"),
                        "fuente": r.get("fuente"),
                        "estado_dato": r.get("estado_dato"),
                        "activo": r.get("activo"),
                    }
                    valido, msg = self.validar_integridad("peajes", datos, conexion)
                    if valido:
                        cod, _ = self.insertar_registro("peajes", datos, conexion, 1)
                        if cod == "REGISTRO_EXITOSO":
                            conteos["peajes"] = conteos["peajes"] + 1
                        else:
                            errores.append("peajes.csv L" + str(num_linea) + ": " + cod)
                    else:
                        errores.append("peajes.csv L" + str(num_linea) + ": " + msg)

                # 7. tarifas_peaje.csv (valor_cop = -1 valido si PENDIENTE_VALIDACION)
                filas_tar = self._leer_csv_semilla(
                    ruta_dir / "tarifas_peaje.csv",
                    COLUMNAS_PUBLICAS["tarifas_peaje"],
                    advertencias,
                    errores,
                )
                for num_linea, r in filas_tar:
                    datos = {
                        "id_tarifa": r.get("id_tarifa"),
                        "id_peaje": r.get("id_peaje"),
                        "categoria": r.get("categoria"),
                        "valor_cop": r.get("valor_cop"),
                        "fecha_vigencia": r.get("fecha_vigencia"),
                        "fuente": r.get("fuente"),
                    }
                    valido, msg = self.validar_integridad("tarifas_peaje", datos, conexion)
                    if valido:
                        cod, _ = self.insertar_registro("tarifas_peaje", datos, conexion, 1)
                        if cod == "REGISTRO_EXITOSO":
                            conteos["tarifas_peaje"] = conteos["tarifas_peaje"] + 1
                        else:
                            errores.append("tarifas_peaje.csv L" + str(num_linea) + ": " + cod)
                    else:
                        errores.append("tarifas_peaje.csv L" + str(num_linea) + ": " + msg)

                # 8. tramo_peajes.csv
                filas_tp = self._leer_csv_semilla(
                    ruta_dir / "tramo_peajes.csv",
                    COLUMNAS_PUBLICAS["tramo_peajes"],
                    advertencias,
                    errores,
                )
                for num_linea, r in filas_tp:
                    datos = {
                        "id_tramo": r.get("id_tramo"),
                        "id_peaje": r.get("id_peaje"),
                        "orden_en_tramo": r.get("orden_en_tramo"),
                    }
                    valido, msg = self.validar_integridad("tramo_peajes", datos, conexion)
                    if valido:
                        cod, _ = self.insertar_registro("tramo_peajes", datos, conexion, 1)
                        if cod == "REGISTRO_EXITOSO":
                            conteos["tramo_peajes"] = conteos["tramo_peajes"] + 1
                        else:
                            errores.append("tramo_peajes.csv L" + str(num_linea) + ": " + cod)
                    else:
                        errores.append("tramo_peajes.csv L" + str(num_linea) + ": " + msg)

                if len(errores) == 0:
                    cur.execute(
                        "INSERT INTO metadatos_sistema(clave, valor) VALUES (?, ?) "
                        "ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
                        ("semilla_importada", "1"),
                    )
                    cur.execute(
                        "INSERT INTO metadatos_sistema(clave, valor) VALUES (?, ?) "
                        "ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
                        ("version_esquema", "1.0"),
                    )
                    cur.execute(
                        "INSERT INTO metadatos_sistema(clave, valor) VALUES (?, ?) "
                        "ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
                        ("fecha_ultima_importacion", obtener_timestamp_iso()),
                    )
                    rev_actual = self.leer_metadato_revision(conexion)
                    if rev_actual < 1:
                        self.actualizar_metadato_revision(1, conexion)
                    conexion.execute("COMMIT;")
                    importada = True
                else:
                    conexion.execute("ROLLBACK;")
                    for k_cnt in conteos.keys():
                        conteos[k_cnt] = 0
                    importada = False
            except Exception as exc:
                try:
                    conexion.execute("ROLLBACK;")
                except sqlite3.Error:
                    pass
                for k_cnt in conteos.keys():
                    conteos[k_cnt] = 0
                importada = False
                errores.append("Error fatal importando semilla: " + str(exc))
            finally:
                self.cerrar_conexion_individual(conexion)

        return {
            "importada": importada,
            "conteos": conteos,
            "advertencias": advertencias,
            "errores": errores,
        }

    def _construir_where(self, entidad, filtros):
        """Construye clausula WHERE segura con placeholders '?' usando lista blanca."""
        permitidos = LISTA_BLANCA_FILTROS[entidad]
        clausulas = []
        parametros = []
        for campo, valor in filtros.items():
            if campo in permitidos:
                clausulas.append(campo + " = ?")
                parametros.append(valor)
        where_sql = ""
        if clausulas:
            where_sql = " WHERE " + " AND ".join(clausulas)
        return (where_sql, parametros)

    def contar_registros(self, entidad, filtros):
        """Devuelve el total de registros que cumplen los filtros antes de paginar."""
        total = 0
        if entidad in LISTA_BLANCA_ENTIDADES_LECTURA:
            where_sql, params = self._construir_where(entidad, filtros)
            conexion = self.obtener_conexion()
            try:
                fila = conexion.execute(
                    "SELECT COUNT(*) AS cnt FROM " + entidad + where_sql,
                    params,
                ).fetchone()
                if fila is not None:
                    total = int(fila["cnt"])
            finally:
                self.cerrar_conexion_individual(conexion)
        return total

    def consultar_registros(self, entidad, filtros, limite, desplazamiento):
        """Ejecuta SELECT parametrizado (?) en lista blanca con LIMIT y OFFSET."""
        registros = []
        if entidad in LISTA_BLANCA_ENTIDADES_LECTURA:
            columnas_sql = ", ".join(COLUMNAS_PUBLICAS[entidad])
            where_sql, params = self._construir_where(entidad, filtros)
            orden_sql = ""
            if entidad == "tramo_peajes":
                orden_sql = " ORDER BY id_tramo ASC, orden_en_tramo ASC, id_peaje ASC"
            else:
                orden_sql = " ORDER BY " + PK_SIMPLE_ENTIDAD[entidad] + " ASC"
            sql = (
                "SELECT "
                + columnas_sql
                + " FROM "
                + entidad
                + where_sql
                + orden_sql
                + " LIMIT ? OFFSET ?"
            )
            params_final = list(params)
            params_final.append(int(limite))
            params_final.append(int(desplazamiento))

            conexion = self.obtener_conexion()
            try:
                filas = conexion.execute(sql, params_final).fetchall()
                for row in filas:
                    registros.append(dict(row))
            finally:
                self.cerrar_conexion_individual(conexion)
        return registros

    def consultar_registros_y_total(self, entidad, filtros, limite, desplazamiento):
        """Lee total y pagina en un unico snapshot WAL consistente sobre una sola conexion."""
        total = 0
        registros = []
        if entidad in LISTA_BLANCA_ENTIDADES_LECTURA:
            columnas_sql = ", ".join(COLUMNAS_PUBLICAS[entidad])
            where_sql, params = self._construir_where(entidad, filtros)
            orden_sql = ""
            if entidad == "tramo_peajes":
                orden_sql = " ORDER BY id_tramo ASC, orden_en_tramo ASC, id_peaje ASC"
            else:
                orden_sql = " ORDER BY " + PK_SIMPLE_ENTIDAD[entidad] + " ASC"
            sql_cnt = "SELECT COUNT(*) AS cnt FROM " + entidad + where_sql
            sql_rows = (
                "SELECT "
                + columnas_sql
                + " FROM "
                + entidad
                + where_sql
                + orden_sql
                + " LIMIT ? OFFSET ?"
            )
            params_final = list(params)
            params_final.append(int(limite))
            params_final.append(int(desplazamiento))

            conexion = self.obtener_conexion()
            try:
                conexion.execute("BEGIN DEFERRED;")
                try:
                    fila = conexion.execute(sql_cnt, params).fetchone()
                    if fila is not None:
                        total = int(fila["cnt"])
                    filas = conexion.execute(sql_rows, params_final).fetchall()
                    for row in filas:
                        registros.append(dict(row))
                finally:
                    try:
                        conexion.execute("COMMIT;")
                    except sqlite3.Error:
                        pass
            finally:
                self.cerrar_conexion_individual(conexion)
        return (total, registros)

    def validar_integridad(self, entidad, datos, conexion, es_actualizacion=False):
        """Valida campos obligatorios, tipos, rangos, enums, unicidad y FKs."""
        es_valido = False
        mensaje = ""
        if entidad not in LISTA_BLANCA_ENTIDADES_ESCRITURA:
            mensaje = "Entidad no escribible: " + str(entidad)
        elif not isinstance(datos, dict):
            mensaje = "El objeto datos debe ser un diccionario JSON"
        else:
            cur = conexion.cursor()
            if entidad == "combustibles":
                ok_id, id_c = convertir_entero_estricto(datos.get("id_combustible"))
                nombre = str(datos.get("nombre", "")).strip()
                ok_pr, precio = convertir_flotante_estricto(datos.get("precio_cop_litro"))
                unidad = str(datos.get("unidad_origen", "")).strip()
                fecha = str(datos.get("fecha_actualizacion", "")).strip()
                fuente = str(datos.get("fuente", "")).strip()
                estado = str(datos.get("estado_dato", "")).strip()
                if not ok_id or id_c <= 0:
                    mensaje = "id_combustible debe ser entero > 0"
                elif not nombre or not fecha or not fuente:
                    mensaje = "Campos de texto obligatorios vacios en combustibles"
                elif not ok_pr or precio <= 0.0:
                    mensaje = "precio_cop_litro debe ser > 0"
                elif unidad not in ENUM_UNIDAD_ORIGEN:
                    mensaje = "unidad_origen invalida"
                elif estado not in ENUM_ESTADO_DATO:
                    mensaje = "estado_dato invalido"
                else:
                    es_valido = True

            elif entidad == "perfiles_vehiculares":
                ok_id, id_p = convertir_entero_estricto(datos.get("id_perfil"))
                nombre = str(datos.get("nombre", "")).strip()
                ok_ic, id_c = convertir_entero_estricto(datos.get("id_combustible"))
                ok_rd, rend = convertir_flotante_estricto(datos.get("rendimiento_km_l"))
                cat = str(datos.get("categoria_peaje_sugerida", "")).strip()
                fuente = str(datos.get("fuente_rendimiento", "")).strip()
                ok_ac, act = convertir_entero_estricto(datos.get("activo", 1))
                if not ok_id or id_p <= 0:
                    mensaje = "id_perfil debe ser entero > 0"
                elif not nombre or not cat or not fuente:
                    mensaje = "Campos obligatorios vacios en perfiles_vehiculares"
                elif not ok_ic or id_c <= 0:
                    mensaje = "id_combustible invalido"
                elif not ok_rd or rend <= 0.0:
                    mensaje = "rendimiento_km_l debe ser > 0"
                elif not ok_ac or act not in (0, 1):
                    mensaje = "activo debe ser 0 o 1"
                else:
                    ex_c = cur.execute(
                        "SELECT 1 FROM combustibles WHERE id_combustible = ?",
                        (id_c,),
                    ).fetchone()
                    if ex_c is None:
                        mensaje = "id_combustible no existe en combustibles"
                    else:
                        es_valido = True

            elif entidad == "ciudades":
                ok_id, id_ciu = convertir_entero_estricto(datos.get("id_ciudad"))
                nombre = str(datos.get("nombre", "")).strip()
                depto = str(datos.get("departamento", "")).strip()
                tipo_v = str(datos.get("tipo_vertice", "")).strip()
                ok_lat, lat = convertir_flotante_estricto(datos.get("latitud"))
                ok_lon, lon = convertir_flotante_estricto(datos.get("longitud"))
                conect = str(datos.get("estado_conectividad", "")).strip()
                fuente = str(datos.get("fuente_coordenadas", "")).strip()
                ok_ac, act = convertir_entero_estricto(datos.get("activo", 1))
                if not ok_id or id_ciu <= 0:
                    mensaje = "id_ciudad debe ser entero > 0"
                elif not nombre or not depto or not fuente:
                    mensaje = "Campos de texto obligatorios vacios en ciudades"
                elif tipo_v not in ENUM_TIPO_VERTICE:
                    mensaje = "tipo_vertice invalido"
                elif not ok_lat or not ok_lon or not es_coordenada_colombia(lat, lon):
                    mensaje = "Coordenadas fuera del rango geografico de Colombia"
                elif conect not in ENUM_CONECTIVIDAD:
                    mensaje = "estado_conectividad invalido"
                elif not ok_ac or act not in (0, 1):
                    mensaje = "activo debe ser 0 o 1"
                else:
                    es_valido = True

            elif entidad == "tramos_viales":
                ok_id, id_tr = convertir_entero_estricto(datos.get("id_tramo"))
                ok_o, id_o = convertir_entero_estricto(datos.get("id_origen"))
                ok_d, id_d = convertir_entero_estricto(datos.get("id_destino"))
                corredor = str(datos.get("nombre_corredor", "")).strip()
                tipo_via = str(datos.get("tipo_via", "")).strip()
                ok_dist, dist = convertir_flotante_estricto(datos.get("distancia_km"))
                ok_t, tmin = convertir_flotante_estricto(datos.get("tiempo_estimado_min"))
                fuente = str(datos.get("fuente_datos", "")).strip()
                estado = str(datos.get("estado_dato", "")).strip()
                ok_ac, act = convertir_entero_estricto(datos.get("activo", 1))
                if not ok_id or id_tr <= 0:
                    mensaje = "id_tramo debe ser entero > 0"
                elif not ok_o or not ok_d or id_o <= 0 or id_d <= 0 or id_o == id_d:
                    mensaje = "id_origen e id_destino invalidos o iguales"
                elif not corredor or not fuente:
                    mensaje = "nombre_corredor o fuente_datos vacios"
                elif tipo_via not in ENUM_TIPO_VIA:
                    mensaje = "tipo_via invalido"
                elif not ok_dist or dist <= 0.0:
                    mensaje = "distancia_km debe ser > 0"
                elif not ok_t or tmin <= 0.0:
                    mensaje = "tiempo_estimado_min debe ser > 0"
                elif estado not in ENUM_ESTADO_DATO:
                    mensaje = "estado_dato invalido"
                elif not ok_ac or act not in (0, 1):
                    mensaje = "activo debe ser 0 o 1"
                else:
                    ex_o = cur.execute(
                        "SELECT 1 FROM ciudades WHERE id_ciudad = ?", (id_o,)
                    ).fetchone()
                    ex_d = cur.execute(
                        "SELECT 1 FROM ciudades WHERE id_ciudad = ?", (id_d,)
                    ).fetchone()
                    if ex_o is None or ex_d is None:
                        mensaje = "Ciudad de origen o destino no existe"
                    else:
                        es_valido = True

            elif entidad == "peajes":
                ok_id, id_pj = convertir_entero_estricto(datos.get("id_peaje"))
                nombre = str(datos.get("nombre", "")).strip()
                depto = str(datos.get("departamento", "")).strip()
                sentido = str(datos.get("sentido_cobro", "")).strip()
                fuente = str(datos.get("fuente", "")).strip()
                estado = str(datos.get("estado_dato", "")).strip()
                ok_ac, act = convertir_entero_estricto(datos.get("activo", 1))
                lat_raw = datos.get("latitud")
                lon_raw = datos.get("longitud")
                coords_ok = True
                if lat_raw is not None or lon_raw is not None:
                    if lat_raw is None or lon_raw is None:
                        coords_ok = False
                    else:
                        ok_la, lat_v = convertir_flotante_estricto(lat_raw)
                        ok_lo, lon_v = convertir_flotante_estricto(lon_raw)
                        if not ok_la or not ok_lo or not es_coordenada_colombia(lat_v, lon_v):
                            coords_ok = False
                if not ok_id or id_pj <= 0:
                    mensaje = "id_peaje debe ser entero > 0"
                elif not nombre or not depto or not fuente:
                    mensaje = "Campos obligatorios vacios en peajes"
                elif not coords_ok:
                    mensaje = "Coordenadas de peaje invalidas o fuera de Colombia"
                elif sentido not in ENUM_SENTIDO_COBRO:
                    mensaje = "sentido_cobro invalido"
                elif estado not in ENUM_ESTADO_DATO:
                    mensaje = "estado_dato invalido"
                elif not ok_ac or act not in (0, 1):
                    mensaje = "activo debe ser 0 o 1"
                else:
                    es_valido = True

            elif entidad == "tarifas_peaje":
                ok_id, id_tf = convertir_entero_estricto(datos.get("id_tarifa"))
                ok_pj, id_pj = convertir_entero_estricto(datos.get("id_peaje"))
                cat = str(datos.get("categoria", "")).strip()
                ok_v, val = convertir_flotante_estricto(datos.get("valor_cop"))
                vig = str(datos.get("fecha_vigencia", "")).strip()
                fuente = str(datos.get("fuente", "")).strip()
                if not ok_id or id_tf <= 0:
                    mensaje = "id_tarifa debe ser entero > 0"
                elif not ok_pj or id_pj <= 0:
                    mensaje = "id_peaje invalido"
                elif not cat or not vig or not fuente:
                    mensaje = "categoria, fecha_vigencia o fuente vacios"
                elif not ok_v or (val < 0.0 and val != -1.0):
                    mensaje = "valor_cop debe ser >= 0 o -1 si pendiente"
                else:
                    ex_p = cur.execute(
                        "SELECT 1 FROM peajes WHERE id_peaje = ?", (id_pj,)
                    ).fetchone()
                    if ex_p is None:
                        mensaje = "id_peaje no existe en peajes"
                    else:
                        es_valido = True

            elif entidad == "tramo_peajes":
                ok_t, id_tr = convertir_entero_estricto(datos.get("id_tramo"))
                ok_p, id_pj = convertir_entero_estricto(datos.get("id_peaje"))
                ok_o, orden = convertir_entero_estricto(datos.get("orden_en_tramo", 1))
                if not ok_t or id_tr <= 0 or not ok_p or id_pj <= 0:
                    mensaje = "id_tramo o id_peaje invalido"
                elif not ok_o or orden < 1:
                    mensaje = "orden_en_tramo debe ser >= 1"
                elif es_actualizacion:
                    es_valido = True
                else:
                    uni_ok, uni_msg = self._validar_unicidad_peaje_sentido(cur, id_tr, id_pj)
                    if uni_ok:
                        es_valido = True
                    else:
                        mensaje = uni_msg

            elif entidad == "historial_consultas":
                ok_id, id_con = convertir_entero_estricto(datos.get("id_consulta", 0))
                fecha = str(datos.get("fecha_hora", "")).strip()
                ok_o, id_o = convertir_entero_estricto(datos.get("id_origen"))
                ok_d, id_d = convertir_entero_estricto(datos.get("id_destino"))
                crit = str(datos.get("criterio", "")).strip()
                ok_pf, id_pf = convertir_entero_estricto(datos.get("id_perfil"))
                cat_p = str(datos.get("categoria_peaje", "")).strip()
                ok_dk, d_km = convertir_flotante_estricto(datos.get("distancia_km"))
                ok_tm, t_min = convertir_flotante_estricto(datos.get("tiempo_min"))
                ok_cc, c_comb = convertir_flotante_estricto(datos.get("costo_comb_cop"))
                ok_cp, c_peaj = convertir_flotante_estricto(datos.get("costo_peajes_cop"))
                ok_ct, c_tot = convertir_flotante_estricto(datos.get("costo_total_cop"))
                if not ok_id or id_con < 0:
                    mensaje = "id_consulta invalido"
                elif not fecha or not cat_p:
                    mensaje = "fecha_hora o categoria_peaje vacios"
                elif not ok_o or not ok_d or not ok_pf:
                    mensaje = "Claves foraneas invalidas en historial_consultas"
                elif crit not in ENUM_CRITERIO:
                    mensaje = "criterio invalido"
                elif (
                    not ok_dk
                    or not ok_tm
                    or not ok_cc
                    or not ok_cp
                    or not ok_ct
                    or d_km < 0.0
                    or t_min < 0.0
                    or c_comb < 0.0
                    or c_peaj < 0.0
                    or c_tot < 0.0
                ):
                    mensaje = "Valores numericos negativos o invalidos en historial_consultas"
                else:
                    ex_o = cur.execute(
                        "SELECT 1 FROM ciudades WHERE id_ciudad = ?", (id_o,)
                    ).fetchone()
                    ex_d = cur.execute(
                        "SELECT 1 FROM ciudades WHERE id_ciudad = ?", (id_d,)
                    ).fetchone()
                    ex_p = cur.execute(
                        "SELECT 1 FROM perfiles_vehiculares WHERE id_perfil = ?", (id_pf,)
                    ).fetchone()
                    if ex_o is None or ex_d is None or ex_p is None:
                        mensaje = "FK inexistente en historial_consultas"
                    else:
                        es_valido = True

        return (es_valido, mensaje)

    def _siguiente_id_libre(self, cur, entidad):
        """Calcula el siguiente ID entero positivo disponible en una tabla."""
        pk = PK_SIMPLE_ENTIDAD[entidad]
        fila = cur.execute("SELECT COALESCE(MAX(" + pk + "), 0) + 1 AS sig FROM " + entidad).fetchone()
        siguiente = 1
        if fila is not None:
            siguiente = int(fila["sig"])
        return siguiente

    def insertar_registro(self, entidad, datos, conexion, revision_nueva=None):
        """Inserta un registro validado dentro de la transaccion activa."""
        codigo = "ERROR"
        detalle = {}
        rev_mod = 1
        if revision_nueva is not None:
            rev_mod = int(revision_nueva)

        valido, msg = self.validar_integridad(entidad, datos, conexion, False)
        if not valido:
            if msg == "DUPLICADO":
                codigo = "DUPLICADO"
                detalle = {"mensaje": "Registro duplicado en " + entidad}
            else:
                codigo = "ERROR"
                detalle = {"mensaje": msg}
        else:
            cur = conexion.cursor()
            try:
                if entidad == "combustibles":
                    rid = int(datos["id_combustible"])
                    cur.execute(
                        "INSERT INTO combustibles VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            rid,
                            str(datos["nombre"]).strip(),
                            float(datos["precio_cop_litro"]),
                            str(datos["unidad_origen"]).strip(),
                            str(datos["fecha_actualizacion"]).strip(),
                            str(datos["fuente"]).strip(),
                            str(datos["estado_dato"]).strip(),
                            rev_mod,
                        ),
                    )
                    codigo = "REGISTRO_EXITOSO"
                    detalle = {"id": rid}

                elif entidad == "perfiles_vehiculares":
                    rid = int(datos["id_perfil"])
                    cur.execute(
                        "INSERT INTO perfiles_vehiculares VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            rid,
                            str(datos["nombre"]).strip(),
                            int(datos["id_combustible"]),
                            float(datos["rendimiento_km_l"]),
                            str(datos["categoria_peaje_sugerida"]).strip(),
                            str(datos["fuente_rendimiento"]).strip(),
                            int(datos.get("activo", 1)),
                            rev_mod,
                        ),
                    )
                    codigo = "REGISTRO_EXITOSO"
                    detalle = {"id": rid}

                elif entidad == "ciudades":
                    rid = int(datos["id_ciudad"])
                    cur.execute(
                        "INSERT INTO ciudades VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            rid,
                            str(datos["nombre"]).strip(),
                            str(datos["departamento"]).strip(),
                            str(datos["tipo_vertice"]).strip(),
                            float(datos["latitud"]),
                            float(datos["longitud"]),
                            str(datos["estado_conectividad"]).strip(),
                            str(datos["fuente_coordenadas"]).strip(),
                            int(datos.get("activo", 1)),
                            rev_mod,
                        ),
                    )
                    codigo = "REGISTRO_EXITOSO"
                    detalle = {"id": rid}

                elif entidad == "tramos_viales":
                    rid = int(datos["id_tramo"])
                    cur.execute(
                        "INSERT INTO tramos_viales VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            rid,
                            int(datos["id_origen"]),
                            int(datos["id_destino"]),
                            str(datos["nombre_corredor"]).strip(),
                            str(datos["tipo_via"]).strip(),
                            float(datos["distancia_km"]),
                            float(datos["tiempo_estimado_min"]),
                            str(datos["fuente_datos"]).strip(),
                            str(datos["estado_dato"]).strip(),
                            int(datos.get("activo", 1)),
                            rev_mod,
                        ),
                    )
                    codigo = "REGISTRO_EXITOSO"
                    detalle = {"id": rid}

                elif entidad == "peajes":
                    rid = int(datos["id_peaje"])
                    lat_v = None
                    lon_v = None
                    if datos.get("latitud") is not None:
                        lat_v = float(datos["latitud"])
                    if datos.get("longitud") is not None:
                        lon_v = float(datos["longitud"])
                    cur.execute(
                        "INSERT INTO peajes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            rid,
                            str(datos["nombre"]).strip(),
                            str(datos["departamento"]).strip(),
                            str(datos.get("corredor_vial", "")).strip(),
                            str(datos.get("concesion", "")).strip(),
                            lat_v,
                            lon_v,
                            str(datos["sentido_cobro"]).strip(),
                            str(datos["fuente"]).strip(),
                            str(datos["estado_dato"]).strip(),
                            int(datos.get("activo", 1)),
                            rev_mod,
                        ),
                    )
                    codigo = "REGISTRO_EXITOSO"
                    detalle = {"id": rid}

                elif entidad == "tarifas_peaje":
                    rid = int(datos["id_tarifa"])
                    cur.execute(
                        "INSERT INTO tarifas_peaje VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            rid,
                            int(datos["id_peaje"]),
                            str(datos["categoria"]).strip(),
                            float(datos["valor_cop"]),
                            str(datos["fecha_vigencia"]).strip(),
                            str(datos["fuente"]).strip(),
                            rev_mod,
                        ),
                    )
                    codigo = "REGISTRO_EXITOSO"
                    detalle = {"id": rid}

                elif entidad == "tramo_peajes":
                    id_tr = int(datos["id_tramo"])
                    id_pj = int(datos["id_peaje"])
                    cur.execute(
                        "INSERT INTO tramo_peajes VALUES (?, ?, ?, ?)",
                        (id_tr, id_pj, int(datos.get("orden_en_tramo", 1)), rev_mod),
                    )
                    codigo = "REGISTRO_EXITOSO"
                    detalle = {"id_tramo": id_tr, "id_peaje": id_pj}

                elif entidad == "historial_consultas":
                    ok_id, rid = convertir_entero_estricto(datos.get("id_consulta", 0))
                    if not ok_id or rid <= 0:
                        rid = self._siguiente_id_libre(cur, "historial_consultas")
                    cur.execute(
                        "INSERT INTO historial_consultas VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            rid,
                            str(datos["fecha_hora"]).strip(),
                            int(datos["id_origen"]),
                            int(datos["id_destino"]),
                            str(datos["criterio"]).strip(),
                            int(datos["id_perfil"]),
                            str(datos["categoria_peaje"]).strip(),
                            float(datos["distancia_km"]),
                            float(datos["tiempo_min"]),
                            float(datos["costo_comb_cop"]),
                            float(datos["costo_peajes_cop"]),
                            float(datos["costo_total_cop"]),
                            rev_mod,
                        ),
                    )
                    codigo = "REGISTRO_EXITOSO"
                    detalle = {"id": rid}
            except sqlite3.IntegrityError as exc:
                texto_err = str(exc)
                if "UNIQUE" in texto_err or "PRIMARY KEY" in texto_err:
                    codigo = "DUPLICADO"
                else:
                    codigo = "ERROR"
                detalle = {"mensaje": texto_err}

        return (codigo, detalle)

    def actualizar_registro(self, entidad, identificador, datos, conexion, revision_nueva=None):
        """Actualiza un registro existente dentro de la transaccion activa."""
        codigo = "ERROR"
        detalle = {}
        rev_mod = 1
        if revision_nueva is not None:
            rev_mod = int(revision_nueva)

        if entidad not in PK_SIMPLE_ENTIDAD or entidad == "geometrias_tramos":
            detalle = {"mensaje": "Entidad no actualizable via PUT: " + str(entidad)}
        else:
            ok_id, rid = convertir_entero_estricto(identificador)
            if not ok_id or rid <= 0:
                detalle = {"mensaje": "Identificador invalido para PUT"}
            else:
                pk = PK_SIMPLE_ENTIDAD[entidad]
                cur = conexion.cursor()
                existente = cur.execute(
                    "SELECT * FROM " + entidad + " WHERE " + pk + " = ?",
                    (rid,),
                ).fetchone()
                if existente is None:
                    codigo = "NO_ENCONTRADO"
                    detalle = {"id": rid, "mensaje": "Registro no encontrado"}
                else:
                    datos_completos = dict(datos)
                    datos_completos[pk] = rid
                    valido, msg = self.validar_integridad(entidad, datos_completos, conexion, True)
                    if not valido:
                        codigo = "ERROR"
                        detalle = {"mensaje": msg}
                    else:
                        try:
                            if entidad == "combustibles":
                                cur.execute(
                                    "UPDATE combustibles SET nombre=?, precio_cop_litro=?, unidad_origen=?, "
                                    "fecha_actualizacion=?, fuente=?, estado_dato=?, ultima_revision_modificacion=? "
                                    "WHERE id_combustible=?",
                                    (
                                        str(datos_completos["nombre"]).strip(),
                                        float(datos_completos["precio_cop_litro"]),
                                        str(datos_completos["unidad_origen"]).strip(),
                                        str(datos_completos["fecha_actualizacion"]).strip(),
                                        str(datos_completos["fuente"]).strip(),
                                        str(datos_completos["estado_dato"]).strip(),
                                        rev_mod,
                                        rid,
                                    ),
                                )
                            elif entidad == "perfiles_vehiculares":
                                cur.execute(
                                    "UPDATE perfiles_vehiculares SET nombre=?, id_combustible=?, rendimiento_km_l=?, "
                                    "categoria_peaje_sugerida=?, fuente_rendimiento=?, activo=?, "
                                    "ultima_revision_modificacion=? WHERE id_perfil=?",
                                    (
                                        str(datos_completos["nombre"]).strip(),
                                        int(datos_completos["id_combustible"]),
                                        float(datos_completos["rendimiento_km_l"]),
                                        str(datos_completos["categoria_peaje_sugerida"]).strip(),
                                        str(datos_completos["fuente_rendimiento"]).strip(),
                                        int(datos_completos.get("activo", 1)),
                                        rev_mod,
                                        rid,
                                    ),
                                )
                            elif entidad == "ciudades":
                                cur.execute(
                                    "UPDATE ciudades SET nombre=?, departamento=?, tipo_vertice=?, latitud=?, "
                                    "longitud=?, estado_conectividad=?, fuente_coordenadas=?, activo=?, "
                                    "ultima_revision_modificacion=? WHERE id_ciudad=?",
                                    (
                                        str(datos_completos["nombre"]).strip(),
                                        str(datos_completos["departamento"]).strip(),
                                        str(datos_completos["tipo_vertice"]).strip(),
                                        float(datos_completos["latitud"]),
                                        float(datos_completos["longitud"]),
                                        str(datos_completos["estado_conectividad"]).strip(),
                                        str(datos_completos["fuente_coordenadas"]).strip(),
                                        int(datos_completos.get("activo", 1)),
                                        rev_mod,
                                        rid,
                                    ),
                                )
                            elif entidad == "tramos_viales":
                                cur.execute(
                                    "UPDATE tramos_viales SET id_origen=?, id_destino=?, nombre_corredor=?, "
                                    "tipo_via=?, distancia_km=?, tiempo_estimado_min=?, fuente_datos=?, "
                                    "estado_dato=?, activo=?, ultima_revision_modificacion=? WHERE id_tramo=?",
                                    (
                                        int(datos_completos["id_origen"]),
                                        int(datos_completos["id_destino"]),
                                        str(datos_completos["nombre_corredor"]).strip(),
                                        str(datos_completos["tipo_via"]).strip(),
                                        float(datos_completos["distancia_km"]),
                                        float(datos_completos["tiempo_estimado_min"]),
                                        str(datos_completos["fuente_datos"]).strip(),
                                        str(datos_completos["estado_dato"]).strip(),
                                        int(datos_completos.get("activo", 1)),
                                        rev_mod,
                                        rid,
                                    ),
                                )
                            elif entidad == "peajes":
                                lat_v = None
                                lon_v = None
                                if datos_completos.get("latitud") is not None:
                                    lat_v = float(datos_completos["latitud"])
                                if datos_completos.get("longitud") is not None:
                                    lon_v = float(datos_completos["longitud"])
                                cur.execute(
                                    "UPDATE peajes SET nombre=?, departamento=?, corredor_vial=?, concesion=?, "
                                    "latitud=?, longitud=?, sentido_cobro=?, fuente=?, estado_dato=?, activo=?, "
                                    "ultima_revision_modificacion=? WHERE id_peaje=?",
                                    (
                                        str(datos_completos["nombre"]).strip(),
                                        str(datos_completos["departamento"]).strip(),
                                        str(datos_completos.get("corredor_vial", "")).strip(),
                                        str(datos_completos.get("concesion", "")).strip(),
                                        lat_v,
                                        lon_v,
                                        str(datos_completos["sentido_cobro"]).strip(),
                                        str(datos_completos["fuente"]).strip(),
                                        str(datos_completos["estado_dato"]).strip(),
                                        int(datos_completos.get("activo", 1)),
                                        rev_mod,
                                        rid,
                                    ),
                                )
                            elif entidad == "tarifas_peaje":
                                cur.execute(
                                    "UPDATE tarifas_peaje SET id_peaje=?, categoria=?, valor_cop=?, "
                                    "fecha_vigencia=?, fuente=?, ultima_revision_modificacion=? WHERE id_tarifa=?",
                                    (
                                        int(datos_completos["id_peaje"]),
                                        str(datos_completos["categoria"]).strip(),
                                        float(datos_completos["valor_cop"]),
                                        str(datos_completos["fecha_vigencia"]).strip(),
                                        str(datos_completos["fuente"]).strip(),
                                        rev_mod,
                                        rid,
                                    ),
                                )
                            elif entidad == "historial_consultas":
                                cur.execute(
                                    "UPDATE historial_consultas SET fecha_hora=?, id_origen=?, id_destino=?, "
                                    "criterio=?, id_perfil=?, categoria_peaje=?, distancia_km=?, tiempo_min=?, "
                                    "costo_comb_cop=?, costo_peajes_cop=?, costo_total_cop=?, "
                                    "ultima_revision_modificacion=? WHERE id_consulta=?",
                                    (
                                        str(datos_completos["fecha_hora"]).strip(),
                                        int(datos_completos["id_origen"]),
                                        int(datos_completos["id_destino"]),
                                        str(datos_completos["criterio"]).strip(),
                                        int(datos_completos["id_perfil"]),
                                        str(datos_completos["categoria_peaje"]).strip(),
                                        float(datos_completos["distancia_km"]),
                                        float(datos_completos["tiempo_min"]),
                                        float(datos_completos["costo_comb_cop"]),
                                        float(datos_completos["costo_peajes_cop"]),
                                        float(datos_completos["costo_total_cop"]),
                                        rev_mod,
                                        rid,
                                    ),
                                )
                            codigo = "MODIFICACION_EXITOSA"
                            detalle = {"id": rid}
                        except sqlite3.IntegrityError as exc:
                            texto_err = str(exc)
                            if "UNIQUE" in texto_err or "PRIMARY KEY" in texto_err:
                                codigo = "DUPLICADO"
                            else:
                                codigo = "ERROR"
                            detalle = {"mensaje": texto_err}
        return (codigo, detalle)

    def eliminar_registro(self, entidad, identificador, conexion, revision_nueva=None):
        """Elimina fisicamente un registro validando FK y registrando tombstone."""
        codigo = "ERROR"
        detalle = {}
        rev_elim = 1
        if revision_nueva is not None:
            rev_elim = int(revision_nueva)

        if entidad not in LISTA_BLANCA_ENTIDADES_ESCRITURA:
            detalle = {"mensaje": "Entidad no eliminable: " + str(entidad)}
        else:
            cur = conexion.cursor()
            if entidad == "tramo_peajes":
                if not isinstance(identificador, dict):
                    detalle = {"mensaje": "tramo_peajes requiere id_tramo e id_peaje"}
                else:
                    ok_t, id_tr = convertir_entero_estricto(identificador.get("id_tramo"))
                    ok_p, id_pj = convertir_entero_estricto(identificador.get("id_peaje"))
                    if not ok_t or not ok_p or id_tr <= 0 or id_pj <= 0:
                        detalle = {"mensaje": "Clave compuesta invalida en tramo_peajes"}
                    else:
                        prev = cur.execute(
                            "SELECT * FROM tramo_peajes WHERE id_tramo = ? AND id_peaje = ?",
                            (id_tr, id_pj),
                        ).fetchone()
                        if prev is None:
                            codigo = "NO_ENCONTRADO"
                            detalle = {"id_tramo": id_tr, "id_peaje": id_pj}
                        else:
                            cur.execute(
                                "DELETE FROM tramo_peajes WHERE id_tramo = ? AND id_peaje = ?",
                                (id_tr, id_pj),
                            )
                            clave_log = calcular_clave_logica("tramo_peajes", dict(prev))
                            cur.execute(
                                "INSERT INTO registro_eliminaciones("
                                "entidad, clave_logica, id_registro_original, revision_eliminacion, fecha_hora"
                                ") VALUES (?, ?, ?, ?, ?)",
                                (
                                    "tramo_peajes",
                                    clave_log,
                                    str(id_tr) + ":" + str(id_pj),
                                    rev_elim,
                                    obtener_timestamp_iso(),
                                ),
                            )
                            codigo = "ELIMINACION_EXITOSA"
                            detalle = {"id_tramo": id_tr, "id_peaje": id_pj}
            else:
                ok_id, rid = convertir_entero_estricto(identificador)
                if not ok_id or rid <= 0:
                    detalle = {"mensaje": "Identificador invalido para DELETE"}
                else:
                    pk = PK_SIMPLE_ENTIDAD[entidad]
                    prev = cur.execute(
                        "SELECT * FROM " + entidad + " WHERE " + pk + " = ?",
                        (rid,),
                    ).fetchone()
                    if prev is None:
                        codigo = "NO_ENCONTRADO"
                        detalle = {"id": rid}
                    else:
                        try:
                            cur.execute(
                                "DELETE FROM " + entidad + " WHERE " + pk + " = ?",
                                (rid,),
                            )
                            clave_log = calcular_clave_logica(entidad, dict(prev))
                            cur.execute(
                                "INSERT INTO registro_eliminaciones("
                                "entidad, clave_logica, id_registro_original, revision_eliminacion, fecha_hora"
                                ") VALUES (?, ?, ?, ?, ?)",
                                (
                                    entidad,
                                    clave_log,
                                    str(rid),
                                    rev_elim,
                                    obtener_timestamp_iso(),
                                ),
                            )
                            codigo = "ELIMINACION_EXITOSA"
                            detalle = {"id": rid}
                        except sqlite3.IntegrityError as exc:
                            texto_err = str(exc)
                            if "FOREIGN KEY" in texto_err:
                                codigo = "ELIMINACION_RESTRINGIDA"
                            else:
                                codigo = "ERROR"
                            detalle = {"id": rid, "mensaje": texto_err}
        return (codigo, detalle)

    def _buscar_fila_por_clave_logica(self, cur, entidad, clave_logica):
        """Busca una fila existente en entidad por su clave logica de negocio."""
        encontrada = None
        filas = cur.execute("SELECT * FROM " + entidad).fetchall()
        for row in filas:
            if encontrada is None:
                row_d = dict(row)
                if calcular_clave_logica(entidad, row_d) == clave_logica:
                    encontrada = row_d
        return encontrada

    def _buscar_tombstone_conflicto(self, cur, entidad, clave_logica, id_original, revision_base):
        """Comprueba si existe una eliminacion concurrente en registro_eliminaciones."""
        hay_conflicto = False
        filas = []
        if id_original is None:
            if clave_logica:
                filas = cur.execute(
                    "SELECT revision_eliminacion FROM registro_eliminaciones "
                    "WHERE entidad = ? AND clave_logica = ?",
                    (entidad, clave_logica),
                ).fetchall()
        else:
            filas = cur.execute(
                "SELECT revision_eliminacion FROM registro_eliminaciones "
                "WHERE entidad = ? AND (clave_logica = ? OR id_registro_original = ?)",
                (entidad, clave_logica, str(id_original)),
            ).fetchall()
        for row in filas:
            rev_el = int(row["revision_eliminacion"])
            if revision_base is None:
                hay_conflicto = True
            elif rev_el > int(revision_base):
                hay_conflicto = True
        return hay_conflicto

    def _registro_es_identico(self, entidad, fila_bd, reg_entrada):
        """Determina si todos los atributos publicos de un registro coinciden."""
        identico = True
        for col in COLUMNAS_PUBLICAS[entidad]:
            if col in reg_entrada:
                if not valores_atributos_iguales(fila_bd.get(col), reg_entrada.get(col)):
                    identico = False
        return identico

    def _registro_es_identico_sin_pk(self, entidad, fila_bd, reg_entrada):
        """Compara todos los atributos publicos excepto la clave primaria simple."""
        identico = True
        pk = PK_SIMPLE_ENTIDAD.get(entidad, "")
        for col in COLUMNAS_PUBLICAS[entidad]:
            if col != pk:
                if not valores_atributos_iguales(fila_bd.get(col), reg_entrada.get(col)):
                    identico = False
        return identico

    def _buscar_historial_identico(self, cur, reg):
        """Busca en historial_consultas una fila con misma clave logica e identicos atributos."""
        encontrada = None
        clave_obj = calcular_clave_logica("historial_consultas", reg)
        if clave_obj:
            filas = cur.execute("SELECT * FROM historial_consultas").fetchall()
            for row in filas:
                if encontrada is None:
                    row_d = dict(row)
                    if calcular_clave_logica("historial_consultas", row_d) == clave_obj:
                        if self._registro_es_identico_sin_pk("historial_consultas", row_d, reg):
                            encontrada = row_d
        return encontrada

    def _remapear_fks_registro(self, entidad, reg, mapas_ids):
        """Aplica remapeo de IDs temporales negativos a claves foraneas."""
        copia = dict(reg)
        if entidad == "perfiles_vehiculares":
            ok_fk, val_fk = convertir_entero_estricto(copia.get("id_combustible"))
            if ok_fk and val_fk in mapas_ids["combustibles"]:
                copia["id_combustible"] = mapas_ids["combustibles"][val_fk]
        elif entidad == "tramos_viales":
            ok_o, val_o = convertir_entero_estricto(copia.get("id_origen"))
            ok_d, val_d = convertir_entero_estricto(copia.get("id_destino"))
            if ok_o and val_o in mapas_ids["ciudades"]:
                copia["id_origen"] = mapas_ids["ciudades"][val_o]
            if ok_d and val_d in mapas_ids["ciudades"]:
                copia["id_destino"] = mapas_ids["ciudades"][val_d]
        elif entidad == "tarifas_peaje":
            ok_p, val_p = convertir_entero_estricto(copia.get("id_peaje"))
            if ok_p and val_p in mapas_ids["peajes"]:
                copia["id_peaje"] = mapas_ids["peajes"][val_p]
        elif entidad == "tramo_peajes":
            ok_t, val_t = convertir_entero_estricto(copia.get("id_tramo"))
            ok_p, val_p = convertir_entero_estricto(copia.get("id_peaje"))
            if ok_t and val_t in mapas_ids["tramos_viales"]:
                copia["id_tramo"] = mapas_ids["tramos_viales"][val_t]
            if ok_p and val_p in mapas_ids["peajes"]:
                copia["id_peaje"] = mapas_ids["peajes"][val_p]
        elif entidad == "historial_consultas":
            ok_o, val_o = convertir_entero_estricto(copia.get("id_origen"))
            ok_d, val_d = convertir_entero_estricto(copia.get("id_destino"))
            ok_pf, val_pf = convertir_entero_estricto(copia.get("id_perfil"))
            if ok_o and val_o in mapas_ids["ciudades"]:
                copia["id_origen"] = mapas_ids["ciudades"][val_o]
            if ok_d and val_d in mapas_ids["ciudades"]:
                copia["id_destino"] = mapas_ids["ciudades"][val_d]
            if ok_pf and val_pf in mapas_ids["perfiles_vehiculares"]:
                copia["id_perfil"] = mapas_ids["perfiles_vehiculares"][val_pf]
        return copia

    def procesar_lote_datos(self, paquete, revision_base, conexion, revision_nueva=None):
        """Procesa POST /api/datos/lote en orden topologico dentro de una TX unica."""
        insertados = 0
        actualizados = 0
        identicos = 0
        conflictos = []
        errores = []
        codigo_conflicto_principal = ""

        rev_mod = 1
        if revision_nueva is not None:
            rev_mod = int(revision_nueva)

        colecciones = paquete.get("colecciones")
        if not isinstance(colecciones, dict):
            errores.append("El campo 'colecciones' debe ser un objeto JSON")
        else:
            for nombre_col in colecciones.keys():
                if nombre_col not in ORDEN_TOPOLOGICO_LOTE:
                    errores.append("Coleccion no permitida en lote: " + str(nombre_col))

        if not errores:
            cur = conexion.cursor()
            mapas_ids = {}
            for ent_mapa in ORDEN_TOPOLOGICO_LOTE:
                mapas_ids[ent_mapa] = {}

            for entidad in ORDEN_TOPOLOGICO_LOTE:
                registros = colecciones.get(entidad, [])
                if not isinstance(registros, list):
                    errores.append("La coleccion " + entidad + " debe ser una lista")
                else:
                    for reg_original in registros:
                        if not isinstance(reg_original, dict):
                            errores.append("Elemento no dict en " + entidad)
                        else:
                            reg = self._remapear_fks_registro(entidad, reg_original, mapas_ids)

                            if entidad == "tramo_peajes":
                                ok_t, id_tr = convertir_entero_estricto(reg.get("id_tramo"))
                                ok_p, id_pj = convertir_entero_estricto(reg.get("id_peaje"))
                                if not ok_t or not ok_p or id_tr <= 0 or id_pj <= 0:
                                    errores.append("tramo_peajes con clave compuesta invalida")
                                else:
                                    prev_row = cur.execute(
                                        "SELECT * FROM tramo_peajes WHERE id_tramo = ? AND id_peaje = ?",
                                        (id_tr, id_pj),
                                    ).fetchone()
                                    clave_tp = calcular_clave_logica("tramo_peajes", reg)
                                    if prev_row is None:
                                        hay_tomb = self._buscar_tombstone_conflicto(
                                            cur,
                                            "tramo_peajes",
                                            clave_tp,
                                            str(id_tr) + ":" + str(id_pj),
                                            revision_base,
                                        )
                                        if hay_tomb:
                                            conflictos.append(
                                                "CONFLICTO_ELIMINACION_CONCURRENTE: tramo_peajes ("
                                                + str(id_tr)
                                                + ","
                                                + str(id_pj)
                                                + ")"
                                            )
                                            if not codigo_conflicto_principal:
                                                codigo_conflicto_principal = (
                                                    "CONFLICTO_ELIMINACION_CONCURRENTE"
                                                )
                                        else:
                                            cod_ins, det_ins = self.insertar_registro(
                                                "tramo_peajes", reg, conexion, rev_mod
                                            )
                                            if cod_ins == "REGISTRO_EXITOSO":
                                                insertados = insertados + 1
                                            else:
                                                errores.append(
                                                    "tramo_peajes ("
                                                    + str(id_tr)
                                                    + ","
                                                    + str(id_pj)
                                                    + "): "
                                                    + str(det_ins.get("mensaje", cod_ins))
                                                )
                                    else:
                                        prev_d = dict(prev_row)
                                        if self._registro_es_identico("tramo_peajes", prev_d, reg):
                                            identicos = identicos + 1
                                        else:
                                            rev_fila = int(prev_d.get("ultima_revision_modificacion", 1))
                                            conflicto_conc = (
                                                revision_base is None
                                                or rev_fila > int(revision_base)
                                            )
                                            if conflicto_conc:
                                                conflictos.append(
                                                    "CONFLICTO_CONCURRENTE: tramo_peajes ("
                                                    + str(id_tr)
                                                    + ","
                                                    + str(id_pj)
                                                    + ")"
                                                )
                                                if not codigo_conflicto_principal:
                                                    codigo_conflicto_principal = "CONFLICTO_CONCURRENTE"
                                            else:
                                                ok_ord, ord_val = convertir_entero_estricto(
                                                    reg.get("orden_en_tramo", 1)
                                                )
                                                if not ok_ord or ord_val < 1:
                                                    errores.append(
                                                        "orden_en_tramo invalido en tramo_peajes"
                                                    )
                                                else:
                                                    cur.execute(
                                                        "UPDATE tramo_peajes SET orden_en_tramo=?, "
                                                        "ultima_revision_modificacion=? "
                                                        "WHERE id_tramo=? AND id_peaje=?",
                                                        (ord_val, rev_mod, id_tr, id_pj),
                                                    )
                                                    actualizados = actualizados + 1

                            elif entidad == "historial_consultas":
                                ok_id, id_con = convertir_entero_estricto(reg.get("id_consulta", 0))
                                id_original_temp = None
                                if ok_id and id_con < 0:
                                    id_original_temp = id_con

                                prev_h = None
                                if ok_id and id_con > 0:
                                    prev_h = cur.execute(
                                        "SELECT * FROM historial_consultas WHERE id_consulta = ?",
                                        (id_con,),
                                    ).fetchone()

                                if prev_h is not None and self._registro_es_identico(
                                    "historial_consultas", dict(prev_h), reg
                                ):
                                    identicos = identicos + 1
                                else:
                                    hist_equiv = self._buscar_historial_identico(cur, reg)
                                    if hist_equiv is not None:
                                        identicos = identicos + 1
                                        if id_original_temp is not None:
                                            mapas_ids["historial_consultas"][
                                                id_original_temp
                                            ] = int(hist_equiv["id_consulta"])
                                    else:
                                        if id_original_temp is not None or prev_h is not None or not ok_id or id_con <= 0:
                                            reg["id_consulta"] = self._siguiente_id_libre(
                                                cur, "historial_consultas"
                                            )
                                        cod_h, det_h = self.insertar_registro(
                                            "historial_consultas", reg, conexion, rev_mod
                                        )
                                        if cod_h == "REGISTRO_EXITOSO":
                                            insertados = insertados + 1
                                            if id_original_temp is not None:
                                                mapas_ids["historial_consultas"][
                                                    id_original_temp
                                                ] = det_h["id"]
                                        else:
                                            errores.append(
                                                "historial_consultas: "
                                                + str(det_h.get("mensaje", cod_h))
                                            )

                            else:
                                pk = PK_SIMPLE_ENTIDAD[entidad]
                                ok_pk, pk_entrada = convertir_entero_estricto(reg.get(pk))
                                clave_log = calcular_clave_logica(entidad, reg)

                                if not ok_pk or pk_entrada == 0:
                                    errores.append(entidad + ": " + pk + " invalido")
                                elif pk_entrada < 0:
                                    # ID temporal negativo: buscar si ya existe por clave logica o tombstone
                                    fila_log = self._buscar_fila_por_clave_logica(
                                        cur, entidad, clave_log
                                    )
                                    if fila_log is None:
                                        hay_tomb_neg = False
                                        if clave_log:
                                            hay_tomb_neg = self._buscar_tombstone_conflicto(
                                                cur, entidad, clave_log, None, revision_base
                                            )
                                        if hay_tomb_neg:
                                            conflictos.append(
                                                "CONFLICTO_ELIMINACION_CONCURRENTE: "
                                                + entidad
                                                + " clave="
                                                + clave_log
                                            )
                                            if not codigo_conflicto_principal:
                                                codigo_conflicto_principal = (
                                                    "CONFLICTO_ELIMINACION_CONCURRENTE"
                                                )
                                        else:
                                            nuevo_id = self._siguiente_id_libre(cur, entidad)
                                            reg[pk] = nuevo_id
                                            cod_i, det_i = self.insertar_registro(
                                                entidad, reg, conexion, rev_mod
                                            )
                                            if cod_i == "REGISTRO_EXITOSO":
                                                mapas_ids[entidad][pk_entrada] = nuevo_id
                                                insertados = insertados + 1
                                            else:
                                                errores.append(
                                                    entidad
                                                    + " (temp "
                                                    + str(pk_entrada)
                                                    + "): "
                                                    + str(det_i.get("mensaje", cod_i))
                                                )
                                    else:
                                        id_existente = int(fila_log[pk])
                                        mapas_ids[entidad][pk_entrada] = id_existente
                                        reg[pk] = id_existente
                                        if self._registro_es_identico(entidad, fila_log, reg):
                                            identicos = identicos + 1
                                        else:
                                            rev_fila = int(
                                                fila_log.get("ultima_revision_modificacion", 1)
                                            )
                                            conflicto_conc = (
                                                revision_base is None
                                                or rev_fila > int(revision_base)
                                            )
                                            if conflicto_conc:
                                                conflictos.append(
                                                    "CONFLICTO_CONCURRENTE: "
                                                    + entidad
                                                    + " clave="
                                                    + clave_log
                                                )
                                                if not codigo_conflicto_principal:
                                                    codigo_conflicto_principal = (
                                                        "CONFLICTO_CONCURRENTE"
                                                    )
                                            else:
                                                cod_u, det_u = self.actualizar_registro(
                                                    entidad, id_existente, reg, conexion, rev_mod
                                                )
                                                if cod_u == "MODIFICACION_EXITOSA":
                                                    actualizados = actualizados + 1
                                                else:
                                                    errores.append(
                                                        entidad
                                                        + " "
                                                        + str(id_existente)
                                                        + ": "
                                                        + str(det_u.get("mensaje", cod_u))
                                                    )
                                else:
                                    # ID positivo explicito
                                    fila_pk_raw = cur.execute(
                                        "SELECT * FROM " + entidad + " WHERE " + pk + " = ?",
                                        (pk_entrada,),
                                    ).fetchone()
                                    if fila_pk_raw is not None:
                                        fila_pk = dict(fila_pk_raw)
                                        clave_bd = calcular_clave_logica(entidad, fila_pk)
                                        if clave_bd != clave_log:
                                            conflictos.append(
                                                "CONFLICTO_IDENTIDAD: "
                                                + entidad
                                                + " id="
                                                + str(pk_entrada)
                                                + " (BD='"
                                                + clave_bd
                                                + "' vs lote='"
                                                + clave_log
                                                + "')"
                                            )
                                            if not codigo_conflicto_principal:
                                                codigo_conflicto_principal = "CONFLICTO_IDENTIDAD"
                                        elif self._registro_es_identico(entidad, fila_pk, reg):
                                            identicos = identicos + 1
                                        else:
                                            rev_fila = int(
                                                fila_pk.get("ultima_revision_modificacion", 1)
                                            )
                                            conflicto_conc = (
                                                revision_base is None
                                                or rev_fila > int(revision_base)
                                            )
                                            if conflicto_conc:
                                                conflictos.append(
                                                    "CONFLICTO_CONCURRENTE: "
                                                    + entidad
                                                    + " id="
                                                    + str(pk_entrada)
                                                )
                                                if not codigo_conflicto_principal:
                                                    codigo_conflicto_principal = (
                                                        "CONFLICTO_CONCURRENTE"
                                                    )
                                            else:
                                                cod_u, det_u = self.actualizar_registro(
                                                    entidad, pk_entrada, reg, conexion, rev_mod
                                                )
                                                if cod_u == "MODIFICACION_EXITOSA":
                                                    actualizados = actualizados + 1
                                                else:
                                                    errores.append(
                                                        entidad
                                                        + " "
                                                        + str(pk_entrada)
                                                        + ": "
                                                        + str(det_u.get("mensaje", cod_u))
                                                    )
                                    else:
                                        fila_log = self._buscar_fila_por_clave_logica(
                                            cur, entidad, clave_log
                                        )
                                        if fila_log is not None:
                                            conflictos.append(
                                                "CONFLICTO_IDENTIDAD: "
                                                + entidad
                                                + " clave logica ya existe con id="
                                                + str(fila_log[pk])
                                            )
                                            if not codigo_conflicto_principal:
                                                codigo_conflicto_principal = "CONFLICTO_IDENTIDAD"
                                        else:
                                            hay_tomb = self._buscar_tombstone_conflicto(
                                                cur, entidad, clave_log, pk_entrada, revision_base
                                            )
                                            if hay_tomb:
                                                conflictos.append(
                                                    "CONFLICTO_ELIMINACION_CONCURRENTE: "
                                                    + entidad
                                                    + " id="
                                                    + str(pk_entrada)
                                                )
                                                if not codigo_conflicto_principal:
                                                    codigo_conflicto_principal = (
                                                        "CONFLICTO_ELIMINACION_CONCURRENTE"
                                                    )
                                            else:
                                                cod_i, det_i = self.insertar_registro(
                                                    entidad, reg, conexion, rev_mod
                                                )
                                                if cod_i == "REGISTRO_EXITOSO":
                                                    insertados = insertados + 1
                                                else:
                                                    errores.append(
                                                        entidad
                                                        + " "
                                                        + str(pk_entrada)
                                                        + ": "
                                                        + str(det_i.get("mensaje", cod_i))
                                                    )

        confirmable = (len(conflictos) == 0) and (len(errores) == 0)
        hubo_cambios = confirmable and ((insertados + actualizados) > 0)
        resumen = {
            "insertados": insertados,
            "actualizados": actualizados,
            "identicos": identicos,
            "conflictos": conflictos,
            "errores": errores,
            "codigo_conflicto": codigo_conflicto_principal,
        }
        return (confirmable, hubo_cambios, resumen)

    def crear_respaldo(self):
        """Genera una copia consistente de Persistencia/pera.db en Persistencia/backups/."""
        carpeta_backups = self._ruta_bd.parent / "backups"
        carpeta_backups.mkdir(parents=True, exist_ok=True)
        marca = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        ruta_destino = carpeta_backups / ("pera_backup_" + marca + ".db")

        origen = self.obtener_conexion()
        destino = sqlite3.connect(str(ruta_destino))
        try:
            origen.backup(destino)
        finally:
            destino.close()
            self.cerrar_conexion_individual(origen)
        return ruta_destino


# ============================================================================
# SECCION 3: GESTOR DE SOLICITUDES Y COLA FIFO CON ADMISION ATOMICA
# ============================================================================

class GestorSolicitudes:
    """Almacena en memoria el seguimiento temporal de solicitudes FIFO (retencion 5 min)."""

    def __init__(self, retencion_seg=RETENCION_SOLICITUDES_SEG):
        self._lock = threading.Lock()
        self._solicitudes = {}
        self._retencion_seg = float(retencion_seg)

    def registrar_solicitud(self, solicitud):
        """Registra una solicitud admitida en estado inicial PENDIENTE."""
        id_solicitud = str(solicitud["id_solicitud"])
        registro = {
            "id_solicitud": id_solicitud,
            "operacion": str(solicitud["operacion"]),
            "entidad": str(solicitud["entidad"]),
            "estado": "PENDIENTE",
            "resultado": "",
            "revision_datos": solicitud.get("revision_datos"),
            "detalle": {},
            "_timestamp_fin_mono": None,
        }
        with self._lock:
            self._solicitudes[id_solicitud] = registro
        return self._copia_publica(registro)

    def actualizar_estado(self, id_solicitud, estado, resultado):
        """Actualiza estado, resultado definitivo y marca temporal de fin."""
        existia = False
        with self._lock:
            reg = self._solicitudes.get(id_solicitud)
            if reg is not None:
                existia = True
                reg["estado"] = str(estado)
                if isinstance(resultado, dict):
                    if "resultado" in resultado:
                        reg["resultado"] = str(resultado["resultado"])
                    if "revision_datos" in resultado:
                        reg["revision_datos"] = resultado["revision_datos"]
                    if "detalle" in resultado:
                        reg["detalle"] = resultado["detalle"]
                if estado in ("COMPLETADA", "DUPLICADA", "ERROR"):
                    reg["_timestamp_fin_mono"] = time.monotonic()
        return existia

    def consultar_solicitud(self, id_solicitud):
        """Recupera el seguimiento de una solicitud si existe y no ha caducado."""
        self.purgar_solicitudes_vencidas()
        copia = None
        with self._lock:
            reg = self._solicitudes.get(id_solicitud)
            if reg is not None:
                copia = self._copia_publica(reg)
        return copia

    def purgar_solicitudes_vencidas(self):
        """Elimina solo registros finalizados con antiguedad > retencion_seg."""
        ahora = time.monotonic()
        purgadas = 0
        with self._lock:
            a_eliminar = []
            for sid, reg in self._solicitudes.items():
                est = reg["estado"]
                ts_fin = reg["_timestamp_fin_mono"]
                if est not in ("PENDIENTE", "PROCESANDO") and ts_fin is not None:
                    if (ahora - ts_fin) >= self._retencion_seg:
                        a_eliminar.append(sid)
            for sid in a_eliminar:
                del self._solicitudes[sid]
                purgadas = purgadas + 1
        return purgadas

    def contar_pendientes_o_procesando(self):
        """Devuelve la cantidad de solicitudes aun no finalizadas (para auditoria)."""
        conteo = 0
        with self._lock:
            for reg in self._solicitudes.values():
                if reg["estado"] in ("PENDIENTE", "PROCESANDO"):
                    conteo = conteo + 1
        return conteo

    def _copia_publica(self, reg):
        """Construye la vista JSON publica del registro sin campos internos."""
        return {
            "id_solicitud": reg["id_solicitud"],
            "operacion": reg["operacion"],
            "entidad": reg["entidad"],
            "estado": reg["estado"],
            "resultado": reg["resultado"],
            "revision_datos": reg["revision_datos"],
            "detalle": reg["detalle"],
        }


class ColaEscriturasFIFO:
    """Cola FIFO unica con admision y cierre protegidos por el mismo Lock."""

    def __init__(self):
        self._lock_admision = threading.Lock()
        self._cola = queue.Queue()
        self._admision_abierta = True
        self._en_proceso = 0
        self._estado_trabajador = "ACTIVO"

    def admitir_solicitud(self, solicitud, gestor_solicitudes):
        """Registra en GestorSolicitudes y encola en FIFO de manera atomica."""
        admitida = False
        id_solicitud = None
        with self._lock_admision:
            if self._admision_abierta:
                id_solicitud = "req-" + uuid.uuid4().hex[:12]
                item = dict(solicitud)
                item["id_solicitud"] = id_solicitud
                gestor_solicitudes.registrar_solicitud(item)
                self._cola.put(item)
                admitida = True
        return (admitida, id_solicitud)

    def obtener_siguiente(self, timeout=0.1):
        """Extrae el siguiente trabajo FIFO respetando un timeout acotado."""
        item = None
        try:
            item = self._cola.get(timeout=float(timeout))
        except queue.Empty:
            item = None
        return item

    def marcar_tarea_completada(self):
        """Notifica a la cola interna que el elemento extraido termino."""
        self._cola.task_done()

    def establecer_en_proceso(self, cantidad):
        """Actualiza el indicador de trabajos actualmente en ejecucion."""
        with self._lock_admision:
            self._en_proceso = int(cantidad)

    def establecer_estado_trabajador(self, estado):
        """Actualiza el estado del trabajador (ACTIVO, DRENANDO, DETENIDO)."""
        with self._lock_admision:
            self._estado_trabajador = str(estado)

    def consultar_cantidad_pendiente(self):
        """Devuelve la cantidad de solicitudes en espera en la cola FIFO."""
        return int(self._cola.qsize())

    def esta_admision_abierta(self):
        """Indica si la cola acepta nuevas solicitudes de escritura."""
        with self._lock_admision:
            abierta = self._admision_abierta
        return abierta

    def obtener_estado_cola(self):
        """Devuelve el resumen JSON para GET /api/cola/estado."""
        with self._lock_admision:
            estado = {
                "pendientes": int(self._cola.qsize()),
                "en_proceso": int(self._en_proceso),
                "estado_trabajador": self._estado_trabajador,
                "admision_abierta": bool(self._admision_abierta),
            }
        return estado

    def cerrar_admision(self):
        """Cierra la admision bajo el mismo Lock evitando solicitudes huerfanas."""
        with self._lock_admision:
            self._admision_abierta = False


# ============================================================================
# SECCION 4: GESTOR DE SINCRONIZACION Y TRABAJADOR DE ESCRITURA ATOMICO
# ============================================================================

class GestorSincronizacion:
    """Propietario unico del contador global revision_datos en memoria."""

    def __init__(self, revision_inicial=0):
        self._lock = threading.Lock()
        self._revision_datos = int(revision_inicial)

    def obtener_revision(self):
        """Devuelve el valor entero confirmado actual de revision_datos."""
        with self._lock:
            rev = self._revision_datos
        return rev

    def preparar_siguiente_revision(self):
        """Calcula revision_actual + 1 sin modificar todavia la cache en memoria."""
        with self._lock:
            candidata = self._revision_datos + 1
        return candidata

    def confirmar_revision(self, nueva_revision):
        """Actualiza la cache en memoria unicamente tras COMMIT exitoso en SQLite."""
        with self._lock:
            self._revision_datos = int(nueva_revision)
            confirmada = self._revision_datos
        return confirmada

    def obtener_estado_sincronizacion(self):
        """Construye la respuesta JSON para GET /api/sincronizacion/estado."""
        rev = self.obtener_revision()
        return {
            "revision_datos": rev,
            "timestamp": obtener_timestamp_iso(),
        }


class TrabajadorEscritura:
    """Unico consumidor de ColaEscriturasFIFO con transacciones SQLite atomicas."""

    def __init__(self, repositorio, cola_fifo, gestor_solicitudes, gestor_sincronizacion):
        self._repositorio = repositorio
        self._cola = cola_fifo
        self._gestor_solicitudes = gestor_solicitudes
        self._gestor_sinc = gestor_sincronizacion
        self._evento_fin = threading.Event()
        self._hilo = None

    def iniciar_hilo(self):
        """Arranca el hilo dedicado de escritura secuencial."""
        if self._hilo is None:
            self._hilo = threading.Thread(
                target=self.ejecutar,
                name="TrabajadorEscrituraPERA",
                daemon=False,
            )
            self._hilo.start()

    def ejecutar(self):
        """Consume secuencialmente ColaEscriturasFIFO hasta drenar tras cierre."""
        self._cola.establecer_estado_trabajador("ACTIVO")
        continuar = True
        while continuar:
            solicitud = self._cola.obtener_siguiente(0.1)
            if solicitud is not None:
                self._cola.establecer_en_proceso(1)
                try:
                    self.procesar_solicitud(solicitud)
                finally:
                    self._cola.establecer_en_proceso(0)
                    self._cola.marcar_tarea_completada()
            else:
                if self._evento_fin.is_set() and self._cola.consultar_cantidad_pendiente() == 0:
                    continuar = False
        self._cola.establecer_estado_trabajador("DETENIDO")

    def procesar_solicitud(self, solicitud):
        """Marca PROCESANDO, ejecuta transaccion y registra resultado definitivo."""
        id_solicitud = str(solicitud["id_solicitud"])
        self._gestor_solicitudes.actualizar_estado(id_solicitud, "PROCESANDO", {})

        confirmada, codigo_resultado, detalle = self.ejecutar_transaccion(solicitud)

        estado_final = "COMPLETADA"
        if codigo_resultado == "DUPLICADO":
            estado_final = "DUPLICADA"
        elif not confirmada and codigo_resultado in (
            "ERROR",
            "CONFLICTO_IDENTIDAD",
            "CONFLICTO_CONCURRENTE",
            "CONFLICTO_ELIMINACION_CONCURRENTE",
        ):
            estado_final = "ERROR"

        resultado_final = {
            "resultado": codigo_resultado,
            "revision_datos": self._gestor_sinc.obtener_revision(),
            "detalle": detalle,
        }
        self._gestor_solicitudes.actualizar_estado(id_solicitud, estado_final, resultado_final)
        return resultado_final

    def ejecutar_transaccion(self, solicitud):
        """Ejecuta escritura individual o lote + revision_datos en un unico COMMIT."""
        operacion = str(solicitud["operacion"])
        entidad = str(solicitud["entidad"])
        payload = solicitud.get("payload", {})

        confirmada = False
        codigo_resultado = "ERROR"
        detalle = {}

        conexion = self._repositorio.obtener_conexion()
        try:
            conexion.execute("BEGIN IMMEDIATE;")
            rev_candidata = self._gestor_sinc.preparar_siguiente_revision()
            hubo_cambios = False

            if operacion == "POST":
                datos = payload.get("datos", {})
                codigo_resultado, detalle = self._repositorio.insertar_registro(
                    entidad, datos, conexion, rev_candidata
                )
                hubo_cambios = codigo_resultado == "REGISTRO_EXITOSO"
                confirmada = hubo_cambios

            elif operacion == "PUT":
                identificador = payload.get("id")
                datos = payload.get("datos", {})
                codigo_resultado, detalle = self._repositorio.actualizar_registro(
                    entidad, identificador, datos, conexion, rev_candidata
                )
                hubo_cambios = codigo_resultado == "MODIFICACION_EXITOSA"
                confirmada = hubo_cambios

            elif operacion == "DELETE":
                if entidad == "tramo_peajes":
                    identificador = {
                        "id_tramo": payload.get("id_tramo"),
                        "id_peaje": payload.get("id_peaje"),
                    }
                else:
                    identificador = payload.get("id")
                codigo_resultado, detalle = self._repositorio.eliminar_registro(
                    entidad, identificador, conexion, rev_candidata
                )
                hubo_cambios = codigo_resultado == "ELIMINACION_EXITOSA"
                confirmada = hubo_cambios

            elif operacion == "POST_LOTE":
                rev_base = payload.get("revision_base")
                lote_ok, lote_cambio, resumen_lote = self._repositorio.procesar_lote_datos(
                    payload, rev_base, conexion, rev_candidata
                )
                detalle = {
                    "insertados": resumen_lote["insertados"],
                    "actualizados": resumen_lote["actualizados"],
                    "identicos": resumen_lote["identicos"],
                    "conflictos": resumen_lote["conflictos"],
                    "errores": resumen_lote["errores"],
                }
                if lote_ok:
                    confirmada = True
                    hubo_cambios = lote_cambio
                    if resumen_lote["insertados"] > 0 and resumen_lote["insertados"] >= resumen_lote["actualizados"]:
                        codigo_resultado = "REGISTRO_EXITOSO"
                    else:
                        codigo_resultado = "MODIFICACION_EXITOSA"
                else:
                    confirmada = False
                    hubo_cambios = False
                    if resumen_lote["codigo_conflicto"]:
                        codigo_resultado = resumen_lote["codigo_conflicto"]
                    else:
                        codigo_resultado = "ERROR"
            else:
                codigo_resultado = "ERROR"
                detalle = {"mensaje": "Operacion desconocida: " + operacion}

            if confirmada:
                if hubo_cambios:
                    self._repositorio.actualizar_metadato_revision(rev_candidata, conexion)
                    conexion.execute("COMMIT;")
                    self._gestor_sinc.confirmar_revision(rev_candidata)
                else:
                    conexion.execute("COMMIT;")
            else:
                conexion.execute("ROLLBACK;")
        except Exception as exc:
            try:
                conexion.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            confirmada = False
            codigo_resultado = "ERROR"
            detalle = {"mensaje": str(exc)}
        finally:
            self._repositorio.cerrar_conexion_individual(conexion)

        return (confirmada, codigo_resultado, detalle)

    def finalizar_trabajador(self):
        """Senaliza cierre ordenado y espera a que la cola FIFO se drene."""
        self._cola.establecer_estado_trabajador("DRENANDO")
        self._evento_fin.set()
        if self._hilo is not None and self._hilo.is_alive():
            if threading.current_thread() is not self._hilo:
                self._hilo.join(timeout=10.0)


# ============================================================================
# SECCION 5: GESTOR DE CICLO DE VIDA DEL BACKEND (GRACIA, HEARTBEAT, SHUTDOWN)
# ============================================================================

class GestorCicloVidaBackend:
    """Supervisa clientes, ventana de gracia inicial y apagado controlado en 8 pasos."""

    def __init__(
        self,
        repositorio,
        cola_fifo,
        trabajador,
        gestor_solicitudes,
        ventana_gracia_seg=VENTANA_GRACIA_DEFECTO_SEG,
        timeout_heartbeat_seg=TIMEOUT_HEARTBEAT_DEFECTO_SEG,
        callback_detener_http=None,
        intervalo_supervision_seg=INTERVALO_SUPERVISION_SEG,
    ):
        self._lock = threading.Lock()
        self._repositorio = repositorio
        self._cola = cola_fifo
        self._trabajador = trabajador
        self._gestor_solicitudes = gestor_solicitudes
        self._ventana_gracia_seg = float(ventana_gracia_seg)
        self._timeout_heartbeat_seg = float(timeout_heartbeat_seg)
        self._callback_detener_http = callback_detener_http
        self._intervalo_supervision_seg = float(intervalo_supervision_seg)

        self._inicio_mono = time.monotonic()
        self._estado_servicio = "INICIANDO_GRACIA"
        self._algun_cliente_registrado = False
        self._state_cpp = "INACTIVO"
        self._state_py = "INACTIVO"
        self._ultimo_hb_cpp = None
        self._ultimo_hb_py = None
        self._consultas_activas = 0
        self._apagado_iniciado = False
        self._evento_detener_supervisor = threading.Event()
        self._hilo_supervisor = None

    def establecer_callback_detener_http(self, callback):
        """Registra la funcion que detendra el servidor HTTP durante el apagado."""
        with self._lock:
            self._callback_detener_http = callback

    def iniciar_supervisor(self):
        """Inicia el hilo periodico de supervision de timeouts, purga y cierre."""
        if self._hilo_supervisor is None:
            self._hilo_supervisor = threading.Thread(
                target=self._bucle_supervisor,
                name="SupervisorCicloVidaPERA",
                daemon=True,
            )
            self._hilo_supervisor.start()

    def _bucle_supervisor(self):
        """Ejecuta comprobaciones periodicas hasta iniciar apagado controlado."""
        continuar = True
        while continuar:
            detenido = self._evento_detener_supervisor.wait(self._intervalo_supervision_seg)
            if detenido:
                continuar = False
            else:
                self._gestor_solicitudes.purgar_solicitudes_vencidas()
                self.verificar_timeouts()
                if self.evaluar_cierre_backend():
                    self.iniciar_apagado_controlado()
                    continuar = False

    def obtener_salud(self):
        """Devuelve el estado de salud para GET /health."""
        with self._lock:
            salud = {
                "estado": self._estado_servicio,
                "state_cpp": self._state_cpp,
                "state_py": self._state_py,
            }
        return salud

    def esta_apagandose(self):
        """Indica si el backend ya transito a SHUTTING_DOWN."""
        with self._lock:
            apagando = self._estado_servicio == "SHUTTING_DOWN"
        return apagando

    def registrar_inicio_consulta_get(self):
        """Incrementa contador de consultas GET activas si no esta en SHUTTING_DOWN."""
        aceptada = False
        with self._lock:
            if self._estado_servicio != "SHUTTING_DOWN":
                self._consultas_activas = self._consultas_activas + 1
                aceptada = True
        return aceptada

    def registrar_fin_consulta_get(self):
        """Decrementa contador de consultas GET activas al concluir la respuesta."""
        with self._lock:
            if self._consultas_activas > 0:
                self._consultas_activas = self._consultas_activas - 1

    def registrar_aplicativo(self, tipo):
        """Marca cpp o py como ACTIVO y finaliza INICIANDO_GRACIA."""
        ahora = time.monotonic()
        resultado = {"ok": False, "codigo_http": 400, "datos": {}}
        if tipo not in ENUM_APLICATIVOS:
            resultado["datos"] = {
                "estado": "ERROR",
                "codigo": "APLICATIVO_INVALIDO",
                "mensaje": "aplicativo debe ser 'cpp' o 'py'",
            }
        else:
            with self._lock:
                if self._estado_servicio == "SHUTTING_DOWN":
                    resultado["codigo_http"] = 503
                    resultado["datos"] = {
                        "estado": "ERROR",
                        "codigo": "SHUTTING_DOWN",
                        "mensaje": "Backend en proceso de apagado controlado",
                    }
                else:
                    if tipo == "cpp":
                        self._state_cpp = "ACTIVO"
                        self._ultimo_hb_cpp = ahora
                    else:
                        self._state_py = "ACTIVO"
                        self._ultimo_hb_py = ahora
                    self._algun_cliente_registrado = True
                    self._estado_servicio = "OK"
                    resultado["ok"] = True
                    resultado["codigo_http"] = 200
                    resultado["datos"] = {
                        "estado": "OK",
                        "aplicativo": tipo,
                        "estado_aplicativo": "ACTIVO",
                    }
        return resultado

    def actualizar_estado_aplicativo(self, tipo, estado):
        """Actualiza el estado explicito del cliente y evalua cierre autonomo."""
        ahora = time.monotonic()
        resultado = {"ok": False, "codigo_http": 400, "datos": {}, "debe_apagar": False}
        if tipo not in ENUM_APLICATIVOS or estado not in ENUM_ESTADOS_APP:
            resultado["datos"] = {
                "estado": "ERROR",
                "codigo": "SOLICITUD_INVALIDA",
                "mensaje": "Parametros aplicativo o estado invalidos",
            }
        else:
            with self._lock:
                if self._estado_servicio == "SHUTTING_DOWN" and estado == "ACTIVO":
                    resultado["ok"] = False
                    resultado["codigo_http"] = 503
                    resultado["datos"] = {
                        "estado": "ERROR",
                        "codigo": "SHUTTING_DOWN",
                        "mensaje": "Backend en proceso de apagado controlado",
                    }
                else:
                    if tipo == "cpp":
                        self._state_cpp = estado
                        if estado == "ACTIVO":
                            self._ultimo_hb_cpp = ahora
                            self._algun_cliente_registrado = True
                            if self._estado_servicio == "INICIANDO_GRACIA":
                                self._estado_servicio = "OK"
                    else:
                        self._state_py = estado
                        if estado == "ACTIVO":
                            self._ultimo_hb_py = ahora
                            self._algun_cliente_registrado = True
                            if self._estado_servicio == "INICIANDO_GRACIA":
                                self._estado_servicio = "OK"
                    resultado["ok"] = True
                    resultado["codigo_http"] = 200
                    resultado["datos"] = {
                        "estado": "OK",
                        "aplicativo": tipo,
                        "estado_aplicativo": estado,
                    }
            if resultado["ok"]:
                resultado["debe_apagar"] = self.evaluar_cierre_backend()
        return resultado

    def registrar_heartbeat(self, tipo):
        """Renueva la marca de actividad del aplicativo indicado."""
        ahora = time.monotonic()
        resultado = {"ok": False, "codigo_http": 400, "datos": {}}
        if tipo not in ENUM_APLICATIVOS:
            resultado["datos"] = {
                "estado": "ERROR",
                "codigo": "APLICATIVO_INVALIDO",
                "mensaje": "aplicativo debe ser 'cpp' o 'py'",
            }
        else:
            with self._lock:
                if self._estado_servicio == "SHUTTING_DOWN":
                    resultado["codigo_http"] = 503
                    resultado["datos"] = {
                        "estado": "ERROR",
                        "codigo": "SHUTTING_DOWN",
                        "mensaje": "Backend en proceso de apagado controlado",
                    }
                else:
                    if tipo == "cpp":
                        self._state_cpp = "ACTIVO"
                        self._ultimo_hb_cpp = ahora
                    else:
                        self._state_py = "ACTIVO"
                        self._ultimo_hb_py = ahora
                    self._algun_cliente_registrado = True
                    self._estado_servicio = "OK"
                    resultado["ok"] = True
                    resultado["codigo_http"] = 200
                    resultado["datos"] = {
                        "estado": "OK",
                        "aplicativo": tipo,
                        "timestamp": obtener_timestamp_iso(),
                    }
        return resultado

    def verificar_timeouts(self):
        """Marca como INACTIVO cualquier cliente cuyo heartbeat haya expirado."""
        ahora = time.monotonic()
        expirados = []
        with self._lock:
            if self._state_cpp == "ACTIVO" and self._ultimo_hb_cpp is not None:
                if (ahora - self._ultimo_hb_cpp) > self._timeout_heartbeat_seg:
                    self._state_cpp = "INACTIVO"
                    expirados.append("cpp")
            if self._state_py == "ACTIVO" and self._ultimo_hb_py is not None:
                if (ahora - self._ultimo_hb_py) > self._timeout_heartbeat_seg:
                    self._state_py = "INACTIVO"
                    expirados.append("py")
        return expirados

    def evaluar_cierre_backend(self):
        """Determina si corresponde iniciar SHUTTING_DOWN respetando la ventana de gracia."""
        ahora = time.monotonic()
        corresponde = False
        with self._lock:
            if self._estado_servicio != "SHUTTING_DOWN":
                en_gracia = (
                    (not self._algun_cliente_registrado)
                    and ((ahora - self._inicio_mono) < self._ventana_gracia_seg)
                )
                if not en_gracia:
                    if self._estado_servicio == "INICIANDO_GRACIA":
                        self._estado_servicio = "OK"
                    if self._state_cpp == "INACTIVO" and self._state_py == "INACTIVO":
                        corresponde = True
        return corresponde

    def iniciar_apagado_controlado(self):
        """Ejecuta los 8 pasos de SHUTTING_DOWN drenando la cola y liberando recursos."""
        ejecutar_pasos = False
        callback_http = None
        with self._lock:
            if not self._apagado_iniciado:
                self._apagado_iniciado = True
                self._estado_servicio = "SHUTTING_DOWN"
                callback_http = self._callback_detener_http
                ejecutar_pasos = True

        if ejecutar_pasos:
            # Paso 1 y 2: SHUTTING_DOWN activo y cierre atomico de admision FIFO
            self._cola.cerrar_admision()
            self._evento_detener_supervisor.set()

            # Paso 3: Drenar solicitudes ya admitidas en la cola FIFO
            self._trabajador.finalizar_trabajador()

            # Paso 4: Esperar finalizacion de consultas GET activas (con limite acotado)
            espera_inicio = time.monotonic()
            esperando = True
            while esperando:
                with self._lock:
                    activas = self._consultas_activas
                if activas == 0 or (time.monotonic() - espera_inicio) >= 5.0:
                    esperando = False
                else:
                    time.sleep(0.05)

            # Paso 5 y 6: Cerrar conexiones SQLite administradas
            self._repositorio.cerrar_conexiones()

            # Paso 7 y 8: Detener servidor HTTP sin bloquear el propio hilo de peticion
            if callback_http is not None:
                hilo_stop = threading.Thread(
                    target=callback_http,
                    name="DetenerHttpPERA",
                    daemon=True,
                )
                hilo_stop.start()


# ============================================================================
# SECCION 6: SERVIDOR HTTP LOCAL (ServidorApiPERA — 127.0.0.1, 12 ENDPOINTS)
# ============================================================================

class _ServidorHttpInstanciaUnica(http.server.ThreadingHTTPServer):
    """ThreadingHTTPServer con enlace exclusivo en 127.0.0.1 (instancia unica)."""

    allow_reuse_address = False
    daemon_threads = True


class ServidorApiPERA:
    """Orquesta el servidor HTTP local en 127.0.0.1 y los 12 endpoints del contrato."""

    def __init__(
        self,
        host=HOST_LOCAL,
        puerto=PUERTO_LOCAL_DEFECTO,
        ventana_gracia_seg=VENTANA_GRACIA_DEFECTO_SEG,
        timeout_heartbeat_seg=TIMEOUT_HEARTBEAT_DEFECTO_SEG,
        max_lote_bytes=MAX_LOTE_BYTES_DEFECTO,
        ruta_bd_personalizada=None,
        ruta_semilla_personalizada=None,
        intervalo_supervision_seg=INTERVALO_SUPERVISION_SEG,
    ):
        self.host = str(host)
        self.puerto = int(puerto)
        self.max_lote_bytes = int(max_lote_bytes)
        self.ventana_gracia_seg = float(ventana_gracia_seg)
        self.timeout_heartbeat_seg = float(timeout_heartbeat_seg)
        self.intervalo_supervision_seg = float(intervalo_supervision_seg)
        self._ruta_bd_personalizada = ruta_bd_personalizada
        self._ruta_semilla_personalizada = ruta_semilla_personalizada

        self.httpd = None
        self.repositorio = None
        self.gestor_solicitudes = None
        self.cola_fifo = None
        self.gestor_sinc = None
        self.trabajador = None
        self.ciclo_vida = None
        self.ultimo_resumen_inicializacion = None

    def validar_entidad(self, entidad, solo_escritura=False):
        """Comprueba que entidad pertenezca a la lista blanca cerrada del contrato."""
        valida = False
        if solo_escritura:
            valida = entidad in LISTA_BLANCA_ENTIDADES_ESCRITURA
        else:
            valida = entidad in LISTA_BLANCA_ENTIDADES_LECTURA
        return valida

    def validar_filtros(self, entidad, filtros, limite, desplazamiento):
        """Valida lista blanca de filtros y paginacion (limite y desplazamiento)."""
        valido = False
        filtros_limpios = {}
        limite_int = LIMITE_PAGINACION_DEFECTO
        offset_int = 0

        if self.validar_entidad(entidad, False):
            ok_lim, lim_val = convertir_entero_estricto(limite)
            ok_off, off_val = convertir_entero_estricto(desplazamiento)
            if ok_lim and ok_off and lim_val >= 1 and lim_val <= LIMITE_PAGINACION_MAX and off_val >= 0:
                limite_int = lim_val
                offset_int = off_val
                permitidos = LISTA_BLANCA_FILTROS[entidad]
                todos_ok = True
                for campo, valor in filtros.items():
                    if campo in permitidos:
                        filtros_limpios[campo] = valor
                    else:
                        todos_ok = False
                if todos_ok:
                    valido = True
        return (valido, filtros_limpios, limite_int, offset_int)

    def _descartar_cuerpo_excedente(self, handler, longitud):
        """Descarta bytes excedentes con read1() y timeout dinamico dentro del presupuesto."""
        drenado_completo = False
        restante = int(longitud)
        if restante <= 0:
            drenado_completo = True
        else:
            inicio = time.monotonic()
            timeout_previo = None
            timeout_capturado = False
            socket_protegido = False

            if hasattr(handler, "connection") and handler.connection is not None:
                try:
                    timeout_previo = handler.connection.gettimeout()
                    timeout_capturado = True
                    handler.connection.settimeout(TIMEOUT_LECTURA_DESCARTE_SEG)
                    socket_protegido = True
                except OSError:
                    socket_protegido = False

            if socket_protegido:
                try:
                    continuar = True
                    while continuar:
                        tiempo_restante = PRESUPUESTO_DRENADO_413_SEG - (
                            time.monotonic() - inicio
                        )
                        if tiempo_restante <= 0.0:
                            continuar = False
                        else:
                            timeout_iter = TIMEOUT_LECTURA_DESCARTE_SEG
                            if tiempo_restante < timeout_iter:
                                timeout_iter = tiempo_restante
                            tam_bloque = CHUNK_DESCARTE_BYTES
                            if restante < tam_bloque:
                                tam_bloque = restante
                            try:
                                handler.connection.settimeout(timeout_iter)
                                chunk = handler.rfile.read1(tam_bloque)
                            except (socket.timeout, OSError):
                                chunk = b""
                                continuar = False
                            if not chunk:
                                continuar = False
                            else:
                                restante = restante - len(chunk)
                                if restante <= 0:
                                    drenado_completo = True
                                    continuar = False
                finally:
                    if timeout_capturado:
                        try:
                            handler.connection.settimeout(timeout_previo)
                        except OSError:
                            pass
        return drenado_completo

    def leer_cuerpo_json(self, handler, verificar_limite_lote=False):
        """Lee Content-Length, verifica limite 413 con descarte O(1) y parsea JSON UTF-8."""
        codigo_http = 200
        datos = None
        mensaje_err = ""

        header_len = handler.headers.get("Content-Length", "0")
        ok_len, longitud = convertir_entero_estricto(header_len)
        if not ok_len or longitud < 0:
            codigo_http = 400
            mensaje_err = "Content-Length invalido"
        elif verificar_limite_lote and longitud > self.max_lote_bytes:
            handler.close_connection = True
            drenado_ok = self._descartar_cuerpo_excedente(handler, longitud)
            handler._requiere_shutdown_wr = not drenado_ok
            codigo_http = 413
            mensaje_err = "Payload excede el limite maximo permitido"
        else:
            try:
                crudo = b"{}"
                if longitud > 0:
                    crudo = handler.rfile.read(longitud)
                texto = crudo.decode("utf-8")
                parseado = json.loads(texto)
                if isinstance(parseado, dict):
                    datos = parseado
                else:
                    codigo_http = 400
                    mensaje_err = "El cuerpo JSON debe ser un objeto"
            except (UnicodeDecodeError, ValueError, OSError) as exc:
                codigo_http = 400
                mensaje_err = "JSON invalido: " + str(exc)
        return (codigo_http, datos, mensaje_err)

    def enviar_respuesta_json(self, handler, codigo_http, datos):
        """Serializa datos a JSON UTF-8 con Content-Type contractual y los envia seguro."""
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        try:
            handler.send_response(int(codigo_http))
            handler.send_header("Content-Type", "application/json; charset=utf-8")
            handler.send_header("Content-Length", str(len(cuerpo)))
            handler.send_header("Connection", "close")
            handler.end_headers()
            handler.wfile.write(cuerpo)
            handler.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        if getattr(handler, "_requiere_shutdown_wr", False):
            if hasattr(handler, "connection") and handler.connection is not None:
                try:
                    handler.connection.shutdown(socket.SHUT_WR)
                except OSError:
                    pass

    def _error_json(self, codigo_error, mensaje):
        """Construye el formato uniforme de error JSON del contrato API."""
        return {
            "estado": "ERROR",
            "codigo": str(codigo_error),
            "mensaje": str(mensaje),
        }

    def do_GET(self, handler):
        """Enruta GET: /health, /api/sincronizacion/estado, /api/datos, /api/solicitudes/{id}, /api/cola/estado."""
        parsed = urllib.parse.urlparse(handler.path)
        ruta = parsed.path
        qs = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)

        if ruta == "/health":
            salud = self.ciclo_vida.obtener_salud()
            codigo = 200
            if salud["estado"] == "SHUTTING_DOWN":
                codigo = 503
            self.enviar_respuesta_json(handler, codigo, salud)

        elif ruta == "/api/sincronizacion/estado":
            estado_sinc = self.gestor_sinc.obtener_estado_sincronizacion()
            self.enviar_respuesta_json(handler, 200, estado_sinc)

        elif ruta == "/api/cola/estado":
            estado_cola = self.cola_fifo.obtener_estado_cola()
            self.enviar_respuesta_json(handler, 200, estado_cola)

        elif ruta.startswith("/api/solicitudes/"):
            id_sol = urllib.parse.unquote(ruta[len("/api/solicitudes/"):])
            reg_sol = self.gestor_solicitudes.consultar_solicitud(id_sol)
            if reg_sol is None:
                self.enviar_respuesta_json(
                    handler,
                    404,
                    self._error_json("NO_ENCONTRADO", "Solicitud no encontrada o expirada"),
                )
            else:
                self.enviar_respuesta_json(handler, 200, reg_sol)

        elif ruta == "/api/datos":
            if not self.ciclo_vida.registrar_inicio_consulta_get():
                self.enviar_respuesta_json(
                    handler,
                    503,
                    self._error_json("SHUTTING_DOWN", "Backend en proceso de apagado controlado"),
                )
            else:
                try:
                    entidad = qs.get("entidad", [""])[0]
                    if not self.validar_entidad(entidad, False):
                        self.enviar_respuesta_json(
                            handler,
                            400,
                            self._error_json("ENTIDAD_INVALIDA", "Entidad no permitida: " + entidad),
                        )
                    else:
                        limite_raw = qs.get("limite", [str(LIMITE_PAGINACION_DEFECTO)])[0]
                        offset_raw = qs.get("desplazamiento", ["0"])[0]
                        filtros_raw = {}
                        for k, valores in qs.items():
                            if k not in ("entidad", "limite", "desplazamiento"):
                                filtros_raw[k] = valores[0]
                        valido, filtros_limpios, lim_int, off_int = self.validar_filtros(
                            entidad, filtros_raw, limite_raw, offset_raw
                        )
                        if not valido:
                            self.enviar_respuesta_json(
                                handler,
                                400,
                                self._error_json(
                                    "FILTRO_O_PAGINACION_INVALIDA",
                                    "Filtro fuera de lista blanca o paginacion invalida",
                                ),
                            )
                        else:
                            total, registros = self.repositorio.consultar_registros_y_total(
                                entidad, filtros_limpios, lim_int, off_int
                            )
                            self.enviar_respuesta_json(
                                handler,
                                200,
                                {
                                    "entidad": entidad,
                                    "total": total,
                                    "limite": lim_int,
                                    "desplazamiento": off_int,
                                    "registros": registros,
                                },
                            )
                finally:
                    self.ciclo_vida.registrar_fin_consulta_get()
        else:
            self.enviar_respuesta_json(
                handler,
                404,
                self._error_json("RUTA_NO_ENCONTRADA", "Endpoint no encontrado: " + ruta),
            )

    def do_POST(self, handler):
        """Enruta POST: aplicativos (iniciar/estado/heartbeat), /api/datos y /api/datos/lote."""
        parsed = urllib.parse.urlparse(handler.path)
        ruta = parsed.path

        if ruta == "/api/aplicativos/iniciar":
            cod_json, datos, msg = self.leer_cuerpo_json(handler, False)
            if cod_json != 200:
                self.enviar_respuesta_json(handler, cod_json, self._error_json("SOLICITUD_INVALIDA", msg))
            else:
                res = self.ciclo_vida.registrar_aplicativo(datos.get("aplicativo", ""))
                self.enviar_respuesta_json(handler, res["codigo_http"], res["datos"])

        elif ruta == "/api/aplicativos/estado":
            cod_json, datos, msg = self.leer_cuerpo_json(handler, False)
            if cod_json != 200:
                self.enviar_respuesta_json(handler, cod_json, self._error_json("SOLICITUD_INVALIDA", msg))
            else:
                res = self.ciclo_vida.actualizar_estado_aplicativo(
                    datos.get("aplicativo", ""),
                    datos.get("estado", ""),
                )
                self.enviar_respuesta_json(handler, res["codigo_http"], res["datos"])
                if res["debe_apagar"]:
                    hilo_cierre = threading.Thread(
                        target=self.ciclo_vida.iniciar_apagado_controlado,
                        name="ApagadoAutonomoPERA",
                        daemon=True,
                    )
                    hilo_cierre.start()

        elif ruta == "/api/aplicativos/heartbeat":
            cod_json, datos, msg = self.leer_cuerpo_json(handler, False)
            if cod_json != 200:
                self.enviar_respuesta_json(handler, cod_json, self._error_json("SOLICITUD_INVALIDA", msg))
            else:
                res = self.ciclo_vida.registrar_heartbeat(datos.get("aplicativo", ""))
                self.enviar_respuesta_json(handler, res["codigo_http"], res["datos"])

        elif ruta == "/api/datos":
            cod_json, datos, msg = self.leer_cuerpo_json(handler, False)
            if cod_json != 200:
                self.enviar_respuesta_json(handler, cod_json, self._error_json("SOLICITUD_INVALIDA", msg))
            else:
                entidad = str(datos.get("entidad", ""))
                cuerpo_reg = datos.get("datos")
                if not self.validar_entidad(entidad, True) or not isinstance(cuerpo_reg, dict):
                    self.enviar_respuesta_json(
                        handler,
                        400,
                        self._error_json("SOLICITUD_INVALIDA", "Entidad o campo 'datos' invalido"),
                    )
                else:
                    solicitud = {
                        "operacion": "POST",
                        "entidad": entidad,
                        "payload": datos,
                        "revision_datos": self.gestor_sinc.obtener_revision(),
                    }
                    admitida, id_sol = self.cola_fifo.admitir_solicitud(
                        solicitud, self.gestor_solicitudes
                    )
                    if admitida:
                        self.enviar_respuesta_json(
                            handler,
                            202,
                            {
                                "id_solicitud": id_sol,
                                "estado": "PENDIENTE",
                                "operacion": "POST",
                            },
                        )
                    else:
                        self.enviar_respuesta_json(
                            handler,
                            503,
                            self._error_json("SHUTTING_DOWN", "Admision FIFO cerrada por apagado"),
                        )

        elif ruta == "/api/datos/lote":
            cod_json, datos, msg = self.leer_cuerpo_json(handler, True)
            if cod_json != 200:
                cod_err = "SOLICITUD_INVALIDA"
                if cod_json == 413:
                    cod_err = "PAYLOAD_TOO_LARGE"
                self.enviar_respuesta_json(handler, cod_json, self._error_json(cod_err, msg))
            else:
                colecciones = datos.get("colecciones")
                rev_base = datos.get("revision_base")
                rev_ok = True
                if rev_base is not None:
                    ok_rb, _ = convertir_entero_estricto(rev_base)
                    rev_ok = ok_rb
                cols_validas = isinstance(colecciones, dict)
                if cols_validas:
                    for col_name in colecciones.keys():
                        if col_name not in ORDEN_TOPOLOGICO_LOTE:
                            cols_validas = False
                if not cols_validas or not rev_ok:
                    self.enviar_respuesta_json(
                        handler,
                        400,
                        self._error_json(
                            "LOTE_INVALIDO",
                            "Estructura 'colecciones' o 'revision_base' invalida",
                        ),
                    )
                else:
                    solicitud = {
                        "operacion": "POST_LOTE",
                        "entidad": "lote",
                        "payload": datos,
                        "revision_datos": self.gestor_sinc.obtener_revision(),
                    }
                    admitida, id_sol = self.cola_fifo.admitir_solicitud(
                        solicitud, self.gestor_solicitudes
                    )
                    if admitida:
                        self.enviar_respuesta_json(
                            handler,
                            202,
                            {
                                "id_solicitud": id_sol,
                                "estado": "PENDIENTE",
                                "operacion": "POST_LOTE",
                            },
                        )
                    else:
                        self.enviar_respuesta_json(
                            handler,
                            503,
                            self._error_json("SHUTTING_DOWN", "Admision FIFO cerrada por apagado"),
                        )
        else:
            self.enviar_respuesta_json(
                handler,
                404,
                self._error_json("RUTA_NO_ENCONTRADA", "Endpoint no encontrado: " + ruta),
            )

    def do_PUT(self, handler):
        """Enruta PUT /api/datos hacia admision atomica FIFO."""
        parsed = urllib.parse.urlparse(handler.path)
        if parsed.path != "/api/datos":
            self.enviar_respuesta_json(
                handler,
                404,
                self._error_json("RUTA_NO_ENCONTRADA", "Endpoint no encontrado: " + parsed.path),
            )
        else:
            cod_json, datos, msg = self.leer_cuerpo_json(handler, False)
            if cod_json != 200:
                self.enviar_respuesta_json(handler, cod_json, self._error_json("SOLICITUD_INVALIDA", msg))
            else:
                entidad = str(datos.get("entidad", ""))
                cuerpo_reg = datos.get("datos")
                identificador = datos.get("id")
                ok_id, rid = convertir_entero_estricto(identificador)
                if (
                    not self.validar_entidad(entidad, True)
                    or entidad == "tramo_peajes"
                    or not ok_id
                    or rid <= 0
                    or not isinstance(cuerpo_reg, dict)
                ):
                    self.enviar_respuesta_json(
                        handler,
                        400,
                        self._error_json("SOLICITUD_INVALIDA", "Entidad, id o datos invalidos para PUT"),
                    )
                else:
                    solicitud = {
                        "operacion": "PUT",
                        "entidad": entidad,
                        "payload": datos,
                        "revision_datos": self.gestor_sinc.obtener_revision(),
                    }
                    admitida, id_sol = self.cola_fifo.admitir_solicitud(
                        solicitud, self.gestor_solicitudes
                    )
                    if admitida:
                        self.enviar_respuesta_json(
                            handler,
                            202,
                            {
                                "id_solicitud": id_sol,
                                "estado": "PENDIENTE",
                                "operacion": "PUT",
                            },
                        )
                    else:
                        self.enviar_respuesta_json(
                            handler,
                            503,
                            self._error_json("SHUTTING_DOWN", "Admision FIFO cerrada por apagado"),
                        )

    def do_DELETE(self, handler):
        """Enruta DELETE /api/datos hacia admision atomica FIFO."""
        parsed = urllib.parse.urlparse(handler.path)
        if parsed.path != "/api/datos":
            self.enviar_respuesta_json(
                handler,
                404,
                self._error_json("RUTA_NO_ENCONTRADA", "Endpoint no encontrado: " + parsed.path),
            )
        else:
            qs = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
            entidad = qs.get("entidad", [""])[0]
            payload = {}
            cuerpo_error = 200
            cuerpo_msg = ""

            if not entidad:
                cuerpo_error, datos, cuerpo_msg = self.leer_cuerpo_json(handler, False)
                if cuerpo_error == 200 and isinstance(datos, dict):
                    entidad = str(datos.get("entidad", ""))
                    payload = datos
            elif entidad == "tramo_peajes":
                payload = {
                    "id_tramo": qs.get("id_tramo", [""])[0],
                    "id_peaje": qs.get("id_peaje", [""])[0],
                }
            else:
                payload = {"id": qs.get("id", [""])[0]}

            if cuerpo_error != 200:
                self.enviar_respuesta_json(
                    handler, cuerpo_error, self._error_json("SOLICITUD_INVALIDA", cuerpo_msg)
                )
            elif not self.validar_entidad(entidad, True):
                self.enviar_respuesta_json(
                    handler,
                    400,
                    self._error_json("ENTIDAD_INVALIDA", "Entidad no permitida para DELETE"),
                )
            else:
                clave_valida = False
                if entidad == "tramo_peajes":
                    ok_t, id_t = convertir_entero_estricto(payload.get("id_tramo"))
                    ok_p, id_p = convertir_entero_estricto(payload.get("id_peaje"))
                    clave_valida = ok_t and ok_p and id_t > 0 and id_p > 0
                else:
                    ok_id, rid = convertir_entero_estricto(payload.get("id"))
                    clave_valida = ok_id and rid > 0

                if not clave_valida:
                    self.enviar_respuesta_json(
                        handler,
                        400,
                        self._error_json("SOLICITUD_INVALIDA", "Clave de eliminacion invalida"),
                    )
                else:
                    solicitud = {
                        "operacion": "DELETE",
                        "entidad": entidad,
                        "payload": payload,
                        "revision_datos": self.gestor_sinc.obtener_revision(),
                    }
                    admitida, id_sol = self.cola_fifo.admitir_solicitud(
                        solicitud, self.gestor_solicitudes
                    )
                    if admitida:
                        self.enviar_respuesta_json(
                            handler,
                            202,
                            {
                                "id_solicitud": id_sol,
                                "estado": "PENDIENTE",
                                "operacion": "DELETE",
                            },
                        )
                    else:
                        self.enviar_respuesta_json(
                            handler,
                            503,
                            self._error_json("SHUTTING_DOWN", "Admision FIFO cerrada por apagado"),
                        )

    def _construir_clase_handler(self):
        """Fabrica la clase BaseHTTPRequestHandler enlazada a esta instancia."""
        servidor_api = self

        class _HandlerPERA(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format_str, *args):
                """Suprime salida ruidosa por defecto en consola."""
                _ = (format_str, args)

            def do_GET(self):
                servidor_api.do_GET(self)

            def do_POST(self):
                servidor_api.do_POST(self)

            def do_PUT(self):
                servidor_api.do_PUT(self)

            def do_DELETE(self):
                servidor_api.do_DELETE(self)

        return _HandlerPERA

    def _detener_servidor_http(self):
        """Detiene el bucle serve_forever del servidor HTTP."""
        if self.httpd is not None:
            try:
                self.httpd.shutdown()
            except OSError:
                pass

    def iniciar_servidor(self, bloqueante=True):
        """Adquiere el puerto en 127.0.0.1 antes de abrir SQLite y arranca el servicio."""
        iniciado = False
        handler_cls = self._construir_clase_handler()

        # Adquisicion atomica del puerto ANTES de abrir Persistencia/pera.db (instancia unica)
        try:
            self.httpd = _ServidorHttpInstanciaUnica((self.host, self.puerto), handler_cls)
            iniciado = True
        except OSError:
            iniciado = False

        if iniciado:
            self.repositorio = RepositorioSQLite(
                self._ruta_bd_personalizada,
                self._ruta_semilla_personalizada,
            )
            self.ultimo_resumen_inicializacion = self.repositorio.inicializar_base_datos()

            conn_rev = self.repositorio.obtener_conexion()
            try:
                rev_inicial = self.repositorio.leer_metadato_revision(conn_rev)
            finally:
                self.repositorio.cerrar_conexion_individual(conn_rev)

            self.gestor_solicitudes = GestorSolicitudes(RETENCION_SOLICITUDES_SEG)
            self.cola_fifo = ColaEscriturasFIFO()
            self.gestor_sinc = GestorSincronizacion(rev_inicial)
            self.trabajador = TrabajadorEscritura(
                self.repositorio,
                self.cola_fifo,
                self.gestor_solicitudes,
                self.gestor_sinc,
            )
            self.ciclo_vida = GestorCicloVidaBackend(
                self.repositorio,
                self.cola_fifo,
                self.trabajador,
                self.gestor_solicitudes,
                self.ventana_gracia_seg,
                self.timeout_heartbeat_seg,
                self._detener_servidor_http,
                self.intervalo_supervision_seg,
            )

            self.trabajador.iniciar_hilo()
            self.ciclo_vida.iniciar_supervisor()

            if bloqueante:
                try:
                    self.httpd.serve_forever(poll_interval=0.2)
                except KeyboardInterrupt:
                    self.ciclo_vida.iniciar_apagado_controlado()
                finally:
                    self.ciclo_vida.iniciar_apagado_controlado()
                    try:
                        self.httpd.server_close()
                    except OSError:
                        pass
        return iniciado

    def cerrar_en_prueba(self):
        """Detiene limpiamente una instancia no bloqueante usada en pruebas."""
        if self.ciclo_vida is not None:
            self.ciclo_vida.iniciar_apagado_controlado()
        if self.httpd is not None:
            try:
                self.httpd.shutdown()
            except OSError:
                pass
            try:
                self.httpd.server_close()
            except OSError:
                pass


# ============================================================================
# SECCION 7: AUTOVERIFICACION INTEGRAL DE FASE 4A (7 CLASES + CONTRATO HTTP)
# ============================================================================

def _peticion_http_prueba(puerto, metodo, ruta, cuerpo_dict=None):
    """Ejecuta una peticion HTTP de prueba contra 127.0.0.1 y devuelve (code, json)."""
    url = "http://" + HOST_LOCAL + ":" + str(puerto) + ruta
    datos_bytes = None
    cabeceras = {}
    if cuerpo_dict is not None:
        if isinstance(cuerpo_dict, bytes):
            datos_bytes = cuerpo_dict
        else:
            datos_bytes = json.dumps(cuerpo_dict, ensure_ascii=False).encode("utf-8")
        cabeceras["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=datos_bytes, headers=cabeceras, method=metodo)
    codigo = 0
    respuesta = {}
    try:
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            codigo = int(resp.status)
            respuesta = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        codigo = int(err.code)
        try:
            respuesta = json.loads(err.read().decode("utf-8"))
        except ValueError:
            respuesta = {}
    return (codigo, respuesta)


def _esperar_solicitud_prueba(puerto, id_solicitud):
    """Consulta GET /api/solicitudes/{id} hasta estado final."""
    intentos = 0
    estado_sol = {}
    terminada = False
    while intentos < 60 and not terminada:
        cod, body = _peticion_http_prueba(puerto, "GET", "/api/solicitudes/" + id_solicitud)
        if cod == 200:
            estado_sol = body
            if body.get("estado") in ("COMPLETADA", "DUPLICADA", "ERROR"):
                terminada = True
            else:
                time.sleep(0.05)
        else:
            terminada = True
        intentos = intentos + 1
    return estado_sol


def _obtener_puerto_libre_prueba():
    """Reserva y libera un puerto efimero en 127.0.0.1 para pruebas."""
    sock_libre = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock_libre.bind((HOST_LOCAL, 0))
    puerto = int(sock_libre.getsockname()[1])
    sock_libre.close()
    return puerto


def _escribir_csv_prueba(ruta_archivo, lineas):
    """Escribe un archivo CSV UTF-8 sin BOM con saltos LF para pruebas aisladas."""
    contenido = "\n".join(lineas) + "\n"
    with open(str(ruta_archivo), "w", encoding="utf-8", newline="\n") as arch:
        arch.write(contenido)


def _crear_semilla_sintetica(dir_csv):
    """Genera 8 CSV sinteticos validos (incluye tarifa -1 y peaje con coords NULL)."""
    carpeta = Path(dir_csv)
    carpeta.mkdir(parents=True, exist_ok=True)
    _escribir_csv_prueba(
        carpeta / "combustibles.csv",
        [
            "id_combustible;nombre;precio_cop_litro;unidad_origen;fecha_actualizacion;fuente;estado_dato",
            "1;Gasolina Sintetica;4100.50;GALON_US;2026-11-01;TEST_SINT;OFICIAL",
            "2;Diesel Sintetico;3000.00;LITRO;2026-11-01;TEST_SINT;OFICIAL",
        ],
    )
    _escribir_csv_prueba(
        carpeta / "perfiles_vehiculares.csv",
        [
            "id_perfil;nombre;id_combustible;rendimiento_km_l;categoria_peaje_sugerida;fuente_rendimiento;activo",
            "1;Auto Sintetico;1;13.5;LIVIANO_2E;TEST_SINT;1",
            "2;Bus Sintetico;2;5.0;BUS_2E;TEST_SINT;1",
        ],
    )
    _escribir_csv_prueba(
        carpeta / "ciudades.csv",
        [
            "id_ciudad;nombre;departamento;tipo_vertice;latitud;longitud;estado_conectividad;fuente_coordenadas;activo",
            "1001;Alfa;Cesar;CAPITAL;10.4631;-73.2532;CONECTADA_TRONCAL;TEST_SINT;1",
            "1002;Beta;Atlantico;CAPITAL;10.9685;-74.7813;CONECTADA_TRONCAL;TEST_SINT;1",
            "1003;Gamma;Magdalena;INTERSECCION;10.6500;-74.1000;CONECTADA_TRONCAL;TEST_SINT;1",
        ],
    )
    _escribir_csv_prueba(
        carpeta / "tramos_viales.csv",
        [
            "id_tramo;id_origen;id_destino;nombre_corredor;tipo_via;distancia_km;tiempo_estimado_min;fuente_datos;estado_dato;activo",
            "10;1001;1002;Corredor Norte;TRONCAL;180.5;165.0;TEST_SINT;CARTOGRAFICO_OSM;1",
            "11;1002;1001;Corredor Norte;TRONCAL;181.0;166.0;TEST_SINT;CARTOGRAFICO_OSM;1",
        ],
    )
    _escribir_csv_prueba(
        carpeta / "geometrias_tramos.csv",
        [
            "id_tramo;geometria_json;fuente_geometria",
            "10;[[10.4631, -73.2532], [10.9685, -74.7813]];TEST_SINT_OSRM",
        ],
    )
    _escribir_csv_prueba(
        carpeta / "peajes.csv",
        [
            "id_peaje;nombre;departamento;corredor_vial;concesion;latitud;longitud;sentido_cobro;fuente;estado_dato;activo",
            "50;Peaje Norte;Cesar;RN 80;ConcTest;10.6000;-73.8000;BIDIRECCIONAL;TEST_SINT;OFICIAL;1",
            "51;Peaje Sin Coords;Atlantico;RN 90;ConcTest;;;UNIDIRECCIONAL;TEST_SINT;PENDIENTE_VALIDACION;1",
        ],
    )
    _escribir_csv_prueba(
        carpeta / "tarifas_peaje.csv",
        [
            "id_tarifa;id_peaje;categoria;valor_cop;fecha_vigencia;fuente",
            "501;50;I;12000;2026-01-01;TEST_SINT",
            "502;50;II;-1;2026-01-01;TEST_SINT_PEND",
            "503;51;I;15000;2026-01-01;TEST_SINT",
        ],
    )
    _escribir_csv_prueba(
        carpeta / "tramo_peajes.csv",
        [
            "id_tramo;id_peaje;orden_en_tramo",
            "10;50;1",
            "11;50;1",
            "10;51;2",
        ],
    )


def _contar_total_filas_bd_prueba(ruta_bd):
    """Cuenta el total de filas en las 9 tablas de datos de una BD SQLite de prueba."""
    tablas = (
        "combustibles",
        "perfiles_vehiculares",
        "ciudades",
        "tramos_viales",
        "geometrias_tramos",
        "peajes",
        "tarifas_peaje",
        "tramo_peajes",
        "historial_consultas",
    )
    total = 0
    conn = sqlite3.connect(str(ruta_bd))
    try:
        for t in tablas:
            fila = conn.execute("SELECT COUNT(*) FROM " + t).fetchone()
            if fila is not None:
                total = total + int(fila[0])
    finally:
        conn.close()
    return total


def _leer_metadato_bd_prueba(ruta_bd, clave):
    """Lee un valor de metadatos_sistema desde una BD SQLite de prueba."""
    valor = None
    conn = sqlite3.connect(str(ruta_bd))
    try:
        fila = conn.execute(
            "SELECT valor FROM metadatos_sistema WHERE clave = ?", (clave,)
        ).fetchone()
        if fila is not None:
            valor = str(fila[0])
    finally:
        conn.close()
    return valor


def _arrancar_servidor_prueba(
    ruta_bd,
    ruta_semilla,
    ventana_gracia_seg=5.0,
    timeout_heartbeat_seg=5.0,
    max_lote_bytes=MAX_LOTE_BYTES_DEFECTO,
    intervalo_supervision_seg=0.1,
):
    """Arranca un ServidorApiPERA en puerto efimero y devuelve (srv, puerto, hilo)."""
    puerto = _obtener_puerto_libre_prueba()
    srv = ServidorApiPERA(
        host=HOST_LOCAL,
        puerto=puerto,
        ventana_gracia_seg=ventana_gracia_seg,
        timeout_heartbeat_seg=timeout_heartbeat_seg,
        max_lote_bytes=max_lote_bytes,
        ruta_bd_personalizada=ruta_bd,
        ruta_semilla_personalizada=ruta_semilla,
        intervalo_supervision_seg=intervalo_supervision_seg,
    )
    arranco = srv.iniciar_servidor(bloqueante=False)
    hilo = None
    if arranco:
        hilo = threading.Thread(
            target=srv.httpd.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        )
        hilo.start()
    return (arranco, srv, puerto, hilo)


def ejecutar_pruebas_nivel1_aisladas():
    """NIVEL 1: 12 suites aisladas (SQLite y CSV sinteticos temporales, sin datos reales)."""
    fallos = 0
    total_pruebas = 12
    print("=== NIVEL 1: PRUEBAS AISLADAS (SQLITE + CSV SINTETICOS TEMPORALES) ===")

    # A-01: H-01 Importacion completa sintetica + idempotencia + preservacion datos usuario
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_csv = Path(tmp_dir) / "csv_ok"
        _crear_semilla_sintetica(dir_csv)
        bd_a1 = Path(tmp_dir) / "a1.db"
        repo = RepositorioSQLite(ruta_bd_personalizada=bd_a1, ruta_semilla_personalizada=dir_csv)
        ini1 = repo.inicializar_base_datos()

        # Insertar registro de usuario y reiniciar para comprobar que no se sobrescribe ni duplica
        conn_u = repo.obtener_conexion()
        try:
            conn_u.execute("BEGIN IMMEDIATE;")
            repo.insertar_registro(
                "ciudades",
                {
                    "id_ciudad": 9001,
                    "nombre": "Ciudad Usuario",
                    "departamento": "Cesar",
                    "tipo_vertice": "INTERSECCION",
                    "latitud": 10.1,
                    "longitud": -73.5,
                    "estado_conectividad": "CONECTADA_TRONCAL",
                    "fuente_coordenadas": "USER",
                    "activo": 1,
                },
                conn_u,
                2,
            )
            conn_u.execute("COMMIT;")
        finally:
            repo.cerrar_conexion_individual(conn_u)

        ini2 = repo.inicializar_base_datos()
        filas_tras_reini = _contar_total_filas_bd_prueba(bd_a1)
        meta_sem = _leer_metadato_bd_prueba(bd_a1, "semilla_importada")
        tar_pend = repo.consultar_registros("tarifas_peaje", {"id_tarifa": 502}, 10, 0)
        pj_null = repo.consultar_registros("peajes", {"id_peaje": 51}, 10, 0)
        usr_ok = repo.consultar_registros("ciudades", {"id_ciudad": 9001}, 10, 0)
        repo.cerrar_conexiones()

        a1_ok = (
            ini1["semilla"]["importada"] is True
            and len(ini1["semilla"]["errores"]) == 0
            and ini1["semilla"]["conteos"]["ciudades"] == 3
            and ini1["semilla"]["conteos"]["geometrias_tramos"] == 1
            and ini2["semilla"]["importada"] is False
            and len(ini2["semilla"]["errores"]) == 0
            and meta_sem == "1"
            and filas_tras_reini == 19
            and len(tar_pend) == 1
            and tar_pend[0]["valor_cop"] == -1.0
            and len(pj_null) == 1
            and pj_null[0]["latitud"] is None
            and len(usr_ok) == 1
        )
        if a1_ok:
            print("[OK] A-01. H-01 Semilla sintetica completa (tarifa -1 y peaje NULL validos), idempotencia y datos de usuario intactos")
        else:
            print("[FAIL] A-01. Fallo semilla sintetica o idempotencia: " + str((ini1, ini2, filas_tras_reini)))
            fallos = fallos + 1

    # A-02: H-01 Ausencia de 1 CSV obligatorio y ausencia de varios CSV -> 0 parciales y metadato sin marcar
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_m1 = Path(tmp_dir) / "csv_falta_1"
        _crear_semilla_sintetica(dir_m1)
        (dir_m1 / "peajes.csv").unlink()
        bd_m1 = Path(tmp_dir) / "m1.db"
        repo_m1 = RepositorioSQLite(ruta_bd_personalizada=bd_m1, ruta_semilla_personalizada=dir_m1)
        res_m1 = repo_m1.inicializar_base_datos()
        filas_m1 = _contar_total_filas_bd_prueba(bd_m1)
        meta_m1 = _leer_metadato_bd_prueba(bd_m1, "semilla_importada")
        repo_m1.cerrar_conexiones()

        dir_m3 = Path(tmp_dir) / "csv_falta_3"
        _crear_semilla_sintetica(dir_m3)
        (dir_m3 / "ciudades.csv").unlink()
        (dir_m3 / "tramos_viales.csv").unlink()
        (dir_m3 / "tarifas_peaje.csv").unlink()
        bd_m3 = Path(tmp_dir) / "m3.db"
        repo_m3 = RepositorioSQLite(ruta_bd_personalizada=bd_m3, ruta_semilla_personalizada=dir_m3)
        res_m3 = repo_m3.inicializar_base_datos()
        filas_m3 = _contar_total_filas_bd_prueba(bd_m3)
        meta_m3 = _leer_metadato_bd_prueba(bd_m3, "semilla_importada")
        repo_m3.cerrar_conexiones()

        a2_ok = (
            res_m1["semilla"]["importada"] is False
            and len(res_m1["semilla"]["errores"]) == 1
            and filas_m1 == 0
            and meta_m1 != "1"
            and res_m3["semilla"]["importada"] is False
            and len(res_m3["semilla"]["errores"]) == 3
            and filas_m3 == 0
            and meta_m3 != "1"
        )
        if a2_ok:
            print("[OK] A-02. H-01 Ausencia de 1 CSV y de 3 CSV: rechazo limpio, 0 filas parciales y semilla_importada sin marcar")
        else:
            print("[FAIL] A-02. Fallo validacion de CSV ausentes: " + str((res_m1, filas_m1, res_m3, filas_m3)))
            fallos = fallos + 1

    # A-03: H-01 Encabezado incorrecto, columnas excedentes y columnas faltantes en fila -> ROLLBACK total
    with tempfile.TemporaryDirectory() as tmp_dir:
        # 1) Encabezado incorrecto
        dir_cab = Path(tmp_dir) / "csv_cab"
        _crear_semilla_sintetica(dir_cab)
        _escribir_csv_prueba(
            dir_cab / "peajes.csv",
            [
                "id_peaje;nombre_malo;departamento;corredor_vial;concesion;latitud;longitud;sentido_cobro;fuente;estado_dato;activo",
                "50;Peaje Norte;Cesar;RN 80;ConcTest;10.6;-73.8;BIDIRECCIONAL;TEST;OFICIAL;1",
            ],
        )
        bd_cab = Path(tmp_dir) / "cab.db"
        repo_cab = RepositorioSQLite(ruta_bd_personalizada=bd_cab, ruta_semilla_personalizada=dir_cab)
        res_cab = repo_cab.inicializar_base_datos()
        filas_cab = _contar_total_filas_bd_prueba(bd_cab)
        meta_cab = _leer_metadato_bd_prueba(bd_cab, "semilla_importada")
        repo_cab.cerrar_conexiones()

        # 2) Columnas excedentes en fila
        dir_exc = Path(tmp_dir) / "csv_exc"
        _crear_semilla_sintetica(dir_exc)
        _escribir_csv_prueba(
            dir_exc / "tramo_peajes.csv",
            [
                "id_tramo;id_peaje;orden_en_tramo",
                "10;50;1;COLUMNA_SOBRANTE",
            ],
        )
        bd_exc = Path(tmp_dir) / "exc.db"
        repo_exc = RepositorioSQLite(ruta_bd_personalizada=bd_exc, ruta_semilla_personalizada=dir_exc)
        res_exc = repo_exc.inicializar_base_datos()
        filas_exc = _contar_total_filas_bd_prueba(bd_exc)
        meta_exc = _leer_metadato_bd_prueba(bd_exc, "semilla_importada")
        repo_exc.cerrar_conexiones()

        # 3) Columnas faltantes en fila
        dir_fal = Path(tmp_dir) / "csv_fal"
        _crear_semilla_sintetica(dir_fal)
        _escribir_csv_prueba(
            dir_fal / "tramo_peajes.csv",
            [
                "id_tramo;id_peaje;orden_en_tramo",
                "10;50",
            ],
        )
        bd_fal = Path(tmp_dir) / "fal.db"
        repo_fal = RepositorioSQLite(ruta_bd_personalizada=bd_fal, ruta_semilla_personalizada=dir_fal)
        res_fal = repo_fal.inicializar_base_datos()
        filas_fal = _contar_total_filas_bd_prueba(bd_fal)
        meta_fal = _leer_metadato_bd_prueba(bd_fal, "semilla_importada")
        repo_fal.cerrar_conexiones()

        a3_ok = (
            res_cab["semilla"]["importada"] is False
            and len(res_cab["semilla"]["errores"]) >= 1
            and filas_cab == 0
            and meta_cab != "1"
            and res_exc["semilla"]["importada"] is False
            and len(res_exc["semilla"]["errores"]) >= 1
            and filas_exc == 0
            and meta_exc != "1"
            and res_fal["semilla"]["importada"] is False
            and len(res_fal["semilla"]["errores"]) >= 1
            and filas_fal == 0
            and meta_fal != "1"
        )
        if a3_ok:
            print("[OK] A-03. H-01 Encabezado invalido, columnas excedentes y faltantes: ROLLBACK total (0 filas parciales)")
        else:
            print("[FAIL] A-03. Fallo validacion estructural CSV: " + str((filas_cab, filas_exc, filas_fal)))
            fallos = fallos + 1

    # A-04: H-01 Registro invalido, error de lectura, excepcion en importacion y reintento exitoso
    with tempfile.TemporaryDirectory() as tmp_dir:
        # 1) Registro invalido (distancia_km negativa)
        dir_inv = Path(tmp_dir) / "csv_inv"
        _crear_semilla_sintetica(dir_inv)
        _escribir_csv_prueba(
            dir_inv / "tramos_viales.csv",
            [
                "id_tramo;id_origen;id_destino;nombre_corredor;tipo_via;distancia_km;tiempo_estimado_min;fuente_datos;estado_dato;activo",
                "10;1001;1002;Corredor Roto;TRONCAL;-50.0;120.0;TEST;OFICIAL;1",
            ],
        )
        bd_inv = Path(tmp_dir) / "inv.db"
        repo_inv = RepositorioSQLite(ruta_bd_personalizada=bd_inv, ruta_semilla_personalizada=dir_inv)
        res_inv = repo_inv.inicializar_base_datos()
        filas_inv = _contar_total_filas_bd_prueba(bd_inv)
        meta_inv = _leer_metadato_bd_prueba(bd_inv, "semilla_importada")

        # Reintento exitoso en la MISMA BD tras corregir los CSV
        _crear_semilla_sintetica(dir_inv)
        res_reintento = repo_inv.inicializar_base_datos()
        filas_reintento = _contar_total_filas_bd_prueba(bd_inv)
        meta_reintento = _leer_metadato_bd_prueba(bd_inv, "semilla_importada")
        repo_inv.cerrar_conexiones()

        # 2) Error de lectura (bytes no UTF-8 invalidos en ciudades.csv)
        dir_read = Path(tmp_dir) / "csv_read"
        _crear_semilla_sintetica(dir_read)
        with open(str(dir_read / "ciudades.csv"), "wb") as arch_bin:
            arch_bin.write(b"\xff\xfe\x80\x81invalido")
        bd_read = Path(tmp_dir) / "read.db"
        repo_read = RepositorioSQLite(ruta_bd_personalizada=bd_read, ruta_semilla_personalizada=dir_read)
        res_read = repo_read.inicializar_base_datos()
        filas_read = _contar_total_filas_bd_prueba(bd_read)
        meta_read = _leer_metadato_bd_prueba(bd_read, "semilla_importada")
        repo_read.cerrar_conexiones()

        # 3) Excepcion inesperada a mitad de importacion (despues de insertar combustibles)
        dir_exc_mid = Path(tmp_dir) / "csv_excmid"
        _crear_semilla_sintetica(dir_exc_mid)
        bd_exc_mid = Path(tmp_dir) / "excmid.db"
        repo_mid = RepositorioSQLite(ruta_bd_personalizada=bd_exc_mid, ruta_semilla_personalizada=dir_exc_mid)
        orig_ins = repo_mid.insertar_registro

        def _insertar_con_fallo(entidad, datos, conexion, revision_nueva=None):
            if entidad == "ciudades":
                raise RuntimeError("Fallo simulado a mitad de importacion")
            return orig_ins(entidad, datos, conexion, revision_nueva)

        repo_mid.insertar_registro = _insertar_con_fallo
        res_mid = repo_mid.inicializar_base_datos()
        filas_mid = _contar_total_filas_bd_prueba(bd_exc_mid)
        meta_mid = _leer_metadato_bd_prueba(bd_exc_mid, "semilla_importada")
        repo_mid.cerrar_conexiones()

        a4_ok = (
            res_inv["semilla"]["importada"] is False
            and filas_inv == 0
            and meta_inv != "1"
            and res_reintento["semilla"]["importada"] is True
            and len(res_reintento["semilla"]["errores"]) == 0
            and filas_reintento == 18
            and meta_reintento == "1"
            and res_read["semilla"]["importada"] is False
            and filas_read == 0
            and meta_read != "1"
            and res_mid["semilla"]["importada"] is False
            and filas_mid == 0
            and meta_mid != "1"
        )
        if a4_ok:
            print("[OK] A-04. H-01 Registro invalido, error de lectura, excepcion intermedia (ROLLBACK=0) y reintento exitoso OK")
        else:
            print("[FAIL] A-04. Fallo pruebas de error/excepcion/reintento: " + str((filas_inv, filas_reintento, filas_read, filas_mid)))
            fallos = fallos + 1

    # A-05: H-N1 Claves logicas estables, tombstones con IDs negativos (ROLLBACK), falsos positivos A/B e historial_consultas
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_csv = Path(tmp_dir) / "csv_n1"
        _crear_semilla_sintetica(dir_csv)
        bd_n1 = Path(tmp_dir) / "n1.db"
        arr, srv, puerto, hilo = _arrancar_servidor_prueba(bd_n1, dir_csv)
        try:
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})

            # Verificacion de estabilidad de claves logicas (incluyendo direccion e ints como str con espacios)
            k_tr_ida_int = calcular_clave_logica("tramos_viales", {"id_origen": 1001, "id_destino": 1002, "nombre_corredor": "Corredor Norte"})
            k_tr_ida_str = calcular_clave_logica("tramos_viales", {"id_origen": " 1001 ", "id_destino": "1002 ", "nombre_corredor": "  corredor   norte "})
            k_tr_vue = calcular_clave_logica("tramos_viales", {"id_origen": 1002, "id_destino": 1001, "nombre_corredor": "Corredor Norte"})
            k_tar_a = calcular_clave_logica("tarifas_peaje", {"id_peaje": 50, "categoria": "i"})
            k_tar_b = calcular_clave_logica("tarifas_peaje", {"id_peaje": " 50 ", "categoria": " I "})
            claves_ok = (k_tr_ida_int == k_tr_ida_str) and (k_tr_ida_int != k_tr_vue) and (k_tar_a == k_tar_b)

            # Crear ciudad 2001, guardar rev_antes_del y luego eliminarla para crear tombstone
            _, s0 = _peticion_http_prueba(puerto, "GET", "/api/sincronizacion/estado")
            c_ins, b_ins = _peticion_http_prueba(
                puerto,
                "POST",
                "/api/datos",
                {
                    "entidad": "ciudades",
                    "datos": {
                        "id_ciudad": 2001,
                        "nombre": "Delta Borrable",
                        "departamento": "Cesar",
                        "tipo_vertice": "INTERSECCION",
                        "latitud": 10.2,
                        "longitud": -73.4,
                        "estado_conectividad": "CONECTADA_TRONCAL",
                        "fuente_coordenadas": "TEST",
                        "activo": 1,
                    },
                },
            )
            r_ins = _esperar_solicitud_prueba(puerto, b_ins["id_solicitud"])
            rev_antes_del = int(r_ins["revision_datos"])

            c_del, b_del = _peticion_http_prueba(puerto, "DELETE", "/api/datos?entidad=ciudades&id=2001")
            r_del = _esperar_solicitud_prueba(puerto, b_del["id_solicitud"])
            rev_tras_del = int(r_del["revision_datos"])

            # H-N1.1: Lote con revision_base anterior + combustible valido nuevo + Delta Borrable con id=-1 -> CONFLICTO + ROLLBACK total
            lote_tomb_neg = {
                "revision_base": rev_antes_del,
                "colecciones": {
                    "combustibles": [
                        {
                            "id_combustible": -1,
                            "nombre": "Combustible No Debe Quedar",
                            "precio_cop_litro": 5000.0,
                            "unidad_origen": "LITRO",
                            "fecha_actualizacion": "2026-11-23",
                            "fuente": "TEST",
                            "estado_dato": "ESTIMACION_TECNICA",
                        }
                    ],
                    "ciudades": [
                        {
                            "id_ciudad": -1,
                            "nombre": "Delta Borrable",
                            "departamento": "Cesar",
                            "tipo_vertice": "INTERSECCION",
                            "latitud": 10.2,
                            "longitud": -73.4,
                            "estado_conectividad": "CONECTADA_TRONCAL",
                            "fuente_coordenadas": "TEST",
                            "activo": 1,
                        }
                    ],
                },
            }
            _, bl1 = _peticion_http_prueba(puerto, "POST", "/api/datos/lote", lote_tomb_neg)
            rl1 = _esperar_solicitud_prueba(puerto, bl1["id_solicitud"])
            _, comb_chk = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=combustibles")
            nombres_comb = []
            for item_c in comb_chk.get("registros", []):
                nombres_comb.append(item_c["nombre"])
            hn1_1_ok = (
                rl1.get("resultado") == "CONFLICTO_ELIMINACION_CONCURRENTE"
                and int(rl1["revision_datos"]) == rev_tras_del
                and ("Combustible No Debe Quedar" not in nombres_comb)
            )

            # H-N1.2 (Falso positivo A): revision_base posterior a la eliminacion -> permitido con id=-1 y misma clave
            lote_fp_a = {
                "revision_base": rev_tras_del,
                "colecciones": {
                    "ciudades": [
                        {
                            "id_ciudad": -1,
                            "nombre": "Delta Borrable",
                            "departamento": "Cesar",
                            "tipo_vertice": "INTERSECCION",
                            "latitud": 10.2,
                            "longitud": -73.4,
                            "estado_conectividad": "CONECTADA_TRONCAL",
                            "fuente_coordenadas": "TEST",
                            "activo": 1,
                        }
                    ]
                },
            }
            _, bl_fpa = _peticion_http_prueba(puerto, "POST", "/api/datos/lote", lote_fp_a)
            rl_fpa = _esperar_solicitud_prueba(puerto, bl_fpa["id_solicitud"])
            hn1_2_ok = rl_fpa.get("resultado") == "REGISTRO_EXITOSO" and rl_fpa.get("detalle", {}).get("insertados") == 1

            # H-N1.3 (Falso positivo B): revision_base anterior a la eliminacion pero clave logica diferente -> permitido
            lote_fp_b = {
                "revision_base": rev_antes_del,
                "colecciones": {
                    "ciudades": [
                        {
                            "id_ciudad": -2,
                            "nombre": "Epsilon Distinta",
                            "departamento": "Cesar",
                            "tipo_vertice": "INTERSECCION",
                            "latitud": 10.3,
                            "longitud": -73.3,
                            "estado_conectividad": "CONECTADA_TRONCAL",
                            "fuente_coordenadas": "TEST",
                            "activo": 1,
                        }
                    ]
                },
            }
            _, bl_fpb = _peticion_http_prueba(puerto, "POST", "/api/datos/lote", lote_fp_b)
            rl_fpb = _esperar_solicitud_prueba(puerto, bl_fpb["id_solicitud"])
            hn1_3_ok = rl_fpb.get("resultado") == "REGISTRO_EXITOSO" and rl_fpb.get("detalle", {}).get("insertados") == 1

            # H-N1.4: historial_consultas (reenvio identico sin duplicar + 2 consultas legitimas mismo segundo)
            # Insertar primero id_consulta=1 para forzar colision de PK al reenviar
            _, bh0 = _peticion_http_prueba(
                puerto,
                "POST",
                "/api/datos",
                {
                    "entidad": "historial_consultas",
                    "datos": {
                        "id_consulta": 1,
                        "fecha_hora": "2026-11-23 10:00:00",
                        "id_origen": 1001,
                        "id_destino": 1002,
                        "criterio": "DISTANCIA",
                        "id_perfil": 1,
                        "categoria_peaje": "LIVIANO_2E",
                        "distancia_km": 180.5,
                        "tiempo_min": 165.0,
                        "costo_comb_cop": 54800.0,
                        "costo_peajes_cop": 27000.0,
                        "costo_total_cop": 81800.0,
                    },
                },
            )
            _esperar_solicitud_prueba(puerto, bh0["id_solicitud"])

            lote_hist = {
                "revision_base": None,
                "colecciones": {
                    "historial_consultas": [
                        {
                            "id_consulta": -1,
                            "fecha_hora": "2026-11-23 12:00:00",
                            "id_origen": 1001,
                            "id_destino": 1002,
                            "criterio": "COSTO",
                            "id_perfil": 1,
                            "categoria_peaje": "LIVIANO_2E",
                            "distancia_km": 180.5,
                            "tiempo_min": 165.0,
                            "costo_comb_cop": 54800.0,
                            "costo_peajes_cop": 27000.0,
                            "costo_total_cop": 81800.0,
                        },
                        {
                            "id_consulta": 1,
                            "fecha_hora": "2026-11-23 12:00:00",
                            "id_origen": 1001,
                            "id_destino": 1002,
                            "criterio": "COSTO",
                            "id_perfil": 2,
                            "categoria_peaje": "BUS_2E",
                            "distancia_km": 180.5,
                            "tiempo_min": 165.0,
                            "costo_comb_cop": 108300.0,
                            "costo_peajes_cop": 40000.0,
                            "costo_total_cop": 148300.0,
                        },
                    ]
                },
            }
            _, blh1 = _peticion_http_prueba(puerto, "POST", "/api/datos/lote", lote_hist)
            rlh1 = _esperar_solicitud_prueba(puerto, blh1["id_solicitud"])
            rev_h1 = int(rlh1["revision_datos"])
            _, gh1 = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=historial_consultas")

            # Reenviar exactamente el mismo lote -> 0 insertados, 2 identicos, revision intacta
            _, blh2 = _peticion_http_prueba(puerto, "POST", "/api/datos/lote", lote_hist)
            rlh2 = _esperar_solicitud_prueba(puerto, blh2["id_solicitud"])
            rev_h2 = int(rlh2["revision_datos"])
            _, gh2 = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=historial_consultas")

            hn1_4_ok = (
                rlh1.get("detalle", {}).get("insertados") == 2
                and gh1.get("total") == 3
                and rlh2.get("detalle", {}).get("insertados") == 0
                and rlh2.get("detalle", {}).get("identicos") == 2
                and rev_h2 == rev_h1
                and gh2.get("total") == 3
            )

            if arr and claves_ok and hn1_1_ok and hn1_2_ok and hn1_3_ok and hn1_4_ok:
                print("[OK] A-05. H-N1 Claves logicas, tombstones ID negativo (ROLLBACK), falsos positivos A/B y deduplicacion historial OK")
            else:
                print("[FAIL] A-05. Fallo H-N1: " + str((claves_ok, hn1_1_ok, hn1_2_ok, hn1_3_ok, hn1_4_ok)))
                fallos = fallos + 1
        finally:
            srv.cerrar_en_prueba()
            if hilo is not None:
                hilo.join(timeout=3.0)

    # A-06: H-03.A + H-N2 Rechazo HTTP 503 durante SHUTTING_DOWN sin huerfanas ni escrituras posteriores
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_csv = Path(tmp_dir) / "csv_503"
        _crear_semilla_sintetica(dir_csv)
        bd_503 = Path(tmp_dir) / "s503.db"
        arr, srv, puerto, hilo = _arrancar_servidor_prueba(bd_503, dir_csv)
        try:
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})
            _, s_rev_pre = _peticion_http_prueba(puerto, "GET", "/api/sincronizacion/estado")
            rev_pre = int(s_rev_pre["revision_datos"])

            # Forzar estado SHUTTING_DOWN y cierre atomico de admision manteniendo HTTP vivo para probar 503
            with srv.ciclo_vida._lock:
                srv.ciclo_vida._estado_servicio = "SHUTTING_DOWN"
            srv.cola_fifo.cerrar_admision()

            c_h503, b_h503 = _peticion_http_prueba(puerto, "GET", "/health")
            c_g503, _ = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=ciudades")
            c_p503, _ = _peticion_http_prueba(
                puerto,
                "POST",
                "/api/datos",
                {
                    "entidad": "ciudades",
                    "datos": {
                        "id_ciudad": 8881,
                        "nombre": "No Debe Entrar",
                        "departamento": "Cesar",
                        "tipo_vertice": "INTERSECCION",
                        "latitud": 10.1,
                        "longitud": -73.5,
                        "estado_conectividad": "CONECTADA_TRONCAL",
                        "fuente_coordenadas": "TEST",
                        "activo": 1,
                    },
                },
            )
            c_u503, _ = _peticion_http_prueba(
                puerto,
                "PUT",
                "/api/datos",
                {
                    "entidad": "ciudades",
                    "id": 1001,
                    "datos": {
                        "nombre": "Edit Rechazado",
                        "departamento": "Cesar",
                        "tipo_vertice": "CAPITAL",
                        "latitud": 10.4631,
                        "longitud": -73.2532,
                        "estado_conectividad": "CONECTADA_TRONCAL",
                        "fuente_coordenadas": "TEST",
                        "activo": 1,
                    },
                },
            )
            c_d503, _ = _peticion_http_prueba(puerto, "DELETE", "/api/datos?entidad=ciudades&id=1003")
            c_l503, _ = _peticion_http_prueba(puerto, "POST", "/api/datos/lote", {"revision_base": rev_pre, "colecciones": {"ciudades": []}})
            c_act503, _ = _peticion_http_prueba(puerto, "POST", "/api/aplicativos/estado", {"aplicativo": "cpp", "estado": "ACTIVO"})
            c_ina200, _ = _peticion_http_prueba(puerto, "POST", "/api/aplicativos/estado", {"aplicativo": "cpp", "estado": "INACTIVO"})
            _, s_cola = _peticion_http_prueba(puerto, "GET", "/api/cola/estado")
            _, s_rev_post = _peticion_http_prueba(puerto, "GET", "/api/sincronizacion/estado")

            a6_ok = (
                arr
                and c_h503 == 503
                and b_h503.get("estado") == "SHUTTING_DOWN"
                and c_g503 == 503
                and c_p503 == 503
                and c_u503 == 503
                and c_d503 == 503
                and c_l503 == 503
                and c_act503 == 503
                and c_ina200 == 200
                and s_cola.get("admision_abierta") is False
                and s_cola.get("pendientes") == 0
                and srv.gestor_solicitudes.contar_pendientes_o_procesando() == 0
                and int(s_rev_post["revision_datos"]) == rev_pre
            )
            if a6_ok:
                print("[OK] A-06. H-03.A + H-N2 SHUTTING_DOWN rechaza POST/PUT/DELETE/LOTE/GET/ACTIVO con 503, 0 huerfanas, 0 escrituras")
            else:
                print("[FAIL] A-06. Fallo 503 SHUTTING_DOWN: " + str((c_h503, c_g503, c_p503, c_u503, c_d503, c_l503, c_act503, c_ina200)))
                fallos = fallos + 1
        finally:
            srv.cerrar_en_prueba()
            if hilo is not None:
                hilo.join(timeout=3.0)

    # A-07: H-03.B FIFO real demostrable (orden admision == orden procesamiento == orden finalizacion)
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_csv = Path(tmp_dir) / "csv_fifo"
        _crear_semilla_sintetica(dir_csv)
        bd_fifo = Path(tmp_dir) / "fifo.db"
        arr, srv, puerto, hilo = _arrancar_servidor_prueba(bd_fifo, dir_csv)
        try:
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})
            puerta_trab = threading.Event()
            orden_proc = []
            orden_fin = []
            orig_proc = srv.trabajador.procesar_solicitud

            def _proc_observado(solicitud):
                puerta_trab.wait(timeout=3.0)
                orden_proc.append(solicitud["id_solicitud"])
                res_p = orig_proc(solicitud)
                orden_fin.append(solicitud["id_solicitud"])
                return res_p

            srv.trabajador.procesar_solicitud = _proc_observado

            orden_adm = []
            idx_f = 1
            while idx_f <= 6:
                c_w, b_w = _peticion_http_prueba(
                    puerto,
                    "PUT",
                    "/api/datos",
                    {
                        "entidad": "ciudades",
                        "id": 1003,
                        "datos": {
                            "nombre": "Gamma Paso " + str(idx_f),
                            "departamento": "Magdalena",
                            "tipo_vertice": "INTERSECCION",
                            "latitud": 10.65,
                            "longitud": -74.1,
                            "estado_conectividad": "CONECTADA_TRONCAL",
                            "fuente_coordenadas": "FIFO_TEST",
                            "activo": 1,
                        },
                    },
                )
                if c_w == 202 and "id_solicitud" in b_w:
                    orden_adm.append(b_w["id_solicitud"])
                idx_f = idx_f + 1

            puerta_trab.set()
            todas_comp = True
            for sid in orden_adm:
                st_f = _esperar_solicitud_prueba(puerto, sid)
                if st_f.get("estado") != "COMPLETADA" or st_f.get("resultado") != "MODIFICACION_EXITOSA":
                    todas_comp = False

            _, g_final = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=ciudades&id_ciudad=1003")
            nombre_final = ""
            if g_final.get("registros"):
                nombre_final = g_final["registros"][0]["nombre"]

            a7_ok = (
                arr
                and len(orden_adm) == 6
                and orden_adm == orden_proc
                and orden_adm == orden_fin
                and todas_comp
                and nombre_final == "Gamma Paso 6"
            )
            if a7_ok:
                print("[OK] A-07. H-03.B FIFO real verificado (orden admision == procesamiento == finalizacion, sin adelantamientos)")
            else:
                print("[FAIL] A-07. Fallo orden FIFO real: " + str((orden_adm, orden_proc, orden_fin, nombre_final)))
                fallos = fallos + 1
        finally:
            srv.cerrar_en_prueba()
            if hilo is not None:
                hilo.join(timeout=3.0)

    # A-08: H-03.C Concurrencia real (GET concurrentes en 4 hilos + escrituras FIFO en 2 hilos bajo WAL)
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_csv = Path(tmp_dir) / "csv_conc"
        _crear_semilla_sintetica(dir_csv)
        bd_conc = Path(tmp_dir) / "conc.db"
        arr, srv, puerto, hilo = _arrancar_servidor_prueba(bd_conc, dir_csv)
        try:
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})
            _, s_ini_c = _peticion_http_prueba(puerto, "GET", "/api/sincronizacion/estado")
            rev_ini_c = int(s_ini_c["revision_datos"])

            errores_lect = []
            lecturas_ok = [0]
            lock_metric = threading.Lock()
            errores_escr = []
            ids_escr = []

            def _hilo_lector():
                k = 0
                while k < 15:
                    try:
                        cg, bg = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=ciudades&limite=200&desplazamiento=0")
                        if cg == 200 and bg.get("total") == len(bg.get("registros", [])) and bg.get("total", 0) >= 3:
                            with lock_metric:
                                lecturas_ok[0] = lecturas_ok[0] + 1
                        else:
                            with lock_metric:
                                errores_lect.append((cg, bg.get("total"), len(bg.get("registros", []))))
                    except Exception as exc:
                        with lock_metric:
                            errores_lect.append(str(exc))
                    k = k + 1

            def _hilo_escritor(base_id):
                k = 0
                while k < 5:
                    cid = base_id + k
                    try:
                        cp, bp = _peticion_http_prueba(
                            puerto,
                            "POST",
                            "/api/datos",
                            {
                                "entidad": "ciudades",
                                "datos": {
                                    "id_ciudad": cid,
                                    "nombre": "Conc " + str(cid),
                                    "departamento": "Cesar",
                                    "tipo_vertice": "INTERSECCION",
                                    "latitud": 10.1,
                                    "longitud": -73.5,
                                    "estado_conectividad": "CONECTADA_TRONCAL",
                                    "fuente_coordenadas": "CONC_TEST",
                                    "activo": 1,
                                },
                            },
                        )
                        if cp == 202 and "id_solicitud" in bp:
                            with lock_metric:
                                ids_escr.append(bp["id_solicitud"])
                        else:
                            with lock_metric:
                                errores_escr.append((cp, bp))
                    except Exception as exc:
                        with lock_metric:
                            errores_escr.append(str(exc))
                    k = k + 1

            hilos_c = []
            idx_l = 0
            while idx_l < 4:
                hilos_c.append(threading.Thread(target=_hilo_lector))
                idx_l = idx_l + 1
            hilos_c.append(threading.Thread(target=_hilo_escritor, args=(5100,)))
            hilos_c.append(threading.Thread(target=_hilo_escritor, args=(5200,)))

            for hc in hilos_c:
                hc.start()
            for hc in hilos_c:
                hc.join(timeout=15.0)

            escr_ok = 0
            for sid in ids_escr:
                st_c = _esperar_solicitud_prueba(puerto, sid)
                if st_c.get("resultado") == "REGISTRO_EXITOSO":
                    escr_ok = escr_ok + 1

            _, s_fin_c = _peticion_http_prueba(puerto, "GET", "/api/sincronizacion/estado")
            rev_fin_c = int(s_fin_c["revision_datos"])
            _, g_tot_c = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=ciudades&limite=200&desplazamiento=0")

            a8_ok = (
                arr
                and lecturas_ok[0] == 60
                and len(errores_lect) == 0
                and len(errores_escr) == 0
                and escr_ok == 10
                and rev_fin_c == rev_ini_c + 10
                and g_tot_c.get("total") == 13
            )
            if a8_ok:
                print("[OK] A-08. H-03.C Concurrencia real WAL: 60 GET simultaneos + 10 escrituras FIFO sin bloqueos ni parciales")
            else:
                print("[FAIL] A-08. Fallo concurrencia: " + str((lecturas_ok[0], len(errores_lect), escr_ok, rev_ini_c, rev_fin_c)))
                fallos = fallos + 1
        finally:
            srv.cerrar_en_prueba()
            if hilo is not None:
                hilo.join(timeout=3.0)

    # A-09: H-03.D Ciclo de vida completo (INICIANDO_GRACIA, cpp+py, heartbeat, timeout real, SHUTTING_DOWN, drenado y liberacion puerto)
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_csv = Path(tmp_dir) / "csv_life"
        _crear_semilla_sintetica(dir_csv)
        bd_life = Path(tmp_dir) / "life.db"
        arr, srv, puerto, hilo = _arrancar_servidor_prueba(
            bd_life,
            dir_csv,
            ventana_gracia_seg=0.5,
            timeout_heartbeat_seg=0.5,
            intervalo_supervision_seg=0.1,
        )
        try:
            # 1) Durante ventana de gracia inicial no se apaga
            time.sleep(0.2)
            c_g0, b_g0 = _peticion_http_prueba(puerto, "GET", "/health")
            gracia_ok = c_g0 == 200 and b_g0.get("estado") == "INICIANDO_GRACIA"

            # 2) Registrar cpp y py
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/iniciar", {"aplicativo": "py"})

            # 3) Renovar solo cpp durante > 0.65 s para que py expire por timeout automatico
            paso_hb = 0
            while paso_hb < 4:
                time.sleep(0.2)
                _peticion_http_prueba(puerto, "POST", "/api/aplicativos/heartbeat", {"aplicativo": "cpp"})
                paso_hb = paso_hb + 1

            c_hmid, b_hmid = _peticion_http_prueba(puerto, "GET", "/health")
            timeout_py_ok = (
                c_hmid == 200
                and b_hmid.get("estado") == "OK"
                and b_hmid.get("state_cpp") == "ACTIVO"
                and b_hmid.get("state_py") == "INACTIVO"
            )

            # 4) Encolar 2 escrituras y notificar cpp=INACTIVO -> SHUTTING_DOWN drena cola, trabajador DETENIDO y puerto liberado
            _, bw1 = _peticion_http_prueba(
                puerto,
                "POST",
                "/api/datos",
                {
                    "entidad": "ciudades",
                    "datos": {
                        "id_ciudad": 7001,
                        "nombre": "Drenado Uno",
                        "departamento": "Cesar",
                        "tipo_vertice": "INTERSECCION",
                        "latitud": 10.1,
                        "longitud": -73.5,
                        "estado_conectividad": "CONECTADA_TRONCAL",
                        "fuente_coordenadas": "LIFE",
                        "activo": 1,
                    },
                },
            )
            _, bw2 = _peticion_http_prueba(
                puerto,
                "POST",
                "/api/datos",
                {
                    "entidad": "ciudades",
                    "datos": {
                        "id_ciudad": 7002,
                        "nombre": "Drenado Dos",
                        "departamento": "Cesar",
                        "tipo_vertice": "INTERSECCION",
                        "latitud": 10.2,
                        "longitud": -73.6,
                        "estado_conectividad": "CONECTADA_TRONCAL",
                        "fuente_coordenadas": "LIFE",
                        "activo": 1,
                    },
                },
            )
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/estado", {"aplicativo": "cpp", "estado": "INACTIVO"})

            if hilo is not None:
                hilo.join(timeout=5.0)
            srv.httpd.server_close()

            # Verificar que el puerto quedo realmente liberado intentando enlazarlo
            puerto_libre_ok = False
            sock_chk = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                sock_chk.bind((HOST_LOCAL, puerto))
                puerto_libre_ok = True
            except OSError:
                puerto_libre_ok = False
            finally:
                sock_chk.close()

            est_cola_fin = srv.cola_fifo.obtener_estado_cola()
            filas_dren = _contar_total_filas_bd_prueba(bd_life)
            drenado_ok = (
                srv.ciclo_vida.esta_apagandose()
                and est_cola_fin.get("estado_trabajador") == "DETENIDO"
                and est_cola_fin.get("pendientes") == 0
                and srv.gestor_solicitudes.contar_pendientes_o_procesando() == 0
                and filas_dren == 20
                and bw1.get("id_solicitud") is not None
                and bw2.get("id_solicitud") is not None
            )

            if arr and gracia_ok and timeout_py_ok and drenado_ok and puerto_libre_ok:
                print("[OK] A-09. H-03.D Ciclo de vida completo (gracia, heartbeat, timeout py->INACTIVO, drenado, DETENIDO y puerto libre)")
            else:
                print("[FAIL] A-09. Fallo ciclo de vida: " + str((gracia_ok, timeout_py_ok, drenado_ok, puerto_libre_ok, filas_dren)))
                fallos = fallos + 1
        finally:
            srv.cerrar_en_prueba()

    # A-10: H-03.E Validaciones HTTP extendidas (JSON invalido, entidades/filtros/paginacion, IDs inexistentes y FK)
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_csv = Path(tmp_dir) / "csv_http"
        _crear_semilla_sintetica(dir_csv)
        bd_http = Path(tmp_dir) / "http.db"
        arr, srv, puerto, hilo = _arrancar_servidor_prueba(bd_http, dir_csv)
        try:
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})

            c_mal, _ = _peticion_http_prueba(puerto, "POST", "/api/datos", b"{json_malformado")
            c_arr, _ = _peticion_http_prueba(puerto, "POST", "/api/datos", b"[1, 2, 3]")
            c_ent_g, _ = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=tabla_falsa")
            c_ent_p, _ = _peticion_http_prueba(puerto, "POST", "/api/datos", {"entidad": "geometrias_tramos", "datos": {"id_tramo": 10}})
            c_ent_u, _ = _peticion_http_prueba(puerto, "PUT", "/api/datos", {"entidad": "geometrias_tramos", "id": 10, "datos": {}})
            c_ent_d, _ = _peticion_http_prueba(puerto, "DELETE", "/api/datos?entidad=geometrias_tramos&id=10")
            c_fil, _ = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=ciudades&campo_malicioso=1")
            c_lim0, _ = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=ciudades&limite=0")
            c_limhi, _ = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=ciudades&limite=1001")
            c_limstr, _ = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=ciudades&limite=abc")
            c_offneg, _ = _peticion_http_prueba(puerto, "GET", "/api/datos?entidad=ciudades&desplazamiento=-1")
            c_404_ruta, _ = _peticion_http_prueba(puerto, "GET", "/api/ruta_inexistente")
            c_404_sol, _ = _peticion_http_prueba(puerto, "GET", "/api/solicitudes/req-no-existe")

            # IDs inexistentes (PUT/DELETE -> NO_ENCONTRADO)
            _, b_put_nf = _peticion_http_prueba(
                puerto,
                "PUT",
                "/api/datos",
                {
                    "entidad": "ciudades",
                    "id": 999999,
                    "datos": {
                        "nombre": "X",
                        "departamento": "Cesar",
                        "tipo_vertice": "INTERSECCION",
                        "latitud": 10.1,
                        "longitud": -73.5,
                        "estado_conectividad": "CONECTADA_TRONCAL",
                        "fuente_coordenadas": "TEST",
                        "activo": 1,
                    },
                },
            )
            r_put_nf = _esperar_solicitud_prueba(puerto, b_put_nf["id_solicitud"])
            _, b_del_nf = _peticion_http_prueba(puerto, "DELETE", "/api/datos?entidad=ciudades&id=999999")
            r_del_nf = _esperar_solicitud_prueba(puerto, b_del_nf["id_solicitud"])

            # Violacion FK en POST (ciudad origen inexistente) -> ERROR
            _, b_fk_post = _peticion_http_prueba(
                puerto,
                "POST",
                "/api/datos",
                {
                    "entidad": "tramos_viales",
                    "datos": {
                        "id_tramo": 999,
                        "id_origen": 88888,
                        "id_destino": 1002,
                        "nombre_corredor": "Roto FK",
                        "tipo_via": "TRONCAL",
                        "distancia_km": 10.0,
                        "tiempo_estimado_min": 10.0,
                        "fuente_datos": "TEST",
                        "estado_dato": "OFICIAL",
                        "activo": 1,
                    },
                },
            )
            r_fk_post = _esperar_solicitud_prueba(puerto, b_fk_post["id_solicitud"])

            # Violacion FK en DELETE (ciudad 1001 referenciada por tramos 10/11) -> ELIMINACION_RESTRINGIDA
            _, b_fk_del = _peticion_http_prueba(puerto, "DELETE", "/api/datos?entidad=ciudades&id=1001")
            r_fk_del = _esperar_solicitud_prueba(puerto, b_fk_del["id_solicitud"])

            a10_ok = (
                arr
                and c_mal == 400
                and c_arr == 400
                and c_ent_g == 400
                and c_ent_p == 400
                and c_ent_u == 400
                and c_ent_d == 400
                and c_fil == 400
                and c_lim0 == 400
                and c_limhi == 400
                and c_limstr == 400
                and c_offneg == 400
                and c_404_ruta == 404
                and c_404_sol == 404
                and r_put_nf.get("resultado") == "NO_ENCONTRADO"
                and r_del_nf.get("resultado") == "NO_ENCONTRADO"
                and r_fk_post.get("resultado") == "ERROR"
                and r_fk_del.get("resultado") == "ELIMINACION_RESTRINGIDA"
            )
            if a10_ok:
                print("[OK] A-10. H-03.E Validaciones HTTP (400 JSON/entidades/filtros/paginacion, 404, NO_ENCONTRADO, FK y ELIMINACION_RESTRINGIDA)")
            else:
                print("[FAIL] A-10. Fallo validaciones HTTP extendidas")
                fallos = fallos + 1
        finally:
            srv.cerrar_en_prueba()
            if hilo is not None:
                hilo.join(timeout=3.0)

    # A-11: H-N3 HTTP 413 real (>10 MB = 10,700,000 B, >20 MB = 22,000,000 B e interrupcion de cliente)
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_csv = Path(tmp_dir) / "csv_413"
        _crear_semilla_sintetica(dir_csv)
        bd_413 = Path(tmp_dir) / "s413.db"
        arr, srv, puerto, hilo = _arrancar_servidor_prueba(
            bd_413, dir_csv, max_lote_bytes=MAX_LOTE_BYTES_DEFECTO
        )
        try:
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})
            _, s_rev0 = _peticion_http_prueba(puerto, "GET", "/api/sincronizacion/estado")
            rev_antes_413 = int(s_rev0["revision_datos"])

            # H-N3.1: Cuerpo real de 10,700,000 bytes (> 10 MB) -> cliente recibe HTTP 413 limpiamente
            cuerpo_10m = b"x" * 10700000
            c_10m, b_10m = _peticion_http_prueba(puerto, "POST", "/api/datos/lote", cuerpo_10m)
            cuerpo_10m = b""

            # H-N3.2: Cuerpo real de 22,000,000 bytes (> 20 MB) -> cliente recibe HTTP 413 limpiamente
            cuerpo_22m = b"y" * 22000000
            c_22m, b_22m = _peticion_http_prueba(puerto, "POST", "/api/datos/lote", cuerpo_22m)
            cuerpo_22m = b""

            # H-N3.3a: Cliente anuncia Content-Length 15 MB, envia 4 KB y cierra abruptamente
            cab_15m = (
                "POST /api/datos/lote HTTP/1.1\r\n"
                + "Host: 127.0.0.1:"
                + str(puerto)
                + "\r\n"
                + "Content-Type: application/json\r\n"
                + "Content-Length: 15000000\r\n"
                + "Connection: close\r\n\r\n"
            ).encode("ascii")
            s_abrupt = socket.create_connection((HOST_LOCAL, puerto), timeout=3.0)
            s_abrupt.sendall(cab_15m + (b"z" * 4096))
            s_abrupt.close()

            # H-N3.3b: Cliente anuncia Content-Length 15 MB, envia 4 KB y deja de transmitir (stalled)
            t0_stall = time.monotonic()
            s_stall = socket.create_connection((HOST_LOCAL, puerto), timeout=3.0)
            s_stall.sendall(cab_15m + (b"w" * 4096))
            s_stall.settimeout(3.0)
            resp_stall = b""
            try:
                resp_stall = s_stall.recv(1024)
            except OSError:
                resp_stall = b""
            finally:
                s_stall.close()
            dur_stall = time.monotonic() - t0_stall

            # Servidor debe seguir sano, con 0 solicitudes en FIFO y revision intacta
            c_hpost, b_hpost = _peticion_http_prueba(puerto, "GET", "/health")
            _, cola_post = _peticion_http_prueba(puerto, "GET", "/api/cola/estado")
            _, s_rev_post = _peticion_http_prueba(puerto, "GET", "/api/sincronizacion/estado")

            a11_ok = (
                arr
                and c_10m == 413
                and b_10m.get("codigo") == "PAYLOAD_TOO_LARGE"
                and c_22m == 413
                and b_22m.get("codigo") == "PAYLOAD_TOO_LARGE"
                and dur_stall <= 3.0
                and c_hpost == 200
                and b_hpost.get("estado") == "OK"
                and cola_post.get("pendientes") == 0
                and cola_post.get("en_proceso") == 0
                and srv.gestor_solicitudes.contar_pendientes_o_procesando() == 0
                and int(s_rev_post["revision_datos"]) == rev_antes_413
            )
            if a11_ok:
                print(
                    "[OK] A-11. H-N3 HTTP 413 real (10.7 MB=413, 22 MB=413, cierre abrupto y stalled en "
                    + str(round(dur_stall, 2))
                    + "s sin bloquear ni encolar FIFO)"
                )
            else:
                print("[FAIL] A-11. Fallo H-N3 413: " + str((c_10m, c_22m, round(dur_stall, 2), c_hpost, len(resp_stall))))
                fallos = fallos + 1
        finally:
            srv.cerrar_en_prueba()
            if hilo is not None:
                hilo.join(timeout=3.0)

    # A-12: H-N3 Slowloris (64 B cada 0.2 s sobre Content-Length 11 MB) + fallo de settimeout() sin lecturas
    with tempfile.TemporaryDirectory() as tmp_dir:
        dir_csv = Path(tmp_dir) / "csv_slow"
        _crear_semilla_sintetica(dir_csv)
        bd_slow = Path(tmp_dir) / "slow.db"
        arr, srv, puerto, hilo = _arrancar_servidor_prueba(
            bd_slow, dir_csv, max_lote_bytes=MAX_LOTE_BYTES_DEFECTO
        )
        try:
            _peticion_http_prueba(puerto, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})
            _, s_rev_sl0 = _peticion_http_prueba(puerto, "GET", "/api/sincronizacion/estado")
            rev_antes_slow = int(s_rev_sl0["revision_datos"])

            # A-12a: Slowloris (goteo continuo de 64 B cada 0.2 s durante hasta 6.0 s)
            ev_drenado_fin = threading.Event()
            metric_dren = {"duracion": -1.0, "completo": True}
            orig_descartar = srv._descartar_cuerpo_excedente

            def _descartar_medido(handler_h, longitud_h):
                t_ini_d = time.monotonic()
                res_d = orig_descartar(handler_h, longitud_h)
                metric_dren["duracion"] = time.monotonic() - t_ini_d
                metric_dren["completo"] = res_d
                ev_drenado_fin.set()
                return res_d

            srv._descartar_cuerpo_excedente = _descartar_medido
            detener_slow = threading.Event()

            def _cliente_slowloris():
                cab_11m = (
                    "POST /api/datos/lote HTTP/1.1\r\n"
                    + "Host: 127.0.0.1:"
                    + str(puerto)
                    + "\r\n"
                    + "Content-Type: application/json\r\n"
                    + "Content-Length: 11000000\r\n"
                    + "Connection: close\r\n\r\n"
                ).encode("ascii")
                s_sl = None
                try:
                    s_sl = socket.create_connection((HOST_LOCAL, puerto), timeout=3.0)
                    s_sl.sendall(cab_11m)
                    t_cli = time.monotonic()
                    seguir_goteo = True
                    while seguir_goteo and (time.monotonic() - t_cli) < 6.0 and not detener_slow.is_set():
                        try:
                            s_sl.sendall(b"a" * 64)
                        except OSError:
                            seguir_goteo = False
                        if seguir_goteo:
                            detener_slow.wait(0.2)
                except OSError:
                    pass
                finally:
                    if s_sl is not None:
                        try:
                            s_sl.close()
                        except OSError:
                            pass

            hilo_slow = threading.Thread(target=_cliente_slowloris, daemon=True)
            hilo_slow.start()

            # Mientras el cliente slowloris gotea, otro cliente consulta GET /health -> 200 OK
            time.sleep(0.5)
            c_h_durante, b_h_durante = _peticion_http_prueba(puerto, "GET", "/health")

            drenado_corto = ev_drenado_fin.wait(timeout=4.5)
            detener_slow.set()
            hilo_slow.join(timeout=2.0)

            c_h_despues, b_h_despues = _peticion_http_prueba(puerto, "GET", "/health")
            _, cola_slow = _peticion_http_prueba(puerto, "GET", "/api/cola/estado")
            _, s_rev_sl1 = _peticion_http_prueba(puerto, "GET", "/api/sincronizacion/estado")

            slow_ok = (
                drenado_corto
                and metric_dren["completo"] is False
                and metric_dren["duracion"] >= 2.8
                and metric_dren["duracion"] <= 3.8
                and c_h_durante == 200
                and b_h_durante.get("estado") == "OK"
                and c_h_despues == 200
                and b_h_despues.get("estado") == "OK"
                and cola_slow.get("pendientes") == 0
                and cola_slow.get("en_proceso") == 0
                and srv.gestor_solicitudes.contar_pendientes_o_procesando() == 0
                and int(s_rev_sl1["revision_datos"]) == rev_antes_slow
            )

            # A-12b: Fallo de settimeout() -> retorna False inmediatamente sin invocar read() ni read1()
            srv._descartar_cuerpo_excedente = orig_descartar
            conteos_lectura = {"read": 0, "read1": 0}

            class _SockFalloTimeout:
                def gettimeout(self):
                    return None

                def settimeout(self, _val):
                    raise OSError("settimeout no soportado")

            class _RfileEspia:
                def read(self, _n=-1):
                    conteos_lectura["read"] = conteos_lectura["read"] + 1
                    return b""

                def read1(self, _n=-1):
                    conteos_lectura["read1"] = conteos_lectura["read1"] + 1
                    return b""

            class _HandlerFalloTimeout:
                def __init__(self):
                    self.connection = _SockFalloTimeout()
                    self.rfile = _RfileEspia()

            res_setto = srv._descartar_cuerpo_excedente(_HandlerFalloTimeout(), 11000000)
            setto_ok = (
                res_setto is False
                and conteos_lectura["read"] == 0
                and conteos_lectura["read1"] == 0
            )

            if arr and slow_ok and setto_ok:
                print(
                    "[OK] A-12. H-N3 Slowloris acotado ("
                    + str(round(metric_dren["duracion"], 2))
                    + "s <= 3.8s, /health=200, FIFO=0) y fallo settimeout() aborta sin read/read1"
                )
            else:
                print(
                    "[FAIL] A-12. Fallo slowloris o settimeout(): "
                    + str((drenado_corto, metric_dren, c_h_durante, c_h_despues, res_setto, conteos_lectura))
                )
                fallos = fallos + 1
        finally:
            srv.cerrar_en_prueba()
            if hilo is not None:
                hilo.join(timeout=3.0)

    print(
        "=== RESULTADO NIVEL 1 (PRUEBAS AISLADAS): "
        + str(total_pruebas - fallos)
        + "/"
        + str(total_pruebas)
        + " OK (fallos="
        + str(fallos)
        + ") ==="
    )
    return fallos


def ejecutar_pruebas_nivel2_nacional():
    """NIVEL 2: 9 pruebas historicas conservadas (Correcciones A y B) + N-10 aceptacion nacional."""
    fallos = 0
    total_pruebas = 10
    print("=== NIVEL 2: PRUEBAS DE ACEPTACION NACIONAL (8 CSV REALES + PERSISTENCIA) ===")

    # Prueba 1 (Correccion historica B conservada): Resolucion dinamica de Persistencia/pera.db independiente de cwd
    repo_prod = RepositorioSQLite()
    ruta_esperada = resolver_raiz_proyecto() / "Persistencia" / "pera.db"
    cwd_orig = os.getcwd()
    try:
        os.chdir(tempfile.gettempdir())
        ruta_desde_tmp = repo_prod.resolver_ruta_bd()
    finally:
        os.chdir(cwd_orig)
    if ruta_desde_tmp == ruta_esperada:
        print("[OK] 1. RepositorioSQLite.resolver_ruta_bd() independiente de cwd -> " + str(ruta_esperada))
    else:
        print("[FAIL] 1. resolver_ruta_bd() fallo al cambiar cwd")
        fallos = fallos + 1

    with tempfile.TemporaryDirectory() as tmp_dir:
        ruta_bd_tmp = Path(tmp_dir) / "Persistencia" / "pera_test.db"
        repo = RepositorioSQLite(ruta_bd_personalizada=ruta_bd_tmp)
        info_ini = repo.inicializar_base_datos()
        conteos = info_ini["semilla"]["conteos"]
        info_reini = repo.inicializar_base_datos()

        # Prueba 2: Inicializacion WAL, FK ON, importacion de los 8 CSV e idempotencia
        total_semilla = (
            conteos.get("ciudades", 0)
            + conteos.get("tramos_viales", 0)
            + conteos.get("peajes", 0)
            + conteos.get("tarifas_peaje", 0)
            + conteos.get("tramo_peajes", 0)
            + conteos.get("combustibles", 0)
            + conteos.get("perfiles_vehiculares", 0)
        )
        p2_ok = (
            info_ini["modo_journal"] == "WAL"
            and info_ini["semilla"]["importada"] is True
            and total_semilla == 1078
            and conteos.get("geometrias_tramos", 0) == 148
            and len(info_ini["semilla"]["advertencias"]) == 0
            and len(info_ini["semilla"]["errores"]) == 0
            and (not info_reini["semilla"]["importada"])
        )
        if p2_ok:
            print("[OK] 2. SQLite WAL + FK ON + semilla completa (1078 base + 148 geom, 0 adv, 0 err) sin reimportar")
        else:
            print("[FAIL] 2. Fallo inicializacion WAL o semilla: " + str(info_ini))
            fallos = fallos + 1

        # Prueba 3: Respaldo consistente con sqlite3.backup()
        ruta_bak = repo.crear_respaldo()
        if ruta_bak.exists() and ruta_bak.stat().st_size > 0:
            print("[OK] 3. RepositorioSQLite.crear_respaldo() genero copia valida (" + str(ruta_bak.stat().st_size) + " bytes)")
        else:
            print("[FAIL] 3. Fallo crear_respaldo()")
            fallos = fallos + 1

        # Prueba 4: Admision atomica FIFO sin huerfanas + purga de 5 min sin caducar PENDIENTE
        gs = GestorSolicitudes(retencion_seg=0.15)
        cola = ColaEscriturasFIFO()
        ad1, sid1 = cola.admitir_solicitud({"operacion": "POST", "entidad": "ciudades"}, gs)
        cola.cerrar_admision()
        ad2, sid2 = cola.admitir_solicitud({"operacion": "POST", "entidad": "ciudades"}, gs)
        time.sleep(0.2)
        purgadas_pend = gs.purgar_solicitudes_vencidas()
        s1_aun = gs.consultar_solicitud(sid1)
        gs.actualizar_estado(sid1, "COMPLETADA", {"resultado": "REGISTRO_EXITOSO"})
        time.sleep(0.2)
        purgadas_fin = gs.purgar_solicitudes_vencidas()
        s1_exp = gs.consultar_solicitud(sid1)
        if ad1 and (not ad2) and sid2 is None and purgadas_pend == 0 and s1_aun is not None and purgadas_fin == 1 and s1_exp is None:
            print("[OK] 4. Admision atomica FIFO (0 huerfanas al cerrar) y purga de finalizadas sin caducar PENDIENTE")
        else:
            print("[FAIL] 4. Fallo admision atomica o purga de GestorSolicitudes")
            fallos = fallos + 1

        # Prueba 5: ServidorApiPERA en puerto temporal (instancia unica, INICIANDO_GRACIA y 12 endpoints)
        puerto_test = _obtener_puerto_libre_prueba()
        srv = ServidorApiPERA(
            host=HOST_LOCAL,
            puerto=puerto_test,
            ventana_gracia_seg=2.0,
            timeout_heartbeat_seg=2.0,
            max_lote_bytes=MAX_LOTE_BYTES_DEFECTO,
            ruta_bd_personalizada=ruta_bd_tmp,
        )
        arranco_1 = srv.iniciar_servidor(bloqueante=False)
        hilo_http = threading.Thread(
            target=srv.httpd.serve_forever,
            kwargs={"poll_interval": 0.1},
            daemon=True,
        )
        hilo_http.start()

        srv_dup = ServidorApiPERA(
            host=HOST_LOCAL,
            puerto=puerto_test,
            ruta_bd_personalizada=ruta_bd_tmp,
        )
        arranco_dup = srv_dup.iniciar_servidor(bloqueante=False)

        cod_h0, body_h0 = _peticion_http_prueba(puerto_test, "GET", "/health")
        if arranco_1 and (not arranco_dup) and cod_h0 == 200 and body_h0.get("estado") == "INICIANDO_GRACIA":
            print("[OK] 5. Instancia unica en 127.0.0.1:" + str(puerto_test) + " y ventana INICIANDO_GRACIA OK")
        else:
            print("[FAIL] 5. Fallo instancia unica o estado INICIANDO_GRACIA")
            fallos = fallos + 1

        # Prueba 6: Registro cpp=ACTIVO, heartbeat, GET /api/datos paginado + filtro valido 200 e invalido 400
        cod_in, body_in = _peticion_http_prueba(puerto_test, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})
        cod_hb, _ = _peticion_http_prueba(puerto_test, "POST", "/api/aplicativos/heartbeat", {"aplicativo": "cpp"})
        cod_h1, body_h1 = _peticion_http_prueba(puerto_test, "GET", "/health")
        cod_g1, body_g1 = _peticion_http_prueba(
            puerto_test, "GET", "/api/datos?entidad=ciudades&tipo_vertice=CAPITAL&limite=10&desplazamiento=0"
        )
        cod_gbad, _ = _peticion_http_prueba(
            puerto_test, "GET", "/api/datos?entidad=ciudades&campo_ilegal=1"
        )
        cod_geom, body_geom = _peticion_http_prueba(
            puerto_test, "GET", "/api/datos?entidad=geometrias_tramos&limite=50&desplazamiento=0"
        )
        if (
            cod_in == 200
            and body_in.get("estado_aplicativo") == "ACTIVO"
            and cod_hb == 200
            and cod_h1 == 200
            and body_h1.get("estado") == "OK"
            and cod_g1 == 200
            and body_g1.get("total") == 32
            and len(body_g1.get("registros", [])) == 10
            and cod_gbad == 400
            and cod_geom == 200
            and body_geom.get("total") == 148
        ):
            print("[OK] 6. Ciclo iniciar/heartbeat, GET /api/datos paginado (total=32, 148 geom) y rechazo 400 OK")
        else:
            print("[FAIL] 6. Fallo endpoints GET/iniciar/heartbeat/filtros")
            fallos = fallos + 1

        # Prueba 7: Escrituras FIFO (POST, DUPLICADO sin tocar revision, PUT, DELETE con tombstone, 404)
        _, s_rev0 = _peticion_http_prueba(puerto_test, "GET", "/api/sincronizacion/estado")
        rev0 = int(s_rev0["revision_datos"])
        ciudad_nueva = {
            "id_ciudad": 995001,
            "nombre": "Puerto Fase4A",
            "departamento": "Cesar",
            "tipo_vertice": "INTERSECCION",
            "latitud": 9.85,
            "longitud": -73.75,
            "estado_conectividad": "CONECTADA_TRONCAL",
            "fuente_coordenadas": "TEST_4A",
            "activo": 1,
        }
        c_p1, b_p1 = _peticion_http_prueba(puerto_test, "POST", "/api/datos", {"entidad": "ciudades", "datos": ciudad_nueva})
        r_p1 = _esperar_solicitud_prueba(puerto_test, b_p1["id_solicitud"])
        rev1 = int(r_p1["revision_datos"])

        c_dup, b_dup = _peticion_http_prueba(puerto_test, "POST", "/api/datos", {"entidad": "ciudades", "datos": ciudad_nueva})
        r_dup = _esperar_solicitud_prueba(puerto_test, b_dup["id_solicitud"])
        rev_dup = int(r_dup["revision_datos"])

        ciudad_edit = dict(ciudad_nueva)
        ciudad_edit["nombre"] = "Puerto Fase4A Editado"
        c_put, b_put = _peticion_http_prueba(
            puerto_test, "PUT", "/api/datos", {"entidad": "ciudades", "id": 995001, "datos": ciudad_edit}
        )
        r_put = _esperar_solicitud_prueba(puerto_test, b_put["id_solicitud"])

        c_del, b_del = _peticion_http_prueba(puerto_test, "DELETE", "/api/datos?entidad=ciudades&id=995001")
        r_del = _esperar_solicitud_prueba(puerto_test, b_del["id_solicitud"])

        c_404, _ = _peticion_http_prueba(puerto_test, "GET", "/api/solicitudes/no-existe-4a")

        if (
            c_p1 == 202
            and r_p1.get("resultado") == "REGISTRO_EXITOSO"
            and rev1 == rev0 + 1
            and c_dup == 202
            and r_dup.get("resultado") == "DUPLICADO"
            and rev_dup == rev1
            and c_put == 202
            and r_put.get("resultado") == "MODIFICACION_EXITOSA"
            and c_del == 202
            and r_del.get("resultado") == "ELIMINACION_EXITOSA"
            and c_404 == 404
        ):
            print("[OK] 7. CRUD FIFO + atomicidad revision_datos (POST/DUPLICADO/PUT/DELETE/404) OK")
        else:
            print("[FAIL] 7. Fallo CRUD FIFO o atomicidad de revision_datos")
            fallos = fallos + 1

        # Prueba 8 (Correccion historica A conservada): POST /api/datos/lote
        _, s_rev_l = _peticion_http_prueba(puerto_test, "GET", "/api/sincronizacion/estado")
        rev_antes_lote = int(s_rev_l["revision_datos"])

        lote_temp_neg = {
            "revision_base": rev_antes_lote,
            "colecciones": {
                "combustibles": [
                    {
                        "id_combustible": -1,
                        "nombre": "Biocombustible Prueba 4A",
                        "precio_cop_litro": 3500.0,
                        "unidad_origen": "LITRO",
                        "fecha_actualizacion": "2026-11-23",
                        "fuente": "TEST_4A",
                        "estado_dato": "ESTIMACION_TECNICA",
                    }
                ],
                "perfiles_vehiculares": [
                    {
                        "id_perfil": -1,
                        "nombre": "Perfil Bio 4A",
                        "id_combustible": -1,
                        "rendimiento_km_l": 14.0,
                        "categoria_peaje_sugerida": "LIVIANO_2E",
                        "fuente_rendimiento": "ESTIMACION_TECNICA",
                        "activo": 1,
                    }
                ],
                "ciudades": [],
                "tramos_viales": [],
                "peajes": [],
                "tarifas_peaje": [],
                "tramo_peajes": [],
                "historial_consultas": [],
            },
        }
        c_l1, b_l1 = _peticion_http_prueba(puerto_test, "POST", "/api/datos/lote", lote_temp_neg)
        r_l1 = _esperar_solicitud_prueba(puerto_test, b_l1["id_solicitud"])
        rev_tras_l1 = int(r_l1["revision_datos"])

        lote_ident = {
            "revision_base": rev_tras_l1,
            "colecciones": {
                "combustibles": [
                    {
                        "id_combustible": 1,
                        "nombre": "Gasolina Corriente",
                        "precio_cop_litro": 4196.64,
                        "unidad_origen": "GALON_US",
                        "fecha_actualizacion": "2026-11-01",
                        "fuente": "CREG / MinMinas (PVP 13 ciudades - 15886 COP/gal US)",
                        "estado_dato": "OFICIAL",
                    }
                ]
            },
        }
        c_l2, b_l2 = _peticion_http_prueba(puerto_test, "POST", "/api/datos/lote", lote_ident)
        r_l2 = _esperar_solicitud_prueba(puerto_test, b_l2["id_solicitud"])
        rev_tras_l2 = int(r_l2["revision_datos"])

        lote_conf_id = {
            "revision_base": rev_tras_l2,
            "colecciones": {
                "combustibles": [
                    {
                        "id_combustible": 1,
                        "nombre": "Combustible Distinto Colision",
                        "precio_cop_litro": 5000.0,
                        "unidad_origen": "LITRO",
                        "fecha_actualizacion": "2026-11-23",
                        "fuente": "TEST_4A",
                        "estado_dato": "ESTIMACION_TECNICA",
                    }
                ]
            },
        }
        c_lcid, b_lcid = _peticion_http_prueba(puerto_test, "POST", "/api/datos/lote", lote_conf_id)
        r_lcid = _esperar_solicitud_prueba(puerto_test, b_lcid["id_solicitud"])
        rev_tras_lcid = int(r_lcid["revision_datos"])

        lote_tomb = {
            "revision_base": rev0,
            "colecciones": {"ciudades": [ciudad_edit]},
        }
        c_l3, b_l3 = _peticion_http_prueba(puerto_test, "POST", "/api/datos/lote", lote_tomb)
        r_l3 = _esperar_solicitud_prueba(puerto_test, b_l3["id_solicitud"])
        rev_tras_l3 = int(r_l3["revision_datos"])

        srv.max_lote_bytes = 64
        c_413, _ = _peticion_http_prueba(puerto_test, "POST", "/api/datos/lote", lote_temp_neg)
        srv.max_lote_bytes = MAX_LOTE_BYTES_DEFECTO

        if (
            c_l1 == 202
            and r_l1.get("resultado") == "REGISTRO_EXITOSO"
            and r_l1.get("detalle", {}).get("insertados") == 2
            and rev_tras_l1 == rev_antes_lote + 1
            and c_l2 == 202
            and r_l2.get("detalle", {}).get("identicos") == 1
            and rev_tras_l2 == rev_tras_l1
            and c_lcid == 202
            and r_lcid.get("resultado") == "CONFLICTO_IDENTIDAD"
            and rev_tras_lcid == rev_tras_l2
            and c_l3 == 202
            and r_l3.get("resultado") == "CONFLICTO_ELIMINACION_CONCURRENTE"
            and rev_tras_l3 == rev_tras_lcid
            and c_413 == 413
        ):
            print("[OK] 8. POST /api/datos/lote (remapeo IDs negativos, lote identico, CONFLICTO_IDENTIDAD, tombstone/ROLLBACK y 413) OK")
        else:
            print("[FAIL] 8. Fallo POST /api/datos/lote o 413: " + str((r_l1, r_l2, r_lcid, r_l3, c_413)))
            fallos = fallos + 1

        # Prueba 9: Apagado controlado autonomo al notificar cpp=INACTIVO (503 / cierre limpio)
        cod_est, _ = _peticion_http_prueba(
            puerto_test, "POST", "/api/aplicativos/estado", {"aplicativo": "cpp", "estado": "INACTIVO"}
        )
        espera_apagado = 0
        apagado_ok = False
        while espera_apagado < 30 and not apagado_ok:
            if srv.ciclo_vida.esta_apagandose() and not srv.cola_fifo.esta_admision_abierta():
                apagado_ok = True
            else:
                time.sleep(0.1)
            espera_apagado = espera_apagado + 1
        hilo_http.join(timeout=5.0)
        srv.cerrar_en_prueba()

        if cod_est == 200 and apagado_ok and srv.gestor_solicitudes.contar_pendientes_o_procesando() == 0:
            print("[OK] 9. Apagado controlado autonomo (SHUTTING_DOWN, drenado FIFO, 0 huerfanas) OK")
        else:
            print("[FAIL] 9. Fallo apagado controlado autonomo")
            fallos = fallos + 1

        # N-10: Verificacion de integridad referencial, tarifas -1, peajes georreferenciados y BD real Persistencia/pera.db (solo lectura)
        conn_chk = sqlite3.connect(str(ruta_bd_tmp))
        try:
            fk_errs = conn_chk.execute("PRAGMA foreign_key_check;").fetchall()
            int_chk = conn_chk.execute("PRAGMA integrity_check;").fetchone()[0]
            tar_neg1 = conn_chk.execute("SELECT COUNT(*) FROM tarifas_peaje WHERE valor_cop = -1").fetchone()[0]
            pj_con_coord = conn_chk.execute("SELECT COUNT(*) FROM peajes WHERE latitud IS NOT NULL AND longitud IS NOT NULL").fetchone()[0]
            pj_sin_coord = conn_chk.execute("SELECT COUNT(*) FROM peajes WHERE latitud IS NULL OR longitud IS NULL").fetchone()[0]
        finally:
            conn_chk.close()
        repo.cerrar_conexiones()

        bd_real_ok = False
        if ruta_esperada.exists():
            conn_real = sqlite3.connect("file:" + str(ruta_esperada) + "?mode=ro", uri=True)
            try:
                fk_real = conn_real.execute("PRAGMA foreign_key_check;").fetchall()
                int_real = conn_real.execute("PRAGMA integrity_check;").fetchone()[0]
                sem_real = conn_real.execute(
                    "SELECT valor FROM metadatos_sistema WHERE clave = 'semilla_importada'"
                ).fetchone()
                c_ciu_r = conn_real.execute("SELECT COUNT(*) FROM ciudades").fetchone()[0]
                c_tr_r = conn_real.execute("SELECT COUNT(*) FROM tramos_viales").fetchone()[0]
                c_geo_r = conn_real.execute("SELECT COUNT(*) FROM geometrias_tramos").fetchone()[0]
                c_pj_geo_r = conn_real.execute(
                    "SELECT COUNT(*) FROM peajes WHERE latitud IS NOT NULL AND longitud IS NOT NULL"
                ).fetchone()[0]
                bd_real_ok = (
                    len(fk_real) == 0
                    and str(int_real).lower() == "ok"
                    and sem_real is not None
                    and str(sem_real[0]) == "1"
                    and c_ciu_r == 87
                    and c_tr_r == 148
                    and c_geo_r == 148
                    and c_pj_geo_r == 99
                )
            finally:
                conn_real.close()

        n10_ok = (
            len(fk_errs) == 0
            and str(int_chk).lower() == "ok"
            and tar_neg1 >= 1
            and pj_con_coord == 99
            and pj_sin_coord == 0
            and bd_real_ok
        )
        if n10_ok:
            print(
                "[OK] 10. Integridad nacional (FK=0, integrity_check=ok, tarifas -1="
                + str(tar_neg1)
                + ", peajes coords="
                + str(pj_con_coord)
                + "/99, NULL="
                + str(pj_sin_coord)
                + ") y Persistencia/pera.db real integra"
            )
        else:
            print("[FAIL] 10. Fallo verificacion de integridad nacional o Persistencia/pera.db real")
            fallos = fallos + 1

    print(
        "=== RESULTADO NIVEL 2 (ACEPTACION NACIONAL): "
        + str(total_pruebas - fallos)
        + "/"
        + str(total_pruebas)
        + " OK (fallos="
        + str(fallos)
        + ") ==="
    )
    return fallos


def ejecutar_pruebas_fase4a():
    """Ejecuta Nivel 1 (pruebas aisladas) y Nivel 2 (aceptacion nacional) por separado."""
    print("=== AUTOVERIFICACION ETAPA 4 - FASE 4A (NIVEL 1 AISLADAS + NIVEL 2 NACIONAL) ===")
    fallos_n1 = ejecutar_pruebas_nivel1_aisladas()
    fallos_n2 = ejecutar_pruebas_nivel2_nacional()
    total_fallos = fallos_n1 + fallos_n2
    total_ok = (12 - fallos_n1) + (10 - fallos_n2)
    print(
        "=== RESULTADO GLOBAL FASE 4A: "
        + str(total_ok)
        + "/22 OK (Nivel 1 fallos="
        + str(fallos_n1)
        + ", Nivel 2 fallos="
        + str(fallos_n2)
        + ") ==="
    )
    return total_fallos


# ============================================================================
# SECCION 8: CLIENTE HTTP PYTHON (ClienteHTTPPython — SOLO BIBLIOTECA ESTANDAR)
# ============================================================================

BACKOFF_SHUTDOWN_MAX_REINTENTOS = 10
BACKOFF_SHUTDOWN_PAUSA_SEG = 0.5
INTERVALO_HEARTBEAT_CLIENTE_SEG = 5.0
DESCARGA_MAX_REINTENTOS_REV = 5
GALON_US_A_LITROS = 3.785411784

CLASES_FISICAS_VALIDAS = (
    "LIVIANO_2E",
    "BUS_2E",
    "CAMION_2E_PEQUENO",
    "CAMION_2E_GRANDE",
    "CARGA_3_4E",
    "CARGA_5E",
    "CARGA_6E",
)
CLASES_FISICAS_CARGA = (
    "CAMION_2E_PEQUENO",
    "CAMION_2E_GRANDE",
    "CARGA_3_4E",
    "CARGA_5E",
    "CARGA_6E",
)
ESQUEMA_NO_RECONOCIDO = 0
ESQUEMA_5_CAT = 1
ESQUEMA_7_CAT = 2
ESQUEMA_7_SUB_II = 3
EVIDENCIA_NO_VERIFICADA = 0
EVIDENCIA_ADOPTADA_MVP = 1
EVIDENCIA_VERIFICADA_OFICIAL = 2


class ClienteHTTPPython:
    """Cliente HTTP local hacia 127.0.0.1 sin acceso directo a SQLite ni PySide6."""

    def __init__(self, host=HOST_LOCAL, puerto=PUERTO_LOCAL_DEFECTO):
        self.host = str(host)
        self.puerto = int(puerto)
        self._evento_detener_hb = threading.Event()
        self._hilo_hb = None
        self._conectado_activo = False

    def _url_base(self):
        """Construye el prefijo URL local http://127.0.0.1:<puerto>."""
        return "http://" + self.host + ":" + str(self.puerto)

    def ejecutar_peticion(self, metodo, ruta, cuerpo_dict=None, timeout=8.0):
        """Ejecuta una peticion HTTP JSON y retorna (alcanzable, codigo_http, dict)."""
        url = self._url_base() + ruta
        datos_bytes = None
        cabeceras = {}
        if cuerpo_dict is not None:
            if isinstance(cuerpo_dict, bytes):
                datos_bytes = cuerpo_dict
            else:
                datos_bytes = json.dumps(cuerpo_dict, ensure_ascii=False).encode("utf-8")
            cabeceras["Content-Type"] = "application/json; charset=utf-8"

        req = urllib.request.Request(url, data=datos_bytes, headers=cabeceras, method=metodo)
        alcanzable = False
        codigo = 0
        respuesta = {}
        try:
            with urllib.request.urlopen(req, timeout=float(timeout)) as resp:
                alcanzable = True
                codigo = int(resp.status)
                crudo = resp.read().decode("utf-8")
                if crudo:
                    respuesta = json.loads(crudo)
        except urllib.error.HTTPError as err:
            alcanzable = True
            codigo = int(err.code)
            try:
                crudo_err = err.read().decode("utf-8")
                if crudo_err:
                    respuesta = json.loads(crudo_err)
            except (ValueError, OSError):
                respuesta = {}
        except (urllib.error.URLError, OSError, ValueError):
            alcanzable = False
            codigo = 0
            respuesta = {}
        return (alcanzable, codigo, respuesta)

    def consultar_health(self, timeout_seg=2.0):
        """Consulta GET /health y devuelve dict estructurado de disponibilidad."""
        alcanzable, codigo, body = self.ejecutar_peticion("GET", "/health", None, float(timeout_seg))
        return {
            "alcanzable": alcanzable,
            "codigo_http": codigo,
            "estado": str(body.get("estado", "")),
            "state_cpp": str(body.get("state_cpp", "")),
            "state_py": str(body.get("state_py", "")),
        }

    def _lanzar_proceso_oculto(self, comando):
        """Lanza un subproceso desacoplado sin ventana de consola en Windows."""
        lanzado = False
        flags = 0
        if os.name == "nt":
            flags = 0x08000000  # CREATE_NO_WINDOW
        try:
            subprocess.Popen(
                comando,
                cwd=str(resolver_raiz_proyecto()),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
            lanzado = True
        except OSError:
            lanzado = False
        return lanzado

    def _esperar_disponibilidad_health(self, max_intentos):
        """Espera hasta que GET /health responda 200 OK o INICIANDO_GRACIA."""
        disponible = False
        intento = 0
        while intento < int(max_intentos) and not disponible:
            time.sleep(BACKOFF_SHUTDOWN_PAUSA_SEG)
            salud = self.consultar_health()
            if (
                salud["alcanzable"]
                and salud["codigo_http"] == 200
                and salud["estado"] in ("OK", "INICIANDO_GRACIA")
            ):
                disponible = True
            intento = intento + 1
        return disponible

    def lanzar_backend_local(self):
        """Lanza PERA.exe --api (ruta principal) o DLDD-MAFF-JDLA.py --api (respaldo)."""
        disponible = False
        origen = ""
        raiz = resolver_raiz_proyecto()
        ruta_exe_dir = raiz / "PERA_App" / "PERA.exe"
        ruta_exe_raiz = raiz / "PERA.exe"
        ruta_exe = ruta_exe_raiz
        if ruta_exe_dir.exists() and ruta_exe_dir.is_file():
            ruta_exe = ruta_exe_dir
        ruta_py = raiz / "Aplicativo_de_Python" / "DLDD-MAFF-JDLA.py"
        args_puerto = ["--api", "--puerto", str(self.puerto)]

        if ruta_exe.exists() and ruta_exe.is_file():
            if self._lanzar_proceso_oculto([str(ruta_exe)] + args_puerto):
                if self._esperar_disponibilidad_health(24):
                    disponible = True
                    origen = "PERA.exe --api"

        if not disponible and ruta_py.exists() and ruta_py.is_file():
            ejecutable_py = sys.executable
            if getattr(sys, "frozen", False):
                ejecutable_py = "python"
            if self._lanzar_proceso_oculto([ejecutable_py, str(ruta_py)] + args_puerto):
                if self._esperar_disponibilidad_health(20):
                    disponible = True
                    origen = "DLDD-MAFF-JDLA.py --api"

        return (disponible, origen)

    def asegurar_backend_disponible(self):
        """Garantiza backend disponible manejando SHUTTING_DOWN (503) con backoff."""
        disponible = False
        fue_lanzado = False
        mensaje = ""

        salud = self.consultar_health()
        if (
            salud["alcanzable"]
            and salud["codigo_http"] == 200
            and salud["estado"] in ("OK", "INICIANDO_GRACIA")
        ):
            disponible = True
            mensaje = "Backend local activo en " + self.host + ":" + str(self.puerto)
        else:
            if salud["alcanzable"] and (
                salud["codigo_http"] == 503 or salud["estado"] == "SHUTTING_DOWN"
            ):
                intento = 0
                esperando = True
                while intento < BACKOFF_SHUTDOWN_MAX_REINTENTOS and esperando:
                    time.sleep(BACKOFF_SHUTDOWN_PAUSA_SEG)
                    salud = self.consultar_health()
                    if not salud["alcanzable"]:
                        esperando = False
                    elif (
                        salud["codigo_http"] == 200
                        and salud["estado"] in ("OK", "INICIANDO_GRACIA")
                    ):
                        disponible = True
                        esperando = False
                        mensaje = "Backend disponible tras espera de apagado"
                    intento = intento + 1

            if not disponible:
                lanzado_ok, origen = self.lanzar_backend_local()
                if lanzado_ok:
                    disponible = True
                    fue_lanzado = True
                    mensaje = "Backend local iniciado automaticamente (" + origen + ")"
                else:
                    mensaje = "No fue posible iniciar ni conectar el backend local --api"
        return (disponible, fue_lanzado, mensaje)

    def iniciar_aplicativo(self):
        """Registra py = ACTIVO en POST /api/aplicativos/iniciar."""
        alc, cod, _ = self.ejecutar_peticion(
            "POST", "/api/aplicativos/iniciar", {"aplicativo": "py"}, 4.0
        )
        ok = alc and cod == 200
        if ok:
            self._conectado_activo = True
        return ok

    def enviar_heartbeat(self):
        """Envia POST /api/aplicativos/heartbeat para py."""
        alc, cod, _ = self.ejecutar_peticion(
            "POST", "/api/aplicativos/heartbeat", {"aplicativo": "py"}, 3.0
        )
        return alc and cod == 200

    def notificar_inactivo(self):
        """Notifica py = INACTIVO en POST /api/aplicativos/estado."""
        self.detener_heartbeat_fondo()
        alc, cod, _ = self.ejecutar_peticion(
            "POST",
            "/api/aplicativos/estado",
            {"aplicativo": "py", "estado": "INACTIVO"},
            4.0,
        )
        self._conectado_activo = False
        return alc and cod == 200

    def _bucle_heartbeat(self, intervalo_seg):
        """Hilo daemon que renueva el heartbeat de py periodicamente."""
        continuar = True
        while continuar:
            detenido = self._evento_detener_hb.wait(float(intervalo_seg))
            if detenido:
                continuar = False
            else:
                self.enviar_heartbeat()

    def iniciar_heartbeat_fondo(self, intervalo_seg=INTERVALO_HEARTBEAT_CLIENTE_SEG):
        """Arranca el hilo de heartbeat periodico para modo persistente."""
        self.detener_heartbeat_fondo()
        self._evento_detener_hb.clear()
        self._hilo_hb = threading.Thread(
            target=self._bucle_heartbeat,
            args=(float(intervalo_seg),),
            name="HeartbeatClientePythonPERA",
            daemon=True,
        )
        self._hilo_hb.start()

    def detener_heartbeat_fondo(self):
        """Detiene limpiamente el hilo de heartbeat de fondo."""
        self._evento_detener_hb.set()
        if self._hilo_hb is not None and self._hilo_hb.is_alive():
            if threading.current_thread() is not self._hilo_hb:
                self._hilo_hb.join(timeout=2.0)
        self._hilo_hb = None

    def consultar_estado_sincronizacion(self):
        """Consulta GET /api/sincronizacion/estado y devuelve (ok, revision, timestamp)."""
        alc, cod, body = self.ejecutar_peticion("GET", "/api/sincronizacion/estado", None, 3.0)
        ok = False
        rev = 0
        ts = ""
        if alc and cod == 200 and "revision_datos" in body:
            ok_r, rev_int = convertir_entero_estricto(body.get("revision_datos"))
            if ok_r:
                ok = True
                rev = rev_int
                ts = str(body.get("timestamp", ""))
        return (ok, rev, ts)

    def consultar_estado_cola(self):
        """Consulta GET /api/cola/estado y devuelve (ok, dict_estado)."""
        alc, cod, body = self.ejecutar_peticion("GET", "/api/cola/estado", None, 3.0)
        ok = alc and cod == 200 and isinstance(body, dict)
        return (ok, body)

    def descargar_entidad_paginada(self, entidad, filtros=None, limite=LIMITE_PAGINACION_DEFECTO):
        """Descarga todos los registros de una entidad paginando GET /api/datos."""
        ok = True
        acumulados = []
        limite_ef = int(limite)
        if limite_ef < 1:
            limite_ef = 1
        elif limite_ef > LIMITE_PAGINACION_MAX:
            limite_ef = LIMITE_PAGINACION_MAX

        desplazamiento = 0
        total_esperado = -1
        continuar = True

        while continuar and ok:
            params = [("entidad", str(entidad))]
            if isinstance(filtros, dict):
                for fk, fv in filtros.items():
                    params.append((str(fk), str(fv)))
            params.append(("limite", str(limite_ef)))
            params.append(("desplazamiento", str(desplazamiento)))
            ruta = "/api/datos?" + urllib.parse.urlencode(params)
            alc, cod, body = self.ejecutar_peticion("GET", ruta, None, 8.0)
            if alc and cod == 200 and isinstance(body.get("registros"), list):
                total_esperado = int(body.get("total", 0))
                lote_regs = body["registros"]
                for r in lote_regs:
                    acumulados.append(r)
                if len(acumulados) >= total_esperado or len(lote_regs) == 0:
                    continuar = False
                else:
                    desplazamiento = desplazamiento + len(lote_regs)
            else:
                ok = False

        if ok and total_esperado >= 0:
            ok = len(acumulados) == total_esperado
        return (ok, acumulados)

    def descargar_todo_consistente(self, incluir_geometrias=True):
        """Protocolo de descarga paginada completa verificando revision_datos antes y despues."""
        entidades = list(ORDEN_TOPOLOGICO_LOTE)
        if incluir_geometrias:
            entidades.append("geometrias_tramos")

        exito = False
        revision_final = 0
        paquete = {}
        mensaje = ""

        intento = 0
        while intento < DESCARGA_MAX_REINTENTOS_REV and not exito:
            ok_r1, rev_antes, _ = self.consultar_estado_sincronizacion()
            if ok_r1:
                temp_paq = {}
                descarga_ok = True
                idx_e = 0
                while idx_e < len(entidades) and descarga_ok:
                    ent = entidades[idx_e]
                    ok_ent, regs = self.descargar_entidad_paginada(ent)
                    if ok_ent:
                        temp_paq[ent] = regs
                    else:
                        descarga_ok = False
                    idx_e = idx_e + 1

                if descarga_ok:
                    ok_r2, rev_despues, _ = self.consultar_estado_sincronizacion()
                    if ok_r2 and rev_antes == rev_despues:
                        exito = True
                        revision_final = rev_despues
                        paquete = temp_paq
                        mensaje = "Descarga completa y consistente (rev. " + str(rev_despues) + ")"
                    else:
                        mensaje = "revision_datos cambio durante descarga; reintentando"
                else:
                    mensaje = "Fallo al descargar entidades paginadas desde /api/datos"
            else:
                mensaje = "No se pudo consultar /api/sincronizacion/estado"
            intento = intento + 1

        return (exito, revision_final, paquete, mensaje)

    def consultar_solicitud(self, id_solicitud):
        """Consulta GET /api/solicitudes/{id} y retorna (ok, codigo_http, dict)."""
        ruta = "/api/solicitudes/" + urllib.parse.quote(str(id_solicitud), safe="")
        alc, cod, body = self.ejecutar_peticion("GET", ruta, None, 4.0)
        return (alc and cod == 200, cod, body)

    def esperar_resultado_definitivo(self, id_solicitud, max_intentos=120, pausa_seg=0.05):
        """Hace polling de GET /api/solicitudes/{id} hasta estado final definitivo."""
        estado_final = {
            "consulta_ok": False,
            "codigo_http": 0,
            "id_solicitud": str(id_solicitud),
            "estado": "ERROR",
            "resultado": "ERROR",
            "revision_datos": None,
            "detalle": {},
        }
        intento = 0
        esperando = True
        while intento < int(max_intentos) and esperando:
            ok, cod, body = self.consultar_solicitud(id_solicitud)
            estado_final["codigo_http"] = cod
            if not ok:
                esperando = False
            else:
                estado_final["consulta_ok"] = True
                estado_final["operacion"] = body.get("operacion", "")
                estado_final["entidad"] = body.get("entidad", "")
                estado_final["estado"] = str(body.get("estado", ""))
                estado_final["resultado"] = str(body.get("resultado", ""))
                estado_final["revision_datos"] = body.get("revision_datos")
                estado_final["detalle"] = body.get("detalle", {})
                if estado_final["estado"] in ("COMPLETADA", "DUPLICADA", "ERROR"):
                    esperando = False
                else:
                    time.sleep(float(pausa_seg))
            intento = intento + 1
        return estado_final

    def _enviar_escritura_fifo(self, metodo, ruta, cuerpo_dict=None):
        """Envia escritura a cola FIFO (espera 202) y resuelve su resultado definitivo."""
        alc, cod, body = self.ejecutar_peticion(metodo, ruta, cuerpo_dict, 15.0)
        res = {
            "consulta_ok": False,
            "codigo_http": cod,
            "id_solicitud": "",
            "estado": "ERROR",
            "resultado": "ERROR",
            "revision_datos": None,
            "detalle": {},
        }
        if alc:
            if cod == 202 and "id_solicitud" in body:
                res = self.esperar_resultado_definitivo(body["id_solicitud"])
            else:
                res["detalle"] = body
                res["resultado"] = str(body.get("codigo", "ERROR"))
        else:
            res["detalle"] = {"mensaje": "No fue posible comunicarse con el backend local"}
        return res

    def enviar_post(self, entidad, datos):
        """Envia POST /api/datos hacia cola FIFO y espera resultado definitivo."""
        return self._enviar_escritura_fifo("POST", "/api/datos", {"entidad": entidad, "datos": datos})

    def enviar_put(self, entidad, identificador, datos):
        """Envia PUT /api/datos hacia cola FIFO y espera resultado definitivo."""
        return self._enviar_escritura_fifo(
            "PUT", "/api/datos", {"entidad": entidad, "id": int(identificador), "datos": datos}
        )

    def enviar_delete(self, entidad, identificador):
        """Envia DELETE /api/datos hacia cola FIFO y espera resultado definitivo."""
        ruta = (
            "/api/datos?entidad="
            + urllib.parse.quote(str(entidad), safe="")
            + "&id="
            + str(int(identificador))
        )
        return self._enviar_escritura_fifo("DELETE", ruta, None)

    def enviar_delete_tramo_peaje(self, id_tramo, id_peaje):
        """Envia DELETE compuesto de tramo_peajes hacia cola FIFO."""
        ruta = (
            "/api/datos?entidad=tramo_peajes&id_tramo="
            + str(int(id_tramo))
            + "&id_peaje="
            + str(int(id_peaje))
        )
        return self._enviar_escritura_fifo("DELETE", ruta, None)

    def enviar_lote(self, paquete_lote):
        """Envia POST /api/datos/lote (guardado masivo) y espera resultado definitivo."""
        return self._enviar_escritura_fifo("POST", "/api/datos/lote", paquete_lote)


# ============================================================================
# SECCION 9: MOTOR DE GRAFOS Y DIJKSTRA PROPIO (GrafoVialPERA — EQUIVALENTE C++98)
# ============================================================================

def convertir_galon_us_a_litro(precio_galon_us):
    """Convierte COP/galon US a la unidad canonica COP/L."""
    resultado = 0.0
    if float(precio_galon_us) > 0.0:
        resultado = float(precio_galon_us) / GALON_US_A_LITROS
    return resultado


def calcular_tiempo_respaldo_min(distancia_km, tipo_via):
    """Estima tiempo en minutos por velocidad referencial INVIAS si falta en CRUD."""
    vel = 50.0
    if tipo_via == "TRONCAL":
        vel = 70.0
    elif tipo_via == "TERCIARIA":
        vel = 30.0
    tiempo = 0.0
    if float(distancia_km) > 0.0:
        tiempo = (float(distancia_km) / vel) * 60.0
    return tiempo


def es_clase_fisica_valida(clase):
    """Verifica pertenencia al catalogo cerrado de 7 clases fisicas MVP."""
    return str(clase) in CLASES_FISICAS_VALIDAS


def es_clase_fisica_carga(clase):
    """Verifica si la clase fisica corresponde a las 5 clases de carga del Perfil 4."""
    return str(clase) in CLASES_FISICAS_CARGA


def requiere_seleccion_obligatoria(perfil):
    """Indica si un perfil vehicular exige elegir clase fisica explicita."""
    cat = str(perfil.get("categoria_peaje_sugerida", ""))
    return cat == "SELECCION_OBLIGATORIA" or (not es_clase_fisica_valida(cat))


def nombre_estado_evidencia(estado_evidencia):
    """Traduce el codigo de evidencia tarifaria a su etiqueta textual oficial."""
    nombre = "NO_VERIFICADA"
    if estado_evidencia == EVIDENCIA_VERIFICADA_OFICIAL:
        nombre = "VERIFICADA_OFICIAL"
    elif estado_evidencia == EVIDENCIA_ADOPTADA_MVP:
        nombre = "ADOPTADA_MVP"
    return nombre


def detectar_esquema_desde_categorias(categorias):
    """Deduce deterministicamente el esquema tarifario de una estacion de peaje."""
    esquema = ESQUEMA_NO_RECONOCIDO
    conjunto = set(categorias)
    if len(conjunto) == 5 and conjunto == {"I", "II", "III", "IV", "V"}:
        esquema = ESQUEMA_5_CAT
    elif len(conjunto) == 7:
        if conjunto == {"I", "II", "III", "IV", "V", "VI", "VII"}:
            esquema = ESQUEMA_7_CAT
        elif conjunto == {"I", "IIA", "IIB", "IIC", "III", "IV", "V"}:
            esquema = ESQUEMA_7_SUB_II
    return esquema


def traducir_clase_fisica_a_categoria(esquema, clase_fisica):
    """Mapea clase fisica MVP a etiqueta tarifaria segun el esquema de la estacion."""
    categoria = ""
    if esquema == ESQUEMA_5_CAT:
        if clase_fisica == "LIVIANO_2E":
            categoria = "I"
        elif clase_fisica in ("BUS_2E", "CAMION_2E_PEQUENO", "CAMION_2E_GRANDE"):
            categoria = "II"
        elif clase_fisica == "CARGA_3_4E":
            categoria = "III"
        elif clase_fisica == "CARGA_5E":
            categoria = "IV"
        elif clase_fisica == "CARGA_6E":
            categoria = "V"
    elif esquema == ESQUEMA_7_CAT:
        mapa_7 = {
            "LIVIANO_2E": "I",
            "BUS_2E": "II",
            "CAMION_2E_PEQUENO": "III",
            "CAMION_2E_GRANDE": "IV",
            "CARGA_3_4E": "V",
            "CARGA_5E": "VI",
            "CARGA_6E": "VII",
        }
        categoria = mapa_7.get(clase_fisica, "")
    elif esquema == ESQUEMA_7_SUB_II:
        mapa_sub = {
            "LIVIANO_2E": "I",
            "BUS_2E": "IIA",
            "CAMION_2E_PEQUENO": "IIB",
            "CAMION_2E_GRANDE": "IIC",
            "CARGA_3_4E": "III",
            "CARGA_5E": "IV",
            "CARGA_6E": "V",
        }
        categoria = mapa_sub.get(clase_fisica, "")
    return categoria


def obtener_estado_evidencia_concesion(concesion, esquema, clase_fisica):
    """Matriz oficial de evidencias de la Seccion 15 (identica a C++98)."""
    estado = EVIDENCIA_NO_VERIFICADA
    if esquema != ESQUEMA_NO_RECONOCIDO and es_clase_fisica_valida(clase_fisica):
        c = normalizar_texto_clave(concesion)
        if "accenorte" in c:
            if clase_fisica == "LIVIANO_2E":
                estado = EVIDENCIA_ADOPTADA_MVP
            else:
                estado = EVIDENCIA_NO_VERIFICADA
        elif "coviandina" in c:
            if clase_fisica in ("CAMION_2E_PEQUENO", "CAMION_2E_GRANDE"):
                estado = EVIDENCIA_VERIFICADA_OFICIAL
            else:
                estado = EVIDENCIA_ADOPTADA_MVP
        elif "covioriente" in c:
            if clase_fisica in (
                "LIVIANO_2E",
                "BUS_2E",
                "CAMION_2E_PEQUENO",
                "CAMION_2E_GRANDE",
            ):
                estado = EVIDENCIA_VERIFICADA_OFICIAL
            else:
                estado = EVIDENCIA_ADOPTADA_MVP
        elif (
            "bts" in c
            or "yuma" in c
            or "autopistas del caribe" in c
            or "ruta costera" in c
            or "sierra mar" in c
        ):
            estado = EVIDENCIA_VERIFICADA_OFICIAL
        else:
            estado = EVIDENCIA_ADOPTADA_MVP
    return estado


class ColaPrioridadMinPERA:
    """Monticulo binario minimo manual con desempate deterministico por menor id_ciudad."""

    def __init__(self):
        self._datos = []

    def esta_vacia(self):
        """Indica si el monticulo no contiene elementos."""
        return len(self._datos) == 0

    def _es_menor(self, nodo_a, nodo_b):
        """Compara (peso, id_ciudad) con tolerancia 1e-9 identica a C++98."""
        menor = False
        if nodo_a[0] < (nodo_b[0] - 1e-9):
            menor = True
        elif abs(nodo_a[0] - nodo_b[0]) <= 1e-9 and nodo_a[1] < nodo_b[1]:
            menor = True
        return menor

    def insertar(self, id_vertice, peso):
        """Inserta un par (peso, id_vertice) preservando propiedad min-heap."""
        self._datos.append((float(peso), int(id_vertice)))
        idx = len(self._datos) - 1
        subir = True
        while idx > 0 and subir:
            padre = (idx - 1) // 2
            if self._es_menor(self._datos[idx], self._datos[padre]):
                tmp = self._datos[idx]
                self._datos[idx] = self._datos[padre]
                self._datos[padre] = tmp
                idx = padre
            else:
                subir = False

    def extraer_minimo(self):
        """Extrae y devuelve el par (peso, id_vertice) minimo."""
        minimo = self._datos[0]
        ultimo = self._datos.pop()
        if len(self._datos) > 0:
            self._datos[0] = ultimo
            idx = 0
            n = len(self._datos)
            bajar = True
            while bajar:
                izq = (2 * idx) + 1
                der = (2 * idx) + 2
                mejor = idx
                if izq < n and self._es_menor(self._datos[izq], self._datos[mejor]):
                    mejor = izq
                if der < n and self._es_menor(self._datos[der], self._datos[mejor]):
                    mejor = der
                if mejor != idx:
                    tmp = self._datos[idx]
                    self._datos[idx] = self._datos[mejor]
                    self._datos[mejor] = tmp
                    idx = mejor
                else:
                    bajar = False
        return minimo


class GrafoVialPERA:
    """Topologia vial dirigida en memoria con proyeccion Gd/Gt/Gc, validacion y carga atomica."""

    def __init__(self):
        self._lock = threading.RLock()
        self.revision_datos = 0
        self.ciudades = {}
        self.tramos = {}
        self.adyacencia = {}
        self.geometrias_tramos = {}
        self.peajes = {}
        self.tarifas = {}
        self.tramo_peajes = []
        self.combustibles = {}
        self.perfiles = {}
        self.historial = []
        self._tarifas_por_peaje = {}
        self._peajes_por_tramo = {}

    def vaciar_todo(self):
        """Limpia todas las estructuras del grafo en memoria."""
        self.ciudades = {}
        self.tramos = {}
        self.adyacencia = {}
        self.geometrias_tramos = {}
        self.peajes = {}
        self.tarifas = {}
        self.tramo_peajes = []
        self.combustibles = {}
        self.perfiles = {}
        self.historial = []
        self._tarifas_por_peaje = {}
        self._peajes_por_tramo = {}

    def reconstruir_indices_y_adyacencia(self):
        """Reconstruye listas de adyacencia dirigidas e indices auxiliares."""
        self.adyacencia = {}
        for id_c in self.ciudades.keys():
            self.adyacencia[id_c] = []

        self._tarifas_por_peaje = {}
        for tar in self.tarifas.values():
            pid = int(tar["id_peaje"])
            if pid not in self._tarifas_por_peaje:
                self._tarifas_por_peaje[pid] = {}
            self._tarifas_por_peaje[pid][str(tar["categoria"])] = tar

        self._peajes_por_tramo = {}
        asocs_ordenadas = sorted(
            self.tramo_peajes,
            key=lambda x: (int(x["id_tramo"]), int(x["orden_en_tramo"]), int(x["id_peaje"])),
        )
        for tp in asocs_ordenadas:
            tid = int(tp["id_tramo"])
            pid = int(tp["id_peaje"])
            if tid not in self._peajes_por_tramo:
                self._peajes_por_tramo[tid] = []
            self._peajes_por_tramo[tid].append(pid)

        for tid in sorted(self.tramos.keys()):
            tr = self.tramos[tid]
            id_o = int(tr["id_origen"])
            if id_o not in self.adyacencia:
                self.adyacencia[id_o] = []
            self.adyacencia[id_o].append(tr)

    def validar_integridad_interna(self):
        """Valida consistencia referencial entre todas las colecciones antes de publicar el grafo."""
        errores = []
        for pid, pf in self.perfiles.items():
            if int(pf["id_combustible"]) not in self.combustibles:
                errores.append(
                    "Perfil " + str(pid) + " referencia combustible inexistente " + str(pf["id_combustible"])
                )
        for tid, tr in self.tramos.items():
            id_o = int(tr["id_origen"])
            id_d = int(tr["id_destino"])
            if id_o not in self.ciudades:
                errores.append("Tramo " + str(tid) + " referencia origen inexistente " + str(id_o))
            if id_d not in self.ciudades:
                errores.append("Tramo " + str(tid) + " referencia destino inexistente " + str(id_d))
            if id_o == id_d:
                errores.append("Tramo " + str(tid) + " tiene origen igual a destino")
            if float(tr["distancia_km"]) <= 0.0 or float(tr["tiempo_estimado_min"]) <= 0.0:
                errores.append("Tramo " + str(tid) + " tiene distancia o tiempo no positivo")
        for gtid in self.geometrias_tramos.keys():
            if int(gtid) not in self.tramos:
                errores.append("Geometria referencia tramo inexistente " + str(gtid))
        for tfid, tar in self.tarifas.items():
            if int(tar["id_peaje"]) not in self.peajes:
                errores.append(
                    "Tarifa " + str(tfid) + " referencia peaje inexistente " + str(tar["id_peaje"])
                )
        for tp in self.tramo_peajes:
            if int(tp["id_tramo"]) not in self.tramos:
                errores.append("Asociacion referencia tramo inexistente " + str(tp["id_tramo"]))
            if int(tp["id_peaje"]) not in self.peajes:
                errores.append("Asociacion referencia peaje inexistente " + str(tp["id_peaje"]))
        return (len(errores) == 0, errores)

    @classmethod
    def construir_desde_paquete_api(cls, paquete, revision_datos=0):
        """Construye y valida una instancia independiente de GrafoVialPERA sin mutar el grafo activo."""
        if not isinstance(paquete, dict):
            raise ValueError("El paquete API debe ser un diccionario valido")
        nuevo = cls()
        nuevo.revision_datos = int(revision_datos)
        for r in paquete.get("combustibles", []):
            cid = int(r["id_combustible"])
            nuevo.combustibles[cid] = {
                "id_combustible": cid,
                "nombre": str(r["nombre"]),
                "precio_cop_litro": float(r["precio_cop_litro"]),
                "unidad_origen": str(r["unidad_origen"]),
                "fecha_actualizacion": str(r["fecha_actualizacion"]),
                "fuente": str(r["fuente"]),
                "estado_dato": str(r["estado_dato"]),
            }
        for r in paquete.get("perfiles_vehiculares", []):
            pid = int(r["id_perfil"])
            nuevo.perfiles[pid] = {
                "id_perfil": pid,
                "nombre": str(r["nombre"]),
                "id_combustible": int(r["id_combustible"]),
                "rendimiento_km_l": float(r["rendimiento_km_l"]),
                "categoria_peaje_sugerida": str(r["categoria_peaje_sugerida"]),
                "fuente_rendimiento": str(r["fuente_rendimiento"]),
                "activo": int(r.get("activo", 1)),
            }
        for r in paquete.get("ciudades", []):
            cid = int(r["id_ciudad"])
            nuevo.ciudades[cid] = {
                "id_ciudad": cid,
                "nombre": str(r["nombre"]),
                "departamento": str(r["departamento"]),
                "tipo_vertice": str(r["tipo_vertice"]),
                "latitud": float(r["latitud"]),
                "longitud": float(r["longitud"]),
                "estado_conectividad": str(r["estado_conectividad"]),
                "fuente_coordenadas": str(r["fuente_coordenadas"]),
                "activo": int(r.get("activo", 1)),
            }
        for r in paquete.get("tramos_viales", []):
            tid = int(r["id_tramo"])
            nuevo.tramos[tid] = {
                "id_tramo": tid,
                "id_origen": int(r["id_origen"]),
                "id_destino": int(r["id_destino"]),
                "nombre_corredor": str(r["nombre_corredor"]),
                "tipo_via": str(r["tipo_via"]),
                "distancia_km": float(r["distancia_km"]),
                "tiempo_estimado_min": float(r["tiempo_estimado_min"]),
                "fuente_datos": str(r["fuente_datos"]),
                "estado_dato": str(r["estado_dato"]),
                "activo": int(r.get("activo", 1)),
            }
        for r in paquete.get("geometrias_tramos", []):
            tid = int(r["id_tramo"])
            try:
                puntos = json.loads(str(r["geometria_json"]))
            except ValueError:
                puntos = []
            nuevo.geometrias_tramos[tid] = {
                "id_tramo": tid,
                "geometria_json": str(r["geometria_json"]),
                "puntos": puntos,
                "fuente_geometria": str(r.get("fuente_geometria", "")),
            }
        for r in paquete.get("peajes", []):
            pid = int(r["id_peaje"])
            lat_v = None
            lon_v = None
            if r.get("latitud") is not None and str(r.get("latitud")).strip() != "":
                lat_v = float(r["latitud"])
            if r.get("longitud") is not None and str(r.get("longitud")).strip() != "":
                lon_v = float(r["longitud"])
            nuevo.peajes[pid] = {
                "id_peaje": pid,
                "nombre": str(r["nombre"]),
                "departamento": str(r["departamento"]),
                "corredor_vial": str(r.get("corredor_vial", "")),
                "concesion": str(r.get("concesion", "")),
                "latitud": lat_v,
                "longitud": lon_v,
                "sentido_cobro": str(r["sentido_cobro"]),
                "fuente": str(r["fuente"]),
                "estado_dato": str(r["estado_dato"]),
                "activo": int(r.get("activo", 1)),
            }
        for r in paquete.get("tarifas_peaje", []):
            tfid = int(r["id_tarifa"])
            nuevo.tarifas[tfid] = {
                "id_tarifa": tfid,
                "id_peaje": int(r["id_peaje"]),
                "categoria": str(r["categoria"]),
                "valor_cop": float(r["valor_cop"]),
                "fecha_vigencia": str(r["fecha_vigencia"]),
                "fuente": str(r["fuente"]),
            }
        for r in paquete.get("tramo_peajes", []):
            nuevo.tramo_peajes.append(
                {
                    "id_tramo": int(r["id_tramo"]),
                    "id_peaje": int(r["id_peaje"]),
                    "orden_en_tramo": int(r.get("orden_en_tramo", 1)),
                }
            )
        for r in paquete.get("historial_consultas", []):
            nuevo.historial.append(
                {
                    "id_consulta": int(r["id_consulta"]),
                    "fecha_hora": str(r["fecha_hora"]),
                    "id_origen": int(r["id_origen"]),
                    "id_destino": int(r["id_destino"]),
                    "criterio": str(r["criterio"]),
                    "id_perfil": int(r["id_perfil"]),
                    "categoria_peaje": str(r["categoria_peaje"]),
                    "distancia_km": float(r["distancia_km"]),
                    "tiempo_min": float(r["tiempo_min"]),
                    "costo_comb_cop": float(r["costo_comb_cop"]),
                    "costo_peajes_cop": float(r["costo_peajes_cop"]),
                    "costo_total_cop": float(r["costo_total_cop"]),
                }
            )
        nuevo.reconstruir_indices_y_adyacencia()
        val_ok, val_errs = nuevo.validar_integridad_interna()
        if not val_ok:
            raise ValueError("Inconsistencia referencial al construir grafo: " + "; ".join(val_errs[:5]))
        return nuevo

    def cargar_desde_paquete_api(self, paquete, revision_datos=0):
        """Construye y valida fuera de linea y publica atomicamente en self bajo RLock."""
        nuevo = GrafoVialPERA.construir_desde_paquete_api(paquete, revision_datos=revision_datos)
        with self._lock:
            self.revision_datos = nuevo.revision_datos
            self.combustibles = nuevo.combustibles
            self.perfiles = nuevo.perfiles
            self.ciudades = nuevo.ciudades
            self.tramos = nuevo.tramos
            self.geometrias_tramos = nuevo.geometrias_tramos
            self.peajes = nuevo.peajes
            self.tarifas = nuevo.tarifas
            self.tramo_peajes = nuevo.tramo_peajes
            self.historial = nuevo.historial
            self.adyacencia = nuevo.adyacencia
            self._tarifas_por_peaje = nuevo._tarifas_por_peaje
            self._peajes_por_tramo = nuevo._peajes_por_tramo

    def cargar_semilla_base_desde_csv(self, ruta_semilla=None):
        """Carga los 8 CSV base de Colombia en memoria (Modo Temporal, 0 historial)."""
        if ruta_semilla is None:
            dir_csv = resolver_raiz_proyecto() / "datos_iniciales"
        else:
            dir_csv = Path(ruta_semilla)

        paquete = {
            "combustibles": [],
            "perfiles_vehiculares": [],
            "ciudades": [],
            "tramos_viales": [],
            "geometrias_tramos": [],
            "peajes": [],
            "tarifas_peaje": [],
            "tramo_peajes": [],
            "historial_consultas": [],
        }
        errores = []
        for nombre_arch, clave_col in ARCHIVOS_SEMILLA_OBLIGATORIOS:
            ruta_arch = dir_csv / nombre_arch
            if not ruta_arch.exists():
                errores.append("CSV ausente: " + nombre_arch)
            else:
                try:
                    with open(str(ruta_arch), "r", encoding="utf-8-sig", newline="") as arch:
                        lector = csv.DictReader(arch, delimiter=";")
                        for fila in lector:
                            paquete[clave_col].append(dict(fila))
                except (OSError, UnicodeDecodeError, csv.Error) as exc:
                    errores.append("Error leyendo " + nombre_arch + ": " + str(exc))

        ok = len(errores) == 0
        if ok:
            self.cargar_desde_paquete_api(paquete)
        return (ok, errores)

    def validar_unicidad_peaje_sentido_memoria(self, id_tramo, id_peaje):
        """Valida la invariante de unicidad de peajes por sentido en memoria."""
        es_valido = False
        mensaje = ""
        peaje = self.peajes.get(int(id_peaje))
        tramo = self.tramos.get(int(id_tramo))
        if peaje is None or tramo is None:
            mensaje = "Tramo o peaje inexistente"
        else:
            asocs = []
            ya_asociado = False
            for tp in self.tramo_peajes:
                if int(tp["id_peaje"]) == int(id_peaje):
                    asocs.append(tp)
                    if int(tp["id_tramo"]) == int(id_tramo):
                        ya_asociado = True
            if ya_asociado:
                mensaje = "DUPLICADO"
            else:
                sentido = str(peaje["sentido_cobro"])
                if sentido == "UNIDIRECCIONAL":
                    if len(asocs) >= 1:
                        mensaje = "Peaje UNIDIRECCIONAL ya asociado a otra arista"
                    else:
                        es_valido = True
                elif sentido == "BIDIRECCIONAL":
                    if len(asocs) >= 2:
                        mensaje = "Peaje BIDIRECCIONAL ya asociado a ambos sentidos"
                    elif len(asocs) == 1:
                        prev_tr = self.tramos.get(int(asocs[0]["id_tramo"]))
                        if (
                            prev_tr is not None
                            and int(prev_tr["id_origen"]) == int(tramo["id_destino"])
                            and int(prev_tr["id_destino"]) == int(tramo["id_origen"])
                        ):
                            es_valido = True
                        else:
                            mensaje = "Peaje BIDIRECCIONAL solo puede asociarse al sentido inverso exacto"
                    else:
                        es_valido = True
                else:
                    mensaje = "sentido_cobro invalido"
        return (es_valido, mensaje)

    def resolver_tarifa_peaje(self, id_peaje, clase_fisica):
        """Resuelve esquema, evidencia y tarifa exacta (Opcion 2, paridad C++98)."""
        res = {
            "esquema": ESQUEMA_NO_RECONOCIDO,
            "categoria_resuelta": "",
            "estado_evidencia": EVIDENCIA_NO_VERIFICADA,
            "tarifa_disponible": False,
            "valor_cop": 0.0,
            "motivo_pendiente": "",
        }
        pj = self.peajes.get(int(id_peaje))
        if pj is None:
            res["motivo_pendiente"] = "Peaje ID " + str(id_peaje) + " inexistente"
        else:
            mapa_cats = self._tarifas_por_peaje.get(int(id_peaje), {})
            cats = list(mapa_cats.keys())
            esquema = detectar_esquema_desde_categorias(cats)
            res["esquema"] = esquema
            if esquema == ESQUEMA_NO_RECONOCIDO:
                res["estado_evidencia"] = EVIDENCIA_NO_VERIFICADA
                res["motivo_pendiente"] = (
                    "Estacion "
                    + pj["nombre"]
                    + " (ID "
                    + str(id_peaje)
                    + "): esquema tarifario incompleto o no reconocido"
                )
            else:
                cat_res = traducir_clase_fisica_a_categoria(esquema, clase_fisica)
                evid = obtener_estado_evidencia_concesion(pj["concesion"], esquema, clase_fisica)
                res["categoria_resuelta"] = cat_res
                res["estado_evidencia"] = evid
                if evid == EVIDENCIA_NO_VERIFICADA:
                    res["motivo_pendiente"] = (
                        "Estacion "
                        + pj["nombre"]
                        + " (ID "
                        + str(id_peaje)
                        + ", "
                        + pj["concesion"]
                        + "): correspondencia NO_VERIFICADA para "
                        + clase_fisica
                        + " -> Cat. "
                        + cat_res
                    )
                else:
                    tar = mapa_cats.get(cat_res)
                    if tar is None or float(tar["valor_cop"]) < 0.0:
                        res["motivo_pendiente"] = (
                            "Estacion "
                            + pj["nombre"]
                            + " (ID "
                            + str(id_peaje)
                            + "): tarifa pendiente o ausente para Cat. "
                            + cat_res
                        )
                    else:
                        res["tarifa_disponible"] = True
                        res["valor_cop"] = float(tar["valor_cop"])
        return res

    def _calcular_costo_combustible_tramo(self, distancia_km, perfil, combustible):
        """Calcula (distancia_km / rendimiento_km_l) * precio_cop_litro."""
        costo = 0.0
        rend = float(perfil["rendimiento_km_l"])
        precio = float(combustible["precio_cop_litro"])
        if float(distancia_km) > 0.0 and rend > 0.0 and precio > 0.0:
            costo = (float(distancia_km) / rend) * precio
        return costo

    def obtener_peso_arista(
        self, tramo, criterio, perfil, combustible, clase_fisica, modo_estricto
    ):
        """Proyecta el peso de arista para DISTANCIA (Gd), TIEMPO (Gt) o COSTO (Gc)."""
        habilitada = False
        peso = -1.0
        if criterio == "DISTANCIA":
            if float(tramo["distancia_km"]) >= 0.0:
                peso = float(tramo["distancia_km"])
                habilitada = True
        elif criterio == "TIEMPO":
            if float(tramo["tiempo_estimado_min"]) >= 0.0:
                peso = float(tramo["tiempo_estimado_min"])
                habilitada = True
        elif criterio == "COSTO":
            costo_comb = self._calcular_costo_combustible_tramo(
                tramo["distancia_km"], perfil, combustible
            )
            suma_peajes = 0.0
            bloqueo_estricto = False
            ids_peajes = self._peajes_por_tramo.get(int(tramo["id_tramo"]), [])
            idx_p = 0
            while idx_p < len(ids_peajes) and not bloqueo_estricto:
                id_pj = ids_peajes[idx_p]
                pj = self.peajes.get(id_pj)
                if pj is not None and int(pj["activo"]) == 1:
                    res_t = self.resolver_tarifa_peaje(id_pj, clase_fisica)
                    if (
                        res_t["tarifa_disponible"]
                        and res_t["estado_evidencia"] != EVIDENCIA_NO_VERIFICADA
                    ):
                        suma_peajes = suma_peajes + float(res_t["valor_cop"])
                    elif modo_estricto:
                        bloqueo_estricto = True
                idx_p = idx_p + 1
            if not bloqueo_estricto:
                peso = costo_comb + suma_peajes
                habilitada = peso >= 0.0
        return (habilitada, peso)

    def ejecutar_dijkstra(
        self,
        id_origen,
        id_destino,
        criterio,
        id_perfil,
        clase_fisica_entrada="",
        modo_estricto=True,
    ):
        """Ejecuta Dijkstra propio con min-heap manual y paridad exacta con C++98."""
        id_o = int(id_origen)
        id_d = int(id_destino)
        id_pf = int(id_perfil)
        crit = str(criterio).upper()
        clase_fisica = str(clase_fisica_entrada).strip()

        resultado = {
            "valido": False,
            "costo_incompleto": False,
            "criterio": crit,
            "id_origen": id_o,
            "id_destino": id_d,
            "id_perfil": id_pf,
            "clase_fisica": clase_fisica,
            "secuencia_vertices": [],
            "secuencia_tramos": [],
            "detalle_peajes": [],
            "pendientes_costo": [],
            "segmentos_geometria": [],
            "distancia_total_km": 0.0,
            "tiempo_total_min": 0.0,
            "combustible_litros": 0.0,
            "costo_combustible_cop": 0.0,
            "costo_peajes_cop": 0.0,
            "costo_total_cop": 0.0,
            "mensaje": "",
        }

        ciu_o = self.ciudades.get(id_o)
        ciu_d = self.ciudades.get(id_d)
        perfil = self.perfiles.get(id_pf)
        combustible = None
        parametros_validos = True

        if ciu_o is None or ciu_d is None:
            parametros_validos = False
            resultado["mensaje"] = "Origen o destino inexistente en el grafo"
        elif int(ciu_o["activo"]) != 1 or int(ciu_d["activo"]) != 1:
            parametros_validos = False
            resultado["mensaje"] = "Origen o destino desactivado"
        elif perfil is None or int(perfil["activo"]) != 1:
            parametros_validos = False
            resultado["mensaje"] = "Perfil vehicular inexistente o inactivo"
        elif crit not in ENUM_CRITERIO:
            parametros_validos = False
            resultado["mensaje"] = "Criterio invalido: " + crit
        else:
            combustible = self.combustibles.get(int(perfil["id_combustible"]))
            if combustible is None:
                parametros_validos = False
                resultado["mensaje"] = "Combustible del perfil vehicular no encontrado"
            else:
                if not clase_fisica:
                    if requiere_seleccion_obligatoria(perfil):
                        parametros_validos = False
                        resultado["mensaje"] = (
                            "El perfil de carga requiere seleccionar obligatoriamente una clase fisica"
                        )
                    else:
                        clase_fisica = str(perfil["categoria_peaje_sugerida"])
                elif not es_clase_fisica_valida(clase_fisica):
                    parametros_validos = False
                    resultado["mensaje"] = "Clase fisica de peaje no reconocida: " + clase_fisica
                elif requiere_seleccion_obligatoria(perfil) and (
                    not es_clase_fisica_carga(clase_fisica)
                ):
                    parametros_validos = False
                    resultado["mensaje"] = (
                        "El perfil de carga debe utilizar una clase fisica de carga valida"
                    )

        resultado["clase_fisica"] = clase_fisica

        if parametros_validos:
            inf = float("inf")
            dist = {}
            visitado = {}
            prev_vertice = {}
            prev_arista = {}
            for cid in self.ciudades.keys():
                dist[cid] = inf
                visitado[cid] = False
                prev_vertice[cid] = None
                prev_arista[cid] = None

            dist[id_o] = 0.0
            cola = ColaPrioridadMinPERA()
            cola.insertar(id_o, 0.0)

            continuar_busqueda = True
            while (not cola.esta_vacia()) and continuar_busqueda:
                _, u = cola.extraer_minimo()
                if u == id_d:
                    continuar_busqueda = False
                elif not visitado.get(u, True):
                    visitado[u] = True
                    for ar in self.adyacencia.get(u, []):
                        v = int(ar["id_destino"])
                        ciu_v = self.ciudades.get(v)
                        if (
                            int(ar["activo"]) == 1
                            and ciu_v is not None
                            and int(ciu_v["activo"]) == 1
                            and (not visitado.get(v, True))
                        ):
                            hab, peso = self.obtener_peso_arista(
                                ar, crit, perfil, combustible, clase_fisica, modo_estricto
                            )
                            if hab and peso >= 0.0:
                                candidato = dist[u] + peso
                                actual_v = dist[v]
                                mejora = candidato < (actual_v - 1e-9)
                                empate_mejor_id = (
                                    abs(candidato - actual_v) <= 1e-9
                                    and prev_vertice[v] is not None
                                    and u < prev_vertice[v]
                                )
                                if mejora or empate_mejor_id:
                                    dist[v] = candidato
                                    prev_vertice[v] = u
                                    prev_arista[v] = ar
                                    cola.insertar(v, candidato)

            if dist[id_d] < inf:
                rev_v = []
                rev_tr = []
                cursor = id_d
                while cursor is not None:
                    rev_v.append(cursor)
                    if prev_arista[cursor] is not None:
                        rev_tr.append(prev_arista[cursor])
                    cursor = prev_vertice[cursor]

                rev_v.reverse()
                rev_tr.reverse()
                resultado["secuencia_vertices"] = rev_v
                resultado["secuencia_tramos"] = rev_tr

                for tr in rev_tr:
                    resultado["distancia_total_km"] = resultado["distancia_total_km"] + float(
                        tr["distancia_km"]
                    )
                    resultado["tiempo_total_min"] = resultado["tiempo_total_min"] + float(
                        tr["tiempo_estimado_min"]
                    )

                    # Geometria del tramo o segmento directo de respaldo (contrato_api_pera.md)
                    tid = int(tr["id_tramo"])
                    geom_reg = self.geometrias_tramos.get(tid)
                    if geom_reg is not None and len(geom_reg.get("puntos", [])) >= 2:
                        resultado["segmentos_geometria"].append(
                            {
                                "id_tramo": tid,
                                "puntos": geom_reg["puntos"],
                                "geometria_detallada": True,
                                "fuente_geometria": geom_reg["fuente_geometria"],
                            }
                        )
                    else:
                        co_t = self.ciudades[int(tr["id_origen"])]
                        cd_t = self.ciudades[int(tr["id_destino"])]
                        puntos_resp = [
                            [float(co_t["latitud"]), float(co_t["longitud"])]
                        ]
                        peajes_en_resp = 0
                        for id_pj_r in self._peajes_por_tramo.get(tid, []):
                            pj_r = self.peajes.get(id_pj_r)
                            if (
                                pj_r is not None
                                and int(pj_r["activo"]) == 1
                                and pj_r.get("latitud") is not None
                                and pj_r.get("longitud") is not None
                            ):
                                puntos_resp.append(
                                    [float(pj_r["latitud"]), float(pj_r["longitud"])]
                                )
                                peajes_en_resp = peajes_en_resp + 1
                        puntos_resp.append(
                            [float(cd_t["latitud"]), float(cd_t["longitud"])]
                        )
                        fuente_resp = "SEGMENTO_DIRECTO_RESPALDO"
                        if peajes_en_resp > 0:
                            fuente_resp = "SEGMENTO_GUIADO_PEAJES_RESPALDO"
                        resultado["segmentos_geometria"].append(
                            {
                                "id_tramo": tid,
                                "puntos": puntos_resp,
                                "geometria_detallada": False,
                                "fuente_geometria": fuente_resp,
                            }
                        )

                    for id_pj in self._peajes_por_tramo.get(tid, []):
                        pj = self.peajes.get(id_pj)
                        if pj is not None and int(pj["activo"]) == 1:
                            res_tar = self.resolver_tarifa_peaje(id_pj, clase_fisica)
                            resultado["detalle_peajes"].append(
                                {
                                    "id_peaje": id_pj,
                                    "nombre_peaje": pj["nombre"],
                                    "concesion": pj["concesion"],
                                    "sentido_cobro": pj["sentido_cobro"],
                                    "latitud": pj["latitud"],
                                    "longitud": pj["longitud"],
                                    "categoria_resuelta": res_tar["categoria_resuelta"],
                                    "estado_evidencia": nombre_estado_evidencia(
                                        res_tar["estado_evidencia"]
                                    ),
                                    "tarifa_disponible": res_tar["tarifa_disponible"],
                                    "valor_cop": res_tar["valor_cop"],
                                    "motivo_pendiente": res_tar["motivo_pendiente"],
                                }
                            )
                            if (
                                res_tar["tarifa_disponible"]
                                and res_tar["estado_evidencia"] != EVIDENCIA_NO_VERIFICADA
                            ):
                                resultado["costo_peajes_cop"] = resultado[
                                    "costo_peajes_cop"
                                ] + float(res_tar["valor_cop"])
                            else:
                                resultado["costo_incompleto"] = True
                                resultado["pendientes_costo"].append(res_tar["motivo_pendiente"])

                rend = float(perfil["rendimiento_km_l"])
                if rend > 0.0:
                    resultado["combustible_litros"] = resultado["distancia_total_km"] / rend
                    resultado["costo_combustible_cop"] = resultado["combustible_litros"] * float(
                        combustible["precio_cop_litro"]
                    )
                resultado["costo_total_cop"] = (
                    resultado["costo_combustible_cop"] + resultado["costo_peajes_cop"]
                )
                resultado["valido"] = True
                if resultado["costo_incompleto"]:
                    resultado["mensaje"] = (
                        "COSTO_INCOMPLETO (no certificada como optima por tarifas o correspondencias pendientes)"
                    )
                else:
                    resultado["mensaje"] = "Ruta optima calculada correctamente"
            else:
                if (
                    ciu_o["estado_conectividad"] == "SIN_CONEXION_TERRESTRE"
                    or ciu_d["estado_conectividad"] == "SIN_CONEXION_TERRESTRE"
                ):
                    resultado["mensaje"] = (
                        "No existe ruta terrestre disponible: una de las capitales no posee conexion terrestre continua"
                    )
                elif crit == "COSTO" and modo_estricto:
                    resultado["mensaje"] = (
                        "No existe ruta certificada en modo estricto (posible desconexion o peaje NO_VERIFICADA/pendiente)"
                    )
                else:
                    resultado["mensaje"] = (
                        "No existe ruta terrestre disponible entre los vertices seleccionados"
                    )
        return resultado

    def comparar_tres_criterios(
        self, id_origen, id_destino, id_perfil, clase_fisica="", modo_estricto=True
    ):
        """Calcula simultaneamente Gd (DISTANCIA), Gt (TIEMPO) y Gc (COSTO)."""
        return {
            "DISTANCIA": self.ejecutar_dijkstra(
                id_origen, id_destino, "DISTANCIA", id_perfil, clase_fisica, modo_estricto
            ),
            "TIEMPO": self.ejecutar_dijkstra(
                id_origen, id_destino, "TIEMPO", id_perfil, clase_fisica, modo_estricto
            ),
            "COSTO": self.ejecutar_dijkstra(
                id_origen, id_destino, "COSTO", id_perfil, clase_fisica, modo_estricto
            ),
        }

    def ejecutar_bfs_conectividad(self, id_origen):
        """Calcula alcanzabilidad dirigida desde id_origen y componentes debilmente conexos."""
        activos = []
        for cid in sorted(self.ciudades.keys()):
            if int(self.ciudades[cid]["activo"]) == 1:
                activos.append(cid)

        res = {
            "cantidad_activos": len(activos),
            "cantidad_alcanzables": 0,
            "componentes_conexos": 0,
            "ids_inalcanzables": [],
        }

        id_o = int(id_origen)
        if id_o in self.ciudades and int(self.ciudades[id_o]["activo"]) == 1:
            vis = {id_o}
            cola = [id_o]
            frente = 0
            while frente < len(cola):
                u = cola[frente]
                frente = frente + 1
                for ar in self.adyacencia.get(u, []):
                    v = int(ar["id_destino"])
                    if (
                        int(ar["activo"]) == 1
                        and v in self.ciudades
                        and int(self.ciudades[v]["activo"]) == 1
                        and (v not in vis)
                    ):
                        vis.add(v)
                        cola.append(v)
            res["cantidad_alcanzables"] = len(cola)
            for cid in activos:
                if cid not in vis:
                    res["ids_inalcanzables"].append(cid)

        # Componentes debilmente conexos (proyeccion no dirigida sobre red activa)
        no_dir = {}
        for cid in activos:
            no_dir[cid] = []
        for u in activos:
            for ar in self.adyacencia.get(u, []):
                v = int(ar["id_destino"])
                if int(ar["activo"]) == 1 and v in no_dir:
                    no_dir[u].append(v)
                    no_dir[v].append(u)

        vis_comp = set()
        for cid in activos:
            if cid not in vis_comp:
                res["componentes_conexos"] = res["componentes_conexos"] + 1
                q = [cid]
                vis_comp.add(cid)
                head = 0
                while head < len(q):
                    act = q[head]
                    head = head + 1
                    for nb in no_dir[act]:
                        if nb not in vis_comp:
                            vis_comp.add(nb)
                            q.append(nb)
        return res

    def exportar_paquete_lote(self, revision_base):
        """Serializa copias profundas e independientes de las 8 colecciones para POST /api/datos/lote."""
        return {
            "revision_base": copy.deepcopy(revision_base),
            "colecciones": {
                "combustibles": copy.deepcopy(list(self.combustibles.values())),
                "perfiles_vehiculares": copy.deepcopy(list(self.perfiles.values())),
                "ciudades": copy.deepcopy(list(self.ciudades.values())),
                "tramos_viales": copy.deepcopy(list(self.tramos.values())),
                "peajes": copy.deepcopy(list(self.peajes.values())),
                "tarifas_peaje": copy.deepcopy(list(self.tarifas.values())),
                "tramo_peajes": copy.deepcopy(list(self.tramo_peajes)),
                "historial_consultas": copy.deepcopy(list(self.historial)),
            },
        }


# ============================================================================
# SECCION 10: COORDINADOR DE CAPAS (ControladorPERA — SIN SQLITE NI PYSIDE6)
# ============================================================================

class ControladorPERA:
    """Coordina ClienteHTTPPython y GrafoVialPERA respetando modos independientes."""

    def __init__(self, cliente_http=None):
        if cliente_http is None:
            self.cliente_http = ClienteHTTPPython()
        else:
            self.cliente_http = cliente_http
        self._lock_estado = threading.RLock()
        self.grafo = GrafoVialPERA()
        self.modo_actual = "INACTIVO"
        self.ultima_revision_sincronizada = 0
        self.revision_base_temporal = None
        self.sincronizacion_local_pendiente = False
        self._contador_temp_neg = 0

    def obtener_snapshot_grafo(self):
        """Devuelve la referencia publicada y consistente del grafo activo bajo RLock."""
        with self._lock_estado:
            return self.grafo

    def aplicar_paquete_grafo_atomico(self, paquete, revision_nueva, permitir_misma_revision=False):
        """Construye, valida y sustituye el grafo activo evitando retrocesos de revision."""
        rev_int = int(revision_nueva)
        aplicado = False
        motivo = ""
        with self._lock_estado:
            rev_actual = int(self.ultima_revision_sincronizada)
            if rev_int < rev_actual:
                motivo = "REVISION_OBSOLETA (" + str(rev_int) + " < " + str(rev_actual) + ")"
            elif (not permitir_misma_revision) and rev_int == rev_actual and rev_actual > 0:
                motivo = "REVISION_YA_APLICADA (" + str(rev_int) + ")"
        if motivo == "":
            try:
                nuevo_grafo = GrafoVialPERA.construir_desde_paquete_api(paquete, revision_datos=rev_int)
            except Exception as exc_g:
                motivo = "ERROR_CONSTRUCCION_GRAFO: " + str(exc_g)
                nuevo_grafo = None
            if nuevo_grafo is not None:
                with self._lock_estado:
                    rev_actual_post = int(self.ultima_revision_sincronizada)
                    if rev_int < rev_actual_post:
                        motivo = "REVISION_OBSOLETA (" + str(rev_int) + " < " + str(rev_actual_post) + ")"
                    elif (not permitir_misma_revision) and rev_int == rev_actual_post and rev_actual_post > 0:
                        motivo = "REVISION_YA_APLICADA (" + str(rev_int) + ")"
                    else:
                        self.grafo = nuevo_grafo
                        self.ultima_revision_sincronizada = rev_int
                        self.sincronizacion_local_pendiente = False
                        aplicado = True
                        motivo = "APLICADO_REV_" + str(rev_int)
        return (aplicado, motivo)

    def _siguiente_id_temporal_negativo(self):
        """Asigna identificadores negativos temporales (-1, -2...) para modo temporal."""
        self._contador_temp_neg = self._contador_temp_neg - 1
        return self._contador_temp_neg

    def iniciar_modo_persistente(self):
        """Conecta/lanza backend --api, registra py=ACTIVO y descarga consistente."""
        self.cerrar_sesion()
        ok_back, _, msg_back = self.cliente_http.asegurar_backend_disponible()
        exito = False
        mensaje = msg_back
        if ok_back:
            if self.cliente_http.iniciar_aplicativo():
                ok_desc, rev, paq, msg_desc = self.cliente_http.descargar_todo_consistente(True)
                if ok_desc:
                    with self._lock_estado:
                        self.ultima_revision_sincronizada = 0
                        self.sincronizacion_local_pendiente = False
                    ap_ok, ap_msg = self.aplicar_paquete_grafo_atomico(paq, rev, permitir_misma_revision=True)
                    if ap_ok:
                        with self._lock_estado:
                            self.modo_actual = "PERSISTENTE"
                        self.cliente_http.iniciar_heartbeat_fondo()
                        exito = True
                        mensaje = msg_back + " | " + msg_desc
                    else:
                        self.cliente_http.notificar_inactivo()
                        mensaje = "Error validando grafo inicial: " + ap_msg
                else:
                    self.cliente_http.notificar_inactivo()
                    mensaje = msg_desc
            else:
                mensaje = "No se pudo registrar aplicativo py en /api/aplicativos/iniciar"
        return (exito, mensaje)

    def iniciar_modo_temporal(self, ruta_semilla=None):
        """Carga los 8 CSV base en memoria (0 historial), sin polling ni arranque de backend."""
        self.cerrar_sesion()
        self.modo_actual = "TEMPORAL"
        self.revision_base_temporal = None
        self._contador_temp_neg = 0

        ok_csv, errs = self.grafo.cargar_semilla_base_desde_csv(ruta_semilla)
        puerto_abierto = False
        try:
            sock_p = socket.create_connection(
                (str(self.cliente_http.host), int(self.cliente_http.puerto)),
                timeout=0.12,
            )
            sock_p.close()
            puerto_abierto = True
        except OSError:
            puerto_abierto = False

        if puerto_abierto:
            salud = self.cliente_http.consultar_health(0.6)
            if (
                salud["alcanzable"]
                and salud["codigo_http"] == 200
                and salud["estado"] in ("OK", "INICIANDO_GRACIA")
            ):
                ok_rev, rev_meta, _ = self.cliente_http.consultar_estado_sincronizacion()
                if ok_rev:
                    self.revision_base_temporal = int(rev_meta)

        mensaje = "Modo temporal iniciado (dataset base en memoria, revision_base=" + str(
            self.revision_base_temporal
        ) + ")"
        if not ok_csv:
            mensaje = "Errores cargando semilla temporal: " + "; ".join(errs)
        return (ok_csv, mensaje)

    def verificar_y_sincronizar(self):
        """Solo en PERSISTENTE: sincroniza atomicamente sin retrocesos de revision."""
        hubo_cambio = False
        desconectado = False
        mensaje = "Sin cambios"
        if self.modo_actual == "PERSISTENTE":
            ok_rev, rev_remota, _ = self.cliente_http.consultar_estado_sincronizacion()
            if not ok_rev:
                desconectado = True
                mensaje = "Desconexion temporal del backend (datos conservados en memoria)"
            else:
                with self._lock_estado:
                    rev_local = int(self.ultima_revision_sincronizada)
                    pend_local = bool(self.sincronizacion_local_pendiente)
                if int(rev_remota) > rev_local or pend_local:
                    ok_desc, rev_nueva, paq, msg_d = self.cliente_http.descargar_todo_consistente(True)
                    if ok_desc:
                        ap_ok, ap_msg = self.aplicar_paquete_grafo_atomico(
                            paq, rev_nueva, permitir_misma_revision=pend_local
                        )
                        if ap_ok:
                            hubo_cambio = True
                            mensaje = "Sincronizado automaticamente a rev. " + str(rev_nueva)
                        elif "REVISION_OBSOLETA" in ap_msg or "REVISION_YA_APLICADA" in ap_msg:
                            mensaje = "Revision descartada por concurrencia (" + ap_msg + ")"
                        else:
                            desconectado = True
                            mensaje = ap_msg
                    else:
                        desconectado = True
                        mensaje = msg_d
                elif int(rev_remota) < rev_local:
                    mensaje = "Revision remota inferior descartada (" + str(rev_remota) + " < " + str(rev_local) + ")"
        return (hubo_cambio, desconectado, mensaje)

    def calcular_ruta(
        self, id_origen, id_destino, criterio, id_perfil, clase_fisica="", modo_estricto=True
    ):
        """Delega el calculo de camino minimo sobre una instantanea consistente del grafo."""
        g_snap = self.obtener_snapshot_grafo()
        return g_snap.ejecutar_dijkstra(
            id_origen, id_destino, criterio, id_perfil, clase_fisica, modo_estricto
        )

    def comparar_tres_criterios(
        self, id_origen, id_destino, id_perfil, clase_fisica="", modo_estricto=True
    ):
        """Compara Gd, Gt y Gc sobre una instantanea consistente del grafo activo."""
        g_snap = self.obtener_snapshot_grafo()
        return g_snap.comparar_tres_criterios(
            id_origen, id_destino, id_perfil, clase_fisica, modo_estricto
        )

    def obtener_conectividad(self, id_origen=11001):
        """Ejecuta BFS de conectividad sobre una instantanea consistente del grafo."""
        g_snap = self.obtener_snapshot_grafo()
        return g_snap.ejecutar_bfs_conectividad(id_origen)

    def obtener_resumen_red(self):
        """Devuelve conteos resumen de la sesion activa sobre instantanea consistente."""
        with self._lock_estado:
            g_snap = self.grafo
            modo = self.modo_actual
            rev_s = self.ultima_revision_sincronizada
            rev_b = self.revision_base_temporal
            sync_pend = self.sincronizacion_local_pendiente
        return {
            "modo": modo,
            "revision_sincronizada": rev_s,
            "revision_base_temporal": rev_b,
            "sincronizacion_local_pendiente": sync_pend,
            "ciudades": len(g_snap.ciudades),
            "tramos_viales": len(g_snap.tramos),
            "geometrias_tramos": len(g_snap.geometrias_tramos),
            "peajes": len(g_snap.peajes),
            "tarifas_peaje": len(g_snap.tarifas),
            "tramo_peajes": len(g_snap.tramo_peajes),
            "combustibles": len(g_snap.combustibles),
            "perfiles_vehiculares": len(g_snap.perfiles),
            "historial_consultas": len(g_snap.historial),
        }

    def _validar_registro_temporal(self, entidad, datos, es_actualizacion=False, id_actual=None):
        """Valida duplicados, integridad FK basica y rangos en modo TEMPORAL."""
        ok = True
        codigo = "OK"
        copia = dict(datos)
        mapa_ent = {
            "ciudades": self.grafo.ciudades,
            "tramos_viales": self.grafo.tramos,
            "peajes": self.grafo.peajes,
            "tarifas_peaje": self.grafo.tarifas,
            "combustibles": self.grafo.combustibles,
            "perfiles_vehiculares": self.grafo.perfiles,
        }

        if (not es_actualizacion) and (entidad in PK_SIMPLE_ENTIDAD) and (entidad != "geometrias_tramos"):
            pk = PK_SIMPLE_ENTIDAD[entidad]
            ok_pk, val_pk = convertir_entero_estricto(copia.get(pk))
            if ok_pk and val_pk != 0:
                col_pk = mapa_ent.get(entidad)
                if col_pk is not None and val_pk in col_pk:
                    ok = False
                    codigo = "DUPLICADO"

        if ok and entidad in ("ciudades", "tramos_viales", "peajes", "tarifas_peaje", "combustibles", "perfiles_vehiculares"):
            clave_nueva = calcular_clave_logica(entidad, copia)
            col = mapa_ent.get(entidad, {})
            for eid, erec in col.items():
                if (not es_actualizacion) or (int(eid) != int(id_actual)):
                    if calcular_clave_logica(entidad, erec) == clave_nueva and clave_nueva != "":
                        ok = False
                        codigo = "DUPLICADO"

        if ok and entidad == "ciudades":
            ok_lat, lat_v = convertir_flotante_estricto(copia.get("latitud"))
            ok_lon, lon_v = convertir_flotante_estricto(copia.get("longitud"))
            if (not ok_lat) or (not ok_lon) or (not es_coordenada_colombia(lat_v, lon_v)):
                ok = False
                codigo = "ERROR"
            elif str(copia.get("nombre", "")).strip() == "" or str(copia.get("departamento", "")).strip() == "":
                ok = False
                codigo = "ERROR"
        elif ok and entidad == "tramos_viales":
            ok_o, id_o = convertir_entero_estricto(copia.get("id_origen"))
            ok_d, id_d = convertir_entero_estricto(copia.get("id_destino"))
            ok_km, km_v = convertir_flotante_estricto(copia.get("distancia_km"))
            ok_tm, tm_v = convertir_flotante_estricto(copia.get("tiempo_estimado_min"))
            if (
                (not ok_o)
                or (not ok_d)
                or id_o == id_d
                or (id_o not in self.grafo.ciudades)
                or (id_d not in self.grafo.ciudades)
                or (not ok_km)
                or km_v <= 0.0
                or (not ok_tm)
                or tm_v <= 0.0
                or str(copia.get("nombre_corredor", "")).strip() == ""
            ):
                ok = False
                codigo = "ERROR"
        elif ok and entidad == "peajes":
            lat_raw = copia.get("latitud")
            lon_raw = copia.get("longitud")
            tiene_lat = lat_raw is not None and str(lat_raw).strip() != ""
            tiene_lon = lon_raw is not None and str(lon_raw).strip() != ""
            if tiene_lat != tiene_lon:
                ok = False
                codigo = "ERROR"
            elif tiene_lat and tiene_lon:
                ok_lat, lat_v = convertir_flotante_estricto(lat_raw)
                ok_lon, lon_v = convertir_flotante_estricto(lon_raw)
                if (not ok_lat) or (not ok_lon) or (not es_coordenada_colombia(lat_v, lon_v)):
                    ok = False
                    codigo = "ERROR"
            if ok and (str(copia.get("nombre", "")).strip() == "" or str(copia.get("departamento", "")).strip() == ""):
                ok = False
                codigo = "ERROR"
        elif ok and entidad == "tarifas_peaje":
            ok_p, id_p = convertir_entero_estricto(copia.get("id_peaje"))
            ok_v, val_v = convertir_flotante_estricto(copia.get("valor_cop"))
            if (not ok_p) or (id_p not in self.grafo.peajes) or (not ok_v) or (val_v < 0.0 and abs(val_v - (-1.0)) > 1e-6):
                ok = False
                codigo = "ERROR"
        elif ok and entidad == "combustibles":
            ok_pr, pr_v = convertir_flotante_estricto(copia.get("precio_cop_litro"))
            if (not ok_pr) or pr_v <= 0.0 or str(copia.get("nombre", "")).strip() == "":
                ok = False
                codigo = "ERROR"
        elif ok and entidad == "perfiles_vehiculares":
            ok_c, id_c = convertir_entero_estricto(copia.get("id_combustible"))
            ok_r, rnd_v = convertir_flotante_estricto(copia.get("rendimiento_km_l"))
            if (not ok_c) or (id_c not in self.grafo.combustibles) or (not ok_r) or rnd_v <= 0.0 or str(copia.get("nombre", "")).strip() == "":
                ok = False
                codigo = "ERROR"

        return (ok, codigo)

    def _tiene_dependencias_temporales(self, entidad, rid):
        """Comprueba si una entidad posee referencias hijas en modo TEMPORAL."""
        restringido = False
        if entidad == "ciudades":
            for tr in self.grafo.tramos.values():
                if int(tr["id_origen"]) == rid or int(tr["id_destino"]) == rid:
                    restringido = True
            for h in self.grafo.historial:
                if int(h["id_origen"]) == rid or int(h["id_destino"]) == rid:
                    restringido = True
        elif entidad == "tramos_viales":
            for tp in self.grafo.tramo_peajes:
                if int(tp["id_tramo"]) == rid:
                    restringido = True
        elif entidad == "peajes":
            for tar in self.grafo.tarifas.values():
                if int(tar["id_peaje"]) == rid:
                    restringido = True
            for tp in self.grafo.tramo_peajes:
                if int(tp["id_peaje"]) == rid:
                    restringido = True
        elif entidad == "combustibles":
            for pf in self.grafo.perfiles.values():
                if int(pf["id_combustible"]) == rid:
                    restringido = True
        elif entidad == "perfiles_vehiculares":
            for h in self.grafo.historial:
                if int(h["id_perfil"]) == rid:
                    restringido = True
        return restringido

    def _sincronizar_post_escritura_persistente(self, codigo_res, detalle):
        """Separa confirmacion de escritura en SQLite de la descarga y actualizacion local del grafo."""
        ok_d, rev_n, paq, msg_d = self.cliente_http.descargar_todo_consistente(True)
        sync_ok = False
        msg_sync = ""
        if ok_d:
            ap_ok, ap_msg = self.aplicar_paquete_grafo_atomico(paq, rev_n, permitir_misma_revision=True)
            if ap_ok:
                sync_ok = True
                msg_sync = "Sincronizado localmente a rev. " + str(rev_n)
            elif "REVISION_OBSOLETA" in ap_msg:
                # Otra sincronizacion mas reciente ya esta publicada en memoria
                sync_ok = True
                msg_sync = "Estado local ya contiene una revision igual o posterior (" + ap_msg + ")"
            else:
                with self._lock_estado:
                    self.sincronizacion_local_pendiente = True
                msg_sync = "Escritura guardada; error validando descarga local (" + ap_msg + ")"
        else:
            with self._lock_estado:
                self.sincronizacion_local_pendiente = True
            msg_sync = "Escritura guardada; descarga local pendiente (" + str(msg_d) + ")"

        estado_op = "ESCRITURA_CONFIRMADA_SYNC_COMPLETA"
        if not sync_ok:
            estado_op = "ESCRITURA_CONFIRMADA_SYNC_PENDIENTE"
        return {
            "exito": True,
            "resultado": codigo_res,
            "detalle": detalle,
            "estado_operacion": estado_op,
            "escritura_confirmada": True,
            "sincronizacion_local_ok": sync_ok,
            "sincronizacion_pendiente": not sync_ok,
            "mensaje_sync": msg_sync,
        }

    def crear_registro(self, entidad, datos):
        """Crea un registro via API FIFO (persistente) o en memoria (temporal)."""
        respuesta = {
            "exito": False,
            "resultado": "ERROR",
            "detalle": {},
            "estado_operacion": "ERROR_ESCRITURA",
            "escritura_confirmada": False,
            "sincronizacion_local_ok": False,
            "sincronizacion_pendiente": False,
            "mensaje_sync": "",
        }
        if self.modo_actual == "PERSISTENTE":
            st = self.cliente_http.enviar_post(entidad, datos)
            codigo = st.get("resultado", "ERROR")
            detalle = st.get("detalle", {})
            if st.get("estado") == "COMPLETADA" and codigo == "REGISTRO_EXITOSO":
                respuesta = self._sincronizar_post_escritura_persistente(codigo, detalle)
            else:
                respuesta["resultado"] = codigo
                respuesta["detalle"] = detalle
        elif self.modo_actual == "TEMPORAL":
            with self._lock_estado:
                copia = dict(datos)
                exito = False
                codigo = "ERROR"
                detalle = {}
                if entidad in PK_SIMPLE_ENTIDAD and entidad != "geometrias_tramos":
                    val_ok, cod_val = self._validar_registro_temporal(entidad, copia, False, None)
                    if not val_ok:
                        codigo = cod_val
                    else:
                        pk = PK_SIMPLE_ENTIDAD[entidad]
                        ok_pk, val_pk = convertir_entero_estricto(copia.get(pk))
                        if not ok_pk or val_pk == 0:
                            copia[pk] = self._siguiente_id_temporal_negativo()
                        rid = int(copia[pk])
                        if entidad == "ciudades":
                            copia["latitud"] = float(copia["latitud"])
                            copia["longitud"] = float(copia["longitud"])
                            copia["activo"] = int(copia.get("activo", 1))
                            self.grafo.ciudades[rid] = copia
                        elif entidad == "tramos_viales":
                            copia["id_origen"] = int(copia["id_origen"])
                            copia["id_destino"] = int(copia["id_destino"])
                            copia["distancia_km"] = float(copia["distancia_km"])
                            copia["tiempo_estimado_min"] = float(copia["tiempo_estimado_min"])
                            copia["activo"] = int(copia.get("activo", 1))
                            self.grafo.tramos[rid] = copia
                        elif entidad == "peajes":
                            lat_r = copia.get("latitud")
                            lon_r = copia.get("longitud")
                            if lat_r is not None and str(lat_r).strip() != "":
                                copia["latitud"] = float(lat_r)
                            else:
                                copia["latitud"] = None
                            if lon_r is not None and str(lon_r).strip() != "":
                                copia["longitud"] = float(lon_r)
                            else:
                                copia["longitud"] = None
                            copia["activo"] = int(copia.get("activo", 1))
                            self.grafo.peajes[rid] = copia
                        elif entidad == "tarifas_peaje":
                            copia["id_peaje"] = int(copia["id_peaje"])
                            copia["valor_cop"] = float(copia["valor_cop"])
                            self.grafo.tarifas[rid] = copia
                        elif entidad == "combustibles":
                            copia["precio_cop_litro"] = float(copia["precio_cop_litro"])
                            self.grafo.combustibles[rid] = copia
                        elif entidad == "perfiles_vehiculares":
                            copia["id_combustible"] = int(copia["id_combustible"])
                            copia["rendimiento_km_l"] = float(copia["rendimiento_km_l"])
                            copia["activo"] = int(copia.get("activo", 1))
                            self.grafo.perfiles[rid] = copia
                        elif entidad == "historial_consultas":
                            self.grafo.historial.append(copia)
                        self.grafo.reconstruir_indices_y_adyacencia()
                        exito = True
                        codigo = "REGISTRO_EXITOSO"
                        detalle = {"id": rid}
                elif entidad == "tramo_peajes":
                    val_ok, msg_u = self.grafo.validar_unicidad_peaje_sentido_memoria(
                        copia.get("id_tramo"), copia.get("id_peaje")
                    )
                    if val_ok:
                        self.grafo.tramo_peajes.append(
                            {
                                "id_tramo": int(copia["id_tramo"]),
                                "id_peaje": int(copia["id_peaje"]),
                                "orden_en_tramo": int(copia.get("orden_en_tramo", 1)),
                            }
                        )
                        self.grafo.reconstruir_indices_y_adyacencia()
                        exito = True
                        codigo = "REGISTRO_EXITOSO"
                        detalle = {
                            "id_tramo": int(copia["id_tramo"]),
                            "id_peaje": int(copia["id_peaje"]),
                        }
                    else:
                        codigo = msg_u
                respuesta["exito"] = exito
                respuesta["resultado"] = codigo
                respuesta["detalle"] = detalle
                if exito:
                    respuesta["estado_operacion"] = "LOCAL_TEMPORAL_APLICADA"
                    respuesta["escritura_confirmada"] = True
                    respuesta["sincronizacion_local_ok"] = True
        return respuesta

    def actualizar_registro(self, entidad, identificador, datos):
        """Modifica un registro via API FIFO (persistente) o en memoria (temporal)."""
        respuesta = {
            "exito": False,
            "resultado": "ERROR",
            "detalle": {},
            "estado_operacion": "ERROR_ESCRITURA",
            "escritura_confirmada": False,
            "sincronizacion_local_ok": False,
            "sincronizacion_pendiente": False,
            "mensaje_sync": "",
        }
        rid = int(identificador)
        if self.modo_actual == "PERSISTENTE":
            st = self.cliente_http.enviar_put(entidad, rid, datos)
            codigo = st.get("resultado", "ERROR")
            detalle = st.get("detalle", {})
            if st.get("estado") == "COMPLETADA" and codigo == "MODIFICACION_EXITOSA":
                respuesta = self._sincronizar_post_escritura_persistente(codigo, detalle)
            else:
                respuesta["resultado"] = codigo
                respuesta["detalle"] = detalle
        elif self.modo_actual == "TEMPORAL":
            with self._lock_estado:
                exito = False
                codigo = "ERROR"
                detalle = {}
                mapa_ent = {
                    "ciudades": self.grafo.ciudades,
                    "tramos_viales": self.grafo.tramos,
                    "peajes": self.grafo.peajes,
                    "tarifas_peaje": self.grafo.tarifas,
                    "combustibles": self.grafo.combustibles,
                    "perfiles_vehiculares": self.grafo.perfiles,
                }
                coleccion = mapa_ent.get(entidad)
                if coleccion is not None and rid in coleccion:
                    copia = dict(datos)
                    copia[PK_SIMPLE_ENTIDAD[entidad]] = rid
                    val_ok, cod_val = self._validar_registro_temporal(entidad, copia, True, rid)
                    if not val_ok:
                        codigo = cod_val
                    else:
                        if entidad == "ciudades":
                            copia["latitud"] = float(copia["latitud"])
                            copia["longitud"] = float(copia["longitud"])
                            copia["activo"] = int(copia.get("activo", 1))
                        elif entidad == "tramos_viales":
                            copia["id_origen"] = int(copia["id_origen"])
                            copia["id_destino"] = int(copia["id_destino"])
                            copia["distancia_km"] = float(copia["distancia_km"])
                            copia["tiempo_estimado_min"] = float(copia["tiempo_estimado_min"])
                            copia["activo"] = int(copia.get("activo", 1))
                        elif entidad == "peajes":
                            lat_r = copia.get("latitud")
                            lon_r = copia.get("longitud")
                            if lat_r is not None and str(lat_r).strip() != "":
                                copia["latitud"] = float(lat_r)
                            else:
                                copia["latitud"] = None
                            if lon_r is not None and str(lon_r).strip() != "":
                                copia["longitud"] = float(lon_r)
                            else:
                                copia["longitud"] = None
                            copia["activo"] = int(copia.get("activo", 1))
                        elif entidad == "tarifas_peaje":
                            copia["id_peaje"] = int(copia["id_peaje"])
                            copia["valor_cop"] = float(copia["valor_cop"])
                        elif entidad == "combustibles":
                            copia["precio_cop_litro"] = float(copia["precio_cop_litro"])
                        elif entidad == "perfiles_vehiculares":
                            copia["id_combustible"] = int(copia["id_combustible"])
                            copia["rendimiento_km_l"] = float(copia["rendimiento_km_l"])
                            copia["activo"] = int(copia.get("activo", 1))
                        coleccion[rid] = copia
                        self.grafo.reconstruir_indices_y_adyacencia()
                        exito = True
                        codigo = "MODIFICACION_EXITOSA"
                        detalle = {"id": rid}
                else:
                    codigo = "NO_ENCONTRADO"
                respuesta["exito"] = exito
                respuesta["resultado"] = codigo
                respuesta["detalle"] = detalle
                if exito:
                    respuesta["estado_operacion"] = "LOCAL_TEMPORAL_APLICADA"
                    respuesta["escritura_confirmada"] = True
                    respuesta["sincronizacion_local_ok"] = True
        return respuesta

    def eliminar_registro(self, entidad, identificador):
        """Elimina un registro via API FIFO (persistente) o en memoria (temporal)."""
        respuesta = {
            "exito": False,
            "resultado": "ERROR",
            "detalle": {},
            "estado_operacion": "ERROR_ESCRITURA",
            "escritura_confirmada": False,
            "sincronizacion_local_ok": False,
            "sincronizacion_pendiente": False,
            "mensaje_sync": "",
        }
        if self.modo_actual == "PERSISTENTE":
            if entidad == "tramo_peajes" and isinstance(identificador, dict):
                st = self.cliente_http.enviar_delete_tramo_peaje(
                    identificador["id_tramo"], identificador["id_peaje"]
                )
            else:
                st = self.cliente_http.enviar_delete(entidad, int(identificador))
            codigo = st.get("resultado", "ERROR")
            detalle = st.get("detalle", {})
            if st.get("estado") == "COMPLETADA" and codigo == "ELIMINACION_EXITOSA":
                respuesta = self._sincronizar_post_escritura_persistente(codigo, detalle)
            else:
                respuesta["resultado"] = codigo
                respuesta["detalle"] = detalle
        elif self.modo_actual == "TEMPORAL":
            with self._lock_estado:
                exito = False
                codigo = "ERROR"
                detalle = {}
                if entidad == "tramo_peajes" and isinstance(identificador, dict):
                    id_t = int(identificador.get("id_tramo", 0))
                    id_p = int(identificador.get("id_peaje", 0))
                    nuevos = []
                    eliminado = False
                    for tp in self.grafo.tramo_peajes:
                        if int(tp["id_tramo"]) == id_t and int(tp["id_peaje"]) == id_p:
                            eliminado = True
                        else:
                            nuevos.append(tp)
                    if eliminado:
                        self.grafo.tramo_peajes = nuevos
                        self.grafo.reconstruir_indices_y_adyacencia()
                        exito = True
                        codigo = "ELIMINACION_EXITOSA"
                        detalle = {"id_tramo": id_t, "id_peaje": id_p}
                    else:
                        codigo = "NO_ENCONTRADO"
                else:
                    rid = int(identificador)
                    mapa_ent = {
                        "ciudades": self.grafo.ciudades,
                        "tramos_viales": self.grafo.tramos,
                        "peajes": self.grafo.peajes,
                        "tarifas_peaje": self.grafo.tarifas,
                        "combustibles": self.grafo.combustibles,
                        "perfiles_vehiculares": self.grafo.perfiles,
                    }
                    coleccion = mapa_ent.get(entidad)
                    if coleccion is not None and rid in coleccion:
                        if self._tiene_dependencias_temporales(entidad, rid):
                            codigo = "ELIMINACION_RESTRINGIDA"
                        else:
                            del coleccion[rid]
                            self.grafo.reconstruir_indices_y_adyacencia()
                            exito = True
                            codigo = "ELIMINACION_EXITOSA"
                            detalle = {"id": rid}
                    else:
                        codigo = "NO_ENCONTRADO"
                respuesta["exito"] = exito
                respuesta["resultado"] = codigo
                respuesta["detalle"] = detalle
                if exito:
                    respuesta["estado_operacion"] = "LOCAL_TEMPORAL_APLICADA"
                    respuesta["escritura_confirmada"] = True
                    respuesta["sincronizacion_local_ok"] = True
        return respuesta

    def cambiar_estado_activo(self, entidad, identificador, nuevo_activo):
        """Conmuta bandera activo (0/1) sobre una entidad con borrado logico usando instantanea consistente."""
        res = {"exito": False, "resultado": "NO_ENCONTRADO", "detalle": {}}
        rid = int(identificador)
        copia = None
        with self._lock_estado:
            mapa_ent = {
                "ciudades": self.grafo.ciudades,
                "tramos_viales": self.grafo.tramos,
                "peajes": self.grafo.peajes,
                "perfiles_vehiculares": self.grafo.perfiles,
            }
            col = mapa_ent.get(entidad)
            if col is not None and rid in col:
                copia = copy.deepcopy(col[rid])
        if copia is not None:
            if int(nuevo_activo) == 1:
                copia["activo"] = 1
            else:
                copia["activo"] = 0
            res = self.actualizar_registro(entidad, rid, copia)
        return res

    def registrar_consulta_viaje(self, resultado_ruta, id_perfil, clase_fisica):
        """Guarda una consulta valida en historial_consultas (API FIFO o memoria)."""
        res = {"exito": False, "resultado": "OMITIDA", "detalle": {}}
        if resultado_ruta is not None and resultado_ruta.get("valido"):
            datos_hist = {
                "fecha_hora": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "id_origen": int(resultado_ruta["id_origen"]),
                "id_destino": int(resultado_ruta["id_destino"]),
                "criterio": str(resultado_ruta["criterio"]),
                "id_perfil": int(id_perfil),
                "categoria_peaje": str(clase_fisica),
                "distancia_km": round(float(resultado_ruta["distancia_total_km"]), 2),
                "tiempo_min": round(float(resultado_ruta["tiempo_total_min"]), 2),
                "costo_comb_cop": round(float(resultado_ruta["costo_combustible_cop"]), 2),
                "costo_peajes_cop": round(float(resultado_ruta["costo_peajes_cop"]), 2),
                "costo_total_cop": round(float(resultado_ruta["costo_total_cop"]), 2),
            }
            res = self.crear_registro("historial_consultas", datos_hist)
        return res

    def consultar_estado_servicio(self):
        """Consulta estado operativo del backend y cola FIFO sin arrancar el servidor."""
        res = {
            "modo": self.modo_actual,
            "revision_sincronizada": self.ultima_revision_sincronizada,
            "revision_base_temporal": self.revision_base_temporal,
            "health": {"alcanzable": False, "estado": "NO_CONECTADO", "state_cpp": "DESCONOCIDO", "state_py": "DESCONOCIDO"},
            "cola": {"pendientes": 0, "solicitud_en_proceso": False, "admision_abierta": False},
            "revision_remota": self.ultima_revision_sincronizada,
        }
        if self.modo_actual == "PERSISTENTE":
            salud = self.cliente_http.consultar_health()
            res["health"] = salud
            ok_cola, body_cola = self.cliente_http.consultar_estado_cola()
            if ok_cola:
                res["cola"] = body_cola
            ok_rev, rev_r, _ = self.cliente_http.consultar_estado_sincronizacion()
            if ok_rev:
                res["revision_remota"] = rev_r
        return res

    def exportar_reporte_viaje_csv(self, ruta_archivo, resultado_ruta, comp_tres=None):
        """Exporta el desglose del viaje y comparativa de criterios a CSV UTF-8 (;)."""
        ok = False
        mensaje = "No hay ruta valida para exportar"
        if resultado_ruta is not None and resultado_ruta.get("valido"):
            try:
                ruta_p = Path(ruta_archivo)
                ruta_p.parent.mkdir(parents=True, exist_ok=True)
                id_o_r = int(resultado_ruta["id_origen"])
                id_d_r = int(resultado_ruta["id_destino"])
                nom_o_r = str(id_o_r)
                nom_d_r = str(id_d_r)
                grafo_exp = self.obtener_snapshot_grafo()
                if id_o_r in grafo_exp.ciudades:
                    nom_o_r = str(grafo_exp.ciudades[id_o_r]["nombre"])
                if id_d_r in grafo_exp.ciudades:
                    nom_d_r = str(grafo_exp.ciudades[id_d_r]["nombre"])
                with open(str(ruta_p), "w", encoding="utf-8", newline="") as arch:
                    esc = csv.writer(arch, delimiter=";")
                    esc.writerow(["SECCION", "CAMPO", "VALOR", "UNIDAD_O_DETALLE"])
                    esc.writerow(["RESUMEN", "Criterio", str(resultado_ruta["criterio"]), ""])
                    esc.writerow(["RESUMEN", "Origen", nom_o_r, str(id_o_r)])
                    esc.writerow(["RESUMEN", "Destino", nom_d_r, str(id_d_r)])
                    esc.writerow(["RESUMEN", "Distancia_total", str(round(resultado_ruta["distancia_total_km"], 2)), "km"])
                    esc.writerow(["RESUMEN", "Tiempo_total", str(round(resultado_ruta["tiempo_total_min"], 2)), "min"])
                    esc.writerow(["RESUMEN", "Combustible_litros", str(round(resultado_ruta["combustible_litros"], 2)), "L"])
                    esc.writerow(["RESUMEN", "Costo_combustible", str(round(resultado_ruta["costo_combustible_cop"], 2)), "COP"])
                    esc.writerow(["RESUMEN", "Costo_peajes", str(round(resultado_ruta["costo_peajes_cop"], 2)), "COP"])
                    esc.writerow(["RESUMEN", "Costo_total", str(round(resultado_ruta["costo_total_cop"], 2)), "COP"])
                    estado_costo = "COMPLETO"
                    if resultado_ruta.get("costo_incompleto"):
                        estado_costo = "COSTO_INCOMPLETO"
                    esc.writerow(["RESUMEN", "Estado_costo", estado_costo, str(resultado_ruta.get("mensaje", ""))])

                    if isinstance(comp_tres, dict):
                        for ck in ("DISTANCIA", "TIEMPO", "COSTO"):
                            rk = comp_tres.get(ck)
                            if rk is not None and rk.get("valido"):
                                esc.writerow([
                                    "COMPARATIVA",
                                    ck,
                                    str(round(rk["costo_total_cop"], 2)),
                                    "km=" + str(round(rk["distancia_total_km"], 2))
                                    + " min=" + str(round(rk["tiempo_total_min"], 1))
                                    + " peajes=" + str(round(rk["costo_peajes_cop"], 0)),
                                ])

                    for tr in resultado_ruta.get("secuencia_tramos", []):
                        esc.writerow([
                            "TRAMO",
                            str(tr["id_tramo"]),
                            str(tr["nombre_corredor"]),
                            str(tr["distancia_km"]) + " km / " + str(tr["tiempo_estimado_min"]) + " min",
                        ])
                    for pj in resultado_ruta.get("detalle_peajes", []):
                        esc.writerow([
                            "PEAJE",
                            str(pj["nombre_peaje"]),
                            str(round(pj["valor_cop"], 2)),
                            str(pj["concesion"]) + " | Cat " + str(pj["categoria_resuelta"]) + " | " + str(pj["estado_evidencia"]),
                        ])
                ok = True
                mensaje = "Reporte exportado a " + str(ruta_p)
            except OSError as exc:
                mensaje = "Error exportando CSV: " + str(exc)
        return (ok, mensaje)

    def _columna_excel_desde_indice(self, idx_cero):
        """Convierte indice 0-based en letra de columna Excel (A, B, ..., AA...)."""
        n = int(idx_cero) + 1
        letras = []
        while n > 0:
            rem = (n - 1) % 26
            letras.append(chr(65 + rem))
            n = (n - 1) // 26
        letras.reverse()
        return "".join(letras)

    def _limpiar_xml_xlsx(self, texto):
        """Sanitiza caracteres de control invalidos en XML 1.0 y escapa entidades."""
        s = str(texto)
        chars = []
        for ch in s:
            cod = ord(ch)
            if cod in (9, 10, 13) or cod >= 32:
                chars.append(ch)
        return html.escape("".join(chars), quote=True)

    def exportar_entidad_xlsx(self, entidad, ruta_archivo):
        """Exporta una coleccion activa en memoria a archivo Excel nativo (.xlsx) con estilos."""
        ok = False
        mensaje = "Tabla no disponible para exportar"
        if entidad in COLUMNAS_PUBLICAS:
            grafo_exp = self.obtener_snapshot_grafo()
            cols = COLUMNAS_PUBLICAS[entidad]
            filas = []
            if entidad == "ciudades":
                for k in sorted(grafo_exp.ciudades.keys()):
                    filas.append(grafo_exp.ciudades[k])
            elif entidad == "tramos_viales":
                for k in sorted(grafo_exp.tramos.keys()):
                    filas.append(grafo_exp.tramos[k])
            elif entidad == "peajes":
                for k in sorted(grafo_exp.peajes.keys()):
                    filas.append(grafo_exp.peajes[k])
            elif entidad == "tarifas_peaje":
                for k in sorted(grafo_exp.tarifas.keys()):
                    filas.append(grafo_exp.tarifas[k])
            elif entidad == "tramo_peajes":
                filas = sorted(
                    grafo_exp.tramo_peajes,
                    key=lambda x: (int(x["id_tramo"]), int(x["orden_en_tramo"]), int(x["id_peaje"])),
                )
            elif entidad == "combustibles":
                for k in sorted(grafo_exp.combustibles.keys()):
                    filas.append(grafo_exp.combustibles[k])
            elif entidad == "perfiles_vehiculares":
                for k in sorted(grafo_exp.perfiles.keys()):
                    filas.append(grafo_exp.perfiles[k])
            elif entidad == "historial_consultas":
                filas = list(grafo_exp.historial)
            elif entidad == "geometrias_tramos":
                for k in sorted(grafo_exp.geometrias_tramos.keys()):
                    filas.append(grafo_exp.geometrias_tramos[k])

            try:
                ruta_p = Path(ruta_archivo)
                if ruta_p.suffix.lower() != ".xlsx":
                    ruta_p = ruta_p.with_suffix(".xlsx")
                ruta_p.parent.mkdir(parents=True, exist_ok=True)

                anchos = [max(12, len(str(c)) + 4) for c in cols]
                filas_xml = []

                # Fila 1: encabezados con estilo azul institucional (s="1")
                celdas_hdr = []
                for ci, col in enumerate(cols):
                    ref = self._columna_excel_desde_indice(ci) + "1"
                    celdas_hdr.append(
                        '<c r="'
                        + ref
                        + '" t="inlineStr" s="1"><is><t>'
                        + self._limpiar_xml_xlsx(col)
                        + "</t></is></c>"
                    )
                filas_xml.append('<row r="1" ht="24" customHeight="1">' + "".join(celdas_hdr) + "</row>")

                # Filas de datos
                for ri, fila in enumerate(filas):
                    num_fila = ri + 2
                    celdas_r = []
                    for ci, col in enumerate(cols):
                        ref = self._columna_excel_desde_indice(ci) + str(num_fila)
                        v = fila.get(col)
                        if v is None:
                            celdas_r.append('<c r="' + ref + '" s="2"/>')
                        elif isinstance(v, bool):
                            txt_b = "SI"
                            if not v:
                                txt_b = "NO"
                            celdas_r.append(
                                '<c r="' + ref + '" t="inlineStr" s="2"><is><t>' + txt_b + "</t></is></c>"
                            )
                        elif isinstance(v, (int, float)):
                            if math.isfinite(float(v)):
                                s_num = str(v)
                                if len(s_num) + 3 > anchos[ci]:
                                    anchos[ci] = min(48, len(s_num) + 3)
                                celdas_r.append('<c r="' + ref + '" s="2"><v>' + s_num + "</v></c>")
                            else:
                                celdas_r.append('<c r="' + ref + '" s="2"/>')
                        else:
                            s_val = str(v)
                            if len(s_val) + 3 > anchos[ci]:
                                anchos[ci] = min(48, len(s_val) + 3)
                            celdas_r.append(
                                '<c r="'
                                + ref
                                + '" t="inlineStr" s="2"><is><t xml:space="preserve">'
                                + self._limpiar_xml_xlsx(s_val)
                                + "</t></is></c>"
                            )
                    filas_xml.append('<row r="' + str(num_fila) + '">' + "".join(celdas_r) + "</row>")

                cols_xml_list = []
                for ci, w in enumerate(anchos):
                    c1 = str(ci + 1)
                    cols_xml_list.append(
                        '<col min="' + c1 + '" max="' + c1 + '" width="' + str(w) + '" customWidth="1"/>'
                    )
                hoja_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    '<sheetViews><sheetView workbookViewId="0">'
                    '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
                    '</sheetView></sheetViews>'
                    '<cols>' + "".join(cols_xml_list) + "</cols>"
                    '<sheetData>' + "".join(filas_xml) + "</sheetData>"
                    "</worksheet>"
                )
                styles_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    '<fonts count="2">'
                    '<font><sz val="10"/><name val="Calibri"/></font>'
                    '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
                    '</fonts>'
                    '<fills count="3">'
                    '<fill><patternFill patternType="none"/></fill>'
                    '<fill><patternFill patternType="gray125"/></fill>'
                    '<fill><patternFill patternType="solid"><fgColor rgb="FF0F2D52"/><bgColor indexed="64"/></patternFill></fill>'
                    '</fills>'
                    '<borders count="2">'
                    '<border><left/><right/><top/><bottom/><diagonal/></border>'
                    '<border>'
                    '<left style="thin"><color rgb="FFD0D7DE"/></left>'
                    '<right style="thin"><color rgb="FFD0D7DE"/></right>'
                    '<top style="thin"><color rgb="FFD0D7DE"/></top>'
                    '<bottom style="thin"><color rgb="FFD0D7DE"/></bottom>'
                    '<diagonal/>'
                    '</border>'
                    '</borders>'
                    '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                    '<cellXfs count="3">'
                    '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
                    '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
                    '<alignment horizontal="center" vertical="center" wrapText="1"/></xf>'
                    '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1">'
                    '<alignment vertical="center"/></xf>'
                    '</cellXfs>'
                    '</styleSheet>'
                )
                nombre_hoja = str(entidad)[:31]
                workbook_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<sheets><sheet name="' + self._limpiar_xml_xlsx(nombre_hoja) + '" sheetId="1" r:id="rId1"/></sheets>'
                    '</workbook>'
                )
                wb_rels_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
                    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                    '</Relationships>'
                )
                root_rels_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                    '</Relationships>'
                )
                content_types_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                    '<Default Extension="xml" ContentType="application/xml"/>'
                    '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                    '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                    '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                    '</Types>'
                )

                with zipfile.ZipFile(str(ruta_p), "w", compression=zipfile.ZIP_DEFLATED) as zf:
                    zf.writestr("[Content_Types].xml", content_types_xml.encode("utf-8"))
                    zf.writestr("_rels/.rels", root_rels_xml.encode("utf-8"))
                    zf.writestr("xl/workbook.xml", workbook_xml.encode("utf-8"))
                    zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml.encode("utf-8"))
                    zf.writestr("xl/styles.xml", styles_xml.encode("utf-8"))
                    zf.writestr("xl/worksheets/sheet1.xml", hoja_xml.encode("utf-8"))
                ok = True
                mensaje = "Archivo Excel guardado correctamente (" + str(len(filas)) + " registros): " + str(ruta_p)
            except OSError as exc:
                mensaje = "No se pudo guardar el archivo Excel: " + str(exc)
        return (ok, mensaje)

    def exportar_entidad_csv(self, entidad, ruta_archivo):
        """Exporta una coleccion activa en memoria a archivo CSV UTF-8 con ;."""
        ok = False
        mensaje = "Entidad no exportable"
        if entidad in COLUMNAS_PUBLICAS:
            grafo_exp = self.obtener_snapshot_grafo()
            cols = COLUMNAS_PUBLICAS[entidad]
            filas = []
            if entidad == "ciudades":
                for k in sorted(grafo_exp.ciudades.keys()):
                    filas.append(grafo_exp.ciudades[k])
            elif entidad == "tramos_viales":
                for k in sorted(grafo_exp.tramos.keys()):
                    filas.append(grafo_exp.tramos[k])
            elif entidad == "peajes":
                for k in sorted(grafo_exp.peajes.keys()):
                    filas.append(grafo_exp.peajes[k])
            elif entidad == "tarifas_peaje":
                for k in sorted(grafo_exp.tarifas.keys()):
                    filas.append(grafo_exp.tarifas[k])
            elif entidad == "tramo_peajes":
                filas = sorted(
                    grafo_exp.tramo_peajes,
                    key=lambda x: (int(x["id_tramo"]), int(x["orden_en_tramo"]), int(x["id_peaje"])),
                )
            elif entidad == "combustibles":
                for k in sorted(grafo_exp.combustibles.keys()):
                    filas.append(grafo_exp.combustibles[k])
            elif entidad == "perfiles_vehiculares":
                for k in sorted(grafo_exp.perfiles.keys()):
                    filas.append(grafo_exp.perfiles[k])
            elif entidad == "historial_consultas":
                filas = list(grafo_exp.historial)
            elif entidad == "geometrias_tramos":
                for k in sorted(grafo_exp.geometrias_tramos.keys()):
                    filas.append(grafo_exp.geometrias_tramos[k])

            try:
                ruta_p = Path(ruta_archivo)
                ruta_p.parent.mkdir(parents=True, exist_ok=True)
                with open(str(ruta_p), "w", encoding="utf-8", newline="") as arch:
                    esc = csv.writer(arch, delimiter=";")
                    esc.writerow(list(cols))
                    for fila in filas:
                        valores = []
                        for col in cols:
                            v = fila.get(col)
                            if v is None:
                                valores.append("")
                            else:
                                valores.append(v)
                        esc.writerow(valores)
                ok = True
                mensaje = "Exportados " + str(len(filas)) + " registros a " + str(ruta_p)
            except OSError as exc:
                mensaje = "Error exportando entidad: " + str(exc)
        return (ok, mensaje)

    def guardar_datos_lote_temporal(self):
        """Opcion exclusiva de Modo Temporal: captura snapshot profundo bajo _lock_estado y envia HTTP fuera del bloqueo."""
        resumen = {
            "exito": False,
            "resultado": "ERROR",
            "revision_datos": None,
            "insertados": 0,
            "actualizados": 0,
            "identicos": 0,
            "conflictos": [],
            "errores": [],
            "mensaje": "",
        }
        es_temporal = False
        paquete_snapshot = None
        with self._lock_estado:
            if self.modo_actual == "TEMPORAL":
                es_temporal = True
                rev_base_snap = self.revision_base_temporal
                paquete_snapshot = self.grafo.exportar_paquete_lote(rev_base_snap)

        if not es_temporal:
            resumen["mensaje"] = "Guardar datos solo esta disponible en Modo Temporal"
        else:
            salud_previa = self.cliente_http.consultar_health()
            py_ya_activo = (
                salud_previa["alcanzable"]
                and salud_previa["codigo_http"] == 200
                and salud_previa["state_py"] == "ACTIVO"
            )
            ok_back, lanzado_por_cli, msg_back = self.cliente_http.asegurar_backend_disponible()
            if not ok_back:
                resumen["mensaje"] = msg_back
            else:
                debe_notificar_ciclo = lanzado_por_cli or (not py_ya_activo)
                if debe_notificar_ciclo:
                    self.cliente_http.iniciar_aplicativo()
                try:
                    st = self.cliente_http.enviar_lote(paquete_snapshot)
                    det = st.get("detalle", {})
                    resumen["resultado"] = st.get("resultado", "ERROR")
                    resumen["revision_datos"] = st.get("revision_datos")
                    resumen["insertados"] = int(det.get("insertados", 0))
                    resumen["actualizados"] = int(det.get("actualizados", 0))
                    resumen["identicos"] = int(det.get("identicos", 0))
                    resumen["conflictos"] = list(det.get("conflictos", []))
                    resumen["errores"] = list(det.get("errores", []))
                    resumen["exito"] = (
                        st.get("estado") == "COMPLETADA"
                        and resumen["resultado"] in ("REGISTRO_EXITOSO", "MODIFICACION_EXITOSA")
                    )
                    resumen["mensaje"] = "Guardado masivo procesado (" + resumen["resultado"] + ")"
                finally:
                    if debe_notificar_ciclo:
                        self.cliente_http.notificar_inactivo()
        return resumen

    def cerrar_sesion(self):
        """Cierra ordenadamente la sesion activa notificando INACTIVO si fue persistente."""
        if self.modo_actual == "PERSISTENTE":
            self.cliente_http.notificar_inactivo()
        with self._lock_estado:
            self.modo_actual = "INACTIVO"
            self.ultima_revision_sincronizada = 0
            self.sincronizacion_local_pendiente = False


# ============================================================================
# SECCION 10B: MOTOR ESTADISTICO Y DASHBOARD MATPLOTLIB (SIN PYSIDE6)
# ============================================================================

class MotorEstadistico:
    """Calcula KPIs, estadisticas descriptivas y graficos Matplotlib (Seccion 22)."""

    def calcular_resumen_descriptivo(self, valores):
        """Calcula n, min, max, media, mediana y desviacion estandar sin errores por vacio."""
        datos = []
        for v in valores:
            ok_v, num = convertir_flotante_estricto(v)
            if ok_v:
                datos.append(num)
        n = len(datos)
        res = {
            "n": n,
            "vacio": n == 0,
            "min": 0.0,
            "max": 0.0,
            "media": 0.0,
            "mediana": 0.0,
            "desv_est": 0.0,
        }
        if n > 0:
            ordenados = sorted(datos)
            res["min"] = ordenados[0]
            res["max"] = ordenados[n - 1]
            suma = 0.0
            for x in ordenados:
                suma = suma + x
            media = suma / float(n)
            res["media"] = media
            mitad = n // 2
            if n % 2 == 1:
                res["mediana"] = ordenados[mitad]
            else:
                res["mediana"] = (ordenados[mitad - 1] + ordenados[mitad]) / 2.0
            suma_cuad = 0.0
            for x in ordenados:
                dif = x - media
                suma_cuad = suma_cuad + (dif * dif)
            res["desv_est"] = math.sqrt(suma_cuad / float(n))
        return res

    def _limpiar_departamento(self, texto):
        """Normaliza nombre de departamento para comparacion de filtros."""
        return normalizar_texto_clave(texto)

    def calcular_kpis_y_series(self, grafo, filtro_departamento="TODOS", filtro_categoria="I"):
        """Calcula los KPIs globales y las 6 series de visualizacion de la Seccion 22."""
        dep_norm = normalizar_texto_clave(filtro_departamento)
        sin_filtro_dep = (dep_norm == "") or (dep_norm == "todos")

        ciudades_act = []
        capitales_act = 0
        intersec_act = 0
        conteo_con = {
            "CONECTADA_TRONCAL": 0,
            "CONEXION_SECUNDARIA": 0,
            "CONEXION_PARCIAL": 0,
            "SIN_CONEXION_TERRESTRE": 0,
            "PENDIENTE_VERIFICACION": 0,
        }
        ids_ciu_filtradas = set()
        for cid, ciu in grafo.ciudades.items():
            if int(ciu.get("activo", 1)) == 1:
                dep_c = normalizar_texto_clave(ciu.get("departamento", ""))
                if sin_filtro_dep or (dep_norm in dep_c):
                    ciudades_act.append(ciu)
                    ids_ciu_filtradas.add(int(cid))
                    if ciu.get("tipo_vertice") == "CAPITAL":
                        capitales_act = capitales_act + 1
                    else:
                        intersec_act = intersec_act + 1
                    est_c = str(ciu.get("estado_conectividad", "PENDIENTE_VERIFICACION"))
                    if est_c in conteo_con:
                        conteo_con[est_c] = conteo_con[est_c] + 1
                    else:
                        conteo_con[est_c] = 1

        distancias_tr = []
        tiempos_tr = []
        tramos_act_total = 0
        tramos_con_geom = 0
        for tid, tr in grafo.tramos.items():
            if int(tr.get("activo", 1)) == 1:
                id_o = int(tr["id_origen"])
                id_d = int(tr["id_destino"])
                if sin_filtro_dep or (id_o in ids_ciu_filtradas) or (id_d in ids_ciu_filtradas):
                    tramos_act_total = tramos_act_total + 1
                    distancias_tr.append(float(tr["distancia_km"]))
                    tiempos_tr.append(float(tr["tiempo_estimado_min"]))
                    geom_r = grafo.geometrias_tramos.get(int(tid))
                    if geom_r is not None and len(geom_r.get("puntos", [])) >= 2:
                        tramos_con_geom = tramos_con_geom + 1

        peajes_act = {}
        peajes_geo = 0
        conteo_dep = {}
        conteo_conc = {}
        for pid, pj in grafo.peajes.items():
            if int(pj.get("activo", 1)) == 1:
                dep_p = str(pj.get("departamento", "")).strip()
                if sin_filtro_dep or (dep_norm in normalizar_texto_clave(dep_p)):
                    peajes_act[int(pid)] = pj
                    if pj.get("latitud") is not None and pj.get("longitud") is not None:
                        peajes_geo = peajes_geo + 1
                    if dep_p != "":
                        conteo_dep[dep_p] = conteo_dep.get(dep_p, 0) + 1
                    conc_p = str(pj.get("concesion", "Sin concesion")).strip()
                    if conc_p == "":
                        conc_p = "Sin concesion"
                    conteo_conc[conc_p] = conteo_conc.get(conc_p, 0) + 1

        cat_obj = str(filtro_categoria).strip().upper()
        tarifas_cat = []
        pares_top_tarifas = []
        for tar in grafo.tarifas.values():
            pid_t = int(tar["id_peaje"])
            if pid_t in peajes_act and str(tar.get("categoria", "")).strip().upper() == cat_obj:
                val_t = float(tar["valor_cop"])
                if val_t >= 0.0:
                    tarifas_cat.append(val_t)
                    pares_top_tarifas.append((peajes_act[pid_t]["nombre"], val_t))

        pares_top_tarifas_ord = sorted(pares_top_tarifas, key=lambda x: (-x[1], x[0]))
        top10_tarifas = pares_top_tarifas_ord[:10]

        hist_etiquetas = []
        hist_comb = []
        hist_peaj = []
        hist_totales = []
        hist_dist = []
        conteo_rutas = {}
        for h in grafo.historial:
            id_o = int(h["id_origen"])
            id_d = int(h["id_destino"])
            if sin_filtro_dep or (id_o in ids_ciu_filtradas) or (id_d in ids_ciu_filtradas):
                co_n = str(id_o)
                cd_n = str(id_d)
                if id_o in grafo.ciudades:
                    co_n = grafo.ciudades[id_o]["nombre"]
                if id_d in grafo.ciudades:
                    cd_n = grafo.ciudades[id_d]["nombre"]
                etq = co_n + " -> " + cd_n
                hist_etiquetas.append(etq)
                hist_comb.append(float(h["costo_comb_cop"]))
                hist_peaj.append(float(h["costo_peajes_cop"]))
                hist_totales.append(float(h["costo_total_cop"]))
                hist_dist.append(float(h["distancia_km"]))
                conteo_rutas[etq] = conteo_rutas.get(etq, 0) + 1

        top_rutas = sorted(conteo_rutas.items(), key=lambda x: (-x[1], x[0]))[:8]
        peajes_dep_ord = sorted(conteo_dep.items(), key=lambda x: (-x[1], x[0]))[:12]
        peajes_conc_ord = sorted(conteo_conc.items(), key=lambda x: (-x[1], x[0]))[:12]

        bfs_bog = grafo.ejecutar_bfs_conectividad(11001)
        perfiles_act = 0
        for pf in grafo.perfiles.values():
            if int(pf.get("activo", 1)) == 1:
                perfiles_act = perfiles_act + 1

        return {
            "filtro_departamento": filtro_departamento,
            "filtro_categoria": cat_obj,
            "kpis": {
                "ciudades_activas": len(ciudades_act),
                "capitales_activas": capitales_act,
                "intersecciones_activas": intersec_act,
                "sin_conexion_terrestre": conteo_con.get("SIN_CONEXION_TERRESTRE", 0),
                "tramos_activos": tramos_act_total,
                "tramos_con_geometria": tramos_con_geom,
                "peajes_activos": len(peajes_act),
                "peajes_georreferenciados": peajes_geo,
                "perfiles_activos": perfiles_act,
                "consultas_historial": len(hist_totales),
                "bfs_alcanzables_bogota": bfs_bog["cantidad_alcanzables"],
                "bfs_componentes_conexos": bfs_bog["componentes_conexos"],
            },
            "estadisticas": {
                "distancias": self.calcular_resumen_descriptivo(distancias_tr),
                "tiempos": self.calcular_resumen_descriptivo(tiempos_tr),
                "tarifas": self.calcular_resumen_descriptivo(tarifas_cat),
                "costos_viajes": self.calcular_resumen_descriptivo(hist_totales),
            },
            "series": {
                "distancias_tramos": distancias_tr,
                "tiempos_tramos": tiempos_tr,
                "tarifas_categoria": tarifas_cat,
                "top10_tarifas": top10_tarifas,
                "peajes_por_departamento": peajes_dep_ord,
                "peajes_por_concesion": peajes_conc_ord,
                "hist_etiquetas": hist_etiquetas,
                "hist_comb": hist_comb,
                "hist_peajes": hist_peaj,
                "hist_totales": hist_totales,
                "hist_distancias": hist_dist,
                "top_rutas": top_rutas,
                "conteo_conectividad": conteo_con,
            },
        }

    def _dibujar_mensaje_vacio(self, ax, titulo, mensaje):
        """Renderiza estado vacio informativo en un eje Matplotlib sin errores."""
        ax.set_title(titulo, fontsize=11, fontweight="bold", color="#0F2D52")
        ax.text(
            0.5,
            0.5,
            mensaje,
            ha="center",
            va="center",
            fontsize=10,
            color="#546E7A",
            transform=ax.transAxes,
        )
        ax.set_xticks([])
        ax.set_yticks([])

    def dibujar_histograma_distancias(self, fig, datos):
        """Grafico 1: Distribucion de longitudes de tramos activos (km)."""
        fig.clear()
        ax = fig.add_subplot(111)
        valores = datos["series"]["distancias_tramos"]
        if len(valores) == 0:
            self._dibujar_mensaje_vacio(
                ax,
                "Distribucion de Longitudes de Tramos (km)",
                "No hay tramos activos para el filtro seleccionado",
            )
        else:
            bins = 15
            if len(valores) < 10:
                bins = max(3, len(valores))
            ax.hist(valores, bins=bins, color="#1565C0", edgecolor="#FFFFFF", alpha=0.88)
            est = datos["estadisticas"]["distancias"]
            ax.axvline(est["media"], color="#D84315", linestyle="--", linewidth=1.8, label="Media: " + str(round(est["media"], 1)) + " km")
            ax.axvline(est["mediana"], color="#2E7D32", linestyle=":", linewidth=1.8, label="Mediana: " + str(round(est["mediana"], 1)) + " km")
            ax.set_title("Distribucion de Longitudes de Tramos (km)", fontsize=11, fontweight="bold", color="#0F2D52")
            ax.set_xlabel("Distancia (km)")
            ax.set_ylabel("Cantidad de tramos")
            ax.grid(axis="y", alpha=0.3)
            ax.legend(fontsize=8)
        fig.subplots_adjust(left=0.14, right=0.96, top=0.88, bottom=0.18, wspace=0.38)

    def dibujar_histograma_tiempos(self, fig, datos):
        """Grafico 2: Distribucion de tiempos estimados por tramo (min)."""
        fig.clear()
        ax = fig.add_subplot(111)
        valores = datos["series"]["tiempos_tramos"]
        if len(valores) == 0:
            self._dibujar_mensaje_vacio(
                ax,
                "Distribucion de Tiempos Estimados (min)",
                "No hay tramos activos para el filtro seleccionado",
            )
        else:
            bins = 15
            if len(valores) < 10:
                bins = max(3, len(valores))
            ax.hist(valores, bins=bins, color="#2E7D32", edgecolor="#FFFFFF", alpha=0.88)
            est = datos["estadisticas"]["tiempos"]
            ax.axvline(est["media"], color="#D84315", linestyle="--", linewidth=1.8, label="Media: " + str(round(est["media"], 1)) + " min")
            ax.axvline(est["mediana"], color="#1565C0", linestyle=":", linewidth=1.8, label="Mediana: " + str(round(est["mediana"], 1)) + " min")
            ax.set_title("Distribucion de Tiempos Estimados (min)", fontsize=11, fontweight="bold", color="#0F2D52")
            ax.set_xlabel("Tiempo estimado (min)")
            ax.set_ylabel("Cantidad de tramos")
            ax.grid(axis="y", alpha=0.3)
            ax.legend(fontsize=8)
        fig.subplots_adjust(left=0.14, right=0.96, top=0.88, bottom=0.18, wspace=0.38)

    def _fmt_cop_corto(self, valor):
        """Formatea montos en COP de manera compacta ($15k, $1.2M) para ejes limpios."""
        v = float(valor)
        txt = "$0"
        if v >= 1000000.0:
            txt = "$" + str(round(v / 1000000.0, 1)) + "M"
        elif v >= 1000.0:
            k_val = v / 1000.0
            if abs(k_val - round(k_val)) < 1e-6:
                txt = "$" + str(int(round(k_val))) + "k"
            else:
                txt = "$" + str(round(k_val, 1)) + "k"
        else:
            txt = "$" + str(int(round(v)))
        return txt

    def _calcular_bins_alineados(self, valores, max_barras=8):
        """Calcula bordes redondeados para histogramas de modo que cada barra tenga su rango exacto."""
        v_min = min(valores)
        v_max = max(valores)
        if v_max <= v_min:
            v_min = max(0.0, v_min - 1000.0)
            v_max = v_max + 1000.0
        rango = v_max - v_min
        pasos = (500.0, 1000.0, 2000.0, 2500.0, 5000.0, 10000.0, 20000.0, 25000.0, 50000.0, 100000.0, 200000.0, 250000.0, 500000.0)
        paso_sel = pasos[-1]
        hallado = False
        for p_cand in pasos:
            if not hallado:
                n_est = math.ceil(rango / p_cand)
                if n_est <= max_barras:
                    paso_sel = p_cand
                    hallado = True
        ini = math.floor(v_min / paso_sel) * paso_sel
        if ini < 0.0:
            ini = 0.0
        bordes = [ini]
        cur = ini
        while cur < v_max:
            cur = cur + paso_sel
            bordes.append(cur)
        if len(bordes) < 2:
            bordes.append(ini + paso_sel)
        return bordes

    def dibujar_tarifas_categoria(self, fig, datos, categoria=None):
        """Grafico 3: Histograma de tarifas con rangos alineados a cada barra + Top 10 peajes."""
        fig.clear()
        cat_txt = str(datos["filtro_categoria"])
        if categoria is not None:
            cat_txt = str(categoria)
        valores = datos["series"]["tarifas_categoria"]
        top10 = datos["series"]["top10_tarifas"]
        if len(valores) == 0:
            ax = fig.add_subplot(111)
            self._dibujar_mensaje_vacio(
                ax,
                "Tarifas de Peaje - Categoria " + cat_txt,
                "Sin tarifas validadas (>= 0 COP) para categoria " + cat_txt,
            )
        else:
            ax1 = fig.add_subplot(121)
            bordes = self._calcular_bins_alineados(valores, 7)
            conteos, bordes_res, _ = ax1.hist(
                valores, bins=bordes, color="#EF6C00", edgecolor="#FFFFFF", alpha=0.90, rwidth=0.86
            )
            centros = []
            etq_rangos = []
            idx_b = 0
            while idx_b < len(conteos):
                c_x = (float(bordes_res[idx_b]) + float(bordes_res[idx_b + 1])) / 2.0
                centros.append(c_x)
                etq_rangos.append(
                    self._fmt_cop_corto(bordes_res[idx_b]) + "-" + self._fmt_cop_corto(bordes_res[idx_b + 1])
                )
                cnt_int = int(round(float(conteos[idx_b])))
                if cnt_int > 0:
                    ax1.text(
                        c_x,
                        float(conteos[idx_b]) + 0.35,
                        str(cnt_int),
                        ha="center",
                        va="bottom",
                        fontsize=8,
                        fontweight="bold",
                        color="#0F2D52",
                    )
                idx_b = idx_b + 1
            ax1.set_xticks(centros)
            ax1.set_xticklabels(etq_rangos, rotation=32, ha="right", fontsize=8)
            ax1.set_title("Dispersion Tarifas Cat. " + cat_txt, fontsize=10, fontweight="bold", color="#0F2D52")
            ax1.set_xlabel("Rango de tarifa (COP)")
            ax1.set_ylabel("Cantidad de peajes")
            ax1.set_ylim(0, max(1.0, float(max(conteos)) * 1.16))
            ax1.grid(axis="y", alpha=0.3)

            ax2 = fig.add_subplot(122)
            etiquetas = []
            montos = []
            for nom, val in reversed(top10):
                etiquetas.append(nom[:20])
                montos.append(val)
            ax2.barh(etiquetas, montos, color="#1565C0", alpha=0.9)
            ax2.set_title("Top 10 Peajes Mas Costosos (Cat. " + cat_txt + ")", fontsize=10, fontweight="bold", color="#0F2D52")
            ax2.set_xlabel("Tarifa (COP)")
            ax2.tick_params(axis="y", labelsize=8)
            ax2.grid(axis="x", alpha=0.3)
        fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.23, wspace=0.44)

    def dibujar_peajes_agrupados(self, fig, datos, agrupar_por="departamento"):
        """Grafico 4: Peajes activos por departamento o concesion (barras horizontales)."""
        fig.clear()
        ax = fig.add_subplot(111)
        if agrupar_por == "concesion":
            pares = datos["series"]["peajes_por_concesion"]
            titulo = "Peajes Activos por Concesion (Top 12)"
        else:
            pares = datos["series"]["peajes_por_departamento"]
            titulo = "Peajes Activos por Departamento (Top 12)"
        if len(pares) == 0:
            self._dibujar_mensaje_vacio(ax, titulo, "No hay peajes activos para mostrar")
        else:
            etiquetas = []
            cantidades = []
            for k, v in reversed(pares):
                etiquetas.append(str(k)[:24])
                cantidades.append(int(v))
            ax.barh(etiquetas, cantidades, color="#00838F", alpha=0.9)
            ax.set_title(titulo, fontsize=11, fontweight="bold", color="#0F2D52")
            ax.set_xlabel("Cantidad de peajes")
            ax.tick_params(axis="y", labelsize=8)
            ax.grid(axis="x", alpha=0.3)
        fig.subplots_adjust(left=0.14, right=0.96, top=0.88, bottom=0.18, wspace=0.38)

    def dibujar_costos_historial(self, fig, datos):
        """Grafico 5: Barras apiladas Combustible vs Peajes + Histograma de costos totales."""
        fig.clear()
        comb = datos["series"]["hist_comb"]
        peaj = datos["series"]["hist_peajes"]
        tot = datos["series"]["hist_totales"]
        etq = datos["series"]["hist_etiquetas"]
        if len(tot) == 0:
            ax = fig.add_subplot(111)
            self._dibujar_mensaje_vacio(
                ax,
                "Desglose y Distribucion de Costos en Historial",
                "Sin consultas registradas en esta sesion.\nCalcule una ruta en el Explorador para alimentar este grafico.",
            )
        else:
            n_ult = min(10, len(tot))
            etq_u = [e[:18] for e in etq[-n_ult:]]
            comb_u = comb[-n_ult:]
            peaj_u = peaj[-n_ult:]
            xs = list(range(len(etq_u)))

            ax1 = fig.add_subplot(121)
            ax1.bar(xs, comb_u, color="#1E88E5", label="Combustible (COP)")
            ax1.bar(xs, peaj_u, bottom=comb_u, color="#FB8C00", label="Peajes (COP)")
            ax1.set_xticks(xs)
            ax1.set_xticklabels(etq_u, rotation=30, ha="right", fontsize=7)
            ax1.set_title("Combustible vs Peajes (ultimas consultas)", fontsize=10, fontweight="bold", color="#0F2D52")
            ax1.set_ylabel("COP")
            ax1.grid(axis="y", alpha=0.3)
            ax1.legend(fontsize=8)

            ax2 = fig.add_subplot(122)
            bins = min(10, max(3, len(tot)))
            ax2.hist(tot, bins=bins, color="#5E35B1", edgecolor="#FFFFFF", alpha=0.88)
            ax2.set_title("Distribucion Costos Totales (COP)", fontsize=10, fontweight="bold", color="#0F2D52")
            ax2.set_xlabel("Costo total (COP)")
            ax2.set_ylabel("Consultas")
            ax2.grid(axis="y", alpha=0.3)
        fig.subplots_adjust(left=0.14, right=0.96, top=0.88, bottom=0.18, wspace=0.38)

    def dibujar_top_rutas_y_conectividad(self, fig, datos):
        """Grafico 6: Top rutas consultadas + Cobertura por estado de conectividad."""
        fig.clear()
        top_r = datos["series"]["top_rutas"]
        con = datos["series"]["conteo_conectividad"]

        ax1 = fig.add_subplot(121)
        if len(top_r) == 0:
            self._dibujar_mensaje_vacio(
                ax1,
                "Top Rutas Mas Consultadas",
                "Sin consultas registradas en esta sesion",
            )
        else:
            etq = []
            cnts = []
            for r_txt, cnt in reversed(top_r):
                etq.append(r_txt[:22])
                cnts.append(int(cnt))
            ax1.barh(etq, cnts, color="#3949AB", alpha=0.9)
            ax1.set_title("Top Rutas Mas Consultadas", fontsize=10, fontweight="bold", color="#0F2D52")
            ax1.set_xlabel("Consultas")
            ax1.tick_params(axis="y", labelsize=8)
            ax1.grid(axis="x", alpha=0.3)

        ax2 = fig.add_subplot(122)
        cats_c = ["Troncal", "Secundaria", "Parcial", "Sin terrestre"]
        vals_c = [
            int(con.get("CONECTADA_TRONCAL", 0)),
            int(con.get("CONEXION_SECUNDARIA", 0)),
            int(con.get("CONEXION_PARCIAL", 0)),
            int(con.get("SIN_CONEXION_TERRESTRE", 0)),
        ]
        cols_c = ["#2E7D32", "#F9A825", "#FB8C00", "#C62828"]
        ax2.bar(cats_c, vals_c, color=cols_c, alpha=0.9)
        ax2.set_title("Nodos Activos por Conectividad Terrestre", fontsize=10, fontweight="bold", color="#0F2D52")
        ax2.set_ylabel("Cantidad de nodos")
        ax2.tick_params(axis="x", labelsize=8)
        ax2.grid(axis="y", alpha=0.3)
        fig.subplots_adjust(left=0.14, right=0.96, top=0.88, bottom=0.18, wspace=0.38)

    def dibujar_combustible_vs_peajes(self, fig, datos):
        """Grafica dedicada (ventana propia): Barras apiladas Combustible vs Peajes."""
        fig.clear()
        ax = fig.add_subplot(111)
        comb = datos["series"]["hist_comb"]
        peaj = datos["series"]["hist_peajes"]
        tot = datos["series"]["hist_totales"]
        etq = datos["series"]["hist_etiquetas"]
        if len(tot) == 0:
            self._dibujar_mensaje_vacio(
                ax,
                "Combustible vs Peajes (Ultimas Consultas)",
                "Sin consultas registradas en esta sesion.\nCalcule una ruta en el Explorador para alimentar este grafico.",
            )
        else:
            n_ult = min(12, len(tot))
            etq_u = [e[:28] for e in etq[-n_ult:]]
            comb_u = comb[-n_ult:]
            peaj_u = peaj[-n_ult:]
            tot_u = tot[-n_ult:]
            xs = list(range(len(etq_u)))
            ax.bar(xs, comb_u, width=0.58, color="#1E88E5", label="Combustible (COP)")
            ax.bar(xs, peaj_u, width=0.58, bottom=comb_u, color="#FB8C00", label="Peajes (COP)")
            max_y = max(tot_u)
            for idx_x, tv in enumerate(tot_u):
                ax.text(
                    idx_x,
                    float(tv) + (max_y * 0.02),
                    self._fmt_cop_corto(tv),
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                    fontweight="bold",
                    color="#0F2D52",
                )
            ax.set_xticks(xs)
            ax.set_xticklabels(etq_u, rotation=26, ha="right", fontsize=9)
            ax.set_ylim(0, max(1.0, max_y * 1.15))
            ax.set_title("Combustible vs Peajes (Ultimas Consultas)", fontsize=12, fontweight="bold", color="#0F2D52")
            ax.set_ylabel("Costo (COP)", fontsize=10)
            ax.grid(axis="y", alpha=0.3)
            ax.legend(fontsize=9)
        fig.subplots_adjust(left=0.12, right=0.96, top=0.90, bottom=0.24)

    def dibujar_distribucion_costos(self, fig, datos):
        """Grafica dedicada (ventana propia): Distribucion de Costos Totales sin solapamiento."""
        fig.clear()
        ax = fig.add_subplot(111)
        tot = datos["series"]["hist_totales"]
        if len(tot) == 0:
            self._dibujar_mensaje_vacio(
                ax,
                "Distribucion de Costos Totales (COP)",
                "Sin consultas registradas en esta sesion.\nCalcule rutas en el Explorador para visualizar la distribucion.",
            )
        else:
            bordes = self._calcular_bins_alineados(tot, 8)
            conteos, bordes_res, _ = ax.hist(
                tot, bins=bordes, color="#5E35B1", edgecolor="#FFFFFF", alpha=0.90, rwidth=0.84
            )
            centros = []
            etq_r = []
            idx_b = 0
            while idx_b < len(conteos):
                c_x = (float(bordes_res[idx_b]) + float(bordes_res[idx_b + 1])) / 2.0
                centros.append(c_x)
                etq_r.append(
                    self._fmt_cop_corto(bordes_res[idx_b]) + " - " + self._fmt_cop_corto(bordes_res[idx_b + 1])
                )
                cnt_i = int(round(float(conteos[idx_b])))
                if cnt_i > 0:
                    ax.text(
                        c_x,
                        float(conteos[idx_b]) + 0.08,
                        str(cnt_i),
                        ha="center",
                        va="bottom",
                        fontsize=9,
                        fontweight="bold",
                        color="#0F2D52",
                    )
                idx_b = idx_b + 1
            ax.set_xticks(centros)
            ax.set_xticklabels(etq_r, rotation=24, ha="right", fontsize=9)
            ax.set_ylim(0, max(1.0, float(max(conteos)) * 1.18))
            ax.set_title("Distribucion de Costos Totales (COP)", fontsize=12, fontweight="bold", color="#0F2D52")
            ax.set_xlabel("Rango de costo total (COP)", fontsize=10)
            ax.set_ylabel("Numero de consultas", fontsize=10)
            ax.grid(axis="y", alpha=0.3)
        fig.subplots_adjust(left=0.11, right=0.96, top=0.90, bottom=0.22)

    def dibujar_top_rutas(self, fig, datos):
        """Grafica dedicada (ventana propia): Top Rutas Mas Consultadas con nombres completos."""
        fig.clear()
        ax = fig.add_subplot(111)
        top_r = datos["series"]["top_rutas"]
        if len(top_r) == 0:
            self._dibujar_mensaje_vacio(
                ax,
                "Top Rutas Mas Consultadas",
                "Sin consultas registradas en esta sesion.",
            )
        else:
            etq = []
            cnts = []
            for r_txt, cnt in reversed(top_r):
                etq.append(str(r_txt)[:38])
                cnts.append(int(cnt))
            ax.barh(etq, cnts, color="#3949AB", alpha=0.92, height=0.62)
            max_c = max(cnts)
            for idx_y, val_c in enumerate(cnts):
                ax.text(
                    float(val_c) + max(0.05, max_c * 0.02),
                    idx_y,
                    str(val_c),
                    va="center",
                    ha="left",
                    fontsize=9,
                    fontweight="bold",
                    color="#0F2D52",
                )
            ax.set_xlim(0, max(1.0, float(max_c) * 1.18))
            ax.set_title("Top Rutas Mas Consultadas", fontsize=12, fontweight="bold", color="#0F2D52")
            ax.set_xlabel("Cantidad de consultas", fontsize=10)
            ax.tick_params(axis="y", labelsize=9.5)
            ax.grid(axis="x", alpha=0.3)
        fig.subplots_adjust(left=0.34, right=0.95, top=0.90, bottom=0.14)

    def dibujar_conectividad_nodos(self, fig, datos):
        """Grafica dedicada (ventana propia): Nodos Activos por Conectividad Terrestre."""
        fig.clear()
        ax = fig.add_subplot(111)
        con = datos["series"]["conteo_conectividad"]
        cats_c = ["Troncal", "Secundaria", "Parcial", "Sin conexion terrestre"]
        vals_c = [
            int(con.get("CONECTADA_TRONCAL", 0)),
            int(con.get("CONEXION_SECUNDARIA", 0)),
            int(con.get("CONEXION_PARCIAL", 0)),
            int(con.get("SIN_CONEXION_TERRESTRE", 0)),
        ]
        cols_c = ["#2E7D32", "#F9A825", "#FB8C00", "#C62828"]
        ax.bar(cats_c, vals_c, color=cols_c, alpha=0.92, width=0.56)
        max_v = max(1, max(vals_c))
        for idx_x, vv in enumerate(vals_c):
            ax.text(
                idx_x,
                float(vv) + (max_v * 0.025),
                str(vv),
                ha="center",
                va="bottom",
                fontsize=10,
                fontweight="bold",
                color="#0F2D52",
            )
        ax.set_ylim(0, float(max_v) * 1.16)
        ax.set_title("Nodos Activos por Conectividad Terrestre", fontsize=12, fontweight="bold", color="#0F2D52")
        ax.set_ylabel("Cantidad de nodos activos", fontsize=10)
        ax.tick_params(axis="x", labelsize=10)
        ax.grid(axis="y", alpha=0.3)
        fig.subplots_adjust(left=0.11, right=0.96, top=0.90, bottom=0.14)


# ============================================================================
# SECCION 10C: GENERADOR DE MAPA INTERACTIVO FOLIUM Y VISOR OFFLINE (SIN PYSIDE6)
# ============================================================================

COLORES_CRITERIO_MAPA = {
    "DISTANCIA": "#1565C0",
    "TIEMPO": "#2E7D32",
    "COSTO": "#D84315",
}

ETIQUETAS_CAPA_CRITERIO = {
    "DISTANCIA": "Ruta mas corta (Azul)",
    "TIEMPO": "Ruta mas rapida (Verde)",
    "COSTO": "Ruta mas economica (Terracota)",
}


class GeneradorMapaFolium:
    """Construye mapas Folium/Leaflet multi-capa y respaldo vectorial Matplotlib."""

    def generar_html_mapa(
        self,
        grafo,
        comparativa_tres,
        criterio_activo,
        ruta_html,
        mostrar_todas_capas=True,
        id_origen_sel=None,
        id_destino_sel=None,
    ):
        """Genera HTML local Folium/Leaflet con capas Gd/Gt/Gc, nodos y peajes."""
        folium_mod = importlib.import_module("folium")
        crit_act = str(criterio_activo).upper()
        if crit_act not in COLORES_CRITERIO_MAPA:
            crit_act = "COSTO"

        mapa = folium_mod.Map(location=[4.65, -74.1], zoom_start=6, tiles="OpenStreetMap")

        capa_nodos = folium_mod.FeatureGroup(name="Capitales y Nodos (Conectividad)", show=True)
        for cid, ciu in grafo.ciudades.items():
            if int(ciu.get("activo", 1)) == 1:
                est_c = str(ciu.get("estado_conectividad", ""))
                color_mk = "#2E7D32"
                if est_c == "SIN_CONEXION_TERRESTRE":
                    color_mk = "#C62828"
                elif est_c != "CONECTADA_TRONCAL":
                    color_mk = "#F9A825"
                radio_mk = 4
                if ciu.get("tipo_vertice") == "CAPITAL":
                    radio_mk = 6
                popup_txt = (
                    "<b>"
                    + str(ciu["nombre"])
                    + "</b><br>Depto: "
                    + str(ciu["departamento"])
                    + "<br>Tipo: "
                    + str(ciu["tipo_vertice"])
                    + "<br>Estado: "
                    + est_c
                )
                folium_mod.CircleMarker(
                    location=[float(ciu["latitud"]), float(ciu["longitud"])],
                    radius=radio_mk,
                    color=color_mk,
                    fill=True,
                    fill_opacity=0.85,
                    popup=folium_mod.Popup(popup_txt, max_width=240),
                    tooltip=str(ciu["nombre"]),
                ).add_to(capa_nodos)
        capa_nodos.add_to(mapa)

        min_lat = 999.0
        max_lat = -999.0
        min_lon = 999.0
        max_lon = -999.0
        conteo_pts_encuadre = 0

        res_activo = None
        capas_ruta_js = {}
        if isinstance(comparativa_tres, dict):
            res_activo = comparativa_tres.get(crit_act)
            for ck in ("DISTANCIA", "TIEMPO", "COSTO"):
                rk = comparativa_tres.get(ck)
                if rk is not None and rk.get("valido"):
                    mostrar_capa = (ck == crit_act) or bool(mostrar_todas_capas)
                    capa_ruta = folium_mod.FeatureGroup(
                        name=ETIQUETAS_CAPA_CRITERIO[ck], show=mostrar_capa
                    )
                    capas_ruta_js[ck] = capa_ruta.get_name()
                    color_linea = COLORES_CRITERIO_MAPA[ck]
                    grosor = 5
                    opacidad = 0.90
                    if bool(mostrar_todas_capas):
                        if ck == "DISTANCIA":
                            grosor = 8
                            opacidad = 0.65
                        elif ck == "TIEMPO":
                            grosor = 5.5
                            opacidad = 0.80
                        else:
                            grosor = 3.2
                            opacidad = 0.96
                    elif ck == crit_act:
                        grosor = 5.5
                        opacidad = 0.94
                    for seg in rk.get("segmentos_geometria", []):
                        estilo_dash = None
                        if not seg.get("geometria_detallada", True):
                            estilo_dash = "8, 6"
                        folium_mod.PolyLine(
                            locations=seg["puntos"],
                            color=color_linea,
                            weight=grosor,
                            opacity=opacidad,
                            dash_array=estilo_dash,
                            tooltip=ETIQUETAS_CAPA_CRITERIO[ck]
                            + " · Tramo #"
                            + str(seg["id_tramo"]),
                        ).add_to(capa_ruta)
                        if ck == crit_act or bool(mostrar_todas_capas):
                            for pt in seg["puntos"]:
                                lat_p = float(pt[0])
                                lon_p = float(pt[1])
                                if lat_p < min_lat:
                                    min_lat = lat_p
                                if lat_p > max_lat:
                                    max_lat = lat_p
                                if lon_p < min_lon:
                                    min_lon = lon_p
                                if lon_p > max_lon:
                                    max_lon = lon_p
                                conteo_pts_encuadre = conteo_pts_encuadre + 1
                    capa_ruta.add_to(mapa)

        capa_peajes = folium_mod.FeatureGroup(name="Peajes del recorrido", show=True)
        peajes_por_id = {}
        peajes_orden = []
        rutas_por_peaje = {}
        if isinstance(comparativa_tres, dict):
            for ck_pj in ("DISTANCIA", "TIEMPO", "COSTO"):
                rk_pj = comparativa_tres.get(ck_pj)
                if rk_pj is not None and rk_pj.get("valido") and (ck_pj in capas_ruta_js):
                    for pj_m in rk_pj.get("detalle_peajes", []):
                        pid_m = int(pj_m.get("id_peaje", 0))
                        if pid_m not in peajes_por_id:
                            peajes_por_id[pid_m] = pj_m
                            peajes_orden.append(pid_m)
                            rutas_por_peaje[pid_m] = []
                        if capas_ruta_js[ck_pj] not in rutas_por_peaje[pid_m]:
                            rutas_por_peaje[pid_m].append(capas_ruta_js[ck_pj])

        vinculos_peaje_js = []
        for pid_m in peajes_orden:
            pj = peajes_por_id[pid_m]
            if pj.get("latitud") is not None and pj.get("longitud") is not None:
                lat_pj = float(pj["latitud"])
                lon_pj = float(pj["longitud"])
                if pj.get("tarifa_disponible"):
                    val_txt = str(round(float(pj["valor_cop"]), 0)) + " COP"
                else:
                    val_txt = "PENDIENTE (" + str(pj.get("motivo_pendiente", "")) + ")"
                html_pj = (
                    "<b>Peaje "
                    + str(pj["nombre_peaje"])
                    + "</b><br>Concesion: "
                    + str(pj.get("concesion", ""))
                    + "<br>Sentido: "
                    + str(pj.get("sentido_cobro", ""))
                    + "<br>Categoria: "
                    + str(pj.get("categoria_resuelta", ""))
                    + "<br>Tarifa: "
                    + val_txt
                    + "<br>Evidencia: "
                    + str(pj.get("estado_evidencia", ""))
                )
                mk_pj = folium_mod.Marker(
                    location=[lat_pj, lon_pj],
                    popup=folium_mod.Popup(html_pj, max_width=280),
                    tooltip=str(pj["nombre_peaje"]) + " (" + val_txt + ")",
                    icon=folium_mod.Icon(color="darkblue", icon="info-sign"),
                )
                mk_pj.add_to(capa_peajes)
                vinculos_peaje_js.append(
                    "{m:" + mk_pj.get_name() + ",rutas:[" + ",".join(rutas_por_peaje[pid_m]) + "]}"
                )
        capa_peajes.add_to(mapa)



        id_o_mk = id_origen_sel
        id_d_mk = id_destino_sel
        if res_activo is not None:
            if id_o_mk is None:
                id_o_mk = res_activo.get("id_origen")
            if id_d_mk is None:
                id_d_mk = res_activo.get("id_destino")

        if id_o_mk is not None and int(id_o_mk) in grafo.ciudades:
            co = grafo.ciudades[int(id_o_mk)]
            lat_o = float(co["latitud"])
            lon_o = float(co["longitud"])
            folium_mod.Marker(
                location=[lat_o, lon_o],
                popup="<b>ORIGEN:</b> " + str(co["nombre"]),
                tooltip="Origen: " + str(co["nombre"]),
                icon=folium_mod.Icon(color="green", icon="play"),
            ).add_to(mapa)
            if lat_o < min_lat:
                min_lat = lat_o
            if lat_o > max_lat:
                max_lat = lat_o
            if lon_o < min_lon:
                min_lon = lon_o
            if lon_o > max_lon:
                max_lon = lon_o
            conteo_pts_encuadre = conteo_pts_encuadre + 1

        if id_d_mk is not None and int(id_d_mk) in grafo.ciudades:
            cd = grafo.ciudades[int(id_d_mk)]
            lat_d = float(cd["latitud"])
            lon_d = float(cd["longitud"])
            folium_mod.Marker(
                location=[lat_d, lon_d],
                popup="<b>DESTINO:</b> " + str(cd["nombre"]) + " (" + str(cd["estado_conectividad"]) + ")",
                tooltip="Destino: " + str(cd["nombre"]),
                icon=folium_mod.Icon(color="red", icon="flag"),
            ).add_to(mapa)
            if lat_d < min_lat:
                min_lat = lat_d
            if lat_d > max_lat:
                max_lat = lat_d
            if lon_d < min_lon:
                min_lon = lon_d
            if lon_d > max_lon:
                max_lon = lon_d
            conteo_pts_encuadre = conteo_pts_encuadre + 1

        if conteo_pts_encuadre >= 2 and min_lat <= max_lat and min_lon <= max_lon:
            if abs(max_lat - min_lat) > 0.01 or abs(max_lon - min_lon) > 0.01:
                d_lat = max(0.08, (max_lat - min_lat) * 0.08)
                d_lon = max(0.08, (max_lon - min_lon) * 0.08)
                mapa.fit_bounds(
                    [[min_lat - d_lat, min_lon - d_lon], [max_lat + d_lat, max_lon + d_lon]],
                    padding_top_left=(65, 75),
                    padding_bottom_right=(70, 60),
                )

        folium_mod.LayerControl(collapsed=False).add_to(mapa)
        mapa.save(str(ruta_html))
        if (len(vinculos_peaje_js) > 0 or len(capas_ruta_js) > 0) and Path(ruta_html).exists():
            pares_capas_js = []
            for ck_js, fg_js in capas_ruta_js.items():
                pares_capas_js.append("'" + ck_js + "':" + fg_js)
            js_sync_peajes = (
                "\n<script>(function(){"
                "var _m=" + mapa.get_name() + ";"
                "var _cp=" + capa_peajes.get_name() + ";"
                "var _v=[" + ",".join(vinculos_peaje_js) + "];"
                "var _cr={" + ",".join(pares_capas_js) + "};"
                "var _enSync=false;"
                "function _sincronizarPeajesPera(){"
                "if(_enSync){return;}"
                "_enSync=true;"
                "try{"
                "for(var i=0;i<_v.length;i++){"
                "var it=_v[i];var vis=false;"
                "for(var j=0;j<it.rutas.length;j++){"
                "if(_m.hasLayer(it.rutas[j])){vis=true;}"
                "}"
                "if(vis){if(!_cp.hasLayer(it.m)){_cp.addLayer(it.m);}}"
                "else{if(_cp.hasLayer(it.m)){_cp.removeLayer(it.m);}}"
                "}"
                "}finally{_enSync=false;}"
                "}"
                "window._peraEnfocarRuta=function(crit){"
                "var c=String(crit||'').toUpperCase();"
                "for(var k in _cr){"
                "if(Object.prototype.hasOwnProperty.call(_cr,k)){"
                "if(k===c){if(!_m.hasLayer(_cr[k])){_m.addLayer(_cr[k]);}}"
                "else{if(_m.hasLayer(_cr[k])){_m.removeLayer(_cr[k]);}}"
                "}"
                "}"
                "_sincronizarPeajesPera();"
                "};"
                "_m.on('overlayadd',_sincronizarPeajesPera);"
                "_m.on('overlayremove',_sincronizarPeajesPera);"
                "_m.on('layeradd',_sincronizarPeajesPera);"
                "_m.on('layerremove',_sincronizarPeajesPera);"
                "_sincronizarPeajesPera();"
                "})();</script>\n"
            )
            html_final_m = Path(ruta_html).read_text(encoding="utf-8")
            if "</html>" in html_final_m:
                html_final_m = html_final_m.replace("</html>", js_sync_peajes + "</html>", 1)
            else:
                html_final_m = html_final_m + js_sync_peajes
            Path(ruta_html).write_text(html_final_m, encoding="utf-8")
        return Path(ruta_html).exists() and Path(ruta_html).stat().st_size > 500

    def dibujar_mapa_vectorial_offline(
        self,
        fig,
        grafo,
        resultado_activo,
        id_origen_sel=None,
        id_destino_sel=None,
        comparativa_tres=None,
        mostrar_todas_capas=False,
    ):
        """Dibuja red vial, conectividad, ruta optima y peajes 100% offline en Matplotlib."""
        fig.clear()
        ax = fig.add_subplot(111)

        # 1. Red vial base en gris suave usando geometrias locales
        for tid, tr in grafo.tramos.items():
            if int(tr.get("activo", 1)) == 1:
                geom_r = grafo.geometrias_tramos.get(int(tid))
                if geom_r is not None and len(geom_r.get("puntos", [])) >= 2:
                    pts_base = geom_r["puntos"]
                    lons_b = [float(p[1]) for p in pts_base]
                    lats_b = [float(p[0]) for p in pts_base]
                    ax.plot(lons_b, lats_b, color="#CFD8DC", linewidth=0.9, zorder=1)
                else:
                    co_b = grafo.ciudades.get(int(tr["id_origen"]))
                    cd_b = grafo.ciudades.get(int(tr["id_destino"]))
                    if co_b is not None and cd_b is not None:
                        ax.plot(
                            [float(co_b["longitud"]), float(cd_b["longitud"])],
                            [float(co_b["latitud"]), float(cd_b["latitud"])],
                            color="#E0E0E0",
                            linewidth=0.7,
                            zorder=1,
                        )

        # 2. Nodos activos por conectividad
        x_tr, y_tr = [], []
        x_sc, y_sc = [], []
        x_sd, y_sd = [], []
        for ciu in grafo.ciudades.values():
            if int(ciu.get("activo", 1)) == 1:
                est_c = str(ciu.get("estado_conectividad", ""))
                lon_c = float(ciu["longitud"])
                lat_c = float(ciu["latitud"])
                if est_c == "CONECTADA_TRONCAL":
                    x_tr.append(lon_c)
                    y_tr.append(lat_c)
                elif est_c == "SIN_CONEXION_TERRESTRE":
                    x_sd.append(lon_c)
                    y_sd.append(lat_c)
                else:
                    x_sc.append(lon_c)
                    y_sc.append(lat_c)
                if ciu.get("tipo_vertice") == "CAPITAL" and est_c == "SIN_CONEXION_TERRESTRE":
                    ax.annotate(str(ciu["nombre"]), (lon_c, lat_c), fontsize=7, color="#B71C1C")

        if len(x_tr) > 0:
            ax.scatter(x_tr, y_tr, s=16, color="#2E7D32", label="Troncal", zorder=2)
        if len(x_sc) > 0:
            ax.scatter(x_sc, y_sc, s=18, color="#F9A825", label="Secundaria/Parcial", zorder=2)
        if len(x_sd) > 0:
            ax.scatter(x_sd, y_sd, s=24, color="#C62828", label="Sin conexion terrestre", zorder=3)

        # 3. Ruta(s) activa(s) y peajes
        rutas_a_dibujar = []
        if bool(mostrar_todas_capas) and isinstance(comparativa_tres, dict):
            for ck_o in ("DISTANCIA", "TIEMPO", "COSTO"):
                rk_o = comparativa_tres.get(ck_o)
                if rk_o is not None and rk_o.get("valido"):
                    rutas_a_dibujar.append((ck_o, rk_o))
        elif resultado_activo is not None and resultado_activo.get("valido"):
            crit_a = str(resultado_activo.get("criterio", "COSTO")).upper()
            rutas_a_dibujar.append((crit_a, resultado_activo))

        nombres_leyenda_off = {
            "DISTANCIA": "Mas corta",
            "TIEMPO": "Mas rapida",
            "COSTO": "Mas economica",
        }
        peajes_vistos_off = set()
        xpj = []
        ypj = []
        for idx_rd, par_rd in enumerate(rutas_a_dibujar):
            crit_rd = par_rd[0]
            res_rd = par_rd[1]
            col_r = COLORES_CRITERIO_MAPA.get(crit_rd, "#1565C0")
            grosor_rd = 2.8
            if len(rutas_a_dibujar) > 1:
                grosor_rd = 3.4 - (idx_rd * 0.5)
            primera_etq = True
            for seg in res_rd.get("segmentos_geometria", []):
                lons_r = [float(p[1]) for p in seg["puntos"]]
                lats_r = [float(p[0]) for p in seg["puntos"]]
                estilo = "-"
                if not seg.get("geometria_detallada", True):
                    estilo = "--"
                etq_r = None
                if primera_etq:
                    etq_r = nombres_leyenda_off.get(crit_rd, "Ruta")
                    primera_etq = False
                ax.plot(lons_r, lats_r, color=col_r, linestyle=estilo, linewidth=grosor_rd, alpha=0.88, label=etq_r, zorder=4 + idx_rd)

            for pj in res_rd.get("detalle_peajes", []):
                pid_o = int(pj.get("id_peaje", 0))
                if pid_o not in peajes_vistos_off and pj.get("latitud") is not None and pj.get("longitud") is not None:
                    peajes_vistos_off.add(pid_o)
                    xpj.append(float(pj["longitud"]))
                    ypj.append(float(pj["latitud"]))
        if len(xpj) > 0:
            ax.scatter(xpj, ypj, s=36, marker="^", color="#0D47A1", label="Peajes", zorder=8)

        if id_origen_sel is not None and int(id_origen_sel) in grafo.ciudades:
            co = grafo.ciudades[int(id_origen_sel)]
            ax.scatter([float(co["longitud"])], [float(co["latitud"])], s=70, marker="o", color="#00C853", edgecolor="#000000", label="Origen", zorder=6)
        if id_destino_sel is not None and int(id_destino_sel) in grafo.ciudades:
            cd = grafo.ciudades[int(id_destino_sel)]
            ax.scatter([float(cd["longitud"])], [float(cd["latitud"])], s=70, marker="s", color="#D50000", edgecolor="#000000", label="Destino", zorder=6)

        ax.set_title("Mapa de Colombia sin conexion", fontsize=10, fontweight="bold", color="#0F2D52")
        ax.set_xlabel("Longitud")
        ax.set_ylabel("Latitud")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="lower left", fontsize=7, ncol=2)
        fig.subplots_adjust(left=0.14, right=0.96, top=0.88, bottom=0.18, wspace=0.38)


# ============================================================================
# SECCION 11: PRUEBA DE CONCEPTO (PoC) REPRESENTATIVA DE FASE 4B (SECCION 20)
# ============================================================================

def _consultar_pmc_handle(h_proc):
    """Consulta GetProcessMemoryInfo (WorkingSet, PeakWorkingSet, Pagefile) para un handle Win32."""
    datos = {
        "ok": False,
        "working_set_mb": 0.0,
        "peak_working_set_mb": 0.0,
        "pagefile_mb": 0.0,
        "peak_pagefile_mb": 0.0,
    }
    if os.name == "nt" and h_proc:
        try:
            class _ProcessMemoryCounters(ctypes.Structure):
                _fields_ = [
                    ("cb", ctypes.c_ulong),
                    ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            pmc = _ProcessMemoryCounters()
            pmc.cb = ctypes.sizeof(pmc)
            fn_mem = ctypes.windll.psapi.GetProcessMemoryInfo
            fn_mem.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
            fn_mem.restype = ctypes.c_int
            ok = fn_mem(h_proc, ctypes.byref(pmc), pmc.cb)
            if ok:
                datos["ok"] = True
                datos["working_set_mb"] = round(float(pmc.WorkingSetSize) / 1048576.0, 2)
                datos["peak_working_set_mb"] = round(float(pmc.PeakWorkingSetSize) / 1048576.0, 2)
                datos["pagefile_mb"] = round(float(pmc.PagefileUsage) / 1048576.0, 2)
                datos["peak_pagefile_mb"] = round(float(pmc.PeakPagefileUsage) / 1048576.0, 2)
        except OSError:
            datos["ok"] = False
    return datos


def _listar_procesos_descendientes_win(pid_raiz):
    """Lista procesos hijos/descendientes (ej. QtWebEngineProcess.exe) via Toolhelp32 (stdlib)."""
    resultado = []
    if os.name == "nt":
        try:
            class _ProcessEntry32W(ctypes.Structure):
                _fields_ = [
                    ("dwSize", ctypes.c_ulong),
                    ("cntUsage", ctypes.c_ulong),
                    ("th32ProcessID", ctypes.c_ulong),
                    ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", ctypes.c_ulong),
                    ("cntThreads", ctypes.c_ulong),
                    ("th32ParentProcessID", ctypes.c_ulong),
                    ("pcPriClassBase", ctypes.c_long),
                    ("dwFlags", ctypes.c_ulong),
                    ("szExeFile", ctypes.c_wchar * 260),
                ]

            k32 = ctypes.windll.kernel32
            k32.CreateToolhelp32Snapshot.argtypes = [ctypes.c_ulong, ctypes.c_ulong]
            k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
            k32.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            k32.Process32FirstW.restype = ctypes.c_int
            k32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            k32.Process32NextW.restype = ctypes.c_int
            k32.CloseHandle.argtypes = [ctypes.c_void_p]
            k32.CloseHandle.restype = ctypes.c_int

            h_snap = k32.CreateToolhelp32Snapshot(0x00000002, 0)
            if h_snap and h_snap != ctypes.c_void_p(-1).value:
                padres_hijos = {}
                nombres_pid = {}
                try:
                    entry = _ProcessEntry32W()
                    entry.dwSize = ctypes.sizeof(_ProcessEntry32W)
                    tiene = bool(k32.Process32FirstW(h_snap, ctypes.byref(entry)))
                    while tiene:
                        pid_c = int(entry.th32ProcessID)
                        ppid_c = int(entry.th32ParentProcessID)
                        nombres_pid[pid_c] = str(entry.szExeFile)
                        if ppid_c not in padres_hijos:
                            padres_hijos[ppid_c] = []
                        padres_hijos[ppid_c].append(pid_c)
                        tiene = bool(k32.Process32NextW(h_snap, ctypes.byref(entry)))
                finally:
                    k32.CloseHandle(h_snap)

                visitados = {int(pid_raiz)}
                cola = [int(pid_raiz)]
                idx = 0
                while idx < len(cola):
                    actual = cola[idx]
                    idx = idx + 1
                    for hijo in padres_hijos.get(actual, []):
                        if hijo not in visitados:
                            visitados.add(hijo)
                            cola.append(hijo)
                            resultado.append((hijo, nombres_pid.get(hijo, "")))
        except OSError:
            resultado = []
    return resultado


def _medir_memoria_detallada_mb():
    """Diferencia RAM actual vs PeakWorkingSet del proceso principal y procesos auxiliares WebEngine."""
    res = {
        "ram_actual_mb": 0.0,
        "ram_pico_proceso_mb": 0.0,
        "pagefile_actual_mb": 0.0,
        "pagefile_pico_mb": 0.0,
        "cantidad_auxiliares": 0,
        "ram_auxiliares_actual_mb": 0.0,
        "ram_auxiliares_pico_mb": 0.0,
        "ram_total_actual_mb": 0.0,
        "ram_suma_picos_individuales_mb": 0.0,
        "procesos_auxiliares": [],
    }
    if os.name == "nt":
        try:
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = ctypes.c_void_p
            k32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
            k32.OpenProcess.restype = ctypes.c_void_p
            k32.CloseHandle.argtypes = [ctypes.c_void_p]
            k32.CloseHandle.restype = ctypes.c_int

            pmc_main = _consultar_pmc_handle(k32.GetCurrentProcess())
            if pmc_main["ok"]:
                res["ram_actual_mb"] = pmc_main["working_set_mb"]
                res["ram_pico_proceso_mb"] = pmc_main["peak_working_set_mb"]
                res["pagefile_actual_mb"] = pmc_main["pagefile_mb"]
                res["pagefile_pico_mb"] = pmc_main["peak_pagefile_mb"]

            aux_act = 0.0
            aux_pico = 0.0
            for pid_h, nom_h in _listar_procesos_descendientes_win(os.getpid()):
                h_hijo = k32.OpenProcess(0x0400 | 0x0010, 0, int(pid_h))
                if not h_hijo:
                    h_hijo = k32.OpenProcess(0x1000, 0, int(pid_h))
                if h_hijo:
                    try:
                        pmc_h = _consultar_pmc_handle(h_hijo)
                        if pmc_h["ok"]:
                            aux_act = aux_act + pmc_h["working_set_mb"]
                            aux_pico = aux_pico + pmc_h["peak_working_set_mb"]
                            res["procesos_auxiliares"].append(
                                {
                                    "pid": int(pid_h),
                                    "nombre": str(nom_h),
                                    "ram_actual_mb": pmc_h["working_set_mb"],
                                    "ram_pico_mb": pmc_h["peak_working_set_mb"],
                                }
                            )
                    finally:
                        k32.CloseHandle(h_hijo)

            res["cantidad_auxiliares"] = len(res["procesos_auxiliares"])
            res["ram_auxiliares_actual_mb"] = round(aux_act, 2)
            res["ram_auxiliares_pico_mb"] = round(aux_pico, 2)
            res["ram_total_actual_mb"] = round(res["ram_actual_mb"] + aux_act, 2)
            res["ram_suma_picos_individuales_mb"] = round(res["ram_pico_proceso_mb"] + aux_pico, 2)
        except OSError:
            pass
    return res


def _medir_ram_proceso_mb():
    """Devuelve el Working Set actual (MB) del proceso principal."""
    return _medir_memoria_detallada_mb()["ram_actual_mb"]


def _medir_entorno_y_disco():
    """Registra version de Python, arquitectura OS, versiones de paquetes y tamano en disco (MB)."""
    importlib_meta = importlib.import_module("importlib.metadata")
    plat = importlib.import_module("platform")
    paquetes_clave = [
        "PySide6",
        "PySide6-Addons",
        "PySide6-Essentials",
        "PySide6-WebEngine",
        "PySide6-Pdf",
        "shiboken6",
        "matplotlib",
        "numpy",
        "pillow",
        "folium",
        "branca",
        "jinja2",
        "requests",
    ]
    versiones = {}
    bytes_tot = 0
    rutas_contadas = set()
    for pkg in paquetes_clave:
        try:
            dist = importlib_meta.distribution(pkg)
            versiones[pkg] = str(dist.version)
            archivos = dist.files
            if archivos is not None:
                for rel_f in archivos:
                    try:
                        abs_f = Path(dist.locate_file(rel_f)).resolve()
                        s_abs = str(abs_f)
                        if s_abs not in rutas_contadas and abs_f.is_file():
                            rutas_contadas.add(s_abs)
                            bytes_tot = bytes_tot + abs_f.stat().st_size
                    except OSError:
                        pass
        except Exception:
            versiones[pkg] = "NO_INSTALADO"
    return {
        "python_version": sys.version.split()[0],
        "python_detalle": sys.version,
        "arquitectura": str(plat.architecture()[0]),
        "sistema_operativo": str(plat.platform()),
        "paquetes": versiones,
        "disco_dependencias_mb": round(float(bytes_tot) / 1048576.0, 2),
    }


def _construir_html_mapa_folium_poc(folium_mod, grafo, resultado_ruta, ruta_html):
    """Genera mapa Folium/Leaflet local con capitales, geometrias reales y peajes."""
    mapa = folium_mod.Map(location=[4.65, -74.1], zoom_start=6, tiles="OpenStreetMap")

    for cid, ciu in grafo.ciudades.items():
        if int(ciu["activo"]) == 1 and ciu["tipo_vertice"] == "CAPITAL":
            color_mk = "green"
            if ciu["estado_conectividad"] == "SIN_CONEXION_TERRESTRE":
                color_mk = "red"
            elif ciu["estado_conectividad"] != "CONECTADA_TRONCAL":
                color_mk = "orange"
            folium_mod.CircleMarker(
                location=[float(ciu["latitud"]), float(ciu["longitud"])],
                radius=5,
                color=color_mk,
                fill=True,
                popup=str(ciu["nombre"]) + " (" + str(ciu["estado_conectividad"]) + ")",
            ).add_to(mapa)

    if resultado_ruta is not None and resultado_ruta.get("valido"):
        min_lat = 999.0
        max_lat = -999.0
        min_lon = 999.0
        max_lon = -999.0
        conteo_pts = 0
        for seg in resultado_ruta.get("segmentos_geometria", []):
            estilo_dash = None
            color_linea = "#1565C0"
            if not seg["geometria_detallada"]:
                estilo_dash = "6, 6"
                color_linea = "#EF6C00"
            folium_mod.PolyLine(
                locations=seg["puntos"],
                color=color_linea,
                weight=5,
                opacity=0.88,
                dash_array=estilo_dash,
                tooltip="Tramo " + str(seg["id_tramo"]) + " (" + str(seg["fuente_geometria"]) + ")",
            ).add_to(mapa)
            for pt in seg["puntos"]:
                lat_p = float(pt[0])
                lon_p = float(pt[1])
                if lat_p < min_lat:
                    min_lat = lat_p
                if lat_p > max_lat:
                    max_lat = lat_p
                if lon_p < min_lon:
                    min_lon = lon_p
                if lon_p > max_lon:
                    max_lon = lon_p
                conteo_pts = conteo_pts + 1

        for pj in resultado_ruta.get("detalle_peajes", []):
            if pj.get("latitud") is not None and pj.get("longitud") is not None:
                folium_mod.Marker(
                    location=[float(pj["latitud"]), float(pj["longitud"])],
                    popup=str(pj["nombre_peaje"]) + " - " + str(pj["valor_cop"]) + " COP",
                    icon=folium_mod.Icon(color="darkblue", icon="info-sign"),
                ).add_to(mapa)

        if conteo_pts >= 2 and min_lat <= max_lat and min_lon <= max_lon:
            mapa.fit_bounds([[min_lat, min_lon], [max_lat, max_lon]])

    mapa.save(str(ruta_html))
    return Path(ruta_html).exists() and Path(ruta_html).stat().st_size > 500


def _contar_colores_muestra_qimage(qimg):
    """Cuenta colores unicos en una cuadricula muestreada de QImage para detectar lienzo en blanco."""
    colores = set()
    ancho = int(qimg.width())
    alto = int(qimg.height())
    if ancho > 0 and alto > 0:
        paso_x = ancho // 24
        paso_y = alto // 24
        if paso_x < 1:
            paso_x = 1
        if paso_y < 1:
            paso_y = 1
        y_pos = 0
        while y_pos < alto:
            x_pos = 0
            while x_pos < ancho:
                colores.add(int(qimg.pixel(x_pos, y_pos)))
                x_pos = x_pos + paso_x
            y_pos = y_pos + paso_y
    return len(colores)


def ejecutar_prueba_fifo_segura_poc(ctrl, id_prueba=994099):
    """Ejecuta POST+DELETE seguro en PoC: nunca modifica/borra registros preexistentes ni borra si POST falla."""
    res_fifo = {
        "exito": False,
        "id_prueba": int(id_prueba),
        "registro_preexistente": False,
        "post_ejecutado": False,
        "post_resultado": "OMITIDO",
        "delete_ejecutado": False,
        "delete_resultado": "OMITIDO",
        "mensaje": "",
    }
    if ctrl.modo_actual == "PERSISTENTE":
        ctrl.verificar_y_sincronizar()
    grafo_pre = ctrl.obtener_snapshot_grafo()
    if int(id_prueba) in grafo_pre.ciudades:
        res_fifo["registro_preexistente"] = True
        res_fifo["mensaje"] = (
            "Registro ID "
            + str(id_prueba)
            + " ya existe; protegido sin modificar ni eliminar."
        )
    else:
        res_fifo["post_ejecutado"] = True
        res_p = ctrl.crear_registro(
            "ciudades",
            {
                "id_ciudad": int(id_prueba),
                "nombre": "Nodo PoC 4B",
                "departamento": "Cesar",
                "tipo_vertice": "INTERSECCION",
                "latitud": 10.15,
                "longitud": -73.45,
                "estado_conectividad": "CONECTADA_TRONCAL",
                "fuente_coordenadas": "POC_4B",
                "activo": 1,
            },
        )
        res_fifo["post_resultado"] = str(res_p.get("resultado", "ERROR"))
        creado_por_esta_prueba = (
            bool(res_p.get("escritura_confirmada", False))
            and res_fifo["post_resultado"] == "REGISTRO_EXITOSO"
        )
        if creado_por_esta_prueba:
            res_fifo["delete_ejecutado"] = True
            res_d = ctrl.eliminar_registro("ciudades", int(id_prueba))
            res_fifo["delete_resultado"] = str(res_d.get("resultado", "ERROR"))
            eliminado_ok = (
                bool(res_d.get("escritura_confirmada", False))
                and res_fifo["delete_resultado"] == "ELIMINACION_EXITOSA"
            )
            res_fifo["exito"] = eliminado_ok
            res_fifo["mensaje"] = (
                "Prueba FIFO API: POST="
                + res_fifo["post_resultado"]
                + ", DELETE="
                + res_fifo["delete_resultado"]
            )
        else:
            res_fifo["mensaje"] = (
                "POST no creo el registro ("
                + res_fifo["post_resultado"]
                + "); DELETE omitido por seguridad."
            )
    return res_fifo


def ejecutar_poc_fase4b(
    puerto_api=None,
    auto_verificar=False,
    usar_backend_aislado=True,
    autorizar_backend_activo=False,
):
    """Ejecuta la PoC representativa PySide6 + QWebEngineView + Folium + Matplotlib + API aislada por defecto."""
    mem_ini = _medir_memoria_detallada_mb()
    reporte = {
        "exito": False,
        "backend_aislado": bool(usar_backend_aislado),
        "puerto_utilizado": 0,
        "bd_utilizada": "",
        "pyside6_ok": False,
        "webengine_ok": False,
        "leaflet_dom_ok": False,
        "leaflet_mapa_ok": False,
        "leaflet_marcadores_ciudades": 0,
        "leaflet_marcadores_peajes": 0,
        "leaflet_polilineas_ruta": 0,
        "leaflet_vertices_ruta": 0,
        "leaflet_coincidencia_geom_ok": False,
        "sin_routing_externo_ok": False,
        "mapa_no_blanco_ok": False,
        "mapa_tiles_cargados": 0,
        "mapa_colores_muestra": 0,
        "folium_html_ok": False,
        "controles_tabla_ok": False,
        "matplotlib_ok": False,
        "vectorial_offline_ok": False,
        "vectorial_colores_muestra": 0,
        "offline_real_ok": False,
        "offline_tiles_bloqueados": 0,
        "api_get_ok": False,
        "api_fifo_ok": False,
        "fifo_detalle": {},
        "ram_mb_inicial": mem_ini["ram_actual_mb"],
        "ram_mb_actual": mem_ini["ram_actual_mb"],
        "ram_mb_pico": mem_ini["ram_pico_proceso_mb"],
        "ram_mb_auxiliares_webengine": 0.0,
        "ram_mb_auxiliares_pico": 0.0,
        "ram_mb_total_actual": mem_ini["ram_total_actual_mb"],
        "ram_mb_combinada_simultanea_max": mem_ini["ram_total_actual_mb"],
        "ram_mb_suma_picos_individuales": mem_ini["ram_suma_picos_individuales_mb"],
        "nota_metrica_ram": (
            "ram_mb_combinada_simultanea_max representa el maximo simultaneo muestreado (WorkingSet principal + auxiliares); "
            "ram_mb_suma_picos_individuales es la suma de PeakWorkingSetSize individuales (cota superior no necesariamente simultanea)."
        ),
        "cantidad_procesos_auxiliares": 0,
        "muestras_memoria": {"arranque": mem_ini},
        "entorno": _medir_entorno_y_disco(),
        "errores": [],
    }

    if (not usar_backend_aislado) and (not autorizar_backend_activo):
        reporte["errores"].append(
            "Operacion bloqueada por seguridad (H-12): conectar la PoC a un backend activo requiere autorizacion explicita."
        )
        return reporte

    try:
        qt_core = importlib.import_module("PySide6.QtCore")
        qt_widgets = importlib.import_module("PySide6.QtWidgets")
        qt_web_core = importlib.import_module("PySide6.QtWebEngineCore")
        qt_web = importlib.import_module("PySide6.QtWebEngineWidgets")
        folium_mod = importlib.import_module("folium")
        mpl_fig = importlib.import_module("matplotlib.figure")
        mpl_qt = importlib.import_module("matplotlib.backends.backend_qtagg")
    except Exception as exc:
        reporte["errores"].append("Error importando stack UI: " + str(exc))
        return reporte

    tmp_dir_poc = tempfile.TemporaryDirectory(prefix="pera_poc_aislado_")
    srv_aislado = None
    hilo_srv_aislado = None
    ctrl = None
    ventana = None
    max_simultaneo_ram = {"mb": mem_ini["ram_total_actual_mb"]}

    def _tomar_muestra_ram(etiqueta=None):
        m_act = _medir_memoria_detallada_mb()
        if m_act["ram_total_actual_mb"] > max_simultaneo_ram["mb"]:
            max_simultaneo_ram["mb"] = m_act["ram_total_actual_mb"]
        if etiqueta is not None:
            reporte["muestras_memoria"][etiqueta] = m_act
        return m_act

    try:
        if usar_backend_aislado:
            ruta_bd_poc = Path(tmp_dir_poc.name) / "Persistencia" / "pera_poc_aislado.db"
            arr_poc, srv_aislado, puerto_efectivo, hilo_srv_aislado = _arrancar_servidor_prueba(
                ruta_bd_poc,
                None,
                ventana_gracia_seg=60.0,
                timeout_heartbeat_seg=60.0,
                intervalo_supervision_seg=0.5,
            )
            if not arr_poc:
                reporte["errores"].append("No se pudo iniciar el backend temporal aislado para la PoC.")
                return reporte
            reporte["puerto_utilizado"] = int(puerto_efectivo)
            reporte["bd_utilizada"] = str(ruta_bd_poc)
        else:
            if puerto_api is None or int(puerto_api) <= 0:
                puerto_efectivo = PUERTO_LOCAL_DEFECTO
            else:
                puerto_efectivo = int(puerto_api)
            reporte["puerto_utilizado"] = int(puerto_efectivo)
            reporte["bd_utilizada"] = "BACKEND_ACTIVO_AUTORIZADO:" + str(puerto_efectivo)

        cliente = ClienteHTTPPython(HOST_LOCAL, int(puerto_efectivo))
        ctrl = ControladorPERA(cliente)
        ok_ini, msg_ini = ctrl.iniciar_modo_persistente()
        if not ok_ini:
            reporte["errores"].append("Error conectando PoC al backend --api: " + msg_ini)
            return reporte

        resumen_red = ctrl.obtener_resumen_red()
        reporte["api_get_ok"] = (
            resumen_red["ciudades"] >= 3 and resumen_red["geometrias_tramos"] >= 1
        )

        app = qt_widgets.QApplication.instance()
        if app is None:
            app = qt_widgets.QApplication(["PERA_PoC_Fase4B"])

        ruta_html = Path(tmp_dir_poc.name) / "mapa_poc_pera.html"

        ventana = qt_widgets.QMainWindow()
        ventana.setWindowTitle("PERA - PoC Representativa Fase 4B (PySide6 + Folium + Matplotlib + API)")
        ventana.resize(1200, 740)

        splitter = qt_widgets.QSplitter(qt_core.Qt.Orientation.Horizontal)
        panel_izq = qt_widgets.QWidget()
        layout_izq = qt_widgets.QVBoxLayout(panel_izq)

        etq_entorno = "AISLADO TEMPORAL"
        if not usar_backend_aislado:
            etq_entorno = "BACKEND ACTIVO AUTORIZADO"
        lbl_titulo = qt_widgets.QLabel(
            "PERA PoC Fase 4B | "
            + etq_entorno
            + " | API 127.0.0.1:"
            + str(puerto_efectivo)
            + " (rev="
            + str(resumen_red["revision_sincronizada"])
            + ")"
        )
        layout_izq.addWidget(lbl_titulo)

        combo_origen = qt_widgets.QComboBox()
        combo_destino = qt_widgets.QComboBox()
        grafo_ini_poc = ctrl.obtener_snapshot_grafo()
        ciudades_act = []
        for cid in sorted(grafo_ini_poc.ciudades.keys()):
            c_obj = grafo_ini_poc.ciudades[cid]
            if int(c_obj["activo"]) == 1:
                ciudades_act.append(c_obj)
                etiqueta = str(cid) + " - " + c_obj["nombre"] + " (" + c_obj["departamento"] + ")"
                combo_origen.addItem(etiqueta, cid)
                combo_destino.addItem(etiqueta, cid)

        idx_o_def = combo_origen.findData(8001)
        idx_d_def = combo_destino.findData(13001)
        if idx_o_def >= 0:
            combo_origen.setCurrentIndex(idx_o_def)
        if idx_d_def >= 0:
            combo_destino.setCurrentIndex(idx_d_def)

        layout_izq.addWidget(qt_widgets.QLabel("Origen:"))
        layout_izq.addWidget(combo_origen)
        layout_izq.addWidget(qt_widgets.QLabel("Destino:"))
        layout_izq.addWidget(combo_destino)

        btn_calc = qt_widgets.QPushButton("Calcular y comparar 3 criterios (Gd / Gt / Gc)")
        btn_offline = qt_widgets.QPushButton("Alternar Mapa Folium / Respaldo Vectorial Offline")
        btn_fifo = qt_widgets.QPushButton("Probar escritura FIFO en API (POST + DELETE)")
        layout_izq.addWidget(btn_calc)
        layout_izq.addWidget(btn_offline)
        layout_izq.addWidget(btn_fifo)

        tabla = qt_widgets.QTableWidget(3, 5)
        tabla.setHorizontalHeaderLabels(
            ["Criterio", "Distancia (km)", "Tiempo (min)", "Peajes (COP)", "Total (COP)"]
        )
        layout_izq.addWidget(tabla)

        lbl_estado = qt_widgets.QLabel("Listo.")
        layout_izq.addWidget(lbl_estado)

        # Panel derecho: QWebEngineView (Folium) + FigureCanvasQTAgg (Matplotlib)
        panel_der = qt_widgets.QWidget()
        layout_der = qt_widgets.QVBoxLayout(panel_der)
        tabs_der = qt_widgets.QTabWidget()

        web_view = qt_web.QWebEngineView()
        web_attr = qt_web_core.QWebEngineSettings.WebAttribute
        web_cfg = web_view.page().settings()
        web_cfg.setAttribute(web_attr.JavascriptEnabled, True)
        web_cfg.setAttribute(web_attr.LocalContentCanAccessRemoteUrls, True)
        web_cfg.setAttribute(web_attr.LocalContentCanAccessFileUrls, True)
        tabs_der.addTab(web_view, "Mapa Interactivo Folium/Leaflet")

        fig_dash = mpl_fig.Figure(figsize=(6, 4), dpi=100)
        canvas_dash = mpl_qt.FigureCanvasQTAgg(fig_dash)
        tabs_der.addTab(canvas_dash, "Grafico Matplotlib y Respaldo Vectorial Offline")

        layout_der.addWidget(tabs_der)
        splitter.addWidget(panel_izq)
        splitter.addWidget(panel_der)
        splitter.setSizes([450, 750])
        ventana.setCentralWidget(splitter)

        estado_poc = {"modo_offline": False, "load_ok": False, "ultima_comp": None}

        def _on_load_finished(ok_flag):
            estado_poc["load_ok"] = bool(ok_flag)

        web_view.loadFinished.connect(_on_load_finished)

        def _dibujar_matplotlib(comp, modo_vectorial):
            fig_dash.clear()
            if modo_vectorial:
                ax = fig_dash.add_subplot(111)
                xs = []
                ys = []
                grafo_v = ctrl.obtener_snapshot_grafo()
                for c_item in grafo_v.ciudades.values():
                    if int(c_item["activo"]) == 1:
                        xs.append(float(c_item["longitud"]))
                        ys.append(float(c_item["latitud"]))
                ax.scatter(xs, ys, s=18, color="#1565C0", label="Nodos red vial Colombia")
                ruta_gc = comp.get("COSTO")
                if ruta_gc is not None and ruta_gc.get("valido"):
                    for seg in ruta_gc["segmentos_geometria"]:
                        lons = []
                        lats = []
                        for pt in seg["puntos"]:
                            lats.append(float(pt[0]))
                            lons.append(float(pt[1]))
                        ax.plot(lons, lats, color="#D32F2F", linewidth=2.5)
                ax.set_title("Visor Vectorial Offline (Matplotlib - sin internet)")
                ax.set_xlabel("Longitud")
                ax.set_ylabel("Latitud")
                ax.grid(True, alpha=0.3)
            else:
                ax = fig_dash.add_subplot(111)
                etiquetas = ["Distancia (Gd)", "Tiempo (Gt)", "Costo (Gc)"]
                costos = []
                for ck in ("DISTANCIA", "TIEMPO", "COSTO"):
                    rk = comp.get(ck)
                    if rk is not None and rk.get("valido"):
                        costos.append(float(rk["costo_total_cop"]))
                    else:
                        costos.append(0.0)
                ax.bar(etiquetas, costos, color=["#1E88E5", "#43A047", "#FB8C00"])
                ax.set_title("Comparativa de Costo Total (COP) - 3 Criterios Dijkstra")
                ax.set_ylabel("COP")
                ax.grid(axis="y", alpha=0.3)
            canvas_dash.draw()

        def _actualizar_consulta():
            id_o = combo_origen.currentData()
            id_d = combo_destino.currentData()
            comp = ctrl.comparar_tres_criterios(id_o, id_d, 1, "LIVIANO_2E", True)
            estado_poc["ultima_comp"] = comp

            fila_idx = 0
            for crit_k in ("DISTANCIA", "TIEMPO", "COSTO"):
                rk = comp[crit_k]
                tabla.setItem(fila_idx, 0, qt_widgets.QTableWidgetItem(crit_k))
                if rk["valido"]:
                    tabla.setItem(
                        fila_idx, 1, qt_widgets.QTableWidgetItem(str(round(rk["distancia_total_km"], 2)))
                    )
                    tabla.setItem(
                        fila_idx, 2, qt_widgets.QTableWidgetItem(str(round(rk["tiempo_total_min"], 1)))
                    )
                    tabla.setItem(
                        fila_idx, 3, qt_widgets.QTableWidgetItem(str(round(rk["costo_peajes_cop"], 0)))
                    )
                    tabla.setItem(
                        fila_idx, 4, qt_widgets.QTableWidgetItem(str(round(rk["costo_total_cop"], 2)))
                    )
                else:
                    tabla.setItem(fila_idx, 1, qt_widgets.QTableWidgetItem("N/A"))
                    tabla.setItem(fila_idx, 2, qt_widgets.QTableWidgetItem("N/A"))
                    tabla.setItem(fila_idx, 3, qt_widgets.QTableWidgetItem("N/A"))
                    tabla.setItem(fila_idx, 4, qt_widgets.QTableWidgetItem("SIN RUTA"))
                fila_idx = fila_idx + 1

            html_ok = _construir_html_mapa_folium_poc(
                folium_mod, ctrl.obtener_snapshot_grafo(), comp["COSTO"], ruta_html
            )
            if html_ok:
                estado_poc["load_ok"] = False
                web_view.load(qt_core.QUrl.fromLocalFile(str(ruta_html.resolve())))
                reporte["folium_html_ok"] = True
            _dibujar_matplotlib(comp, estado_poc["modo_offline"])
            lbl_estado.setText("Consulta actualizada: " + str(id_o) + " -> " + str(id_d))

        def _verificar_render_vectorial_offline(comp_ref):
            """Valida lienzo real Matplotlib, ejes, colecciones, lineas de ruta y pixeles no en blanco."""
            ok_vec = False
            col_vec = 0
            canvas_dash.draw()
            canvas_dash.repaint()
            app.processEvents()
            if len(fig_dash.axes) >= 1:
                ax_v = fig_dash.axes[0]
                tiene_nodos = len(ax_v.collections) >= 1
                segs_esp = []
                if isinstance(comp_ref, dict):
                    r_gc = comp_ref.get("COSTO")
                    if isinstance(r_gc, dict) and r_gc.get("valido"):
                        segs_esp = r_gc.get("segmentos_geometria", [])
                tiene_lineas = len(ax_v.lines) >= len(segs_esp) and len(ax_v.lines) >= 1
                coords_coinciden = False
                if tiene_lineas and len(segs_esp) >= 1:
                    pt0 = segs_esp[0]["puntos"][0]
                    pt1 = segs_esp[0]["puntos"][-1]
                    xs_l = ax_v.lines[0].get_xdata()
                    ys_l = ax_v.lines[0].get_ydata()
                    if len(xs_l) >= 2 and len(ys_l) >= 2:
                        coords_coinciden = (
                            abs(float(ys_l[0]) - float(pt0[0])) < 1e-4
                            and abs(float(xs_l[0]) - float(pt0[1])) < 1e-4
                            and abs(float(ys_l[-1]) - float(pt1[0])) < 1e-4
                            and abs(float(xs_l[-1]) - float(pt1[1])) < 1e-4
                        )
                col_vec = _contar_colores_muestra_qimage(canvas_dash.grab().toImage())
                ok_vec = tiene_nodos and tiene_lineas and coords_coinciden and (col_vec > 2)
            reporte["vectorial_colores_muestra"] = col_vec
            return ok_vec

        def _alternar_offline():
            estado_poc["modo_offline"] = not estado_poc["modo_offline"]
            if estado_poc["ultima_comp"] is not None:
                _dibujar_matplotlib(estado_poc["ultima_comp"], estado_poc["modo_offline"])
            if estado_poc["modo_offline"]:
                tabs_der.setCurrentIndex(1)
                reporte["vectorial_offline_ok"] = _verificar_render_vectorial_offline(
                    estado_poc["ultima_comp"]
                )
            else:
                tabs_der.setCurrentIndex(0)

        def _probar_escritura_fifo():
            permitir_op = True
            if (not usar_backend_aislado) and (not auto_verificar):
                resp_q = qt_widgets.QMessageBox.warning(
                    ventana,
                    "Advertencia: Backend Activo",
                    "Esta PoC esta conectada a un backend activo externo (puerto "
                    + str(puerto_efectivo)
                    + "). Desea ejecutar la prueba FIFO POST+DELETE?",
                    qt_widgets.QMessageBox.StandardButton.Yes | qt_widgets.QMessageBox.StandardButton.No,
                    qt_widgets.QMessageBox.StandardButton.No,
                )
                permitir_op = resp_q == qt_widgets.QMessageBox.StandardButton.Yes
            if permitir_op:
                res_f = ejecutar_prueba_fifo_segura_poc(ctrl, 994099)
                reporte["api_fifo_ok"] = bool(res_f["exito"])
                reporte["fifo_detalle"] = res_f
                lbl_estado.setText(res_f["mensaje"])
            else:
                lbl_estado.setText("Prueba FIFO cancelada por el usuario.")

        btn_calc.clicked.connect(_actualizar_consulta)
        btn_offline.clicked.connect(_alternar_offline)
        btn_fifo.clicked.connect(_probar_escritura_fifo)

        ventana.show()
        reporte["pyside6_ok"] = ventana.isVisible()
        _actualizar_consulta()

        if auto_verificar:
            t_ini_qt = time.monotonic()
            esperando_web = True
            while esperando_web and (time.monotonic() - t_ini_qt) < 12.0:
                app.processEvents()
                if estado_poc["load_ok"]:
                    esperando_web = False
                else:
                    time.sleep(0.05)

            # Esperar carga efectiva de Leaflet, polilineas y mosaicos OSM
            t_tiles = time.monotonic()
            while (time.monotonic() - t_tiles) < 2.5:
                app.processEvents()
                time.sleep(0.05)
            _tomar_muestra_ram()

            js_estado = {"listo": False, "datos": None}

            def _recibir_js_mapa(res_js):
                js_estado["datos"] = res_js
                js_estado["listo"] = True

            def _inspeccionar_leaflet_dom():
                js_st = {"listo": False, "datos": None}

                def _cb_dom(res_js):
                    js_st["datos"] = res_js
                    js_st["listo"] = True

                script_dom = (
                    "(function(){"
                    "var out={hasL:typeof L!=='undefined',mapInit:false,tilesLoaded:0,"
                    "circleMarkers:0,markers:0,polylines:0,polyVertices:0,polyBounds:[]};"
                    "out.tilesLoaded=document.querySelectorAll('img.leaflet-tile-loaded').length;"
                    "if(out.hasL){"
                    "  var ks=Object.keys(window);"
                    "  var mp=null;"
                    "  for(var i=0;i<ks.length;i++){"
                    "    try{if(window[ks[i]] instanceof L.Map){mp=window[ks[i]];}}catch(e){}"
                    "  }"
                    "  if(mp){"
                    "    out.mapInit=true;"
                    "    mp.eachLayer(function(ly){"
                    "      if(ly instanceof L.CircleMarker){out.circleMarkers+=1;}"
                    "      else if(ly instanceof L.Marker){out.markers+=1;}"
                    "      else if(ly instanceof L.Polyline && !(ly instanceof L.Polygon)){"
                    "        out.polylines+=1;"
                    "        var lls=ly.getLatLngs();"
                    "        if(Array.isArray(lls) && lls.length>0 && Array.isArray(lls[0])){lls=lls[0];}"
                    "        if(Array.isArray(lls) && lls.length>=2){"
                    "          out.polyVertices+=lls.length;"
                    "          var p0=lls[0], p1=lls[lls.length-1];"
                    "          out.polyBounds.push([p0.lat,p0.lng,p1.lat,p1.lng]);"
                    "        }"
                    "      }"
                    "    });"
                    "  }"
                    "}"
                    "return JSON.stringify(out);"
                    "})()"
                )
                web_view.page().runJavaScript(script_dom, _cb_dom)
                t_js = time.monotonic()
                while (not js_st["listo"]) and (time.monotonic() - t_js) < 4.0:
                    app.processEvents()
                    time.sleep(0.05)
                datos_d = None
                if isinstance(js_st["datos"], str):
                    try:
                        datos_d = json.loads(js_st["datos"])
                    except ValueError:
                        datos_d = None
                elif isinstance(js_st["datos"], dict):
                    datos_d = js_st["datos"]
                return datos_d

            datos_dom = _inspeccionar_leaflet_dom()
            ruta_gc_esp = None
            if isinstance(estado_poc["ultima_comp"], dict):
                ruta_gc_esp = estado_poc["ultima_comp"].get("COSTO")
            segs_esp = []
            peajes_geo_esp = 0
            verts_esp = 0
            if isinstance(ruta_gc_esp, dict) and ruta_gc_esp.get("valido"):
                segs_esp = ruta_gc_esp.get("segmentos_geometria", [])
                for sg in segs_esp:
                    verts_esp = verts_esp + len(sg.get("puntos", []))
                for pj_e in ruta_gc_esp.get("detalle_peajes", []):
                    if pj_e.get("latitud") is not None and pj_e.get("longitud") is not None:
                        peajes_geo_esp = peajes_geo_esp + 1

            html_texto_poc = ""
            if ruta_html.exists():
                html_texto_poc = ruta_html.read_text(encoding="utf-8", errors="ignore").lower()
            sin_routing_ext = (
                ("router.project-osrm.org" not in html_texto_poc)
                and ("maps.googleapis.com" not in html_texto_poc)
                and ("api.mapbox.com" not in html_texto_poc)
            )
            reporte["sin_routing_externo_ok"] = sin_routing_ext

            if isinstance(datos_dom, dict):
                has_l = bool(datos_dom.get("hasL", False))
                map_init = bool(datos_dom.get("mapInit", False))
                tiles_ok = int(datos_dom.get("tilesLoaded", 0))
                c_mk = int(datos_dom.get("circleMarkers", 0))
                t_mk = int(datos_dom.get("markers", 0))
                p_ln = int(datos_dom.get("polylines", 0))
                p_vt = int(datos_dom.get("polyVertices", 0))
                p_bnds = datos_dom.get("polyBounds", [])

                coincide_geom = (
                    len(segs_esp) >= 1
                    and p_ln == len(segs_esp)
                    and p_vt == verts_esp
                    and len(p_bnds) == len(segs_esp)
                )
                if coincide_geom:
                    idx_sg = 0
                    while idx_sg < len(segs_esp) and coincide_geom:
                        pts_s = segs_esp[idx_sg]["puntos"]
                        b_s = p_bnds[idx_sg]
                        ok_extremos = (
                            abs(float(b_s[0]) - float(pts_s[0][0])) < 1e-4
                            and abs(float(b_s[1]) - float(pts_s[0][1])) < 1e-4
                            and abs(float(b_s[2]) - float(pts_s[-1][0])) < 1e-4
                            and abs(float(b_s[3]) - float(pts_s[-1][1])) < 1e-4
                        )
                        if not ok_extremos:
                            coincide_geom = False
                        idx_sg = idx_sg + 1

                reporte["leaflet_mapa_ok"] = has_l and map_init
                reporte["leaflet_marcadores_ciudades"] = c_mk
                reporte["leaflet_marcadores_peajes"] = t_mk
                reporte["leaflet_polilineas_ruta"] = p_ln
                reporte["leaflet_vertices_ruta"] = p_vt
                reporte["leaflet_coincidencia_geom_ok"] = coincide_geom
                reporte["mapa_tiles_cargados"] = tiles_ok
                reporte["leaflet_dom_ok"] = (
                    has_l
                    and map_init
                    and c_mk >= 10
                    and t_mk == peajes_geo_esp
                    and coincide_geom
                    and sin_routing_ext
                )

            colores_mapa = _contar_colores_muestra_qimage(web_view.grab().toImage())
            reporte["mapa_colores_muestra"] = colores_mapa
            reporte["mapa_no_blanco_ok"] = colores_mapa > 1
            _tomar_muestra_ram("post_carga_mapa")

            reporte["webengine_ok"] = estado_poc["load_ok"]
            reporte["controles_tabla_ok"] = (
                tabla.item(2, 4) is not None and tabla.item(2, 4).text() != ""
            )
            canvas_dash.draw()
            app.processEvents()
            reporte["matplotlib_ok"] = (
                len(fig_dash.axes) >= 1 and len(fig_dash.axes[0].patches) >= 3
            )

            # Verificar conmutacion real a respaldo vectorial offline
            _alternar_offline()
            app.processEvents()
            _tomar_muestra_ram("post_vectorial_offline")

            # Prueba offline real (H-02 §2.3): bloquear hosts externos manteniendo 127.0.0.1 operativo
            bloqueados_ref = {"n": 0}

            class _InterceptorOfflinePrueba(qt_web_core.QWebEngineUrlRequestInterceptor):
                def interceptRequest(self, info):
                    url_q = info.requestUrl()
                    esq = str(url_q.scheme()).lower()
                    host_q = str(url_q.host()).lower()
                    if esq in ("http", "https") and host_q not in ("127.0.0.1", "localhost"):
                        bloqueados_ref["n"] = bloqueados_ref["n"] + 1
                        info.block(True)

            interceptor_off = _InterceptorOfflinePrueba(web_view)
            perfil_web = web_view.page().profile()
            perfil_web.setUrlRequestInterceptor(interceptor_off)
            try:
                # 1) API local y Dijkstra + MotorEstadistico siguen 100% operativos sin internet
                ok_rev_off, _, _ = ctrl.cliente_http.consultar_estado_sincronizacion()
                comp_off = ctrl.comparar_tres_criterios(20001, 13001, 1, "LIVIANO_2E", True)
                est_off = MotorEstadistico().calcular_kpis_y_series(
                    ctrl.obtener_snapshot_grafo(), "TODOS", "I"
                )
                # 2) El mapa local con geometrias sigue generando y cargando el HTML local sin tiles externos
                ruta_html_off = Path(tmp_dir_poc.name) / "mapa_poc_offline.html"
                ok_html_off = _construir_html_mapa_folium_poc(
                    folium_mod, ctrl.obtener_snapshot_grafo(), comp_off["COSTO"], ruta_html_off
                )
                tabs_der.setCurrentIndex(0)
                estado_poc["load_ok"] = False
                web_view.load(qt_core.QUrl.fromLocalFile(str(ruta_html_off.resolve())))
                t_wo = time.monotonic()
                while (not estado_poc["load_ok"]) and (time.monotonic() - t_wo) < 8.0:
                    app.processEvents()
                    time.sleep(0.05)
                t_wo2 = time.monotonic()
                while (time.monotonic() - t_wo2) < 0.8:
                    app.processEvents()
                    time.sleep(0.05)
                # 3) Respaldo vectorial offline dibuja la red local y la ruta sin depender de red externa
                tabs_der.setCurrentIndex(1)
                _dibujar_matplotlib(comp_off, True)
                vec_off_ok = _verificar_render_vectorial_offline(comp_off)
                _tomar_muestra_ram("post_offline_real")
                reporte["offline_tiles_bloqueados"] = bloqueados_ref["n"]
                reporte["offline_real_ok"] = (
                    ok_rev_off
                    and comp_off["COSTO"]["valido"]
                    and est_off["kpis"]["tramos_activos"] >= 1
                    and ok_html_off
                    and vec_off_ok
                )
            finally:
                perfil_web.setUrlRequestInterceptor(None)

            # Escritura FIFO real en API local
            _probar_escritura_fifo()
            app.processEvents()

            # Redimensionamiento estable de ventana + medicion final de RAM/auxiliares
            ventana.resize(1024, 680)
            app.processEvents()
            mem_fin = _tomar_muestra_ram("post_redimensionamiento")
            reporte["ram_mb_actual"] = mem_fin["ram_actual_mb"]
            reporte["ram_mb_pico"] = mem_fin["ram_pico_proceso_mb"]
            reporte["ram_mb_auxiliares_webengine"] = mem_fin["ram_auxiliares_actual_mb"]
            reporte["ram_mb_auxiliares_pico"] = mem_fin["ram_auxiliares_pico_mb"]
            reporte["ram_mb_total_actual"] = mem_fin["ram_total_actual_mb"]
            reporte["ram_mb_combinada_simultanea_max"] = round(max_simultaneo_ram["mb"], 2)
            reporte["ram_mb_suma_picos_individuales"] = mem_fin["ram_suma_picos_individuales_mb"]
            reporte["cantidad_procesos_auxiliares"] = mem_fin["cantidad_auxiliares"]
            ventana.close()
            app.processEvents()
        else:
            app.exec()
            reporte["webengine_ok"] = estado_poc["load_ok"]
            reporte["controles_tabla_ok"] = (
                tabla.item(2, 4) is not None and tabla.item(2, 4).text() != ""
            )
            reporte["matplotlib_ok"] = len(fig_dash.axes) >= 1
            mem_fin = _tomar_muestra_ram("cierre_interactivo")
            reporte["ram_mb_actual"] = mem_fin["ram_actual_mb"]
            reporte["ram_mb_pico"] = mem_fin["ram_pico_proceso_mb"]
            reporte["ram_mb_auxiliares_webengine"] = mem_fin["ram_auxiliares_actual_mb"]
            reporte["ram_mb_auxiliares_pico"] = mem_fin["ram_auxiliares_pico_mb"]
            reporte["ram_mb_total_actual"] = mem_fin["ram_total_actual_mb"]
            reporte["ram_mb_combinada_simultanea_max"] = round(max_simultaneo_ram["mb"], 2)
            reporte["ram_mb_suma_picos_individuales"] = mem_fin["ram_suma_picos_individuales_mb"]
            reporte["cantidad_procesos_auxiliares"] = mem_fin["cantidad_auxiliares"]

    finally:
        if ventana is not None:
            try:
                ventana.close()
            except Exception:
                pass
        if ctrl is not None:
            try:
                ctrl.cerrar_sesion()
            except Exception:
                pass
        if srv_aislado is not None:
            try:
                srv_aislado.cerrar_en_prueba()
            except Exception:
                pass
        if hilo_srv_aislado is not None:
            try:
                hilo_srv_aislado.join(timeout=4.0)
            except Exception:
                pass
        try:
            tmp_dir_poc.cleanup()
        except OSError:
            pass

    reporte["exito"] = (
        reporte["pyside6_ok"]
        and reporte["webengine_ok"]
        and reporte["leaflet_dom_ok"]
        and reporte["mapa_no_blanco_ok"]
        and reporte["folium_html_ok"]
        and reporte["controles_tabla_ok"]
        and reporte["matplotlib_ok"]
        and reporte["vectorial_offline_ok"]
        and reporte["offline_real_ok"]
        and reporte["api_get_ok"]
        and reporte["api_fifo_ok"]
    )
    return reporte


# ============================================================================
# SECCION 11B: INTERFAZ GRAFICA DEFINITIVA DE ESCRITORIO (InterfazPERA - PySide6)
# ============================================================================

QSS_VENTANA_PERA_CLARO = """
QMainWindow, QDialog {
    background-color: #F4F6F9;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 10pt;
    color: #1E293B;
}
QLabel {
    color: #1E293B;
    background-color: transparent;
}
QCheckBox {
    color: #1E293B;
    background-color: transparent;
    spacing: 6px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1.5px solid #64748B;
    border-radius: 4px;
    background-color: #FFFFFF;
}
QCheckBox::indicator:checked {
    background-color: #1565C0;
    border: 1.5px solid #0D47A1;
}
QRadioButton {
    color: #1E293B;
    background-color: transparent;
    spacing: 6px;
    font-weight: bold;
}
QRadioButton::indicator {
    width: 16px;
    height: 16px;
    border-radius: 8px;
    border: 1.5px solid #64748B;
    background-color: #FFFFFF;
}
QRadioButton::indicator:checked {
    background-color: #1565C0;
    border: 3px solid #DBEAFE;
}
QFrame#HeaderPERA {
    background-color: #0F2D52;
    border-radius: 10px;
}
QLabel#HeaderTitulo {
    color: #FFFFFF;
    font-size: 13pt;
    font-weight: bold;
}
QLabel#HeaderSub {
    color: #CBD5E1;
    font-size: 9pt;
}
QFrame#BannerCargaPERA {
    background-color: #EFF6FF;
    border: 1px solid #BFDBFE;
    border-radius: 8px;
}
QLabel#LblCargaPERA {
    color: #1565C0;
    font-weight: bold;
    font-size: 9.5pt;
}
QProgressBar#ProgresoPERA {
    border: 1px solid #CBD5E1;
    border-radius: 5px;
    background-color: #FFFFFF;
}
QProgressBar#ProgresoPERA::chunk {
    background-color: #1565C0;
    border-radius: 4px;
}
QFrame#CardPERA {
    background-color: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-radius: 10px;
}
QLabel#KpiTitulo {
    color: #64748B;
    font-size: 8.5pt;
    font-weight: bold;
}
QLabel#KpiValor {
    color: #0F2D52;
    font-size: 12pt;
    font-weight: bold;
}
QLabel#TituloModoPersistente {
    font-weight: bold;
    font-size: 11pt;
    color: #1565C0;
}
QLabel#TituloModoTemporal {
    font-weight: bold;
    font-size: 11pt;
    color: #EF6C00;
}
QTabWidget::pane {
    border: 1px solid #DCE3EC;
    background-color: #FFFFFF;
    border-radius: 8px;
}
QTabBar::tab {
    background-color: #E2E8F0;
    color: #334155;
    padding: 8px 14px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: bold;
}
QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #0F2D52;
    border-bottom: 2px solid #1565C0;
}
QPushButton {
    background-color: #1565C0;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 6px 13px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #0D47A1;
}
QPushButton#BtnSecundario {
    background-color: #E2E8F0;
    color: #1E293B;
    border: 1px solid #CBD5E1;
}
QPushButton#BtnSecundario:hover {
    background-color: #CBD5E1;
}
QPushButton#BtnExito {
    background-color: #2E7D32;
    color: #FFFFFF;
}
QPushButton#BtnExito:hover {
    background-color: #1B5E20;
}
QPushButton#BtnPeligro {
    background-color: #C62828;
    color: #FFFFFF;
}
QPushButton#BtnPeligro:hover {
    background-color: #8E0000;
}
QPushButton#BtnAdvertencia {
    background-color: #EF6C00;
    color: #FFFFFF;
}
QPushButton#BtnAdvertencia:hover {
    background-color: #E65100;
}
QPushButton:disabled,
QPushButton#BtnSecundario:disabled,
QPushButton#BtnExito:disabled,
QPushButton#BtnPeligro:disabled,
QPushButton#BtnAdvertencia:disabled {
    background-color: #CBD5E1;
    color: #64748B;
    border: none;
}
QMessageBox {
    background-color: #FFFFFF;
    color: #1E293B;
}
QMessageBox QLabel {
    color: #1E293B;
}
QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    color: #1E293B;
    gridline-color: #E2E8F0;
    border: 1px solid #DCE3EC;
    border-radius: 6px;
    selection-background-color: #DBEAFE;
    selection-color: #0F2D52;
}
QTableCornerButton::section {
    background-color: #F1F5F9;
    border: 1px solid #DCE3EC;
}
QHeaderView::section {
    background-color: #F1F5F9;
    color: #0F2D52;
    font-weight: bold;
    padding: 5px;
    border: 1px solid #DCE3EC;
}
QLineEdit, QComboBox, QTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 8px;
    color: #1E293B;
    selection-background-color: #DBEAFE;
    selection-color: #0F2D52;
}
QLineEdit:read-only {
    background-color: #F1F5F9;
    color: #475569;
}
QComboBox QAbstractItemView, QListView {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #94A3B8;
    border-radius: 6px;
    selection-background-color: #DBEAFE;
    selection-color: #0F2D52;
    outline: 0px;
}
QGroupBox {
    font-weight: bold;
    color: #0F2D52;
    background-color: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 12px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #0F2D52;
    background-color: #FFFFFF;
}
QFrame#ToastPERA {
    background-color: #0F2D52;
    border: 1px solid #2563EB;
    border-radius: 10px;
}
QLabel#ToastTextoPERA {
    color: #FFFFFF;
    font-weight: bold;
    font-size: 9.5pt;
}
QStatusBar {
    background-color: #E2E8F0;
    color: #0F2D52;
}
"""

QSS_VENTANA_PERA_OSCURO = """
QMainWindow, QDialog {
    background-color: #0B1324;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 10pt;
    color: #F1F5F9;
}
QLabel {
    color: #F1F5F9;
    background-color: transparent;
}
QCheckBox {
    color: #F1F5F9;
    background-color: transparent;
    spacing: 6px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1.5px solid #4A648C;
    border-radius: 4px;
    background-color: #0B1324;
}
QCheckBox::indicator:checked {
    background-color: #2563EB;
    border: 1.5px solid #60A5FA;
}
QRadioButton {
    color: #F1F5F9;
    background-color: transparent;
    spacing: 6px;
    font-weight: bold;
}
QRadioButton::indicator {
    width: 16px;
    height: 16px;
    border-radius: 8px;
    border: 1.5px solid #4A648C;
    background-color: #0B1324;
}
QRadioButton::indicator:checked {
    background-color: #3B82F6;
    border: 3px solid #1E3A5F;
}
QFrame#HeaderPERA {
    background-color: #091529;
    border: 1px solid #1E3A5F;
    border-radius: 10px;
}
QLabel#HeaderTitulo {
    color: #F8FAFC;
    font-size: 13pt;
    font-weight: bold;
}
QLabel#HeaderSub {
    color: #CBD5E1;
    font-size: 9pt;
}
QFrame#BannerCargaPERA {
    background-color: #132038;
    border: 1px solid #2563EB;
    border-radius: 8px;
}
QLabel#LblCargaPERA {
    color: #60A5FA;
    font-weight: bold;
    font-size: 9.5pt;
}
QProgressBar#ProgresoPERA {
    border: 1px solid #233858;
    border-radius: 5px;
    background-color: #0B1324;
}
QProgressBar#ProgresoPERA::chunk {
    background-color: #3B82F6;
    border-radius: 4px;
}
QFrame#CardPERA {
    background-color: #132038;
    border: 1px solid #233858;
    border-radius: 10px;
}
QLabel#KpiTitulo {
    color: #93A8C7;
    font-size: 8.5pt;
    font-weight: bold;
}
QLabel#KpiValor {
    color: #60A5FA;
    font-size: 12pt;
    font-weight: bold;
}
QLabel#TituloModoPersistente {
    font-weight: bold;
    font-size: 11pt;
    color: #60A5FA;
}
QLabel#TituloModoTemporal {
    font-weight: bold;
    font-size: 11pt;
    color: #FB923C;
}
QTabWidget::pane {
    border: 1px solid #233858;
    background-color: #111C33;
    border-radius: 8px;
}
QTabBar::tab {
    background-color: #162440;
    color: #B8C7DE;
    padding: 8px 14px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: bold;
    border: 1px solid #233858;
    border-bottom: none;
}
QTabBar::tab:selected {
    background-color: #1E3358;
    color: #FFFFFF;
    border-bottom: 2px solid #3B82F6;
}
QPushButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 6px 13px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #1D4ED8;
}
QPushButton#BtnSecundario {
    background-color: #1E3358;
    color: #F1F5F9;
    border: 1px solid #2F4B7A;
}
QPushButton#BtnSecundario:hover {
    background-color: #284270;
}
QPushButton#BtnExito {
    background-color: #15803D;
    color: #FFFFFF;
}
QPushButton#BtnExito:hover {
    background-color: #166534;
}
QPushButton#BtnPeligro {
    background-color: #B91C1C;
    color: #FFFFFF;
}
QPushButton#BtnPeligro:hover {
    background-color: #991B1B;
}
QPushButton#BtnAdvertencia {
    background-color: #D97706;
    color: #FFFFFF;
}
QPushButton#BtnAdvertencia:hover {
    background-color: #B45309;
}
QPushButton:disabled,
QPushButton#BtnSecundario:disabled,
QPushButton#BtnExito:disabled,
QPushButton#BtnPeligro:disabled,
QPushButton#BtnAdvertencia:disabled {
    background-color: #162440;
    color: #5C7294;
    border: 1px solid #233858;
}
QMessageBox {
    background-color: #132038;
    color: #F1F5F9;
}
QMessageBox QLabel {
    color: #F1F5F9;
}
QTableWidget {
    background-color: #0B1324;
    alternate-background-color: #111C33;
    color: #F1F5F9;
    gridline-color: #233858;
    border: 1px solid #233858;
    border-radius: 6px;
    selection-background-color: #1D4ED8;
    selection-color: #FFFFFF;
}
QTableCornerButton::section {
    background-color: #162440;
    border: 1px solid #233858;
}
QHeaderView::section {
    background-color: #162440;
    color: #E2E8F0;
    font-weight: bold;
    padding: 5px;
    border: 1px solid #233858;
}
QLineEdit, QComboBox, QTextEdit {
    background-color: #0B1324;
    border: 1px solid #2A4066;
    border-radius: 6px;
    padding: 5px 8px;
    color: #F1F5F9;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QLineEdit:read-only {
    background-color: #162440;
    color: #93A8C7;
}
QComboBox QAbstractItemView, QListView {
    background-color: #0B1324;
    color: #F1F5F9;
    border: 1px solid #2A4066;
    border-radius: 6px;
    selection-background-color: #1D4ED8;
    selection-color: #FFFFFF;
    outline: 0px;
}
QGroupBox {
    font-weight: bold;
    color: #93C5FD;
    background-color: #132038;
    border: 1px solid #233858;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 12px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #93C5FD;
    background-color: #132038;
}
QSplitter::handle {
    background-color: #1E3358;
}
QFrame#ToastPERA {
    background-color: #1E3358;
    border: 1px solid #3B82F6;
    border-radius: 10px;
}
QLabel#ToastTextoPERA {
    color: #F8FAFC;
    font-weight: bold;
    font-size: 9.5pt;
}
QStatusBar {
    background-color: #091529;
    color: #CBD5E1;
}
"""

ESTILO_QSS_PERA = QSS_VENTANA_PERA_CLARO
ESTILO_QSS_PERA_CLARO = QSS_VENTANA_PERA_CLARO
ESTILO_QSS_PERA_OSCURO = QSS_VENTANA_PERA_OSCURO

MODOS_TEMA_PERA = ("SISTEMA", "CLARO", "OSCURO")
TEMA_DEFECTO_PERA = "SISTEMA"
NOMBRE_ARCHIVO_CONFIG_PERA = "pera_config.json"


def _rutas_config_json_pera():
    """Devuelve la ruta de pera_config.json junto al ejecutable (PERA_App) o junto al script .py."""
    if bool(getattr(sys, "frozen", False)):
        dir_base = Path(sys.executable).resolve().parent
    else:
        dir_base = Path(__file__).resolve().parent
    return [(dir_base / NOMBRE_ARCHIVO_CONFIG_PERA).resolve()]


def _cargar_config_json_pera():
    """Carga configuraciones persistentes desde pera_config.json (con valores por defecto seguros)."""
    cfg = {
        "modo_tema": TEMA_DEFECTO_PERA,
        "modo_estricto_rutas": True,
        "solo_ciudades_activas": False,
    }
    cargado = False
    for ruta_cfg in _rutas_config_json_pera():
        if (not cargado) and ruta_cfg.exists():
            try:
                crudo = json.loads(ruta_cfg.read_text(encoding="utf-8"))
                if isinstance(crudo, dict):
                    mt = str(crudo.get("modo_tema", TEMA_DEFECTO_PERA)).strip().upper()
                    if mt in MODOS_TEMA_PERA:
                        cfg["modo_tema"] = mt
                    if "modo_estricto_rutas" in crudo:
                        cfg["modo_estricto_rutas"] = bool(crudo["modo_estricto_rutas"])
                    if "solo_ciudades_activas" in crudo:
                        cfg["solo_ciudades_activas"] = bool(crudo["solo_ciudades_activas"])
                    cargado = True
            except (OSError, ValueError):
                cargado = False
    if not cargado:
        try:
            qt_core = importlib.import_module("PySide6.QtCore")
            qs = qt_core.QSettings("PERA_Colombia", "PERA_Desktop")
            val_qs = str(qs.value("apariencia/modo_tema", TEMA_DEFECTO_PERA)).strip().upper()
            if val_qs in MODOS_TEMA_PERA:
                cfg["modo_tema"] = val_qs
        except Exception:
            pass
    return cfg


def _guardar_config_json_pera(cfg_dict):
    """Guarda pera_config.json en la carpeta del script y en la raiz del proyecto PERA."""
    modo_norm = str(cfg_dict.get("modo_tema", TEMA_DEFECTO_PERA)).strip().upper()
    if modo_norm not in MODOS_TEMA_PERA:
        modo_norm = TEMA_DEFECTO_PERA
    datos_limpios = {
        "modo_tema": modo_norm,
        "modo_estricto_rutas": bool(cfg_dict.get("modo_estricto_rutas", True)),
        "solo_ciudades_activas": bool(cfg_dict.get("solo_ciudades_activas", False)),
    }
    texto_json = json.dumps(datos_limpios, ensure_ascii=False, indent=2) + "\n"
    for ruta_cfg in _rutas_config_json_pera():
        try:
            ruta_cfg.parent.mkdir(parents=True, exist_ok=True)
            ruta_cfg.write_text(texto_json, encoding="utf-8")
        except OSError:
            pass
    try:
        qt_core = importlib.import_module("PySide6.QtCore")
        qs = qt_core.QSettings("PERA_Colombia", "PERA_Desktop")
        qs.setValue("apariencia/modo_tema", modo_norm)
        qs.sync()
    except Exception:
        pass


def _leer_tema_guardado_pera():
    """Lee el modo de tema guardado en pera_config.json; por defecto retorna SISTEMA."""
    return _cargar_config_json_pera()["modo_tema"]


def _guardar_tema_pera(modo_tema):
    """Actualiza y persiste el modo de tema en pera_config.json (ambas ubicaciones)."""
    cfg_act = _cargar_config_json_pera()
    modo_norm = str(modo_tema).strip().upper()
    if modo_norm not in MODOS_TEMA_PERA:
        modo_norm = TEMA_DEFECTO_PERA
    cfg_act["modo_tema"] = modo_norm
    _guardar_config_json_pera(cfg_act)


def _centrar_ventana_en_monitor(ventana, referencia=None):
    """Centra cualquier ventana o dialogo respecto al area disponible del monitor actual."""
    qt_widgets = importlib.import_module("PySide6.QtWidgets")
    pant = None
    if referencia is not None and hasattr(referencia, "screen"):
        pant = referencia.screen()
    if pant is None and ventana is not None and hasattr(ventana, "screen"):
        pant = ventana.screen()
    if pant is None:
        app_inst = qt_widgets.QApplication.instance()
        if app_inst is not None:
            pant = app_inst.primaryScreen()
    if pant is not None and ventana is not None:
        disp = pant.availableGeometry()
        geo = ventana.frameGeometry()
        geo.moveCenter(disp.center())
        ventana.move(geo.topLeft())


def _detectar_tema_sistema_qt(app):
    """Detecta si el sistema operativo esta en modo OSCURO o CLARO."""
    detectado = "CLARO"
    resuelto_qt = False
    try:
        qt_core = importlib.import_module("PySide6.QtCore")
        hints = app.styleHints()
        if hints is not None and hasattr(hints, "colorScheme"):
            esq = hints.colorScheme()
            if esq == qt_core.Qt.ColorScheme.Dark:
                detectado = "OSCURO"
                resuelto_qt = True
            elif esq == qt_core.Qt.ColorScheme.Light:
                detectado = "CLARO"
                resuelto_qt = True
    except Exception:
        resuelto_qt = False

    if (not resuelto_qt) and sys.platform == "win32":
        try:
            winreg = importlib.import_module("winreg")
            clave = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            )
            val_reg, _ = winreg.QueryValueEx(clave, "AppsUseLightTheme")
            winreg.CloseKey(clave)
            if int(val_reg) == 0:
                detectado = "OSCURO"
            else:
                detectado = "CLARO"
        except Exception:
            detectado = "CLARO"
    return detectado


def _obtener_qss_ventana_pera(tema_ef):
    """Devuelve el QSS redondeado correspondiente al tema efectivo (OSCURO azul marino o CLARO)."""
    if str(tema_ef).strip().upper() == "OSCURO":
        return QSS_VENTANA_PERA_OSCURO
    return QSS_VENTANA_PERA_CLARO


def _estilizar_acentos_ventana(raiz, tema_ef):
    """Aplica el QSS redondeado directamente a la ventana/dialogo (rapido y sin congelar paleta)."""
    if raiz is not None:
        raiz.setStyleSheet(_obtener_qss_ventana_pera(tema_ef))


def _resolver_ruta_icono_pera():
    """Resuelve la ruta de pera.ico (o pera_icon.png) tanto en ejecutable congelado como en script .py."""
    candidatas = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass is not None and str(meipass).strip() != "":
        candidatas.append(Path(str(meipass)) / "pera.ico")
        candidatas.append(Path(str(meipass)) / "docs" / "images" / "pera.ico")
    if bool(getattr(sys, "frozen", False)):
        dir_exe = Path(sys.executable).resolve().parent
        candidatas.append(dir_exe / "pera.ico")
        candidatas.append(dir_exe / "_internal" / "pera.ico")
    raiz = resolver_raiz_proyecto()
    candidatas.append(raiz / "docs" / "images" / "pera.ico")
    candidatas.append(raiz / "docs" / "images" / "pera_icon.png")
    ruta_encontrada = None
    for cand in candidatas:
        if ruta_encontrada is None and cand.exists() and cand.is_file():
            ruta_encontrada = cand
    return ruta_encontrada


def _aplicar_icono_aplicacion_pera(app):
    """Aplica el icono de PERA a QApplication (todas las ventanas, dialogos y barra de tareas)."""
    aplicado = False
    try:
        ruta_ico = _resolver_ruta_icono_pera()
        if ruta_ico is not None:
            qt_gui = importlib.import_module("PySide6.QtGui")
            ico = qt_gui.QIcon(str(ruta_ico))
            if not ico.isNull():
                app.setWindowIcon(ico)
                aplicado = True
    except Exception:
        aplicado = False
    return aplicado


def _aplicar_tema_qt(app, modo_tema="SISTEMA"):
    """Aplica Fusion + ColorScheme + QPalette azul marino/claro + QSS redondeado por ventana."""
    qt_core = importlib.import_module("PySide6.QtCore")
    qt_gui = importlib.import_module("PySide6.QtGui")
    modo_norm = str(modo_tema).strip().upper()
    if modo_norm not in MODOS_TEMA_PERA:
        modo_norm = TEMA_DEFECTO_PERA

    if not bool(app.property("_pera_estilo_base_ok")):
        app.setStyle("Fusion")
        app.setFont(qt_gui.QFont("Segoe UI", 10))
        app.setProperty("_pera_estilo_base_ok", True)

    if app.styleSheet() != "":
        app.setStyleSheet("")

    hints = app.styleHints()
    if modo_norm == "SISTEMA":
        if hints is not None:
            if hasattr(hints, "unsetColorScheme"):
                hints.unsetColorScheme()
            elif hasattr(hints, "setColorScheme"):
                hints.setColorScheme(qt_core.Qt.ColorScheme.Unknown)
        tema_ef = _detectar_tema_sistema_qt(app)
    else:
        tema_ef = modo_norm
        if hints is not None and hasattr(hints, "setColorScheme"):
            if tema_ef == "OSCURO":
                hints.setColorScheme(qt_core.Qt.ColorScheme.Dark)
            else:
                hints.setColorScheme(qt_core.Qt.ColorScheme.Light)

    pal = qt_gui.QPalette()
    if tema_ef == "OSCURO":
        c_win = qt_gui.QColor("#0B1324")
        c_txt = qt_gui.QColor("#F1F5F9")
        c_base = qt_gui.QColor("#111C33")
        c_alt = qt_gui.QColor("#132038")
        c_btn = qt_gui.QColor("#1E3358")
        c_hi = qt_gui.QColor("#1D4ED8")
        c_hi_txt = qt_gui.QColor("#FFFFFF")
        c_ph = qt_gui.QColor("#93A8C7")
        c_mid = qt_gui.QColor("#233858")
        c_midl = qt_gui.QColor("#162440")
        c_dark = qt_gui.QColor("#091529")
        c_link = qt_gui.QColor("#60A5FA")
        c_dis = qt_gui.QColor("#5C7294")
    else:
        c_win = qt_gui.QColor("#F4F6F9")
        c_txt = qt_gui.QColor("#1E293B")
        c_base = qt_gui.QColor("#FFFFFF")
        c_alt = qt_gui.QColor("#F8FAFC")
        c_btn = qt_gui.QColor("#E2E8F0")
        c_hi = qt_gui.QColor("#DBEAFE")
        c_hi_txt = qt_gui.QColor("#0F2D52")
        c_ph = qt_gui.QColor("#64748B")
        c_mid = qt_gui.QColor("#CBD5E1")
        c_midl = qt_gui.QColor("#E2E8F0")
        c_dark = qt_gui.QColor("#94A3B8")
        c_link = qt_gui.QColor("#0F2D52")
        c_dis = qt_gui.QColor("#64748B")

    pal.setColor(qt_gui.QPalette.ColorRole.Window, c_win)
    pal.setColor(qt_gui.QPalette.ColorRole.WindowText, c_txt)
    pal.setColor(qt_gui.QPalette.ColorRole.Base, c_base)
    pal.setColor(qt_gui.QPalette.ColorRole.AlternateBase, c_alt)
    pal.setColor(qt_gui.QPalette.ColorRole.ToolTipBase, c_base)
    pal.setColor(qt_gui.QPalette.ColorRole.ToolTipText, c_txt)
    pal.setColor(qt_gui.QPalette.ColorRole.Text, c_txt)
    pal.setColor(qt_gui.QPalette.ColorRole.Button, c_btn)
    pal.setColor(qt_gui.QPalette.ColorRole.ButtonText, c_txt)
    pal.setColor(qt_gui.QPalette.ColorRole.BrightText, c_hi_txt)
    pal.setColor(qt_gui.QPalette.ColorRole.Highlight, c_hi)
    pal.setColor(qt_gui.QPalette.ColorRole.HighlightedText, c_hi_txt)
    pal.setColor(qt_gui.QPalette.ColorRole.PlaceholderText, c_ph)
    pal.setColor(qt_gui.QPalette.ColorRole.Mid, c_mid)
    pal.setColor(qt_gui.QPalette.ColorRole.Midlight, c_midl)
    pal.setColor(qt_gui.QPalette.ColorRole.Dark, c_dark)
    pal.setColor(qt_gui.QPalette.ColorRole.Link, c_link)
    pal.setColor(qt_gui.QPalette.ColorGroup.Disabled, qt_gui.QPalette.ColorRole.Text, c_dis)
    pal.setColor(qt_gui.QPalette.ColorGroup.Disabled, qt_gui.QPalette.ColorRole.ButtonText, c_dis)
    pal.setColor(qt_gui.QPalette.ColorGroup.Disabled, qt_gui.QPalette.ColorRole.WindowText, c_dis)
    app.setPalette(pal)
    for top_w in app.topLevelWidgets():
        if isinstance(top_w, (importlib.import_module("PySide6.QtWidgets").QMainWindow, importlib.import_module("PySide6.QtWidgets").QDialog)):
            _estilizar_acentos_ventana(top_w, tema_ef)
    return (modo_norm, tema_ef)


def _aplicar_tema_claro_qt(app):
    """Compatibilidad: aplica el tema claro explicito."""
    return _aplicar_tema_qt(app, "CLARO")


def _construir_dialogo_inicio_pera():
    """Construye DialogoModoInicioPERA liviano sin importar Matplotlib, WebEngine ni Folium."""
    qt_core = importlib.import_module("PySide6.QtCore")
    qt_widgets = importlib.import_module("PySide6.QtWidgets")

    class DialogoModoInicioPERA(qt_widgets.QDialog):
        """Dialogo inicial para seleccionar individualmente Modo Persistente o Temporal."""

        def __init__(self, puerto_api, parent=None):
            super().__init__(parent)
            self.modo_elegido = None
            _ = puerto_api
            self.setWindowTitle("PERA - Inicio")
            self.setMinimumWidth(560)

            lay = qt_widgets.QVBoxLayout(self)
            lay.setSpacing(12)

            hdr = qt_widgets.QFrame()
            hdr.setObjectName("HeaderPERA")
            lay_h = qt_widgets.QVBoxLayout(hdr)
            lbl_t = qt_widgets.QLabel("PERA — Programa Estadistico de Rutas de Automoviles")
            lbl_t.setObjectName("HeaderTitulo")
            lbl_s = qt_widgets.QLabel(
                "Elige como deseas iniciar tu sesion en PERA:"
            )
            lbl_s.setObjectName("HeaderSub")
            lbl_s.setWordWrap(True)
            lay_h.addWidget(lbl_t)
            lay_h.addWidget(lbl_s)
            lay.addWidget(hdr)

            card_p = qt_widgets.QFrame()
            card_p.setObjectName("CardPERA")
            lay_p = qt_widgets.QVBoxLayout(card_p)
            lbl_p1 = qt_widgets.QLabel("1. Cargar con datos")
            lbl_p1.setObjectName("TituloModoPersistente")
            lbl_p2 = qt_widgets.QLabel(
                "Abre el programa con tus cambios e historial de viajes guardados. "
                "Todo lo que agregues o modifiques se guardara automaticamente."
            )
            lbl_p2.setWordWrap(True)
            btn_p = qt_widgets.QPushButton("Cargar con datos")
            btn_p.clicked.connect(self._elegir_persistente)
            lay_p.addWidget(lbl_p1)
            lay_p.addWidget(lbl_p2)
            lay_p.addWidget(btn_p)
            lay.addWidget(card_p)

            card_t = qt_widgets.QFrame()
            card_t.setObjectName("CardPERA")
            lay_t = qt_widgets.QVBoxLayout(card_t)
            lbl_t1 = qt_widgets.QLabel("2. Cargar sin datos")
            lbl_t1.setObjectName("TituloModoTemporal")
            lbl_t2 = qt_widgets.QLabel(
                "Inicia con el mapa y las carreteras base de Colombia, sin historial ni cambios previos. "
                "Podras explorar libremente y decidir al final si deseas guardar tus cambios."
            )
            lbl_t2.setWordWrap(True)
            btn_t = qt_widgets.QPushButton("Cargar sin datos")
            btn_t.setObjectName("BtnAdvertencia")
            btn_t.clicked.connect(self._elegir_temporal)
            lay_t.addWidget(lbl_t1)
            lay_t.addWidget(lbl_t2)
            lay_t.addWidget(btn_t)
            lay.addWidget(card_t)
            app_d = qt_widgets.QApplication.instance()
            tema_dlg = "CLARO"
            if app_d is not None:
                modo_g = _leer_tema_guardado_pera()
                if modo_g == "SISTEMA":
                    tema_dlg = _detectar_tema_sistema_qt(app_d)
                else:
                    tema_dlg = modo_g
            _estilizar_acentos_ventana(self, tema_dlg)
            self.adjustSize()
            _centrar_ventana_en_monitor(self)

        def _elegir_persistente(self):
            self.modo_elegido = "PERSISTENTE"
            self.accept()

        def _elegir_temporal(self):
            self.modo_elegido = "TEMPORAL"
            self.accept()

    class DialogoInicioCargaPERA(qt_widgets.QDialog):
        """Cuadro centrado con barra de carga mostrado tras elegir modo hasta abrir la app."""

        def __init__(self, modo_sel, tema_ef, parent=None):
            super().__init__(parent)
            self.setWindowTitle("Iniciando PERA")
            self.setFixedSize(430, 145)
            self.setWindowFlags(
                qt_core.Qt.WindowType.Dialog
                | qt_core.Qt.WindowType.CustomizeWindowHint
                | qt_core.Qt.WindowType.WindowTitleHint
            )
            _estilizar_acentos_ventana(self, tema_ef)

            lay = qt_widgets.QVBoxLayout(self)
            lay.setContentsMargins(16, 14, 16, 14)
            lay.setSpacing(10)

            card = qt_widgets.QFrame()
            card.setObjectName("CardPERA")
            lay_c = qt_widgets.QVBoxLayout(card)
            lay_c.setContentsMargins(16, 14, 16, 14)
            lay_c.setSpacing(8)

            lbl_t = qt_widgets.QLabel("Iniciando aplicacion...")
            lbl_t.setObjectName("KpiValor")
            txt_splash = "Preparando el mapa y las carreteras de Colombia..."
            if str(modo_sel) == "PERSISTENTE":
                txt_splash = "Preparando el mapa y tus datos guardados..."
            self.lbl_sub = qt_widgets.QLabel(txt_splash)
            self.lbl_sub.setObjectName("KpiTitulo")

            barra = qt_widgets.QProgressBar()
            barra.setObjectName("ProgresoPERA")
            barra.setRange(0, 0)
            barra.setTextVisible(False)
            barra.setFixedHeight(12)

            lay_c.addWidget(lbl_t)
            lay_c.addWidget(self.lbl_sub)
            lay_c.addWidget(barra)
            lay.addWidget(card)
            _centrar_ventana_en_monitor(self)

        def actualizar_estado(self, texto):
            """Actualiza el subtitulo de progreso del cuadro de inicio."""
            self.lbl_sub.setText(str(texto))

    return (qt_core, qt_widgets, DialogoModoInicioPERA, DialogoInicioCargaPERA)


def _construir_clases_ui_pera():
    """Construye DialogoModoInicioPERA e InterfazPERA con carga diferida de Matplotlib."""
    qt_core, qt_widgets, DialogoModoInicioPERA, _ = _construir_dialogo_inicio_pera()
    qt_web_core = importlib.import_module("PySide6.QtWebEngineCore")
    qt_web = importlib.import_module("PySide6.QtWebEngineWidgets")

    class _PuenteSyncQt(qt_core.QObject):
        """Puente thread-safe para notificar sincronizacion al hilo principal Qt."""

        senal_sync = qt_core.Signal(bool, bool, str)

    class _PuenteTareaQt(qt_core.QObject):
        """Puente thread-safe para resultados de tareas pesadas o CRUD persistente en segundo plano."""

        senal_fin = qt_core.Signal(int, bool, object, str)

    class _PuenteEstadoServicio(qt_core.QObject):
        """Puente thread-safe para entregar estado HTTP/cola FIFO sin bloquear hilo principal."""

        senal_estado = qt_core.Signal(object)

    class NotificacionToastPERA(qt_widgets.QFrame):
        """Notificacion flotante arriba a la derecha con slide-down 0.3s, pausa 2s y slide-up 0.3s."""

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setObjectName("ToastPERA")
            lay = qt_widgets.QHBoxLayout(self)
            lay.setContentsMargins(16, 10, 16, 10)
            self.lbl_msg = qt_widgets.QLabel("")
            self.lbl_msg.setObjectName("ToastTextoPERA")
            self.lbl_msg.setWordWrap(True)
            lay.addWidget(self.lbl_msg)
            self.setMinimumWidth(280)
            self.setMaximumWidth(460)
            self.hide()

            self._anim = qt_core.QPropertyAnimation(self, b"pos", self)
            self._anim.setDuration(300)
            self._anim.finished.connect(self._on_fin_anim)
            self._estado_anim = "OCULTO"
            self._timer_espera = qt_core.QTimer(self)
            self._timer_espera.setSingleShot(True)
            self._timer_espera.setInterval(2000)
            self._timer_espera.timeout.connect(self._iniciar_salida)

        def _posiciones(self):
            pw = 1200
            if self.parentWidget() is not None:
                pw = self.parentWidget().width()
            w_t = max(280, min(460, self.sizeHint().width() + 24))
            h_t = max(42, self.sizeHint().height() + 8)
            self.resize(w_t, h_t)
            x_t = max(16, pw - w_t - 20)
            pos_oculto = qt_core.QPoint(x_t, -h_t - 12)
            pos_vis = qt_core.QPoint(x_t, 18)
            return (pos_oculto, pos_vis)

        def mostrar_aviso(self, mensaje):
            self._timer_espera.stop()
            self._anim.stop()
            self.lbl_msg.setText(str(mensaje))
            self.adjustSize()
            pos_oculto, pos_vis = self._posiciones()
            self.move(pos_oculto)
            self.show()
            self.raise_()
            self._estado_anim = "ENTRANDO"
            self._anim.setDuration(300)
            self._anim.setEasingCurve(qt_core.QEasingCurve.Type.OutCubic)
            self._anim.setStartValue(pos_oculto)
            self._anim.setEndValue(pos_vis)
            self._anim.start()

        def _iniciar_salida(self):
            pos_oculto, pos_vis = self._posiciones()
            self._estado_anim = "SALIENDO"
            self._anim.stop()
            self._anim.setDuration(300)
            self._anim.setEasingCurve(qt_core.QEasingCurve.Type.InCubic)
            self._anim.setStartValue(self.pos())
            self._anim.setEndValue(pos_oculto)
            self._anim.start()

        def _on_fin_anim(self):
            if self._estado_anim == "ENTRANDO":
                self._estado_anim = "VISIBLE"
                self._timer_espera.start()
            elif self._estado_anim == "SALIENDO":
                self._estado_anim = "OCULTO"
                self.hide()

        def reposicionar_si_visible(self):
            if self.isVisible() and self._estado_anim == "VISIBLE":
                _, pos_vis = self._posiciones()
                self.move(pos_vis)

    class InterfazPERA(qt_widgets.QMainWindow):
        """Ventana principal PySide6 de PERA (Etapa 5 — archivo unico)."""

        def __init__(self, controlador, motor_est, gen_mapa, tmp_dir_mapa=None):
            super().__init__()
            self.ctrl = controlador
            self.motor_est = motor_est
            self.gen_mapa = gen_mapa
            if tmp_dir_mapa is not None:
                self.tmp_dir_mapa = tmp_dir_mapa
            else:
                self.tmp_dir_mapa = tempfile.TemporaryDirectory()
            self.ruta_html_mapa = Path(self.tmp_dir_mapa.name) / "mapa_pera_etapa5.html"

            self._modo_mapa_offline = False
            self._ultima_comp = None
            self._criterio_enfocado = "COSTO"
            self._ultimo_criterio_solicitado = "TODOS"
            self._ultimo_id_perfil = None
            self._ultima_clase_peaje = ""
            self._ultima_comp_ida = None
            self._ultima_comp_regreso = None
            self._id_origen_ida = None
            self._id_destino_ida = None
            self._criterio_solicitado_ida = "TODOS"
            self._criterio_enfocado_ida = "COSTO"
            self._criterio_solicitado_regreso = "TODOS"
            self._criterio_enfocado_regreso = "COSTO"
            self._ultimo_estricto_ida = True
            self._viendo_regreso = False
            self._cache_img_mapa_ida = None
            self._cache_img_mapa_regreso = None
            self._token_captura_mapa = 0
            self._web_load_ok = False
            self._sync_en_curso = False
            self._actualizando_ui = False
            self._silenciar_dialogos = False
            self._operaciones_sincronas = False
            self._ultimo_aviso_ui = ""
            self._cargas_activas = 0
            self._seq_tarea_bg = 0
            self._callbacks_tarea_bg = {}
            self._tarea_crud_activa = False
            self._guardado_lote_en_curso = False
            self._registro_hist_en_curso = False
            self._refresco_srv_en_curso = False
            self._desconectado_sync_prev = False
            self.puente_srv = _PuenteEstadoServicio()
            self.puente_srv.senal_estado.connect(self._aplicar_estado_servicio_ui)
            self._mapa_en_curso = False
            self._dashboard_inicializado = False
            self._dashboard_sucio = True
            self._gen_dash_carga = 0
            self._offline_inicializado = False
            self.fig_offline = None
            self.canvas_offline = None
            self._tab_cargada = {0: True, 1: False, 2: False, 3: False, 4: False}
            self._combos_crud_sucios = True
            self._tabla_sucia = {
                "ciudades": True,
                "tramos_viales": True,
                "peajes": True,
                "tarifas_peaje": True,
                "tramo_peajes": True,
                "perfiles_vehiculares": True,
                "combustibles": True,
            }
            self._form_dirty = {
                "ciudades": False,
                "tramos_viales": False,
                "peajes": False,
                "tarifas_peaje": False,
                "tramo_peajes": False,
                "combustibles": False,
                "perfiles_vehiculares": False,
            }
            self._seleccion_crud = {
                "ciudades": None,
                "tramos_viales": None,
                "peajes": None,
                "tarifas_peaje": None,
                "tramo_peajes": None,
                "combustibles": None,
                "perfiles_vehiculares": None,
            }
            self._botones_sel_crud = {}

            self.puente_sync = _PuenteSyncQt(self)
            self.puente_sync.senal_sync.connect(self._manejar_resultado_sync)
            self.puente_tarea = _PuenteTareaQt(self)
            self.puente_tarea.senal_fin.connect(self._manejar_fin_tarea_bg)
            self.timer_sync = qt_core.QTimer(self)
            self.timer_sync.setInterval(2000)
            self.timer_sync.timeout.connect(self._disparar_sync_fondo)

            self._estaba_maximizada = False
            self._cambiando_tema_interno = False
            self._cierre_en_progreso = False
            self._cierre_autorizado = False
            self._sesion_cerrada = False
            self._dlg_cierre_activo = None
            self._ventanas_graficas = []
            self._cfg_inicial = _cargar_config_json_pera()
            self._modo_tema = self._cfg_inicial["modo_tema"]
            self._tema_efectivo = "CLARO"
            self.setWindowTitle("PERA - Programa Estadistico de Rutas de Automoviles (Colombia)")
            self.resize(1360, 840)

            self._construir_ui()
            self._actualizando_ui = True
            self.chk_modo_estricto.setChecked(bool(self._cfg_inicial.get("modo_estricto_rutas", True)))
            self.chk_solo_act_ciu.setChecked(bool(self._cfg_inicial.get("solo_ciudades_activas", False)))
            self._actualizando_ui = False
            self.cambiar_tema_aplicacion(self._modo_tema, persistir=False, mostrar_toast=False)
            app_inst = qt_widgets.QApplication.instance()
            if app_inst is not None:
                hints = app_inst.styleHints()
                if hints is not None and hasattr(hints, "colorSchemeChanged"):
                    hints.colorSchemeChanged.connect(self._on_tema_sistema_cambiado)
            self._centrar_en_monitor()

        def _mostrar_toast(self, mensaje):
            """Muestra notificacion flotante animada arriba a la derecha (nunca para cargas)."""
            self._ultimo_aviso_ui = str(mensaje)
            if (not self._silenciar_dialogos) and hasattr(self, "toast_pera") and self.toast_pera is not None:
                self.toast_pera.mostrar_aviso(str(mensaje))

        def _mostrar_alerta(self, tipo, titulo, mensaje):
            """Muestra una alerta clara en QMessageBox (salvo en pruebas automatizadas)."""
            self._ultimo_aviso_ui = str(mensaje)
            if not self._silenciar_dialogos:
                if tipo == "error":
                    qt_widgets.QMessageBox.critical(self, str(titulo), str(mensaje))
                elif tipo == "aviso":
                    qt_widgets.QMessageBox.warning(self, str(titulo), str(mensaje))
                else:
                    qt_widgets.QMessageBox.information(self, str(titulo), str(mensaje))

        def _confirmar_accion(self, titulo, mensaje):
            """Solicita confirmacion explicita con botones en espanol (Sí / No)."""
            confirmado = True
            if not self._silenciar_dialogos:
                box = qt_widgets.QMessageBox(self)
                box.setIcon(qt_widgets.QMessageBox.Icon.Question)
                box.setWindowTitle(str(titulo))
                box.setText(str(mensaje))
                btn_si = box.addButton("Sí", qt_widgets.QMessageBox.ButtonRole.YesRole)
                btn_no = box.addButton("No", qt_widgets.QMessageBox.ButtonRole.NoRole)
                box.setDefaultButton(btn_no)
                box.exec()
                confirmado = box.clickedButton() == btn_si
            return confirmado

        def _mostrar_carga(self, mensaje):
            """Muestra la barra de progreso dinamica superior (sin escribir en barra inferior ni toast)."""
            self._cargas_activas = self._cargas_activas + 1
            if hasattr(self, "lbl_carga_operacion") and self.lbl_carga_operacion is not None:
                self.lbl_carga_operacion.setText(str(mensaje))
            if hasattr(self, "barra_carga_frame") and self.barra_carga_frame is not None:
                self.barra_carga_frame.setVisible(True)
            app_i = qt_widgets.QApplication.instance()
            if app_i is not None:
                app_i.processEvents()

        def _ocultar_carga(self):
            """Oculta la barra de progreso dinamica cuando no quedan operaciones pendientes."""
            if self._cargas_activas > 0:
                self._cargas_activas = self._cargas_activas - 1
            if self._cargas_activas == 0:
                if hasattr(self, "barra_carga_frame") and self.barra_carga_frame is not None:
                    self.barra_carga_frame.setVisible(False)

        def _manejar_fin_tarea_bg(self, tid, ok_flag, resultado, err_txt):
            """Recibe en hilo principal Qt el fin de una tarea en segundo plano."""
            cb_par = self._callbacks_tarea_bg.pop(int(tid), None)
            self._ocultar_carga()
            if cb_par is not None:
                fn_ok, fn_err = cb_par
                if ok_flag:
                    if fn_ok is not None:
                        fn_ok(resultado)
                elif fn_err is not None:
                    fn_err(err_txt)
                else:
                    self._mostrar_alerta("error", "Error en Operacion", str(err_txt))

        def _ejecutar_tarea_con_carga(self, mensaje, fn_trabajo, fn_ok, fn_err=None):
            """Ejecuta una operacion con barra dinamica (en hilo de fondo en modo interactivo)."""
            if self._operaciones_sincronas:
                try:
                    res = fn_trabajo()
                    if fn_ok is not None:
                        fn_ok(res)
                except Exception as exc:
                    if fn_err is not None:
                        fn_err(str(exc))
                    else:
                        self._mostrar_alerta("error", "Error en Operacion", str(exc))
            else:
                self._seq_tarea_bg = self._seq_tarea_bg + 1
                tid = self._seq_tarea_bg
                self._callbacks_tarea_bg[tid] = (fn_ok, fn_err)
                self._mostrar_carga(mensaje)

                def _runner():
                    ok_r = False
                    res_r = None
                    err_r = ""
                    try:
                        res_r = fn_trabajo()
                        ok_r = True
                    except Exception as exc:
                        err_r = str(exc)
                    self.puente_tarea.senal_fin.emit(tid, ok_r, res_r, err_r)

                hilo = threading.Thread(target=_runner, daemon=True)
                hilo.start()

        def _aplicar_estado_controles_escritura_crud(self):
            """Sincroniza habilitacion de todos los controles CRUD y Guardar datos segun bloqueos y modo."""
            escritura_bloqueada = bool(self._tarea_crud_activa or self._guardado_lote_en_curso)
            botones_crear = [
                self.btn_c_crear,
                self.btn_t_c,
                self.btn_p_c,
                self.btn_tf_c,
                self.btn_tp_a,
                self.btn_pf_c,
                self.btn_cb_c,
            ]
            for b in botones_crear:
                b.setEnabled(not escritura_bloqueada)
            for ent_k in self._botones_sel_crud.keys():
                self._actualizar_botones_crud(ent_k)
            habilitar_lote = (self.ctrl.modo_actual == "TEMPORAL") and (not escritura_bloqueada)
            if hasattr(self, "btn_guardar_lote") and self.btn_guardar_lote is not None:
                self.btn_guardar_lote.setEnabled(habilitar_lote)
            if hasattr(self, "btn_guardar_lote_hdr") and self.btn_guardar_lote_hdr is not None:
                self.btn_guardar_lote_hdr.setEnabled(habilitar_lote)

        def _set_crud_ocupado(self, ocupado):
            """Deshabilita temporalmente botones CRUD mientras se confirma persistencia."""
            self._tarea_crud_activa = bool(ocupado)
            self._aplicar_estado_controles_escritura_crud()

        def _establecer_bloqueo_escritura_lote(self, bloqueado):
            """Bloquea controles de escritura CRUD durante Guardar datos preservando navegacion y consulta."""
            self._guardado_lote_en_curso = bool(bloqueado)
            self._aplicar_estado_controles_escritura_crud()

        def _ejecutar_crud_con_carga(self, entidad, accion_txt, fn_ctrl, limpiar_fn=None):
            """Ejecuta operacion CRUD protegiendo el snapshot durante Guardado masivo temporal."""
            if self._guardado_lote_en_curso:
                self._mostrar_toast(
                    "Espera un momento a que terminen de guardarse los cambios."
                )
            elif self._tarea_crud_activa:
                self._mostrar_toast("Espera un momento a que termine la operacion actual...")
            elif self._operaciones_sincronas or self.ctrl.modo_actual != "PERSISTENTE":
                res = fn_ctrl()
                self._aplicar_resultado_crud(entidad, res, limpiar_fn, accion_txt)
            else:
                self._set_crud_ocupado(True)

                def _al_terminar(res):
                    self._set_crud_ocupado(False)
                    self._aplicar_resultado_crud(entidad, res, limpiar_fn, accion_txt)

                def _al_fallar(err_s):
                    self._set_crud_ocupado(False)
                    self._mostrar_alerta("error", "Error en " + str(accion_txt), str(err_s))

                self._ejecutar_tarea_con_carga(
                    "Guardando cambios (" + str(accion_txt) + ")...",
                    fn_ctrl,
                    _al_terminar,
                    _al_fallar,
                )

        def _actualizar_botones_crud(self, entidad):
            """Habilita Actualizar/Activar/Eliminar solo con seleccion activa y sin bloqueo de escritura."""
            escritura_bloqueada = bool(self._tarea_crud_activa or self._guardado_lote_en_curso)
            tiene_sel = (self._seleccion_crud.get(entidad) is not None) and (not escritura_bloqueada)
            botones = self._botones_sel_crud.get(entidad, [])
            for btn in botones:
                btn.setEnabled(tiene_sel)

        def _crear_tarjeta_kpi(self, titulo, valor_ini):
            """Crea una tarjeta KPI visual y devuelve (QFrame, QLabel_valor)."""
            marco = qt_widgets.QFrame()
            marco.setObjectName("CardPERA")
            lay = qt_widgets.QVBoxLayout(marco)
            lay.setContentsMargins(10, 8, 10, 8)
            lay.setSpacing(2)
            lbl_t = qt_widgets.QLabel(titulo)
            lbl_t.setObjectName("KpiTitulo")
            lbl_v = qt_widgets.QLabel(valor_ini)
            lbl_v.setObjectName("KpiValor")
            lay.addWidget(lbl_t)
            lay.addWidget(lbl_v)
            return (marco, lbl_v)

        def _construir_ui(self):
            """Construye el encabezado, las 5 pestanas y la barra de estado."""
            central = qt_widgets.QWidget()
            lay_root = qt_widgets.QVBoxLayout(central)
            lay_root.setContentsMargins(10, 10, 10, 6)
            lay_root.setSpacing(8)

            # Encabezado institucional superior
            header = qt_widgets.QFrame()
            header.setObjectName("HeaderPERA")
            lay_hdr = qt_widgets.QHBoxLayout(header)
            lay_hdr.setContentsMargins(14, 10, 14, 10)

            col_tit = qt_widgets.QVBoxLayout()
            self.lbl_hdr_titulo = qt_widgets.QLabel(
                "PERA — Programa Estadistico de Rutas de Automoviles (Colombia)"
            )
            self.lbl_hdr_titulo.setObjectName("HeaderTitulo")
            self.lbl_hdr_sub = qt_widgets.QLabel("Inicializando sesion...")
            self.lbl_hdr_sub.setObjectName("HeaderSub")
            col_tit.addWidget(self.lbl_hdr_titulo)
            col_tit.addWidget(self.lbl_hdr_sub)
            lay_hdr.addLayout(col_tit, 1)

            self.lbl_badge_modo = qt_widgets.QLabel("INACTIVO")
            self.lbl_badge_modo.setStyleSheet(
                "background-color: #334155; color: #FFFFFF; padding: 5px 10px; border-radius: 4px; font-weight: bold;"
            )
            lay_hdr.addWidget(self.lbl_badge_modo)

            self.btn_guardar_lote_hdr = qt_widgets.QPushButton("Guardar datos")
            self.btn_guardar_lote_hdr.setObjectName("BtnExito")
            self.btn_guardar_lote_hdr.setToolTip(
                "Guarda de forma permanente todos los cambios y consultas realizados en esta sesion."
            )
            self.btn_guardar_lote_hdr.clicked.connect(self._on_click_guardar_lote_temporal)
            self.btn_guardar_lote_hdr.setVisible(False)
            lay_hdr.addWidget(self.btn_guardar_lote_hdr)

            self.lbl_badge_sync = qt_widgets.QLabel("")
            self.lbl_badge_sync.setVisible(False)

            self.btn_toggle_offline_hdr = qt_widgets.QPushButton("Mapa: Con conexion")
            self.btn_toggle_offline_hdr.setObjectName("BtnSecundario")
            self.btn_toggle_offline_hdr.clicked.connect(self.alternar_modo_offline_mapa)
            lay_hdr.addWidget(self.btn_toggle_offline_hdr)

            self.btn_ir_config_hdr = qt_widgets.QPushButton("⚙ Configuracion")
            self.btn_ir_config_hdr.setObjectName("BtnSecundario")
            self.btn_ir_config_hdr.setToolTip("Abrir configuracion de apariencia, guardado y exportacion.")
            self.btn_ir_config_hdr.clicked.connect(self._ir_a_configuracion)
            lay_hdr.addWidget(self.btn_ir_config_hdr)

            self.btn_salir_hdr = qt_widgets.QPushButton("Salir")
            self.btn_salir_hdr.setObjectName("BtnPeligro")
            self.btn_salir_hdr.setToolTip("Cerrar el programa de forma segura.")
            self.btn_salir_hdr.clicked.connect(self.solicitar_salida_app)
            lay_hdr.addWidget(self.btn_salir_hdr)

            lay_root.addWidget(header)

            # Banner de barra de carga dinamica (vaiven izquierda-derecha-izquierda)
            self.barra_carga_frame = qt_widgets.QFrame()
            self.barra_carga_frame.setObjectName("BannerCargaPERA")
            lay_carga = qt_widgets.QHBoxLayout(self.barra_carga_frame)
            lay_carga.setContentsMargins(12, 6, 12, 6)
            lay_carga.setSpacing(12)
            self.lbl_carga_operacion = qt_widgets.QLabel("Realizando operacion...")
            self.lbl_carga_operacion.setObjectName("LblCargaPERA")
            self.progreso_operacion = qt_widgets.QProgressBar()
            self.progreso_operacion.setObjectName("ProgresoPERA")
            self.progreso_operacion.setRange(0, 0)
            self.progreso_operacion.setTextVisible(False)
            self.progreso_operacion.setFixedHeight(10)
            self.progreso_operacion.setMinimumWidth(240)
            self.progreso_operacion.setMaximumWidth(360)
            lay_carga.addWidget(self.lbl_carga_operacion, 1)
            lay_carga.addWidget(self.progreso_operacion)
            self.barra_carga_frame.setVisible(False)
            lay_root.addWidget(self.barra_carga_frame)

            app_ui = qt_widgets.QApplication.instance()
            self.tabs_principales = qt_widgets.QTabWidget()
            self.tabs_principales.addTab(self._construir_tab_explorador(), "1. Explorador de Rutas y Mapa")
            if app_ui is not None:
                app_ui.processEvents()
            self.tabs_principales.addTab(self._construir_tab_dashboard(), "2. Dashboard Estadistico")
            if app_ui is not None:
                app_ui.processEvents()
            self.tabs_principales.addTab(self._construir_tab_crud_red(), "3. Ciudades y Carreteras")
            if app_ui is not None:
                app_ui.processEvents()
            self.tabs_principales.addTab(self._construir_tab_crud_costos(), "4. Peajes y Vehiculos")
            if app_ui is not None:
                app_ui.processEvents()
            self.tabs_principales.currentChanged.connect(self._on_cambio_tab_principal)
            lay_root.addWidget(self.tabs_principales, 1)

            self.dlg_configuracion = self._construir_ventana_configuracion()
            if app_ui is not None:
                app_ui.processEvents()

            self.setCentralWidget(central)
            self.barra_estado = self.statusBar()
            self.barra_estado.hide()
            self.toast_pera = NotificacionToastPERA(self)

        def _enfocar_destino_desde_origen(self, *_args):
            """Tras confirmar la ciudad de origen con Enter, mueve el foco al campo de destino."""
            def _aplicar_foco():
                self.combo_destino.setFocus()
                ed_dest = self.combo_destino.lineEdit()
                if ed_dest is not None:
                    ed_dest.selectAll()

            qt_core.QTimer.singleShot(0, _aplicar_foco)

        def _enfocar_origen_desde_destino(self):
            """Al presionar Esc en el campo de destino, devuelve el foco al campo de origen."""
            comp_dest = self.combo_destino.completer()
            if comp_dest is not None:
                popup_d = comp_dest.popup()
                if popup_d is not None and popup_d.isVisible():
                    popup_d.hide()
            self.combo_origen.setFocus()
            ed_orig = self.combo_origen.lineEdit()
            if ed_orig is not None:
                ed_orig.selectAll()

        def eventFilter(self, obj, evento):
            """Intercepta Esc en combo_destino para regresar el foco a combo_origen."""
            manejado = False
            if (
                hasattr(self, "combo_destino")
                and obj in (self.combo_destino, self.combo_destino.lineEdit())
                and evento.type() == qt_core.QEvent.Type.KeyPress
                and evento.key() == qt_core.Qt.Key.Key_Escape
            ):
                self._enfocar_origen_desde_destino()
                manejado = True
            if manejado:
                resultado = True
            else:
                resultado = super().eventFilter(obj, evento)
            return resultado

        def _configurar_combo_buscable(self, combo, placeholder):
            """Configura un QComboBox editable con autocompletado por subcadena sin scroll obligatorio."""
            combo.setEditable(True)
            combo.setInsertPolicy(qt_widgets.QComboBox.InsertPolicy.NoInsert)
            ed = combo.lineEdit()
            if ed is not None:
                ed.setPlaceholderText(placeholder)
                ed.setClearButtonEnabled(True)
            comp = qt_widgets.QCompleter(combo.model(), combo)
            comp.setCompletionMode(qt_widgets.QCompleter.CompletionMode.PopupCompletion)
            comp.setFilterMode(qt_core.Qt.MatchFlag.MatchContains)
            comp.setCaseSensitivity(qt_core.Qt.CaseSensitivity.CaseInsensitive)
            popup_c = comp.popup()
            if popup_c is not None:
                popup_c.setStyleSheet("")
            combo.setCompleter(comp)

        def _resolver_id_ciudad_combo(self, combo):
            """Resuelve el id_ciudad desde seleccion directa o texto escrito en el combo buscable."""
            res_id = None
            txt_raw = combo.currentText().strip()
            if txt_raw != "":
                idx_act = combo.currentIndex()
                if idx_act >= 0 and combo.itemText(idx_act).strip() == txt_raw:
                    res_id = combo.itemData(idx_act)
                if res_id is None:
                    txt_norm = normalizar_texto_clave(txt_raw)
                    idx_hallado = -1
                    idx_i = 0
                    total_i = combo.count()
                    while idx_i < total_i and idx_hallado < 0:
                        item_txt = normalizar_texto_clave(combo.itemText(idx_i))
                        if item_txt == txt_norm or (txt_norm in item_txt):
                            idx_hallado = idx_i
                        idx_i = idx_i + 1
                    if idx_hallado >= 0:
                        combo.setCurrentIndex(idx_hallado)
                        res_id = combo.itemData(idx_hallado)
            return res_id

        def _construir_tab_explorador(self):
            """Construye la Pestana 1: QSplitter con controles, KPIs y mapa embebido."""
            w = qt_widgets.QWidget()
            lay = qt_widgets.QHBoxLayout(w)
            lay.setContentsMargins(6, 6, 6, 6)

            splitter = qt_widgets.QSplitter(qt_core.Qt.Orientation.Horizontal)

            # Panel izquierdo (~38%)
            panel_izq = qt_widgets.QWidget()
            lay_izq = qt_widgets.QVBoxLayout(panel_izq)
            lay_izq.setSpacing(6)

            grp_params = qt_widgets.QGroupBox("Configura tu viaje")
            form_p = qt_widgets.QGridLayout(grp_params)

            self.combo_filtro_depto_ruta = qt_widgets.QComboBox()
            self.combo_filtro_depto_ruta.currentIndexChanged.connect(self._filtrar_combos_origen_destino)
            self.combo_origen = qt_widgets.QComboBox()
            self.combo_destino = qt_widgets.QComboBox()
            self._configurar_combo_buscable(self.combo_origen, "Escribe o selecciona ciudad de origen...")
            self._configurar_combo_buscable(self.combo_destino, "Escribe o selecciona ciudad de destino...")
            ed_orig = self.combo_origen.lineEdit()
            if ed_orig is not None:
                ed_orig.returnPressed.connect(self._enfocar_destino_desde_origen)
            comp_orig = self.combo_origen.completer()
            if comp_orig is not None:
                comp_orig.activated.connect(self._enfocar_destino_desde_origen)
            self.combo_destino.installEventFilter(self)
            ed_dest_ini = self.combo_destino.lineEdit()
            if ed_dest_ini is not None:
                ed_dest_ini.installEventFilter(self)
            self.btn_swap = qt_widgets.QPushButton("O <-> D")
            self.btn_swap.setObjectName("BtnSecundario")
            self.btn_swap.setMinimumWidth(96)
            self.btn_swap.setSizePolicy(
                qt_widgets.QSizePolicy.Policy.Fixed,
                qt_widgets.QSizePolicy.Policy.Fixed,
            )
            self.btn_swap.clicked.connect(self._intercambiar_origen_destino)

            self.combo_perfil_ruta = qt_widgets.QComboBox()
            self.combo_perfil_ruta.currentIndexChanged.connect(self._actualizar_clase_desde_perfil)
            self.combo_clase_peaje = qt_widgets.QComboBox()
            for cl in CLASES_FISICAS_VALIDAS:
                self.combo_clase_peaje.addItem(cl, cl)

            self.combo_criterio_ruta = qt_widgets.QComboBox()
            self.combo_criterio_ruta.addItem("Comparar las 3 opciones", "TODOS")
            self.combo_criterio_ruta.addItem("Ruta mas corta (distancia)", "DISTANCIA")
            self.combo_criterio_ruta.addItem("Ruta mas rapida (tiempo)", "TIEMPO")
            self.combo_criterio_ruta.addItem("Ruta mas economica (costo)", "COSTO")

            self.chk_modo_estricto = qt_widgets.QCheckBox("Modo estricto (bloquear tarifas pendientes)")
            self.chk_modo_estricto.setChecked(True)
            self.chk_registrar_hist = qt_widgets.QCheckBox("Registrar consulta en historial")
            self.chk_registrar_hist.setChecked(True)

            form_p.addWidget(qt_widgets.QLabel("Filtro depto:"), 0, 0)
            form_p.addWidget(self.combo_filtro_depto_ruta, 0, 1, 1, 2)
            form_p.addWidget(qt_widgets.QLabel("Origen:"), 1, 0)
            form_p.addWidget(self.combo_origen, 1, 1)
            form_p.addWidget(self.btn_swap, 1, 2, 2, 1, qt_core.Qt.AlignmentFlag.AlignVCenter)
            form_p.addWidget(qt_widgets.QLabel("Destino:"), 2, 0)
            form_p.addWidget(self.combo_destino, 2, 1)
            form_p.setColumnStretch(0, 0)
            form_p.setColumnStretch(1, 1)
            form_p.setColumnStretch(2, 0)
            form_p.addWidget(qt_widgets.QLabel("Perfil:"), 3, 0)
            form_p.addWidget(self.combo_perfil_ruta, 3, 1, 1, 2)
            form_p.addWidget(qt_widgets.QLabel("Clase peaje:"), 4, 0)
            form_p.addWidget(self.combo_clase_peaje, 4, 1, 1, 2)
            form_p.addWidget(qt_widgets.QLabel("Criterio:"), 5, 0)
            form_p.addWidget(self.combo_criterio_ruta, 5, 1, 1, 2)
            form_p.addWidget(self.chk_modo_estricto, 6, 0, 1, 3)
            form_p.addWidget(self.chk_registrar_hist, 7, 0, 1, 3)

            fila_btns = qt_widgets.QHBoxLayout()
            self.btn_calcular_ruta = qt_widgets.QPushButton("Calcular Ruta Optima")
            self.btn_calcular_ruta.clicked.connect(self._on_click_calcular_ruta)
            self.btn_resetear_consulta = qt_widgets.QPushButton("Limpiar")
            self.btn_resetear_consulta.setObjectName("BtnSecundario")
            self.btn_resetear_consulta.setToolTip(
                "Restablece todos los campos, limpia las tablas y vuelve al mapa original de Colombia."
            )
            self.btn_resetear_consulta.clicked.connect(self.resetear_consulta_viaje)
            self.btn_exportar_viaje = qt_widgets.QPushButton("Exportar reporte PDF")
            self.btn_exportar_viaje.setObjectName("BtnSecundario")
            self.btn_exportar_viaje.clicked.connect(self._on_click_exportar_viaje)
            fila_btns.addWidget(self.btn_calcular_ruta, 2)
            fila_btns.addWidget(self.btn_resetear_consulta, 1)
            fila_btns.addWidget(self.btn_exportar_viaje, 1)
            form_p.addLayout(fila_btns, 8, 0, 1, 3)

            fila_reg = qt_widgets.QHBoxLayout()
            self.btn_ruta_regreso = qt_widgets.QPushButton("Calcular ruta de regreso")
            self.btn_ruta_regreso.setObjectName("BtnSecundario")
            self.btn_ruta_regreso.setEnabled(False)
            self.btn_ruta_regreso.setToolTip(
                "Calcula la ruta de regreso (Destino -> Origen) eligiendo el mismo criterio u otro distinto."
            )
            self.btn_ruta_regreso.clicked.connect(self._on_click_ruta_regreso)
            self.lbl_sentido_activo = qt_widgets.QLabel("")
            self.lbl_sentido_activo.setStyleSheet(
                "background-color: #E3F2FD; color: #0F2D52; font-weight: bold; "
                "padding: 4px 8px; border-radius: 4px; border: 1px solid #90CAF9;"
            )
            self.lbl_sentido_activo.hide()
            fila_reg.addWidget(self.btn_ruta_regreso, 1)
            fila_reg.addWidget(self.lbl_sentido_activo, 1)
            form_p.addLayout(fila_reg, 9, 0, 1, 3)

            # Cualquier modificacion en campos/combos invalida el regreso y se trata como nueva ruta Origen -> Destino
            self.combo_filtro_depto_ruta.currentIndexChanged.connect(self._on_cambio_formulario_ruta)
            self.combo_origen.currentIndexChanged.connect(self._on_cambio_formulario_ruta)
            self.combo_origen.editTextChanged.connect(self._on_cambio_formulario_ruta)
            self.combo_destino.currentIndexChanged.connect(self._on_cambio_formulario_ruta)
            self.combo_destino.editTextChanged.connect(self._on_cambio_formulario_ruta)
            self.combo_perfil_ruta.currentIndexChanged.connect(self._on_cambio_formulario_ruta)
            self.combo_clase_peaje.currentIndexChanged.connect(self._on_cambio_formulario_ruta)
            self.combo_criterio_ruta.currentIndexChanged.connect(self._on_cambio_formulario_ruta)
            self.chk_modo_estricto.toggled.connect(self._on_cambio_formulario_ruta)

            lay_izq.addWidget(grp_params)

            # Tarjetas KPI del viaje
            grid_kpi = qt_widgets.QGridLayout()
            c1, self.lbl_kpi_dist = self._crear_tarjeta_kpi("Distancia", "-- km")
            c2, self.lbl_kpi_tiem = self._crear_tarjeta_kpi("Tiempo Est.", "-- min")
            c3, self.lbl_kpi_comb = self._crear_tarjeta_kpi("Combustible", "-- COP")
            c4, self.lbl_kpi_peaj = self._crear_tarjeta_kpi("Peajes", "-- COP")
            c5, self.lbl_kpi_tot = self._crear_tarjeta_kpi("Costo Total", "-- COP")
            c6, self.lbl_kpi_est_ruta = self._crear_tarjeta_kpi("Estado Ruta", "--")
            grid_kpi.addWidget(c1, 0, 0)
            grid_kpi.addWidget(c2, 0, 1)
            grid_kpi.addWidget(c3, 0, 2)
            grid_kpi.addWidget(c4, 1, 0)
            grid_kpi.addWidget(c5, 1, 1)
            grid_kpi.addWidget(c6, 1, 2)
            lay_izq.addLayout(grid_kpi)

            # 3 Sub-pestanas de detalle
            self.tabs_detalle_ruta = qt_widgets.QTabWidget()

            self.tabla_comp_3 = qt_widgets.QTableWidget(3, 6)
            self.tabla_comp_3.setHorizontalHeaderLabels(
                ["Criterio", "Dist (km)", "Tiempo", "Comb (COP)", "Peajes (COP)", "Total (COP)"]
            )
            self.tabla_comp_3.setSelectionBehavior(qt_widgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.tabla_comp_3.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_comp_3.itemClicked.connect(self._on_click_fila_comp_3)
            self.tabs_detalle_ruta.addTab(self.tabla_comp_3, "Comparativa 3 Criterios")

            self.tabla_detalle_tramos = qt_widgets.QTableWidget(0, 6)
            self.tabla_detalle_tramos.setHorizontalHeaderLabels(
                ["#", "Origen -> Destino", "Corredor", "Via", "km", "min"]
            )
            self.tabla_detalle_tramos.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabs_detalle_ruta.addTab(self.tabla_detalle_tramos, "Tramos y Ciudades")

            self.tabla_detalle_peajes = qt_widgets.QTableWidget(0, 6)
            self.tabla_detalle_peajes.setHorizontalHeaderLabels(
                ["Peaje", "Concesion", "Sentido", "Cat.", "Valor COP", "Evidencia"]
            )
            self.tabla_detalle_peajes.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabs_detalle_ruta.addTab(self.tabla_detalle_peajes, "Peajes del Recorrido")

            lay_izq.addWidget(self.tabs_detalle_ruta, 1)

            # Panel derecho (~62%) - Mapa Folium y Visor Offline
            panel_der = qt_widgets.QWidget()
            lay_der = qt_widgets.QVBoxLayout(panel_der)
            lay_der.setSpacing(6)

            barra_mapa = qt_widgets.QHBoxLayout()
            self.chk_todas_capas_mapa = qt_widgets.QCheckBox("Mostrar las 3 rutas en el mapa")
            self.chk_todas_capas_mapa.setChecked(False)
            self.chk_todas_capas_mapa.stateChanged.connect(self._on_cambio_capas_mapa)
            self.btn_volver_mapa = qt_widgets.QPushButton("← Volver al Mapa")
            self.btn_volver_mapa.setObjectName("BtnSecundario")
            self.btn_volver_mapa.setToolTip(
                "Regresa al mapa de PERA si abriste un enlace externo."
            )
            self.btn_volver_mapa.clicked.connect(self._volver_al_mapa_interactivo)
            self.btn_alternar_mapa = qt_widgets.QPushButton("Cambiar a mapa sin conexion")
            self.btn_alternar_mapa.setObjectName("BtnSecundario")
            self.btn_alternar_mapa.clicked.connect(self.alternar_modo_offline_mapa)
            self.lbl_info_mapa = qt_widgets.QLabel("Listo para trazar rutas en el mapa de Colombia")
            barra_mapa.addWidget(self.chk_todas_capas_mapa)
            barra_mapa.addWidget(self.lbl_info_mapa, 1)
            barra_mapa.addWidget(self.btn_volver_mapa)
            barra_mapa.addWidget(self.btn_alternar_mapa)
            lay_der.addLayout(barra_mapa)

            self.stack_mapa = qt_widgets.QStackedWidget()
            self.web_view = qt_web.QWebEngineView()
            web_attr = qt_web_core.QWebEngineSettings.WebAttribute
            web_cfg = self.web_view.page().settings()
            web_cfg.setAttribute(web_attr.JavascriptEnabled, True)
            web_cfg.setAttribute(web_attr.LocalContentCanAccessRemoteUrls, True)
            web_cfg.setAttribute(web_attr.LocalContentCanAccessFileUrls, True)
            self.web_view.loadFinished.connect(self._on_web_load_finished)
            self.web_view.urlChanged.connect(self._on_web_url_changed)
            self.stack_mapa.addWidget(self.web_view)

            self.panel_offline_cont = qt_widgets.QWidget()
            self._lay_offline_cont = qt_widgets.QVBoxLayout(self.panel_offline_cont)
            self._lay_offline_cont.setContentsMargins(0, 0, 0, 0)
            self.lbl_offline_placeholder = qt_widgets.QLabel(
                "El visor vectorial offline se inicializa automaticamente al activarlo."
            )
            self.lbl_offline_placeholder.setAlignment(qt_core.Qt.AlignmentFlag.AlignCenter)
            self._lay_offline_cont.addWidget(self.lbl_offline_placeholder)
            self.stack_mapa.addWidget(self.panel_offline_cont)
            lay_der.addWidget(self.stack_mapa, 1)

            splitter.addWidget(panel_izq)
            splitter.addWidget(panel_der)
            splitter.setSizes([500, 840])
            lay.addWidget(splitter)
            return w

        def _construir_tab_dashboard(self):
            """Construye la Pestana 2: Dashboard Estadistico Matplotlib (Seccion 22)."""
            w = qt_widgets.QWidget()
            lay = qt_widgets.QVBoxLayout(w)
            lay.setContentsMargins(8, 8, 8, 8)
            lay.setSpacing(8)

            # Filtros Dashboard (actualizacion automatica al cambiar cualquier filtro)
            barra = qt_widgets.QHBoxLayout()
            self.combo_dash_depto = qt_widgets.QComboBox()
            self.combo_dash_depto.addItem("TODOS", "TODOS")
            self.combo_dash_depto.currentIndexChanged.connect(self._on_cambio_filtro_dashboard)
            self.combo_dash_cat = qt_widgets.QComboBox()
            for cat in ("I", "II", "IIA", "IIB", "IIC", "III", "IV", "V", "VI", "VII"):
                self.combo_dash_cat.addItem(cat, cat)
            self.combo_dash_cat.currentIndexChanged.connect(self._on_cambio_filtro_dashboard)
            self.combo_dash_agrupar = qt_widgets.QComboBox()
            self.combo_dash_agrupar.addItem("Departamento", "departamento")
            self.combo_dash_agrupar.addItem("Concesion", "concesion")
            self.combo_dash_agrupar.currentIndexChanged.connect(self._on_cambio_filtro_dashboard)
            btn_act_dash = qt_widgets.QPushButton("Actualizar Dashboard")
            btn_act_dash.clicked.connect(self._refrescar_dashboard_con_carga)

            barra.addWidget(qt_widgets.QLabel("Departamento:"))
            barra.addWidget(self.combo_dash_depto)
            barra.addWidget(qt_widgets.QLabel("Categoria tarifa:"))
            barra.addWidget(self.combo_dash_cat)
            barra.addWidget(qt_widgets.QLabel("Agrupar peajes:"))
            barra.addWidget(self.combo_dash_agrupar)
            barra.addStretch(1)
            barra.addWidget(btn_act_dash)
            lay.addLayout(barra)

            # 6 Tarjetas KPI del Dashboard
            fila_k = qt_widgets.QHBoxLayout()
            k1, self.lbl_dash_cap = self._crear_tarjeta_kpi("Capitales / Nodos", "0 / 0")
            k2, self.lbl_dash_tramos = self._crear_tarjeta_kpi("Tramos activos", "0")
            k3, self.lbl_dash_peajes = self._crear_tarjeta_kpi("Peajes Activos", "0")
            k4, self.lbl_dash_hist = self._crear_tarjeta_kpi("Consultas Historial", "0")
            k5, self.lbl_dash_mdist = self._crear_tarjeta_kpi("Media Dist. Tramo", "0 km")
            k6, self.lbl_dash_mtar = self._crear_tarjeta_kpi("Media Tarifa Cat.", "0 COP")
            for card in (k1, k2, k3, k4, k5, k6):
                fila_k.addWidget(card)
            lay.addLayout(fila_k)

            self.tabs_dash = qt_widgets.QTabWidget()

            # Subtab 1: Red Vial (Distancias y Tiempos) - carga diferida
            t1 = qt_widgets.QWidget()
            self._lay_dash_1 = qt_widgets.QHBoxLayout(t1)
            self._lbl_ph_dash_1 = qt_widgets.QLabel("Cargando graficos de red vial...")
            self._lbl_ph_dash_1.setAlignment(qt_core.Qt.AlignmentFlag.AlignCenter)
            self._lay_dash_1.addWidget(self._lbl_ph_dash_1)
            self.tabs_dash.addTab(t1, "Red Vial (Distancias y Tiempos)")

            # Subtab 2: Peajes y Tarifas - carga diferida
            t2 = qt_widgets.QWidget()
            self._lay_dash_2 = qt_widgets.QHBoxLayout(t2)
            self._lbl_ph_dash_2 = qt_widgets.QLabel("Cargando graficos de peajes y tarifas...")
            self._lbl_ph_dash_2.setAlignment(qt_core.Qt.AlignmentFlag.AlignCenter)
            self._lay_dash_2.addWidget(self._lbl_ph_dash_2)
            self.tabs_dash.addTab(t2, "Peajes y Tarifas por Categoria")

            # Subtab 3: Historial y Conectividad -> Cuadricula 2x2 de tarjetas interactivas
            t3 = qt_widgets.QWidget()
            grid_h = qt_widgets.QGridLayout(t3)
            grid_h.setContentsMargins(18, 18, 18, 18)
            grid_h.setSpacing(16)

            self._resumenes_cards_hist = {}
            espec_cards = [
                (
                    "comb_vs_peajes",
                    "⛽",
                    "Combustible vs Peajes",
                    "Compara el gasto de combustible frente a peajes en las ultimas rutas consultadas.",
                    0,
                    0,
                ),
                (
                    "dist_costos",
                    "💰",
                    "Distribucion de Costos Totales (COP)",
                    "Muestra la dispersion de costos totales acumulados en el historial de viajes.",
                    0,
                    1,
                ),
                (
                    "top_rutas",
                    "🗺️",
                    "Top Rutas Mas Consultadas",
                    "Ranking de los corredores origen-destino con mayor frecuencia de consulta.",
                    1,
                    0,
                ),
                (
                    "conectividad",
                    "🌐",
                    "Nodos Activos por Conectividad Terrestre",
                    "Distribucion de ciudades e intersecciones segun su nivel de conexion vial.",
                    1,
                    1,
                ),
            ]
            for clave_g, ico_g, tit_g, desc_g, f_g, c_g in espec_cards:
                card_g = qt_widgets.QFrame()
                card_g.setObjectName("CardPERA")
                lay_cg = qt_widgets.QVBoxLayout(card_g)
                lay_cg.setContentsMargins(24, 18, 24, 18)
                lay_cg.setSpacing(8)

                lbl_tg = qt_widgets.QLabel(tit_g)
                lbl_tg.setObjectName("KpiValor")
                lbl_tg.setAlignment(qt_core.Qt.AlignmentFlag.AlignCenter)

                lbl_ico = qt_widgets.QLabel(ico_g)
                lbl_ico.setAlignment(qt_core.Qt.AlignmentFlag.AlignCenter)
                lbl_ico.setStyleSheet("font-size: 48pt; background-color: transparent;")

                lbl_dg = qt_widgets.QLabel(desc_g)
                lbl_dg.setWordWrap(True)
                lbl_dg.setAlignment(qt_core.Qt.AlignmentFlag.AlignCenter)

                lbl_rg = qt_widgets.QLabel("Listo para visualizar")
                lbl_rg.setObjectName("KpiTitulo")
                lbl_rg.setAlignment(qt_core.Qt.AlignmentFlag.AlignCenter)

                btn_ver = qt_widgets.QPushButton("Abrir grafica en ventana")
                btn_ver.clicked.connect(lambda _chk=False, k=clave_g: self._abrir_modal_grafica_dashboard(k))

                lay_cg.addWidget(lbl_tg)
                lay_cg.addStretch(1)
                lay_cg.addWidget(lbl_ico)
                lay_cg.addWidget(lbl_dg)
                lay_cg.addStretch(1)
                lay_cg.addWidget(lbl_rg)
                lay_cg.addWidget(btn_ver)
                grid_h.addWidget(card_g, f_g, c_g)
                self._resumenes_cards_hist[clave_g] = lbl_rg

            self.tabs_dash.addTab(t3, "Historial de Viajes y Conectividad")

            lay.addWidget(self.tabs_dash, 1)
            return w

        def _conectar_dirty(self, entidad, widgets_lista):
            """Conecta eventos de edicion para proteger formularios contra polling."""
            def _marcar_sucio():
                if not self._actualizando_ui:
                    self._form_dirty[entidad] = True

            for wg in widgets_lista:
                if hasattr(wg, "textChanged"):
                    wg.textChanged.connect(_marcar_sucio)
                elif hasattr(wg, "currentIndexChanged"):
                    wg.currentIndexChanged.connect(_marcar_sucio)
                elif hasattr(wg, "stateChanged"):
                    wg.stateChanged.connect(_marcar_sucio)

        def _construir_tab_crud_red(self):
            """Construye Pestana 3: CRUD Ciudades e Intersecciones + Tramos Viales."""
            tabs = qt_widgets.QTabWidget()

            # --- Subtab Ciudades ---
            w_ciu = qt_widgets.QWidget()
            lay_ciu = qt_widgets.QHBoxLayout(w_ciu)
            izq_c = qt_widgets.QVBoxLayout()
            fil_c = qt_widgets.QHBoxLayout()
            self.txt_buscar_ciu = qt_widgets.QLineEdit()
            self.txt_buscar_ciu.setPlaceholderText("Buscar por ID, nombre o departamento...")
            self.txt_buscar_ciu.textChanged.connect(self._refrescar_tabla_ciudades)
            self.chk_solo_act_ciu = qt_widgets.QCheckBox("Solo activas")
            self.chk_solo_act_ciu.stateChanged.connect(self._refrescar_tabla_ciudades)
            fil_c.addWidget(self.txt_buscar_ciu, 1)
            fil_c.addWidget(self.chk_solo_act_ciu)
            izq_c.addLayout(fil_c)

            self.tabla_ciudades = qt_widgets.QTableWidget(0, 7)
            self.tabla_ciudades.setHorizontalHeaderLabels(
                ["ID", "Nombre", "Departamento", "Tipo", "Latitud", "Longitud", "Activo"]
            )
            self.tabla_ciudades.setSortingEnabled(True)
            self.tabla_ciudades.setSelectionBehavior(qt_widgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.tabla_ciudades.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_ciudades.itemClicked.connect(self._cargar_ciudad_en_formulario)
            izq_c.addWidget(self.tabla_ciudades, 1)
            lay_ciu.addLayout(izq_c, 6)

            grp_c = qt_widgets.QGroupBox("Formulario Ciudad / Interseccion")
            frm_c = qt_widgets.QFormLayout(grp_c)
            self.c_id = qt_widgets.QLineEdit()
            self.c_nombre = qt_widgets.QLineEdit()
            self.c_depto = qt_widgets.QLineEdit()
            self.c_tipo = qt_widgets.QComboBox()
            for tv in ENUM_TIPO_VERTICE:
                self.c_tipo.addItem(tv, tv)
            self.c_lat = qt_widgets.QLineEdit()
            self.c_lon = qt_widgets.QLineEdit()
            self.c_con = qt_widgets.QComboBox()
            for ec in ENUM_CONECTIVIDAD:
                self.c_con.addItem(ec, ec)
            self.c_fuente = qt_widgets.QLineEdit("USUARIO_GUI")
            self.c_activo = qt_widgets.QComboBox()
            self.c_activo.addItem("1 (Activo)", 1)
            self.c_activo.addItem("0 (Inactivo)", 0)

            frm_c.addRow("Codigo de ciudad (vacio = automatico):", self.c_id)
            frm_c.addRow("Nombre:", self.c_nombre)
            frm_c.addRow("Departamento:", self.c_depto)
            frm_c.addRow("Tipo vertice:", self.c_tipo)
            frm_c.addRow("Latitud [-4.5..13.8]:", self.c_lat)
            frm_c.addRow("Longitud [-82.0..-66.5]:", self.c_lon)
            frm_c.addRow("Conectividad:", self.c_con)
            frm_c.addRow("Fuente coords:", self.c_fuente)
            frm_c.addRow("Estado activo:", self.c_activo)

            btns_c1 = qt_widgets.QHBoxLayout()
            self.btn_c_crear = qt_widgets.QPushButton("Crear")
            self.btn_c_crear.setObjectName("BtnExito")
            self.btn_c_crear.clicked.connect(self._crud_crear_ciudad)
            self.btn_c_upd = qt_widgets.QPushButton("Actualizar")
            self.btn_c_upd.setToolTip("Seleccione una fila de la tabla para actualizar.")
            self.btn_c_upd.clicked.connect(self._crud_actualizar_ciudad)
            self.btn_c_tog = qt_widgets.QPushButton("Activar/Desactivar")
            self.btn_c_tog.setObjectName("BtnSecundario")
            self.btn_c_tog.setToolTip("Seleccione una fila de la tabla para activar o desactivar.")
            self.btn_c_tog.clicked.connect(self._crud_toggle_ciudad)
            btns_c1.addWidget(self.btn_c_crear)
            btns_c1.addWidget(self.btn_c_upd)
            btns_c1.addWidget(self.btn_c_tog)
            frm_c.addRow(btns_c1)

            btns_c2 = qt_widgets.QHBoxLayout()
            self.btn_c_del = qt_widgets.QPushButton("Eliminar")
            self.btn_c_del.setObjectName("BtnPeligro")
            self.btn_c_del.setToolTip("Seleccione una fila de la tabla para eliminar.")
            self.btn_c_del.clicked.connect(self._crud_eliminar_ciudad)
            btn_c_lim = qt_widgets.QPushButton("Limpiar formulario")
            btn_c_lim.setObjectName("BtnSecundario")
            btn_c_lim.clicked.connect(self._limpiar_form_ciudad)
            btns_c2.addWidget(self.btn_c_del)
            btns_c2.addWidget(btn_c_lim)
            frm_c.addRow(btns_c2)
            self._botones_sel_crud["ciudades"] = [self.btn_c_upd, self.btn_c_tog, self.btn_c_del]
            self._actualizar_botones_crud("ciudades")

            self._conectar_dirty(
                "ciudades",
                [self.c_id, self.c_nombre, self.c_depto, self.c_tipo, self.c_lat, self.c_lon, self.c_con, self.c_fuente, self.c_activo],
            )
            lay_ciu.addWidget(grp_c, 4)
            tabs.addTab(w_ciu, "Ciudades e Intersecciones")

            # --- Subtab Tramos Viales ---
            w_tr = qt_widgets.QWidget()
            lay_tr = qt_widgets.QHBoxLayout(w_tr)
            izq_t = qt_widgets.QVBoxLayout()
            fil_t = qt_widgets.QHBoxLayout()
            self.txt_buscar_tramo = qt_widgets.QLineEdit()
            self.txt_buscar_tramo.setPlaceholderText("Filtrar tramo por ID, corredor u origen/destino...")
            self.txt_buscar_tramo.textChanged.connect(self._refrescar_tabla_tramos)
            fil_t.addWidget(self.txt_buscar_tramo)
            izq_t.addLayout(fil_t)

            self.tabla_tramos = qt_widgets.QTableWidget(0, 8)
            self.tabla_tramos.setHorizontalHeaderLabels(
                ["ID", "Origen", "Destino", "Corredor", "Via", "km", "min", "Geom."]
            )
            self.tabla_tramos.setSelectionBehavior(qt_widgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.tabla_tramos.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_tramos.itemClicked.connect(self._cargar_tramo_en_formulario)
            izq_t.addWidget(self.tabla_tramos, 1)
            lay_tr.addLayout(izq_t, 6)

            grp_t = qt_widgets.QGroupBox("Datos del tramo vial")
            frm_t = qt_widgets.QFormLayout(grp_t)
            self.t_id = qt_widgets.QLineEdit()
            self.t_orig = qt_widgets.QComboBox()
            self.t_dest = qt_widgets.QComboBox()
            self.t_corredor = qt_widgets.QLineEdit()
            self.t_tipo_via = qt_widgets.QComboBox()
            for tv in ENUM_TIPO_VIA:
                self.t_tipo_via.addItem(tv, tv)
            self.t_dist = qt_widgets.QLineEdit()
            self.t_tiem = qt_widgets.QLineEdit()
            btn_est_t = qt_widgets.QPushButton("Estimar tiempo INVIAS")
            btn_est_t.setObjectName("BtnSecundario")
            btn_est_t.clicked.connect(self._estimar_tiempo_tramo_gui)
            self.t_fuente = qt_widgets.QLineEdit("USUARIO_GUI")
            self.t_estado = qt_widgets.QComboBox()
            for ed in ENUM_ESTADO_DATO:
                self.t_estado.addItem(ed, ed)
            self.t_activo = qt_widgets.QComboBox()
            self.t_activo.addItem("1 (Activo)", 1)
            self.t_activo.addItem("0 (Inactivo)", 0)
            self.t_bidir = qt_widgets.QCheckBox("Crear tambien sentido inverso (D -> O)")

            frm_t.addRow("ID Tramo:", self.t_id)
            frm_t.addRow("Ciudad Origen:", self.t_orig)
            frm_t.addRow("Ciudad Destino:", self.t_dest)
            frm_t.addRow("Corredor vial:", self.t_corredor)
            frm_t.addRow("Tipo via:", self.t_tipo_via)
            frm_t.addRow("Distancia (km > 0):", self.t_dist)
            frm_t.addRow("Tiempo (min > 0):", self.t_tiem)
            frm_t.addRow("", btn_est_t)
            frm_t.addRow("Fuente:", self.t_fuente)
            frm_t.addRow("Estado dato:", self.t_estado)
            frm_t.addRow("Activo:", self.t_activo)
            frm_t.addRow("", self.t_bidir)

            btns_t = qt_widgets.QHBoxLayout()
            self.btn_t_c = qt_widgets.QPushButton("Crear")
            self.btn_t_c.setObjectName("BtnExito")
            self.btn_t_c.clicked.connect(self._crud_crear_tramo)
            self.btn_t_u = qt_widgets.QPushButton("Actualizar")
            self.btn_t_u.setToolTip("Seleccione un tramo de la tabla para actualizar.")
            self.btn_t_u.clicked.connect(self._crud_actualizar_tramo)
            self.btn_t_tg = qt_widgets.QPushButton("Act./Des.")
            self.btn_t_tg.setObjectName("BtnSecundario")
            self.btn_t_tg.setToolTip("Seleccione un tramo de la tabla para activar o desactivar.")
            self.btn_t_tg.clicked.connect(self._crud_toggle_tramo)
            self.btn_t_d = qt_widgets.QPushButton("Eliminar")
            self.btn_t_d.setObjectName("BtnPeligro")
            self.btn_t_d.setToolTip("Seleccione un tramo de la tabla para eliminar.")
            self.btn_t_d.clicked.connect(self._crud_eliminar_tramo)
            btn_t_l = qt_widgets.QPushButton("Limpiar")
            btn_t_l.setObjectName("BtnSecundario")
            btn_t_l.clicked.connect(self._limpiar_form_tramo)
            for b in (self.btn_t_c, self.btn_t_u, self.btn_t_tg, self.btn_t_d, btn_t_l):
                btns_t.addWidget(b)
            frm_t.addRow(btns_t)
            self._botones_sel_crud["tramos_viales"] = [self.btn_t_u, self.btn_t_tg, self.btn_t_d]
            self._actualizar_botones_crud("tramos_viales")

            self._conectar_dirty(
                "tramos_viales",
                [self.t_id, self.t_orig, self.t_dest, self.t_corredor, self.t_tipo_via, self.t_dist, self.t_tiem, self.t_fuente, self.t_estado, self.t_activo],
            )
            lay_tr.addWidget(grp_t, 4)
            tabs.addTab(w_tr, "Tramos Viales")

            return tabs

        def _construir_tab_crud_costos(self):
            """Construye Pestana 4: CRUD Peajes, Tarifas, Tramo-Peaje, Perfiles y Combustibles."""
            tabs = qt_widgets.QTabWidget()

            # 1. Peajes
            w_pj = qt_widgets.QWidget()
            lay_pj = qt_widgets.QHBoxLayout(w_pj)
            izq_pj = qt_widgets.QVBoxLayout()
            self.txt_buscar_peaje = qt_widgets.QLineEdit()
            self.txt_buscar_peaje.setPlaceholderText("Filtrar peaje por nombre, depto o concesion...")
            self.txt_buscar_peaje.textChanged.connect(self._refrescar_tabla_peajes)
            izq_pj.addWidget(self.txt_buscar_peaje)
            self.tabla_peajes = qt_widgets.QTableWidget(0, 7)
            self.tabla_peajes.setHorizontalHeaderLabels(
                ["ID", "Nombre", "Departamento", "Concesion", "Sentido", "Coords", "Activo"]
            )
            self.tabla_peajes.setSelectionBehavior(qt_widgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.tabla_peajes.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_peajes.itemClicked.connect(self._cargar_peaje_en_formulario)
            izq_pj.addWidget(self.tabla_peajes, 1)
            lay_pj.addLayout(izq_pj, 6)

            grp_pj = qt_widgets.QGroupBox("Formulario Peaje")
            frm_pj = qt_widgets.QFormLayout(grp_pj)
            self.p_id = qt_widgets.QLineEdit()
            self.p_nombre = qt_widgets.QLineEdit()
            self.p_depto = qt_widgets.QLineEdit()
            self.p_corr = qt_widgets.QLineEdit()
            self.p_conc = qt_widgets.QLineEdit()
            self.p_lat = qt_widgets.QLineEdit()
            self.p_lon = qt_widgets.QLineEdit()
            self.p_sent = qt_widgets.QComboBox()
            for sc in ENUM_SENTIDO_COBRO:
                self.p_sent.addItem(sc, sc)
            self.p_fuente = qt_widgets.QLineEdit("USUARIO_GUI")
            self.p_est = qt_widgets.QComboBox()
            for ed in ENUM_ESTADO_DATO:
                self.p_est.addItem(ed, ed)
            self.p_activo = qt_widgets.QComboBox()
            self.p_activo.addItem("1 (Activo)", 1)
            self.p_activo.addItem("0 (Inactivo)", 0)

            frm_pj.addRow("ID Peaje:", self.p_id)
            frm_pj.addRow("Nombre:", self.p_nombre)
            frm_pj.addRow("Departamento:", self.p_depto)
            frm_pj.addRow("Corredor:", self.p_corr)
            frm_pj.addRow("Concesion:", self.p_conc)
            frm_pj.addRow("Latitud (opcional):", self.p_lat)
            frm_pj.addRow("Longitud (opcional):", self.p_lon)
            frm_pj.addRow("Sentido cobro:", self.p_sent)
            frm_pj.addRow("Fuente:", self.p_fuente)
            frm_pj.addRow("Estado dato:", self.p_est)
            frm_pj.addRow("Activo:", self.p_activo)

            btns_pj = qt_widgets.QHBoxLayout()
            self.btn_p_c = qt_widgets.QPushButton("Crear")
            self.btn_p_c.setObjectName("BtnExito")
            self.btn_p_c.clicked.connect(self._crud_crear_peaje)
            self.btn_p_u = qt_widgets.QPushButton("Actualizar")
            self.btn_p_u.setToolTip("Seleccione un peaje de la tabla para actualizar.")
            self.btn_p_u.clicked.connect(self._crud_actualizar_peaje)
            self.btn_p_t = qt_widgets.QPushButton("Act./Des.")
            self.btn_p_t.setObjectName("BtnSecundario")
            self.btn_p_t.setToolTip("Seleccione un peaje de la tabla para activar o desactivar.")
            self.btn_p_t.clicked.connect(self._crud_toggle_peaje)
            self.btn_p_d = qt_widgets.QPushButton("Eliminar")
            self.btn_p_d.setObjectName("BtnPeligro")
            self.btn_p_d.setToolTip("Seleccione un peaje de la tabla para eliminar.")
            self.btn_p_d.clicked.connect(self._crud_eliminar_peaje)
            b_pl = qt_widgets.QPushButton("Limpiar")
            b_pl.setObjectName("BtnSecundario")
            b_pl.clicked.connect(self._limpiar_form_peaje)
            for b in (self.btn_p_c, self.btn_p_u, self.btn_p_t, self.btn_p_d, b_pl):
                btns_pj.addWidget(b)
            frm_pj.addRow(btns_pj)
            self._botones_sel_crud["peajes"] = [self.btn_p_u, self.btn_p_t, self.btn_p_d]
            self._actualizar_botones_crud("peajes")
            self._conectar_dirty(
                "peajes",
                [self.p_id, self.p_nombre, self.p_depto, self.p_corr, self.p_conc, self.p_lat, self.p_lon, self.p_sent, self.p_fuente, self.p_est, self.p_activo],
            )
            lay_pj.addWidget(grp_pj, 4)
            tabs.addTab(w_pj, "Peajes")

            # 2. Tarifas
            w_tf = qt_widgets.QWidget()
            lay_tf = qt_widgets.QHBoxLayout(w_tf)
            izq_tf = qt_widgets.QVBoxLayout()
            self.txt_buscar_tarifa = qt_widgets.QLineEdit()
            self.txt_buscar_tarifa.setPlaceholderText("Filtrar tarifa por nombre de peaje o categoria...")
            self.txt_buscar_tarifa.textChanged.connect(self._refrescar_tabla_tarifas)
            izq_tf.addWidget(self.txt_buscar_tarifa)
            self.tabla_tarifas = qt_widgets.QTableWidget(0, 6)
            self.tabla_tarifas.setHorizontalHeaderLabels(
                ["ID", "ID Peaje", "Peaje", "Categoria", "Valor COP", "Vigencia"]
            )
            self.tabla_tarifas.setSelectionBehavior(qt_widgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.tabla_tarifas.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_tarifas.itemClicked.connect(self._cargar_tarifa_en_formulario)
            izq_tf.addWidget(self.tabla_tarifas, 1)
            lay_tf.addLayout(izq_tf, 6)

            grp_tf = qt_widgets.QGroupBox("Formulario Tarifa de Peaje (-1 = Pendiente Validacion)")
            frm_tf = qt_widgets.QFormLayout(grp_tf)
            self.tf_id = qt_widgets.QLineEdit()
            self.tf_peaje = qt_widgets.QComboBox()
            self.tf_cat = qt_widgets.QComboBox()
            for cat in ("I", "II", "IIA", "IIB", "IIC", "III", "IV", "V", "VI", "VII"):
                self.tf_cat.addItem(cat, cat)
            self.tf_val = qt_widgets.QLineEdit()
            self.tf_vig = qt_widgets.QLineEdit("2026-01-16")
            self.tf_fuente = qt_widgets.QLineEdit("USUARIO_GUI")
            frm_tf.addRow("ID Tarifa:", self.tf_id)
            frm_tf.addRow("Peaje:", self.tf_peaje)
            frm_tf.addRow("Categoria:", self.tf_cat)
            frm_tf.addRow("Valor COP (>=0 o -1):", self.tf_val)
            frm_tf.addRow("Fecha vigencia:", self.tf_vig)
            frm_tf.addRow("Fuente:", self.tf_fuente)
            btns_tf = qt_widgets.QHBoxLayout()
            self.btn_tf_c = qt_widgets.QPushButton("Crear")
            self.btn_tf_c.setObjectName("BtnExito")
            self.btn_tf_c.clicked.connect(self._crud_crear_tarifa)
            self.btn_tf_u = qt_widgets.QPushButton("Actualizar")
            self.btn_tf_u.setToolTip("Seleccione una tarifa de la tabla para actualizar.")
            self.btn_tf_u.clicked.connect(self._crud_actualizar_tarifa)
            self.btn_tf_d = qt_widgets.QPushButton("Eliminar")
            self.btn_tf_d.setObjectName("BtnPeligro")
            self.btn_tf_d.setToolTip("Seleccione una tarifa de la tabla para eliminar.")
            self.btn_tf_d.clicked.connect(self._crud_eliminar_tarifa)
            b_tl = qt_widgets.QPushButton("Limpiar")
            b_tl.setObjectName("BtnSecundario")
            b_tl.clicked.connect(self._limpiar_form_tarifa)
            for b in (self.btn_tf_c, self.btn_tf_u, self.btn_tf_d, b_tl):
                btns_tf.addWidget(b)
            frm_tf.addRow(btns_tf)
            self._botones_sel_crud["tarifas_peaje"] = [self.btn_tf_u, self.btn_tf_d]
            self._actualizar_botones_crud("tarifas_peaje")
            self._conectar_dirty("tarifas_peaje", [self.tf_id, self.tf_peaje, self.tf_cat, self.tf_val, self.tf_vig, self.tf_fuente])
            lay_tf.addWidget(grp_tf, 4)
            tabs.addTab(w_tf, "Tarifas por Categoria")

            # 3. Tramo-Peajes
            w_tp = qt_widgets.QWidget()
            lay_tp = qt_widgets.QHBoxLayout(w_tp)
            izq_tp = qt_widgets.QVBoxLayout()
            self.txt_buscar_tramo_peaje = qt_widgets.QLineEdit()
            self.txt_buscar_tramo_peaje.setPlaceholderText("Filtrar asociacion por ID de tramo, corredor o peaje...")
            self.txt_buscar_tramo_peaje.textChanged.connect(self._refrescar_tabla_tramo_peajes)
            izq_tp.addWidget(self.txt_buscar_tramo_peaje)
            self.tabla_tramo_peajes = qt_widgets.QTableWidget(0, 5)
            self.tabla_tramo_peajes.setHorizontalHeaderLabels(
                ["ID Tramo", "Corredor", "ID Peaje", "Peaje", "Orden"]
            )
            self.tabla_tramo_peajes.setSelectionBehavior(qt_widgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.tabla_tramo_peajes.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_tramo_peajes.itemClicked.connect(self._cargar_tramo_peaje_en_formulario)
            izq_tp.addWidget(self.tabla_tramo_peajes, 1)
            lay_tp.addLayout(izq_tp, 6)

            grp_tp = qt_widgets.QGroupBox("Peajes en cada tramo")
            frm_tp = qt_widgets.QFormLayout(grp_tp)
            self.tp_tramo = qt_widgets.QComboBox()
            self.tp_peaje = qt_widgets.QComboBox()
            self.tp_orden = qt_widgets.QLineEdit("1")
            frm_tp.addRow("Tramo vial:", self.tp_tramo)
            frm_tp.addRow("Peaje:", self.tp_peaje)
            frm_tp.addRow("Orden de paso (1, 2, ...):", self.tp_orden)
            btns_tp = qt_widgets.QHBoxLayout()
            self.btn_tp_a = qt_widgets.QPushButton("Asociar")
            self.btn_tp_a.setObjectName("BtnExito")
            self.btn_tp_a.clicked.connect(self._crud_asociar_tramo_peaje)
            self.btn_tp_d = qt_widgets.QPushButton("Desasociar")
            self.btn_tp_d.setObjectName("BtnPeligro")
            self.btn_tp_d.setToolTip("Seleccione una asociacion de la tabla para desasociar.")
            self.btn_tp_d.clicked.connect(self._crud_desasociar_tramo_peaje)
            b_tpl = qt_widgets.QPushButton("Limpiar")
            b_tpl.setObjectName("BtnSecundario")
            b_tpl.clicked.connect(self._limpiar_form_tramo_peaje)
            btns_tp.addWidget(self.btn_tp_a)
            btns_tp.addWidget(self.btn_tp_d)
            btns_tp.addWidget(b_tpl)
            frm_tp.addRow(btns_tp)
            self._botones_sel_crud["tramo_peajes"] = [self.btn_tp_d]
            self._actualizar_botones_crud("tramo_peajes")
            lay_tp.addWidget(grp_tp, 4)
            tabs.addTab(w_tp, "Asociacion Tramo-Peaje")

            # 4. Perfiles Vehiculares
            w_pf = qt_widgets.QWidget()
            lay_pf = qt_widgets.QHBoxLayout(w_pf)
            izq_pf = qt_widgets.QVBoxLayout()
            self.txt_buscar_perfil = qt_widgets.QLineEdit()
            self.txt_buscar_perfil.setPlaceholderText("Filtrar perfil por ID, nombre o combustible...")
            self.txt_buscar_perfil.textChanged.connect(self._refrescar_tabla_perfiles)
            izq_pf.addWidget(self.txt_buscar_perfil)
            self.tabla_perfiles = qt_widgets.QTableWidget(0, 7)
            self.tabla_perfiles.setHorizontalHeaderLabels(
                ["ID", "Perfil", "Combustible", "km/L", "COP/km", "Cat. Sugerida", "Activo"]
            )
            self.tabla_perfiles.setSelectionBehavior(qt_widgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.tabla_perfiles.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_perfiles.itemClicked.connect(self._cargar_perfil_en_formulario)
            izq_pf.addWidget(self.tabla_perfiles, 1)
            lay_pf.addLayout(izq_pf, 6)

            grp_pf = qt_widgets.QGroupBox("Formulario Perfil Vehicular")
            frm_pf = qt_widgets.QFormLayout(grp_pf)
            self.pf_id = qt_widgets.QLineEdit()
            self.pf_nombre = qt_widgets.QLineEdit()
            self.pf_comb = qt_widgets.QComboBox()
            self.pf_rend = qt_widgets.QLineEdit()
            self.pf_cat = qt_widgets.QComboBox()
            self.pf_cat.addItem("LIVIANO_2E", "LIVIANO_2E")
            self.pf_cat.addItem("BUS_2E", "BUS_2E")
            self.pf_cat.addItem("SELECCION_OBLIGATORIA", "SELECCION_OBLIGATORIA")
            self.pf_fuente = qt_widgets.QLineEdit("ESTIMACION_TECNICA")
            self.pf_activo = qt_widgets.QComboBox()
            self.pf_activo.addItem("1 (Activo)", 1)
            self.pf_activo.addItem("0 (Inactivo)", 0)

            frm_pf.addRow("ID Perfil:", self.pf_id)
            frm_pf.addRow("Nombre:", self.pf_nombre)
            frm_pf.addRow("Combustible:", self.pf_comb)
            frm_pf.addRow("Rendimiento (km/L):", self.pf_rend)
            frm_pf.addRow("Categoria sugerida:", self.pf_cat)
            frm_pf.addRow("Fuente:", self.pf_fuente)
            frm_pf.addRow("Activo:", self.pf_activo)
            btns_pf = qt_widgets.QHBoxLayout()
            self.btn_pf_c = qt_widgets.QPushButton("Crear")
            self.btn_pf_c.setObjectName("BtnExito")
            self.btn_pf_c.clicked.connect(self._crud_crear_perfil)
            self.btn_pf_u = qt_widgets.QPushButton("Actualizar")
            self.btn_pf_u.setToolTip("Seleccione un perfil de la tabla para actualizar.")
            self.btn_pf_u.clicked.connect(self._crud_actualizar_perfil)
            self.btn_pf_t = qt_widgets.QPushButton("Act./Des.")
            self.btn_pf_t.setObjectName("BtnSecundario")
            self.btn_pf_t.setToolTip("Seleccione un perfil de la tabla para activar o desactivar.")
            self.btn_pf_t.clicked.connect(self._crud_toggle_perfil)
            self.btn_pf_d = qt_widgets.QPushButton("Eliminar")
            self.btn_pf_d.setObjectName("BtnPeligro")
            self.btn_pf_d.setToolTip("Seleccione un perfil de la tabla para eliminar.")
            self.btn_pf_d.clicked.connect(self._crud_eliminar_perfil)
            b_pfl = qt_widgets.QPushButton("Limpiar")
            b_pfl.setObjectName("BtnSecundario")
            b_pfl.clicked.connect(self._limpiar_form_perfil)
            for b in (self.btn_pf_c, self.btn_pf_u, self.btn_pf_t, self.btn_pf_d, b_pfl):
                btns_pf.addWidget(b)
            frm_pf.addRow(btns_pf)
            self._botones_sel_crud["perfiles_vehiculares"] = [self.btn_pf_u, self.btn_pf_t, self.btn_pf_d]
            self._actualizar_botones_crud("perfiles_vehiculares")
            self._conectar_dirty("perfiles_vehiculares", [self.pf_id, self.pf_nombre, self.pf_comb, self.pf_rend, self.pf_cat, self.pf_fuente, self.pf_activo])
            lay_pf.addWidget(grp_pf, 4)
            tabs.addTab(w_pf, "Perfiles Vehiculares")

            # 5. Combustibles (con conversor Galon US -> Litro)
            w_cb = qt_widgets.QWidget()
            lay_cb = qt_widgets.QHBoxLayout(w_cb)
            izq_cb = qt_widgets.QVBoxLayout()
            self.txt_buscar_combustible = qt_widgets.QLineEdit()
            self.txt_buscar_combustible.setPlaceholderText("Filtrar combustible por ID, nombre o fuente...")
            self.txt_buscar_combustible.textChanged.connect(self._refrescar_tabla_combustibles)
            izq_cb.addWidget(self.txt_buscar_combustible)
            self.tabla_combustibles = qt_widgets.QTableWidget(0, 6)
            self.tabla_combustibles.setHorizontalHeaderLabels(
                ["ID", "Combustible", "COP/Litro", "Unidad Origen", "Fecha", "Estado"]
            )
            self.tabla_combustibles.setSelectionBehavior(qt_widgets.QAbstractItemView.SelectionBehavior.SelectRows)
            self.tabla_combustibles.setEditTriggers(qt_widgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_combustibles.itemClicked.connect(self._cargar_combustible_en_formulario)
            izq_cb.addWidget(self.tabla_combustibles, 1)
            lay_cb.addLayout(izq_cb, 6)

            grp_cb = qt_widgets.QGroupBox("Formulario Combustible (Nucleo en COP/L)")
            frm_cb = qt_widgets.QFormLayout(grp_cb)
            self.cb_id = qt_widgets.QLineEdit()
            self.cb_nombre = qt_widgets.QLineEdit()
            self.cb_galon = qt_widgets.QLineEdit()
            btn_conv_gal = qt_widgets.QPushButton("Convertir COP/galon US -> COP/L")
            btn_conv_gal.setObjectName("BtnSecundario")
            btn_conv_gal.clicked.connect(self._convertir_galon_en_form)
            self.cb_litro = qt_widgets.QLineEdit()
            self.cb_unidad = qt_widgets.QComboBox()
            for uo in ENUM_UNIDAD_ORIGEN:
                self.cb_unidad.addItem(uo, uo)
            self.cb_fecha = qt_widgets.QLineEdit(datetime.datetime.now().strftime("%Y-%m-%d"))
            self.cb_fuente = qt_widgets.QLineEdit("CREG / MinMinas")
            self.cb_est = qt_widgets.QComboBox()
            for ed in ENUM_ESTADO_DATO:
                self.cb_est.addItem(ed, ed)

            frm_cb.addRow("ID Combustible:", self.cb_id)
            frm_cb.addRow("Nombre:", self.cb_nombre)
            frm_cb.addRow("Precio COP/galon US (opcional):", self.cb_galon)
            frm_cb.addRow("", btn_conv_gal)
            frm_cb.addRow("Precio COP/Litro (> 0):", self.cb_litro)
            frm_cb.addRow("Unidad origen:", self.cb_unidad)
            frm_cb.addRow("Fecha actualizacion:", self.cb_fecha)
            frm_cb.addRow("Fuente:", self.cb_fuente)
            frm_cb.addRow("Estado dato:", self.cb_est)
            btns_cb = qt_widgets.QHBoxLayout()
            self.btn_cb_c = qt_widgets.QPushButton("Crear")
            self.btn_cb_c.setObjectName("BtnExito")
            self.btn_cb_c.clicked.connect(self._crud_crear_combustible)
            self.btn_cb_u = qt_widgets.QPushButton("Actualizar")
            self.btn_cb_u.setToolTip("Seleccione un combustible de la tabla para actualizar.")
            self.btn_cb_u.clicked.connect(self._crud_actualizar_combustible)
            self.btn_cb_d = qt_widgets.QPushButton("Eliminar")
            self.btn_cb_d.setObjectName("BtnPeligro")
            self.btn_cb_d.setToolTip("Seleccione un combustible de la tabla para eliminar.")
            self.btn_cb_d.clicked.connect(self._crud_eliminar_combustible)
            b_cbl = qt_widgets.QPushButton("Limpiar")
            b_cbl.setObjectName("BtnSecundario")
            b_cbl.clicked.connect(self._limpiar_form_combustible)
            for b in (self.btn_cb_c, self.btn_cb_u, self.btn_cb_d, b_cbl):
                btns_cb.addWidget(b)
            frm_cb.addRow(btns_cb)
            self._botones_sel_crud["combustibles"] = [self.btn_cb_u, self.btn_cb_d]
            self._actualizar_botones_crud("combustibles")
            self._conectar_dirty("combustibles", [self.cb_id, self.cb_nombre, self.cb_litro, self.cb_unidad, self.cb_fecha, self.cb_fuente, self.cb_est])
            lay_cb.addWidget(grp_cb, 4)
            tabs.addTab(w_cb, "Combustibles")

            return tabs

        def _construir_ventana_configuracion(self):
            """Construye la ventana independiente (no maximizada, centrada) de Configuracion, Datos y Sync."""
            dlg = qt_widgets.QDialog(self)
            dlg.setWindowTitle("PERA — Configuracion, Datos y Servicio")
            dlg.resize(780, 620)
            lay = qt_widgets.QVBoxLayout(dlg)
            lay.setContentsMargins(14, 14, 14, 14)
            lay.setSpacing(10)

            # Apartado de Configuracion de la Aplicacion (siempre visible en ambos modos)
            self.panel_config_app = qt_widgets.QGroupBox(
                "Configuracion de la Aplicacion — Apariencia y Tema Visual"
            )
            lay_cfg = qt_widgets.QVBoxLayout(self.panel_config_app)
            lbl_cfg_desc = qt_widgets.QLabel(
                "Seleccione el modo visual de PERA. En 'Modo Sistema' (predeterminado), la interfaz "
                "se adapta automaticamente al tema claro u oscuro configurado en su sistema operativo."
            )
            lbl_cfg_desc.setWordWrap(True)
            lay_cfg.addWidget(lbl_cfg_desc)

            fila_temas = qt_widgets.QHBoxLayout()
            self.grupo_radios_tema = qt_widgets.QButtonGroup(self)
            self.rb_tema_sistema = qt_widgets.QRadioButton("Modo Sistema (Predeterminado)")
            self.rb_tema_claro = qt_widgets.QRadioButton("Modo Claro")
            self.rb_tema_oscuro = qt_widgets.QRadioButton("Modo Oscuro")
            self.grupo_radios_tema.addButton(self.rb_tema_sistema)
            self.grupo_radios_tema.addButton(self.rb_tema_claro)
            self.grupo_radios_tema.addButton(self.rb_tema_oscuro)
            self.rb_tema_sistema.toggled.connect(self._on_radio_tema_toggled)
            self.rb_tema_claro.toggled.connect(self._on_radio_tema_toggled)
            self.rb_tema_oscuro.toggled.connect(self._on_radio_tema_toggled)
            fila_temas.addWidget(self.rb_tema_sistema)
            fila_temas.addWidget(self.rb_tema_claro)
            fila_temas.addWidget(self.rb_tema_oscuro)
            fila_temas.addStretch(1)
            lay_cfg.addLayout(fila_temas)

            self.lbl_estado_tema = qt_widgets.QLabel("Modo configurado: SISTEMA")
            lay_cfg.addWidget(self.lbl_estado_tema)
            lay.addWidget(self.panel_config_app)

            # Panel exclusivo de MODO TEMPORAL (oculto en PERSISTENTE)
            self.panel_temporal_lote = qt_widgets.QGroupBox(
                "Guardar cambios de esta sesion"
            )
            lay_tl = qt_widgets.QVBoxLayout(self.panel_temporal_lote)
            self.lbl_info_temporal = qt_widgets.QLabel(
                "Iniciaste sin cargar datos guardados. Si hiciste cambios y deseas conservarlos, pulsa Guardar datos."
            )
            self.lbl_info_temporal.setWordWrap(True)
            self.btn_guardar_lote = qt_widgets.QPushButton("Guardar datos")
            self.btn_guardar_lote.setObjectName("BtnExito")
            self.btn_guardar_lote.clicked.connect(self._on_click_guardar_lote_temporal)
            self.txt_resumen_lote = qt_widgets.QTextEdit()
            self.txt_resumen_lote.setReadOnly(True)
            self.txt_resumen_lote.setMaximumHeight(160)
            lay_tl.addWidget(self.lbl_info_temporal)
            lay_tl.addWidget(self.btn_guardar_lote)
            lay_tl.addWidget(self.txt_resumen_lote)
            lay.addWidget(self.panel_temporal_lote)

            # Panel de estado del servicio y cola FIFO (para PERSISTENTE)
            self.panel_servicio_api = qt_widgets.QGroupBox(
                "Estado de conexion y actualizaciones"
            )
            lay_sa = qt_widgets.QVBoxLayout(self.panel_servicio_api)
            fila_sa = qt_widgets.QHBoxLayout()
            self.lbl_estado_servicio_det = qt_widgets.QLabel("Consultando...")
            self.lbl_estado_servicio_det.setWordWrap(True)
            btn_ref_srv = qt_widgets.QPushButton("Comprobar estado")
            btn_ref_srv.clicked.connect(self.refrescar_estado_servicio)
            fila_sa.addWidget(self.lbl_estado_servicio_det, 1)
            fila_sa.addWidget(btn_ref_srv)
            lay_sa.addLayout(fila_sa)
            self.txt_log_sync = qt_widgets.QTextEdit()
            self.txt_log_sync.setReadOnly(True)
            self.txt_log_sync.setMaximumHeight(140)
            lay_sa.addWidget(self.txt_log_sync)
            lay.addWidget(self.panel_servicio_api)

            # Panel de exportacion CSV
            grp_exp = qt_widgets.QGroupBox("Exportar tablas a archivo (Excel / CSV)")
            lay_exp = qt_widgets.QHBoxLayout(grp_exp)
            self.combo_exportar_entidad = qt_widgets.QComboBox()
            nombres_tablas_ui = {
                "ciudades": "Ciudades e intersecciones",
                "tramos_viales": "Tramos y carreteras",
                "peajes": "Estaciones de peaje",
                "tarifas_peaje": "Tarifas de peaje",
                "tramo_peajes": "Peajes por tramo",
                "combustibles": "Combustibles",
                "perfiles_vehiculares": "Tipos de vehiculos",
                "historial_consultas": "Historial de viajes",
                "geometrias_tramos": "Trazados del mapa",
            }
            for ent in LISTA_BLANCA_ENTIDADES_LECTURA:
                self.combo_exportar_entidad.addItem(nombres_tablas_ui.get(ent, ent), ent)
            btn_exp_ent = qt_widgets.QPushButton("Exportar tabla")
            btn_exp_ent.clicked.connect(self._on_click_exportar_entidad)
            lay_exp.addWidget(qt_widgets.QLabel("Tabla:"))
            lay_exp.addWidget(self.combo_exportar_entidad, 1)
            lay_exp.addWidget(btn_exp_ent)
            lay.addWidget(grp_exp)

            lay.addStretch(1)
            fila_cerrar = qt_widgets.QHBoxLayout()
            fila_cerrar.addStretch(1)
            btn_cerrar_cfg = qt_widgets.QPushButton("Cerrar")
            btn_cerrar_cfg.setObjectName("BtnSecundario")
            btn_cerrar_cfg.clicked.connect(dlg.close)
            fila_cerrar.addWidget(btn_cerrar_cfg)
            lay.addLayout(fila_cerrar)
            return dlg

        def aplicar_sesion_precargada(self, msg):
            """Aplica en la UI los datos ya cargados en paralelo durante el splash (sin tocar web_view)."""
            self._ultima_comp = None
            self._dashboard_sucio = True
            self._combos_crud_sucios = True
            for ent_k in self._tabla_sucia.keys():
                self._tabla_sucia[ent_k] = True
            self._configurar_visibilidad_modo()
            self.refrescar_toda_la_ui(False)
            if self.ctrl.modo_actual == "PERSISTENTE":
                self.timer_sync.start()
                self._registrar_evento_sync("Sesion iniciada con tus datos guardados.")
            else:
                self.timer_sync.stop()
                self.lbl_info_temporal.setText(
                    "Sesion iniciada sin datos guardados ni historial previo. "
                    "Al pulsar 'Guardar datos', tus cambios se guardaran de forma segura "
                    "y podras seguir trabajando con normalidad."
                )
            self._ultimo_aviso_ui = str(msg)

        def cargar_mapa_html_pregenerado(self):
            """Carga de inmediato el HTML del mapa ya generado en paralelo (o lo genera si falta)."""
            if self.ruta_html_mapa.exists():
                self._web_load_ok = False
                self.web_view.load(qt_core.QUrl.fromLocalFile(str(self.ruta_html_mapa.resolve())))
                self.stack_mapa.setCurrentIndex(0)
                self.lbl_info_mapa.setText(
                    "Mapa interactivo de Colombia | OpenStreetMap"
                )
            else:
                self._refrescar_solo_mapa()

        def iniciar_sesion_y_cargar(self, modo_elegido):
            """Conecta en PERSISTENTE o carga semilla en TEMPORAL con barra dinamica y carga diferida."""
            ok = False
            msg = ""
            if self._operaciones_sincronas:
                if modo_elegido == "PERSISTENTE":
                    ok, msg = self.ctrl.iniciar_modo_persistente()
                else:
                    ok, msg = self.ctrl.iniciar_modo_temporal()
            else:
                self._mostrar_carga("Cargando sesion " + str(modo_elegido) + " y red vial de Colombia...")
                estado_ini = {"fin": False, "ok": False, "msg": ""}

                def _worker_ini():
                    try:
                        if modo_elegido == "PERSISTENTE":
                            ok_w, msg_w = self.ctrl.iniciar_modo_persistente()
                        else:
                            ok_w, msg_w = self.ctrl.iniciar_modo_temporal()
                        estado_ini["ok"] = bool(ok_w)
                        estado_ini["msg"] = str(msg_w)
                    except Exception as exc:
                        estado_ini["ok"] = False
                        estado_ini["msg"] = str(exc)
                    estado_ini["fin"] = True

                hilo_ini = threading.Thread(target=_worker_ini, daemon=True)
                hilo_ini.start()
                app_i = qt_widgets.QApplication.instance()
                while not estado_ini["fin"]:
                    if app_i is not None:
                        app_i.processEvents()
                    time.sleep(0.015)
                self._ocultar_carga()
                ok = estado_ini["ok"]
                msg = estado_ini["msg"]

            if ok:
                self._ultima_comp = None
                self._dashboard_sucio = True
                self._combos_crud_sucios = True
                for ent_k in self._tabla_sucia.keys():
                    self._tabla_sucia[ent_k] = True
                self._configurar_visibilidad_modo()
                self.refrescar_toda_la_ui(False)
                if self._operaciones_sincronas:
                    self._refrescar_solo_mapa()
                else:
                    self.lbl_info_mapa.setText("Cargando mapa interactivo de Colombia...")
                    qt_core.QTimer.singleShot(30, self._refrescar_solo_mapa)
                if self.ctrl.modo_actual == "PERSISTENTE":
                    self.timer_sync.start()
                    self._registrar_evento_sync("Sesion iniciada con tus datos guardados.")
                else:
                    self.timer_sync.stop()
                    self.lbl_info_temporal.setText(
                        "Sesion iniciada sin datos guardados ni historial previo. "
                        "Al pulsar 'Guardar datos', tus cambios se guardaran de forma segura "
                        "y podras seguir trabajando con normalidad."
                    )
                self._ultimo_aviso_ui = str(msg)
            return (ok, msg)

        def _configurar_visibilidad_modo(self):
            """Muestra 'Guardar datos' SOLO en TEMPORAL y oculta en PERSISTENTE."""
            es_temporal = self.ctrl.modo_actual == "TEMPORAL"
            self.panel_temporal_lote.setVisible(es_temporal)
            self.btn_guardar_lote.setVisible(es_temporal)
            if hasattr(self, "btn_guardar_lote_hdr") and self.btn_guardar_lote_hdr is not None:
                self.btn_guardar_lote_hdr.setVisible(es_temporal)
            if hasattr(self, "chk_registrar_hist") and self.chk_registrar_hist is not None:
                self.chk_registrar_hist.setChecked(not es_temporal)
            self._aplicar_estado_controles_escritura_crud()
            self.panel_servicio_api.setVisible(not es_temporal)
            if es_temporal:
                self.lbl_badge_modo.setText("Modo: Cargar sin datos")
                self.lbl_badge_modo.setStyleSheet(
                    "background-color: #EF6C00; color: #FFFFFF; padding: 5px 10px; border-radius: 4px; font-weight: bold;"
                )
                self.lbl_badge_sync.setText("Sin polling (rev_base=" + str(self.ctrl.revision_base_temporal) + ")")
            else:
                self.lbl_badge_modo.setText("Modo: Cargar con datos")
                self.lbl_badge_modo.setStyleSheet(
                    "background-color: #1565C0; color: #FFFFFF; padding: 5px 10px; border-radius: 4px; font-weight: bold;"
                )
                self.lbl_badge_sync.setText("Sync rev. " + str(self.ctrl.ultima_revision_sincronizada))

        def _registrar_evento_sync(self, texto):
            """Agrega una linea con hora al registro de eventos de sincronizacion."""
            linea = "[" + datetime.datetime.now().strftime("%H:%M:%S") + "] " + str(texto)
            self.txt_log_sync.append(linea)

        def _actualizar_cabecera_conteos(self):
            """Actualiza subtitulo superior con conteos de la sesion activa."""
            res = self.ctrl.obtener_resumen_red()
            self.lbl_hdr_sub.setText(
                str(res["ciudades"])
                + " ciudades · "
                + str(res["tramos_viales"])
                + " tramos · "
                + str(res["peajes"])
                + " peajes · "
                + str(res["historial_consultas"])
                + " consultas"
            )
            if self.ctrl.modo_actual == "PERSISTENTE":
                self.lbl_badge_sync.setText("Sync rev. " + str(self.ctrl.ultima_revision_sincronizada))

        def _on_cambio_tab_principal(self, idx_tab):
            """Carga diferida por pestana pesada con barra de progreso dinamica la primera vez."""
            if idx_tab == 1:
                if not self._dashboard_inicializado:
                    self._cargar_tab_con_barra(
                        1,
                        "Cargando Dashboard Estadistico (primera vez)...",
                        self._cargar_tab_dashboard_lazy,
                    )
                elif self._dashboard_sucio:
                    self._cargar_tab_con_barra(
                        1,
                        "Actualizando Dashboard Estadistico...",
                        self.refrescar_dashboard,
                    )
            elif idx_tab == 2:
                es_primera_red = not self._tab_cargada.get(2, False)
                hay_sucio_red = self._tabla_sucia.get("ciudades", True) or self._tabla_sucia.get("tramos_viales", True) or self._combos_crud_sucios
                if es_primera_red or hay_sucio_red:
                    self._cargar_tab_crud_red_lazy()
                    self._tab_cargada[2] = True
            elif idx_tab == 3:
                es_primera_cos = not self._tab_cargada.get(3, False)
                hay_sucio_cos = (
                    self._combos_crud_sucios
                    or self._tabla_sucia.get("peajes", True)
                    or self._tabla_sucia.get("tarifas_peaje", True)
                    or self._tabla_sucia.get("tramo_peajes", True)
                    or self._tabla_sucia.get("perfiles_vehiculares", True)
                    or self._tabla_sucia.get("combustibles", True)
                )
                if es_primera_cos or hay_sucio_cos:
                    self._cargar_tab_crud_costos_lazy()
                    self._tab_cargada[3] = True
            # Nota: Configuracion, Datos y Sync ahora se abre desde el boton superior en ventana centrada

        def _cargar_tab_con_barra(self, idx_tab, mensaje, fn_carga):
            """Muestra la barra dinamica y ejecuta la carga diferida de la pestana."""
            if self._operaciones_sincronas:
                fn_carga()
                self._tab_cargada[idx_tab] = True
            else:
                self._mostrar_carga(mensaje)

                def _paso():
                    try:
                        fn_carga()
                        self._tab_cargada[idx_tab] = True
                    finally:
                        self._ocultar_carga()

                qt_core.QTimer.singleShot(25, _paso)

        def _cargar_tab_dashboard_lazy(self):
            """Inicializa y dibuja los 6 graficos Matplotlib del Dashboard."""
            self._asegurar_canvas_dashboard()
            self.refrescar_dashboard()

        def _cargar_tab_crud_red_lazy(self):
            """Puebla tablas y combos de Pestana 3 (Ciudades y Tramos Viales)."""
            prev = self._actualizando_ui
            self._actualizando_ui = True
            try:
                if self._combos_crud_sucios:
                    self._poblar_combos_crud()
                self._refrescar_tabla_ciudades()
                self._refrescar_tabla_tramos()
                self._tabla_sucia["ciudades"] = False
                self._tabla_sucia["tramos_viales"] = False
            finally:
                self._actualizando_ui = prev

        def _cargar_tab_crud_costos_lazy(self):
            """Puebla tablas y combos de Pestana 4 (Peajes, Tarifas, Tramo-Peaje, Perfiles, Combustibles)."""
            prev = self._actualizando_ui
            self._actualizando_ui = True
            try:
                if self._combos_crud_sucios:
                    self._poblar_combos_crud()
                self._refrescar_tabla_peajes()
                self._refrescar_tabla_tarifas()
                self._refrescar_tabla_tramo_peajes()
                self._refrescar_tabla_perfiles()
                self._refrescar_tabla_combustibles()
                self._tabla_sucia["peajes"] = False
                self._tabla_sucia["tarifas_peaje"] = False
                self._tabla_sucia["tramo_peajes"] = False
                self._tabla_sucia["perfiles_vehiculares"] = False
                self._tabla_sucia["combustibles"] = False
            finally:
                self._actualizando_ui = prev

        def refrescar_toda_la_ui(self, recalcular_ruta=False):
            """Refresca UI aplicando carga diferida a pestanas pesadas no visibles."""
            self._actualizando_ui = True
            try:
                self._poblar_combos_explorador()
                self._actualizar_cabecera_conteos()
                self._dashboard_sucio = True
                self._combos_crud_sucios = True
                for ent_k in self._tabla_sucia.keys():
                    self._tabla_sucia[ent_k] = True

                tab_act = self.tabs_principales.currentIndex()
                if self._operaciones_sincronas:
                    self._poblar_combos_crud()
                    self._refrescar_tabla_ciudades()
                    self._refrescar_tabla_tramos()
                    self._refrescar_tabla_peajes()
                    self._refrescar_tabla_tarifas()
                    self._refrescar_tabla_tramo_peajes()
                    self._refrescar_tabla_perfiles()
                    self._refrescar_tabla_combustibles()
                    for ent_k in self._tabla_sucia.keys():
                        self._tabla_sucia[ent_k] = False
                    if self._dashboard_inicializado:
                        self.refrescar_dashboard()
                    if self.ctrl.modo_actual == "PERSISTENTE":
                        self.refrescar_estado_servicio()
                else:
                    if tab_act == 2 or self._tab_cargada.get(2, False):
                        if tab_act == 2:
                            self._cargar_tab_crud_red_lazy()
                    if tab_act == 3 or self._tab_cargada.get(3, False):
                        if tab_act == 3:
                            self._cargar_tab_crud_costos_lazy()
                    if tab_act == 1 and self._dashboard_inicializado:
                        self.refrescar_dashboard()
                    if self.dlg_configuracion.isVisible() and self.ctrl.modo_actual == "PERSISTENTE":
                        self.refrescar_estado_servicio()
            finally:
                self._actualizando_ui = False

            if recalcular_ruta:
                self.ejecutar_calculo_ruta(guardar_historial=False)

        def _poblar_combos_explorador(self):
            """Puebla unicamente los selectores necesarios para el Explorador sobre una instantanea consistente."""
            grafo = self.ctrl.obtener_snapshot_grafo()
            depto_ruta_prev = self.combo_filtro_depto_ruta.currentData()
            depto_dash_prev = self.combo_dash_depto.currentData()
            orig_prev = self._resolver_id_ciudad_combo(self.combo_origen)
            dest_prev = self._resolver_id_ciudad_combo(self.combo_destino)
            perf_prev = self.combo_perfil_ruta.currentData()

            deptos = set()
            for ciu in grafo.ciudades.values():
                if int(ciu.get("activo", 1)) == 1:
                    d_txt = str(ciu.get("departamento", "")).strip()
                    if d_txt != "":
                        deptos.add(d_txt)
            deptos_ord = sorted(deptos)

            self.combo_filtro_depto_ruta.blockSignals(True)
            self.combo_filtro_depto_ruta.clear()
            self.combo_filtro_depto_ruta.addItem("Todos los departamentos", "TODOS")
            for dp in deptos_ord:
                self.combo_filtro_depto_ruta.addItem(dp, dp)
            if depto_ruta_prev is not None:
                idx_dr = self.combo_filtro_depto_ruta.findData(depto_ruta_prev)
                if idx_dr >= 0:
                    self.combo_filtro_depto_ruta.setCurrentIndex(idx_dr)
            self.combo_filtro_depto_ruta.blockSignals(False)

            self.combo_dash_depto.blockSignals(True)
            self.combo_dash_depto.clear()
            self.combo_dash_depto.addItem("TODOS", "TODOS")
            for dp in deptos_ord:
                self.combo_dash_depto.addItem(dp, dp)
            if depto_dash_prev is not None:
                idx_dd = self.combo_dash_depto.findData(depto_dash_prev)
                if idx_dd >= 0:
                    self.combo_dash_depto.setCurrentIndex(idx_dd)
            self.combo_dash_depto.blockSignals(False)

            self._filtrar_combos_origen_destino(grafo_snap=grafo)
            if orig_prev is not None and self.combo_origen.findData(orig_prev) >= 0:
                self.combo_origen.setCurrentIndex(self.combo_origen.findData(orig_prev))
            else:
                self.combo_origen.setCurrentIndex(-1)
                self.combo_origen.setEditText("")
            if dest_prev is not None and self.combo_destino.findData(dest_prev) >= 0:
                self.combo_destino.setCurrentIndex(self.combo_destino.findData(dest_prev))
            else:
                self.combo_destino.setCurrentIndex(-1)
                self.combo_destino.setEditText("")

            self.combo_perfil_ruta.blockSignals(True)
            self.combo_perfil_ruta.clear()
            for pid in sorted(grafo.perfiles.keys()):
                pf = grafo.perfiles[pid]
                if int(pf.get("activo", 1)) == 1:
                    etq_pf = str(pid) + " - " + str(pf["nombre"]) + " (" + str(pf["rendimiento_km_l"]) + " km/L)"
                    self.combo_perfil_ruta.addItem(etq_pf, pid)
            if perf_prev is not None and self.combo_perfil_ruta.findData(perf_prev) >= 0:
                self.combo_perfil_ruta.setCurrentIndex(self.combo_perfil_ruta.findData(perf_prev))
            self.combo_perfil_ruta.blockSignals(False)
            self._actualizar_clase_desde_perfil(grafo_snap=grafo)

        def _poblar_combos_crud(self):
            """Puebla los combos internos de los formularios CRUD sobre una instantanea consistente."""
            grafo = self.ctrl.obtener_snapshot_grafo()
            t_orig_prev = self.t_orig.currentData()
            t_dest_prev = self.t_dest.currentData()
            self.t_orig.clear()
            self.t_dest.clear()
            for cid in sorted(grafo.ciudades.keys()):
                c_obj = grafo.ciudades[cid]
                etq = str(cid) + " - " + str(c_obj["nombre"])
                self.t_orig.addItem(etq, cid)
                self.t_dest.addItem(etq, cid)
            if t_orig_prev is not None and self.t_orig.findData(t_orig_prev) >= 0:
                self.t_orig.setCurrentIndex(self.t_orig.findData(t_orig_prev))
            if t_dest_prev is not None and self.t_dest.findData(t_dest_prev) >= 0:
                self.t_dest.setCurrentIndex(self.t_dest.findData(t_dest_prev))

            self.tf_peaje.clear()
            self.tp_peaje.clear()
            for pid in sorted(grafo.peajes.keys()):
                pj = grafo.peajes[pid]
                etq_p = str(pid) + " - " + str(pj["nombre"]) + " (" + str(pj["sentido_cobro"]) + ")"
                self.tf_peaje.addItem(etq_p, pid)
                self.tp_peaje.addItem(etq_p, pid)

            self.tp_tramo.clear()
            for tid in sorted(grafo.tramos.keys()):
                tr = grafo.tramos[tid]
                etq_t = str(tid) + ": " + str(tr["id_origen"]) + " -> " + str(tr["id_destino"]) + " (" + str(tr["nombre_corredor"])[:36] + ")"
                self.tp_tramo.addItem(etq_t, tid)

            self.pf_comb.clear()
            for cid in sorted(grafo.combustibles.keys()):
                cb = grafo.combustibles[cid]
                self.pf_comb.addItem(str(cid) + " - " + str(cb["nombre"]), cid)
            self._combos_crud_sucios = False

        def _poblar_combos_globales(self):
            """Puebla todos los combos del Explorador y los formularios CRUD."""
            self._poblar_combos_explorador()
            self._poblar_combos_crud()

        def _filtrar_combos_origen_destino(self, *_args, grafo_snap=None):
            """Filtra ciudades activas en selectores Origen/Destino sobre una instantanea consistente."""
            grafo = grafo_snap
            if grafo is None:
                grafo = self.ctrl.obtener_snapshot_grafo()
            dep_sel = self.combo_filtro_depto_ruta.currentData()
            dep_norm = normalizar_texto_clave(dep_sel)
            sin_filtro = (dep_norm == "") or (dep_norm == "todos")

            orig_prev = self._resolver_id_ciudad_combo(self.combo_origen)
            dest_prev = self._resolver_id_ciudad_combo(self.combo_destino)
            self.combo_origen.blockSignals(True)
            self.combo_destino.blockSignals(True)
            self.combo_origen.clear()
            self.combo_destino.clear()
            for cid in sorted(grafo.ciudades.keys()):
                ciu = grafo.ciudades[cid]
                if int(ciu.get("activo", 1)) == 1:
                    etq = str(cid) + " - " + str(ciu["nombre"]) + " (" + str(ciu["departamento"]) + ")"
                    if sin_filtro or (dep_norm in normalizar_texto_clave(ciu.get("departamento", ""))):
                        self.combo_origen.addItem(etq, cid)
                    self.combo_destino.addItem(etq, cid)
            if orig_prev is not None and self.combo_origen.findData(orig_prev) >= 0:
                self.combo_origen.setCurrentIndex(self.combo_origen.findData(orig_prev))
            else:
                self.combo_origen.setCurrentIndex(-1)
                self.combo_origen.setEditText("")
            if dest_prev is not None and self.combo_destino.findData(dest_prev) >= 0:
                self.combo_destino.setCurrentIndex(self.combo_destino.findData(dest_prev))
            else:
                self.combo_destino.setCurrentIndex(-1)
                self.combo_destino.setEditText("")
            self.combo_origen.blockSignals(False)
            self.combo_destino.blockSignals(False)

        def _intercambiar_origen_destino(self):
            """Intercambia ciudad origen y destino validando que ambos sean validos."""
            id_o = self._resolver_id_ciudad_combo(self.combo_origen)
            id_d = self._resolver_id_ciudad_combo(self.combo_destino)
            if id_o is None or id_d is None:
                self._mostrar_alerta(
                    "aviso",
                    "Intercambiar Origen y Destino",
                    "Seleccione o escriba tanto la ciudad de origen como la de destino antes de intercambiarlas.",
                )
            else:
                idx_o = self.combo_origen.findData(id_d)
                idx_d = self.combo_destino.findData(id_o)
                if idx_o >= 0 and idx_d >= 0:
                    self.combo_origen.setCurrentIndex(idx_o)
                    self.combo_destino.setCurrentIndex(idx_d)
                    self._invalidar_consulta_regreso()
                else:
                    self._mostrar_alerta(
                        "aviso",
                        "Filtro de Departamento Activo",
                        "La ciudad de destino no pertenece al departamento filtrado en Origen. Cambie el filtro a TODOS para intercambiar.",
                    )

        def _actualizar_clase_desde_perfil(self, *_args, grafo_snap=None):
            """Ajusta el selector de clase fisica segun categoria_peaje_sugerida del perfil."""
            grafo = grafo_snap
            if grafo is None:
                grafo = self.ctrl.obtener_snapshot_grafo()
            id_pf = self.combo_perfil_ruta.currentData()
            if id_pf is not None and int(id_pf) in grafo.perfiles:
                pf = grafo.perfiles[int(id_pf)]
                cat_sug = str(pf.get("categoria_peaje_sugerida", ""))
                self.combo_clase_peaje.clear()
                if requiere_seleccion_obligatoria(pf):
                    for cl in CLASES_FISICAS_CARGA:
                        self.combo_clase_peaje.addItem(cl + " (Carga)", cl)
                else:
                    for cl in CLASES_FISICAS_VALIDAS:
                        self.combo_clase_peaje.addItem(cl, cl)
                    idx_s = self.combo_clase_peaje.findData(cat_sug)
                    if idx_s >= 0:
                        self.combo_clase_peaje.setCurrentIndex(idx_s)

        def _invalidar_consulta_regreso(self):
            """Deshabilita el boton de regreso y limpia caches cuando cambia cualquier campo del formulario."""
            self._ultima_comp_ida = None
            self._ultima_comp_regreso = None
            self._id_origen_ida = None
            self._id_destino_ida = None
            self._viendo_regreso = False
            self._cache_img_mapa_ida = None
            self._cache_img_mapa_regreso = None
            self._token_captura_mapa = self._token_captura_mapa + 1
            if hasattr(self, "btn_ruta_regreso"):
                self.btn_ruta_regreso.setEnabled(False)
                self.btn_ruta_regreso.setText("Calcular ruta de regreso")
            if hasattr(self, "lbl_sentido_activo"):
                self.lbl_sentido_activo.setText("")
                self.lbl_sentido_activo.hide()

        def _on_cambio_formulario_ruta(self, *_args):
            """Al mas minimo cambio en el formulario, trata la consulta como nueva ruta Origen -> Destino."""
            if not self._actualizando_ui:
                self._invalidar_consulta_regreso()

        def _on_cambio_capas_mapa(self, *_args):
            """Al cambiar la casilla de 3 rutas manualmente, invalida la captura en cache del sentido actual."""
            if self._viendo_regreso:
                self._cache_img_mapa_regreso = None
            else:
                self._cache_img_mapa_ida = None
            self._refrescar_solo_mapa()

        def resetear_consulta_viaje(self):
            """Restablece campos, combos, tablas comparativas, KPIs y mapa al estado inicial."""
            prev_act = self._actualizando_ui
            self._actualizando_ui = True
            self._ultima_comp = None
            self._criterio_enfocado = "COSTO"
            self._ultimo_criterio_solicitado = "TODOS"
            self._ultimo_id_perfil = None
            self._ultima_clase_peaje = ""
            self._invalidar_consulta_regreso()

            # 1. Restablecer campos de origen, destino y filtro de departamento
            self.combo_origen.blockSignals(True)
            self.combo_destino.blockSignals(True)
            self.combo_origen.setCurrentIndex(-1)
            self.combo_origen.setEditText("")
            self.combo_destino.setCurrentIndex(-1)
            self.combo_destino.setEditText("")
            self.combo_origen.blockSignals(False)
            self.combo_destino.blockSignals(False)

            if self.combo_filtro_depto_ruta.count() > 0:
                self.combo_filtro_depto_ruta.blockSignals(True)
                self.combo_filtro_depto_ruta.setCurrentIndex(0)
                self.combo_filtro_depto_ruta.blockSignals(False)
            self._filtrar_combos_origen_destino()

            # 2. Restablecer perfil vehicular, clase de peaje, criterio y casillas
            if self.combo_perfil_ruta.count() > 0:
                self.combo_perfil_ruta.blockSignals(True)
                self.combo_perfil_ruta.setCurrentIndex(0)
                self.combo_perfil_ruta.blockSignals(False)
                self._actualizar_clase_desde_perfil()
            elif self.combo_clase_peaje.count() > 0:
                self.combo_clase_peaje.setCurrentIndex(0)

            if self.combo_criterio_ruta.count() > 0:
                self.combo_criterio_ruta.setCurrentIndex(0)

            self.chk_modo_estricto.setChecked(
                bool(self._cfg_inicial.get("modo_estricto_rutas", True))
            )
            self.chk_registrar_hist.setChecked(self.ctrl.modo_actual != "TEMPORAL")
            self.chk_todas_capas_mapa.blockSignals(True)
            self.chk_todas_capas_mapa.setChecked(False)
            self.chk_todas_capas_mapa.blockSignals(False)

            # 3. Limpiar tarjetas KPI y estilos de estado
            self.lbl_kpi_dist.setText("-- km")
            self.lbl_kpi_tiem.setText("-- min")
            self.lbl_kpi_comb.setText("-- COP")
            self.lbl_kpi_peaj.setText("-- COP")
            self.lbl_kpi_tot.setText("-- COP")
            self.lbl_kpi_est_ruta.setText("--")
            self.lbl_kpi_est_ruta.setStyleSheet("")

            # 4. Limpiar tabla comparativa, tramos y peajes
            self.tabla_comp_3.clearContents()
            self.tabla_comp_3.setRowCount(3)
            self.tabla_comp_3.clearSelection()
            self.tabla_detalle_tramos.setRowCount(0)
            self.tabla_detalle_peajes.setRowCount(0)
            self.tabs_detalle_ruta.setCurrentIndex(0)

            self._actualizando_ui = prev_act

            # 5. Restaurar mapa original de Colombia (sin rutas ni marcadores de viaje)
            self._refrescar_solo_mapa()
            if not self._modo_mapa_offline:
                self.lbl_info_mapa.setText("Listo para trazar rutas en el mapa de Colombia")
            self._mostrar_toast("Consulta restablecida.")
            self.combo_origen.setFocus()

        def _on_click_calcular_ruta(self):
            """Calcula comparativa, registra consulta si aplica y refresca mapa."""
            guardar_h = self.chk_registrar_hist.isChecked()
            self.ejecutar_calculo_ruta(guardar_historial=guardar_h, mostrar_avisos=True)

        def ejecutar_calculo_ruta(self, guardar_historial=False, mostrar_avisos=False):
            """Ejecuta comparacion Gd/Gt/Gc via ControladorPERA con validacion completa."""
            txt_o = self.combo_origen.currentText().strip()
            txt_d = self.combo_destino.currentText().strip()
            id_o = self._resolver_id_ciudad_combo(self.combo_origen)
            id_d = self._resolver_id_ciudad_combo(self.combo_destino)
            id_pf = self.combo_perfil_ruta.currentData()
            clase_f = self.combo_clase_peaje.currentData()
            crit_sel = self.combo_criterio_ruta.currentData()
            estricto = self.chk_modo_estricto.isChecked()

            errores = []
            if txt_o == "":
                errores.append("• Debe seleccionar o escribir una ciudad de Origen.")
            elif id_o is None:
                errores.append("• La ciudad de Origen escrita ('" + txt_o + "') no coincide con ninguna localidad activa.")
            if txt_d == "":
                errores.append("• Debe seleccionar o escribir una ciudad de Destino.")
            elif id_d is None:
                errores.append("• La ciudad de Destino escrita ('" + txt_d + "') no coincide con ninguna localidad activa.")
            if id_o is not None and id_d is not None and int(id_o) == int(id_d):
                errores.append("• La ciudad de Origen y la de Destino no pueden ser la misma.")
            if id_pf is None:
                errores.append("• Debe seleccionar un Perfil Vehicular valido.")
            if clase_f is None:
                errores.append("• Debe seleccionar una Clase de Peaje valida.")

            if len(errores) > 0:
                msg_err = "No se puede calcular la ruta. Corrija lo siguiente:\n" + "\n".join(errores)
                if mostrar_avisos:
                    self._mostrar_alerta("aviso", "Validacion de Calculo de Viaje", msg_err)
                else:
                    self._mostrar_toast(errores[0])
            else:
                comp = self.ctrl.comparar_tres_criterios(id_o, id_d, id_pf, clase_f, estricto)
                self._ultima_comp = comp

                self._ultimo_criterio_solicitado = str(crit_sel).upper()
                self._ultimo_id_perfil = int(id_pf)
                self._ultima_clase_peaje = str(clase_f)
                self._ultimo_estricto_ida = bool(estricto)

                if crit_sel in ("DISTANCIA", "TIEMPO", "COSTO"):
                    self._criterio_enfocado = str(crit_sel)
                    mostrar_tres_auto = False
                else:
                    self._criterio_enfocado = "COSTO"
                    mostrar_tres_auto = True

                self._viendo_regreso = False
                self._ultima_comp_regreso = None
                self._cache_img_mapa_ida = None
                self._cache_img_mapa_regreso = None
                self._criterio_solicitado_ida = self._ultimo_criterio_solicitado
                self._criterio_enfocado_ida = self._criterio_enfocado

                self.chk_todas_capas_mapa.blockSignals(True)
                self.chk_todas_capas_mapa.setChecked(mostrar_tres_auto)
                self.chk_todas_capas_mapa.blockSignals(False)

                self._poblar_tabla_comparativa_3(comp)
                res_act = comp.get(self._criterio_enfocado)
                self._mostrar_detalle_ruta_activa(res_act)

                if res_act is not None and res_act.get("valido"):
                    self._ultima_comp_ida = comp
                    self._id_origen_ida = int(id_o)
                    self._id_destino_ida = int(id_d)
                    self.btn_ruta_regreso.setEnabled(True)
                    self.btn_ruta_regreso.setText("Calcular ruta de regreso")
                    self.lbl_sentido_activo.setText("")
                    self.lbl_sentido_activo.hide()
                else:
                    self._invalidar_consulta_regreso()

                self._refrescar_solo_mapa()

                if res_act is None or (not res_act.get("valido")):
                    motivo = "No existe una ruta terrestre conectada entre las localidades seleccionadas."
                    if res_act is not None and str(res_act.get("mensaje", "")).strip() != "":
                        motivo = str(res_act.get("mensaje"))
                    if mostrar_avisos:
                        self._mostrar_alerta("aviso", "Ruta No Disponible", motivo)
                    else:
                        self._mostrar_toast(motivo)
                elif guardar_historial and self._guardado_lote_en_curso and self.ctrl.modo_actual == "TEMPORAL":
                    self._mostrar_toast("Ruta de ida calculada (registro en historial pausado mientras finaliza Guardar datos).")
                elif guardar_historial:
                    self._registrar_viaje_en_historial_ui(res_act, id_pf, clase_f, mostrar_avisos, es_regreso=False)
                else:
                    self._mostrar_toast("Ruta de ida calculada correctamente.")

        def _registrar_viaje_en_historial_ui(self, res_act, id_pf, clase_f, mostrar_avisos=True, es_regreso=False):
            """Registra en historial una ruta de ida o regreso y muestra el toast de confirmacion."""
            res_copia = dict(res_act)
            etq_sentido = "Ruta de ida"
            if es_regreso:
                etq_sentido = "Ruta de regreso"

            def _finalizar_registro_hist(reg_h):
                self._registro_hist_en_curso = False
                if reg_h.get("escritura_confirmada") or reg_h.get("exito"):
                    self._actualizar_cabecera_conteos()
                    self._dashboard_sucio = True
                    if self._dashboard_inicializado and self.tabs_principales.currentIndex() == 1:
                        self.refrescar_dashboard()
                    if reg_h.get("sincronizacion_pendiente"):
                        self.lbl_badge_sync.setText("Sincronizacion pendiente")
                        self.lbl_badge_sync.setStyleSheet(
                            "background-color: #B45309; color: #FFFFFF; padding: 5px 10px; border-radius: 4px;"
                        )
                        self._registrar_evento_sync("Consulta guardada en el historial; actualizacion visual en curso.")
                        self._mostrar_toast(etq_sentido + " calculada y guardada en tu historial.")
                    else:
                        self._mostrar_toast(etq_sentido + " calculada y guardada en tu historial de viajes.")
                else:
                    self._mostrar_toast(etq_sentido + " calculada correctamente.")
                    if mostrar_avisos:
                        self._mostrar_alerta(
                            "aviso",
                            "Registro en Historial",
                            "La ruta se calculo correctamente, pero no se pudo guardar en historial: "
                            + str(reg_h["resultado"]),
                        )

            def _error_registro_hist(err_s):
                self._registro_hist_en_curso = False
                self._mostrar_toast(etq_sentido + " calculada correctamente.")
                if mostrar_avisos:
                    self._mostrar_alerta(
                        "aviso",
                        "Registro en Historial",
                        "La ruta se calculo correctamente, pero ocurrio un error guardando en historial: "
                        + str(err_s),
                    )

            if (not self._operaciones_sincronas) and self.ctrl.modo_actual == "PERSISTENTE":
                if self._registro_hist_en_curso:
                    self._mostrar_toast(etq_sentido + " calculada correctamente.")
                else:
                    self._registro_hist_en_curso = True
                    self._ejecutar_tarea_con_carga(
                        "Guardando consulta en el historial...",
                        lambda: self.ctrl.registrar_consulta_viaje(res_copia, id_pf, clase_f),
                        _finalizar_registro_hist,
                        _error_registro_hist,
                    )
            else:
                reg_h_sync = self.ctrl.registrar_consulta_viaje(res_copia, id_pf, clase_f)
                _finalizar_registro_hist(reg_h_sync)

        def _preguntar_criterio_regreso(self, titulo_dlg="Criterio para la ruta de regreso"):
            """Muestra pop-up con 2 checkboxes (mismo criterio / otro criterio) y combo box habilitable."""
            grafo_snap = self.ctrl.obtener_snapshot_grafo()
            nom_o = str(self._id_origen_ida)
            nom_d = str(self._id_destino_ida)
            if self._id_origen_ida in grafo_snap.ciudades:
                nom_o = str(grafo_snap.ciudades[self._id_origen_ida]["nombre"])
            if self._id_destino_ida in grafo_snap.ciudades:
                nom_d = str(grafo_snap.ciudades[self._id_destino_ida]["nombre"])

            dlg = qt_widgets.QDialog(self)
            dlg.setWindowTitle(titulo_dlg)
            dlg.setModal(True)
            dlg.setMinimumWidth(430)
            lay_d = qt_widgets.QVBoxLayout(dlg)
            lay_d.setSpacing(10)

            lbl_tit = qt_widgets.QLabel(
                "<b>Trayecto de regreso:</b> " + nom_d + " &rarr; " + nom_o
            )
            lbl_sub = qt_widgets.QLabel(
                "Se conservaran el mismo perfil vehicular, clase de peaje y modo estricto. "
                "Elige el criterio de busqueda para el regreso:"
            )
            lbl_sub.setWordWrap(True)
            lay_d.addWidget(lbl_tit)
            lay_d.addWidget(lbl_sub)

            crit_ida_u = str(self._criterio_solicitado_ida or "TODOS").upper()
            chk_mismo = qt_widgets.QCheckBox(
                "Usar el mismo criterio de la ida (" + self._nombre_criterio_amigable(crit_ida_u) + ")"
            )
            chk_mismo.setChecked(True)
            chk_otro = qt_widgets.QCheckBox("Elegir otro criterio para el regreso")
            chk_otro.setChecked(False)

            combo_crit_reg = qt_widgets.QComboBox()
            combo_crit_reg.addItem("Comparar las 3 opciones", "TODOS")
            combo_crit_reg.addItem("Ruta mas corta (distancia)", "DISTANCIA")
            combo_crit_reg.addItem("Ruta mas rapida (tiempo)", "TIEMPO")
            combo_crit_reg.addItem("Ruta mas economica (costo)", "COSTO")
            idx_cur = combo_crit_reg.findData(crit_ida_u)
            if idx_cur >= 0:
                combo_crit_reg.setCurrentIndex(idx_cur)
            combo_crit_reg.setEnabled(False)

            def _on_click_mismo():
                chk_mismo.blockSignals(True)
                chk_otro.blockSignals(True)
                chk_mismo.setChecked(True)
                chk_otro.setChecked(False)
                combo_crit_reg.setEnabled(False)
                chk_mismo.blockSignals(False)
                chk_otro.blockSignals(False)

            def _on_click_otro():
                chk_mismo.blockSignals(True)
                chk_otro.blockSignals(True)
                chk_otro.setChecked(True)
                chk_mismo.setChecked(False)
                combo_crit_reg.setEnabled(True)
                chk_mismo.blockSignals(False)
                chk_otro.blockSignals(False)

            chk_mismo.clicked.connect(_on_click_mismo)
            chk_otro.clicked.connect(_on_click_otro)

            lay_d.addWidget(chk_mismo)
            lay_d.addWidget(chk_otro)
            lay_d.addWidget(combo_crit_reg)

            fila_ok = qt_widgets.QHBoxLayout()
            fila_ok.addStretch(1)
            btn_cancel = qt_widgets.QPushButton("Cancelar")
            btn_cancel.setObjectName("BtnSecundario")
            btn_cancel.clicked.connect(dlg.reject)
            btn_ok = qt_widgets.QPushButton("Confirmar")
            btn_ok.setDefault(True)
            btn_ok.clicked.connect(dlg.accept)
            fila_ok.addWidget(btn_cancel)
            fila_ok.addWidget(btn_ok)
            lay_d.addLayout(fila_ok)

            _estilizar_acentos_ventana(dlg, self._tema_efectivo)
            criterio_elegido = None
            if dlg.exec() == int(qt_widgets.QDialog.DialogCode.Accepted):
                if chk_otro.isChecked():
                    criterio_elegido = str(combo_crit_reg.currentData() or crit_ida_u).upper()
                else:
                    criterio_elegido = crit_ida_u
            return criterio_elegido

        def _guardar_captura_mapa_en_cache(self, token_esperado=None):
            """Captura el mapa actualmente visible en pantalla y lo guarda en cache (Ida o Regreso)."""
            if token_esperado is not None and int(token_esperado) != int(self._token_captura_mapa):
                return None
            if self._ultima_comp is None:
                return None
            img_cap = self._capturar_widget_mapa_actual_qimage()
            if img_cap is not None and (not img_cap.isNull()):
                if self._viendo_regreso:
                    self._cache_img_mapa_regreso = img_cap
                else:
                    self._cache_img_mapa_ida = img_cap
            return img_cap

        def _aplicar_vista_sentido_viaje(self, ver_regreso):
            """Alterna la vista de KPIs, tablas y mapa entre Ida y Regreso sin modificar los combos."""
            # Antes de cambiar de vista, preservar captura del mapa actualmente pintado
            self._guardar_captura_mapa_en_cache()

            grafo_snap = self.ctrl.obtener_snapshot_grafo()
            nom_o = str(self._id_origen_ida)
            nom_d = str(self._id_destino_ida)
            if self._id_origen_ida in grafo_snap.ciudades:
                nom_o = str(grafo_snap.ciudades[self._id_origen_ida]["nombre"])
            if self._id_destino_ida in grafo_snap.ciudades:
                nom_d = str(grafo_snap.ciudades[self._id_destino_ida]["nombre"])

            self._viendo_regreso = bool(ver_regreso)
            if self._viendo_regreso:
                self._ultima_comp = self._ultima_comp_regreso
                self._ultimo_criterio_solicitado = self._criterio_solicitado_regreso
                self._criterio_enfocado = self._criterio_enfocado_regreso
                mostrar_3 = self._criterio_solicitado_regreso == "TODOS"
                self.btn_ruta_regreso.setText("Ver ruta de ida")
                self.lbl_sentido_activo.setText("Viendo: Regreso (" + nom_d + " -> " + nom_o + ")")
            else:
                self._ultima_comp = self._ultima_comp_ida
                self._ultimo_criterio_solicitado = self._criterio_solicitado_ida
                self._criterio_enfocado = self._criterio_enfocado_ida
                mostrar_3 = self._criterio_solicitado_ida == "TODOS"
                self.btn_ruta_regreso.setText("Ver ruta de regreso")
                self.lbl_sentido_activo.setText("Viendo: Ida (" + nom_o + " -> " + nom_d + ")")
            self.lbl_sentido_activo.show()

            self.chk_todas_capas_mapa.blockSignals(True)
            self.chk_todas_capas_mapa.setChecked(mostrar_3)
            self.chk_todas_capas_mapa.blockSignals(False)

            if isinstance(self._ultima_comp, dict):
                self._poblar_tabla_comparativa_3(self._ultima_comp)
                res_v = self._ultima_comp.get(self._criterio_enfocado)
                self._mostrar_detalle_ruta_activa(res_v)
            self._refrescar_solo_mapa()

        def calcular_ruta_regreso(self, criterio_regreso, guardar_historial=False, mostrar_avisos=False):
            """Calcula la ruta de regreso (Destino -> Origen) y muestra su resultado sin alterar combos."""
            exito_reg = False
            if self._ultima_comp_ida is not None and self._id_origen_ida is not None and self._id_destino_ida is not None:
                # Preservar captura del mapa de Ida antes de cargar el mapa de Regreso
                if not self._viendo_regreso:
                    self._guardar_captura_mapa_en_cache()

                crit_r = str(criterio_regreso or self._criterio_solicitado_ida or "TODOS").upper()
                comp_reg = self.ctrl.comparar_tres_criterios(
                    int(self._id_destino_ida),
                    int(self._id_origen_ida),
                    int(self._ultimo_id_perfil),
                    str(self._ultima_clase_peaje),
                    bool(self._ultimo_estricto_ida),
                )
                crit_enf_r = "COSTO"
                if crit_r in ("DISTANCIA", "TIEMPO", "COSTO"):
                    crit_enf_r = crit_r
                res_reg = comp_reg.get(crit_enf_r)

                if res_reg is None or (not res_reg.get("valido")):
                    motivo = "No existe una ruta terrestre de regreso disponible entre las localidades."
                    if res_reg is not None and str(res_reg.get("mensaje", "")).strip() != "":
                        motivo = str(res_reg.get("mensaje"))
                    if mostrar_avisos:
                        self._mostrar_alerta("aviso", "Ruta de Regreso No Disponible", motivo)
                    else:
                        self._mostrar_toast(motivo)
                else:
                    self._ultima_comp_regreso = comp_reg
                    self._criterio_solicitado_regreso = crit_r
                    self._criterio_enfocado_regreso = crit_enf_r
                    self._cache_img_mapa_regreso = None
                    self._aplicar_vista_sentido_viaje(ver_regreso=True)
                    exito_reg = True

                    if guardar_historial and self._guardado_lote_en_curso and self.ctrl.modo_actual == "TEMPORAL":
                        self._mostrar_toast("Ruta de regreso calculada (historial pausado mientras finaliza Guardar datos).")
                    elif guardar_historial:
                        self._registrar_viaje_en_historial_ui(
                            res_reg,
                            int(self._ultimo_id_perfil),
                            str(self._ultima_clase_peaje),
                            mostrar_avisos,
                            es_regreso=True,
                        )
                    else:
                        self._mostrar_toast("Ruta de regreso calculada correctamente.")
            return exito_reg

        def _on_click_ruta_regreso(self):
            """Calcula el regreso mediante pop-up de criterio o alterna entre vista de Ida y Regreso."""
            if self._ultima_comp_ida is not None:
                if self._ultima_comp_regreso is None:
                    crit_reg = self._preguntar_criterio_regreso()
                    if crit_reg is not None:
                        guardar_h = self.chk_registrar_hist.isChecked()
                        self.calcular_ruta_regreso(crit_reg, guardar_historial=guardar_h, mostrar_avisos=True)
                else:
                    self._aplicar_vista_sentido_viaje(ver_regreso=(not self._viendo_regreso))

        def _poblar_tabla_comparativa_3(self, comp):
            """Llena la tabla comparativa de Distancia, Tiempo y Costo."""
            fila = 0
            for ck in ("DISTANCIA", "TIEMPO", "COSTO"):
                rk = comp.get(ck)
                self.tabla_comp_3.setItem(fila, 0, qt_widgets.QTableWidgetItem(ck))
                if rk is not None and rk.get("valido"):
                    self.tabla_comp_3.setItem(fila, 1, qt_widgets.QTableWidgetItem(str(round(rk["distancia_total_km"], 2))))
                    self.tabla_comp_3.setItem(fila, 2, qt_widgets.QTableWidgetItem(str(round(rk["tiempo_total_min"], 1)) + " min"))
                    self.tabla_comp_3.setItem(fila, 3, qt_widgets.QTableWidgetItem(str(round(rk["costo_combustible_cop"], 0))))
                    self.tabla_comp_3.setItem(fila, 4, qt_widgets.QTableWidgetItem(str(round(rk["costo_peajes_cop"], 0))))
                    self.tabla_comp_3.setItem(fila, 5, qt_widgets.QTableWidgetItem(str(round(rk["costo_total_cop"], 2))))
                else:
                    self.tabla_comp_3.setItem(fila, 1, qt_widgets.QTableWidgetItem("N/A"))
                    self.tabla_comp_3.setItem(fila, 2, qt_widgets.QTableWidgetItem("N/A"))
                    self.tabla_comp_3.setItem(fila, 3, qt_widgets.QTableWidgetItem("N/A"))
                    self.tabla_comp_3.setItem(fila, 4, qt_widgets.QTableWidgetItem("N/A"))
                    self.tabla_comp_3.setItem(fila, 5, qt_widgets.QTableWidgetItem("SIN RUTA"))
                fila = fila + 1

        def _on_click_fila_comp_3(self, item):
            """Actualiza KPIs, detalle y muestra solo la ruta elegida en el mapa sin reiniciarlo."""
            fila = item.row()
            criterios = ("DISTANCIA", "TIEMPO", "COSTO")
            if 0 <= fila < len(criterios) and self._ultima_comp is not None:
                nuevo_crit = criterios[fila]
                estaba_todas = self.chk_todas_capas_mapa.isChecked()
                cambio_crit = nuevo_crit != self._criterio_enfocado
                if cambio_crit or estaba_todas:
                    self._criterio_enfocado = nuevo_crit
                    if self._viendo_regreso:
                        self._criterio_enfocado_regreso = self._criterio_enfocado
                        self._cache_img_mapa_regreso = None
                    else:
                        self._criterio_enfocado_ida = self._criterio_enfocado
                        self._cache_img_mapa_ida = None

                    if estaba_todas:
                        self.chk_todas_capas_mapa.blockSignals(True)
                        self.chk_todas_capas_mapa.setChecked(False)
                        self.chk_todas_capas_mapa.blockSignals(False)

                    self._mostrar_detalle_ruta_activa(self._ultima_comp.get(self._criterio_enfocado))

                    if self._modo_mapa_offline:
                        self._refrescar_solo_mapa()
                    elif self._web_load_ok and hasattr(self, "web_view") and self.web_view is not None:
                        js_enf = "if(window._peraEnfocarRuta){window._peraEnfocarRuta('" + nuevo_crit + "');}"
                        self.web_view.page().runJavaScript(js_enf)
                        self._token_captura_mapa = self._token_captura_mapa + 1
                        tok_c = self._token_captura_mapa
                        qt_core.QTimer.singleShot(
                            200,
                            lambda t=tok_c: self._guardar_captura_mapa_en_cache(t),
                        )
                    else:
                        self._refrescar_solo_mapa()

        def _mostrar_detalle_ruta_activa(self, res_act):
            """Actualiza KPIs del viaje y tablas de tramos/peajes."""
            self.tabla_detalle_tramos.setRowCount(0)
            self.tabla_detalle_peajes.setRowCount(0)
            if res_act is not None and res_act.get("valido"):
                mins_tot = int(round(float(res_act["tiempo_total_min"])))
                hrs = mins_tot // 60
                m_res = mins_tot % 60
                self.lbl_kpi_dist.setText(str(round(res_act["distancia_total_km"], 2)) + " km")
                self.lbl_kpi_tiem.setText(str(hrs) + "h " + str(m_res) + "m")
                self.lbl_kpi_comb.setText(
                    str(round(res_act["combustible_litros"], 1))
                    + " L ($"
                    + str(int(round(res_act["costo_combustible_cop"])))
                    + ")"
                )
                self.lbl_kpi_peaj.setText(
                    str(len(res_act["detalle_peajes"]))
                    + " ($"
                    + str(int(round(res_act["costo_peajes_cop"])))
                    + ")"
                )
                self.lbl_kpi_tot.setText("$" + str(round(res_act["costo_total_cop"], 2)) + " COP")
                if res_act.get("costo_incompleto"):
                    self.lbl_kpi_est_ruta.setText("Costo estimado (faltan tarifas)")
                    self.lbl_kpi_est_ruta.setStyleSheet("color: #EF6C00; font-size: 10pt; font-weight: bold;")
                else:
                    self.lbl_kpi_est_ruta.setText("OPTIMA (" + str(res_act["criterio"]) + ")")
                    self.lbl_kpi_est_ruta.setStyleSheet("color: #2E7D32; font-size: 10pt; font-weight: bold;")

                grafo = self.ctrl.obtener_snapshot_grafo()
                tramos_sec = res_act.get("secuencia_tramos", [])
                self.tabla_detalle_tramos.setRowCount(len(tramos_sec))
                for idx_t, tr in enumerate(tramos_sec):
                    co_n = str(tr["id_origen"])
                    cd_n = str(tr["id_destino"])
                    if int(tr["id_origen"]) in grafo.ciudades:
                        co_n = str(grafo.ciudades[int(tr["id_origen"])]["nombre"])
                    if int(tr["id_destino"]) in grafo.ciudades:
                        cd_n = str(grafo.ciudades[int(tr["id_destino"])]["nombre"])
                    self.tabla_detalle_tramos.setItem(idx_t, 0, qt_widgets.QTableWidgetItem(str(idx_t + 1)))
                    self.tabla_detalle_tramos.setItem(idx_t, 1, qt_widgets.QTableWidgetItem(co_n + " -> " + cd_n))
                    self.tabla_detalle_tramos.setItem(idx_t, 2, qt_widgets.QTableWidgetItem(str(tr["nombre_corredor"])))
                    self.tabla_detalle_tramos.setItem(idx_t, 3, qt_widgets.QTableWidgetItem(str(tr["tipo_via"])))
                    self.tabla_detalle_tramos.setItem(idx_t, 4, qt_widgets.QTableWidgetItem(str(round(float(tr["distancia_km"]), 2))))
                    self.tabla_detalle_tramos.setItem(idx_t, 5, qt_widgets.QTableWidgetItem(str(round(float(tr["tiempo_estimado_min"]), 1))))

                peajes_det = res_act.get("detalle_peajes", [])
                self.tabla_detalle_peajes.setRowCount(len(peajes_det))
                for idx_p, pj in enumerate(peajes_det):
                    val_txt = "PENDIENTE"
                    if pj.get("tarifa_disponible"):
                        val_txt = str(int(round(float(pj["valor_cop"]))))
                    self.tabla_detalle_peajes.setItem(idx_p, 0, qt_widgets.QTableWidgetItem(str(pj["nombre_peaje"])))
                    self.tabla_detalle_peajes.setItem(idx_p, 1, qt_widgets.QTableWidgetItem(str(pj["concesion"])))
                    self.tabla_detalle_peajes.setItem(idx_p, 2, qt_widgets.QTableWidgetItem(str(pj["sentido_cobro"])))
                    self.tabla_detalle_peajes.setItem(idx_p, 3, qt_widgets.QTableWidgetItem(str(pj["categoria_resuelta"])))
                    self.tabla_detalle_peajes.setItem(idx_p, 4, qt_widgets.QTableWidgetItem(val_txt))
                    self.tabla_detalle_peajes.setItem(idx_p, 5, qt_widgets.QTableWidgetItem(str(pj["estado_evidencia"])))
            else:
                self.lbl_kpi_dist.setText("SIN RUTA")
                self.lbl_kpi_tiem.setText("--")
                self.lbl_kpi_comb.setText("--")
                self.lbl_kpi_peaj.setText("--")
                self.lbl_kpi_tot.setText("--")
                self.lbl_kpi_est_ruta.setText("SIN CONEXION")
                self.lbl_kpi_est_ruta.setStyleSheet("color: #C62828; font-size: 10pt; font-weight: bold;")
                if res_act is not None:
                    self._ultimo_aviso_ui = str(res_act.get("mensaje", "No existe ruta disponible"))

        def _on_web_load_finished(self, ok_flag):
            self._web_load_ok = bool(ok_flag)
            if ok_flag and self._ultima_comp is not None and (not self._modo_mapa_offline):
                self._token_captura_mapa = self._token_captura_mapa + 1
                tok_cur = self._token_captura_mapa
                qt_core.QTimer.singleShot(
                    850,
                    lambda t=tok_cur: self._guardar_captura_mapa_en_cache(t),
                )

        def _aplicar_estilo_boton_volver_mapa(self, en_enlace_externo):
            """Resalta en naranja el boton Volver al Mapa cuando se navega fuera del HTML local."""
            if en_enlace_externo:
                self.btn_volver_mapa.setObjectName("BtnAdvertencia")
                self.lbl_info_mapa.setText(
                    "Viendo enlace externo — pulse '← Volver al Mapa' para regresar al mapa de PERA."
                )
            else:
                self.btn_volver_mapa.setObjectName("BtnSecundario")
                if not self._modo_mapa_offline:
                    self.lbl_info_mapa.setText(
                        "Mapa interactivo de Colombia | OpenStreetMap"
                    )
            self.btn_volver_mapa.style().unpolish(self.btn_volver_mapa)
            self.btn_volver_mapa.style().polish(self.btn_volver_mapa)

        def _on_web_url_changed(self, qurl):
            """Detecta si el usuario pulso un enlace externo (OpenStreetMap / Leaflet) dentro del mapa."""
            esq = str(qurl.scheme()).lower()
            es_externo = (esq != "") and (esq != "file") and (esq != "about")
            self._aplicar_estilo_boton_volver_mapa(es_externo)

        def _volver_al_mapa_interactivo(self):
            """Recarga el mapa interactivo Folium local de PERA tras visitar enlaces externos."""
            if self._modo_mapa_offline:
                self._modo_mapa_offline = False
                self.btn_toggle_offline_hdr.setText("Mapa: Con conexion")
                self.btn_alternar_mapa.setText("Cambiar a mapa sin conexion")
            self._aplicar_estilo_boton_volver_mapa(False)
            if self.ruta_html_mapa.exists():
                self._web_load_ok = False
                self.web_view.load(qt_core.QUrl.fromLocalFile(str(self.ruta_html_mapa.resolve())))
                self.stack_mapa.setCurrentIndex(0)
                self._mostrar_toast("Mapa interactivo de PERA recargado.")
            else:
                self._refrescar_solo_mapa()

        def _asegurar_canvas_offline(self):
            """Crea bajo demanda el lienzo Matplotlib del visor vectorial offline."""
            if not self._offline_inicializado:
                if not self._operaciones_sincronas:
                    self._mostrar_carga("Inicializando visor vectorial offline (primera vez)...")
                try:
                    mpl_fig = importlib.import_module("matplotlib.figure")
                    mpl_qt = importlib.import_module("matplotlib.backends.backend_qtagg")
                    self.fig_offline = mpl_fig.Figure(figsize=(7, 5), dpi=100)
                    self.canvas_offline = mpl_qt.FigureCanvasQTAgg(self.fig_offline)
                    self.lbl_offline_placeholder.hide()
                    self._lay_offline_cont.addWidget(self.canvas_offline)
                    self._offline_inicializado = True
                finally:
                    if not self._operaciones_sincronas:
                        self._ocultar_carga()

        def _asegurar_canvas_dashboard(self):
            """Importa Matplotlib y crea los 6 lienzos del Dashboard solo al abrirlo por primera vez."""
            if not self._dashboard_inicializado:
                mpl_fig = importlib.import_module("matplotlib.figure")
                mpl_qt = importlib.import_module("matplotlib.backends.backend_qtagg")

                self.fig_dash_dist = mpl_fig.Figure(figsize=(5.5, 4), dpi=100)
                self.canvas_dash_dist = mpl_qt.FigureCanvasQTAgg(self.fig_dash_dist)
                self.fig_dash_tiem = mpl_fig.Figure(figsize=(5.5, 4), dpi=100)
                self.canvas_dash_tiem = mpl_qt.FigureCanvasQTAgg(self.fig_dash_tiem)
                self._lbl_ph_dash_1.hide()
                self._lay_dash_1.addWidget(self.canvas_dash_dist)
                self._lay_dash_1.addWidget(self.canvas_dash_tiem)

                self.fig_dash_tar = mpl_fig.Figure(figsize=(6, 4), dpi=100)
                self.canvas_dash_tar = mpl_qt.FigureCanvasQTAgg(self.fig_dash_tar)
                self.fig_dash_pj = mpl_fig.Figure(figsize=(5, 4), dpi=100)
                self.canvas_dash_pj = mpl_qt.FigureCanvasQTAgg(self.fig_dash_pj)
                self._lbl_ph_dash_2.hide()
                self._lay_dash_2.addWidget(self.canvas_dash_tar, 6)
                self._lay_dash_2.addWidget(self.canvas_dash_pj, 5)

                self._dashboard_inicializado = True

        def _refrescar_solo_mapa(self):
            """Actualiza Folium HTML o Visor Vectorial Offline usando una instantanea consistente del grafo."""
            grafo_snap = self.ctrl.obtener_snapshot_grafo()
            if self._viendo_regreso and self._id_destino_ida is not None and self._id_origen_ida is not None:
                id_o = int(self._id_destino_ida)
                id_d = int(self._id_origen_ida)
            elif (not self._viendo_regreso) and self._ultima_comp_ida is not None and self._id_origen_ida is not None and self._id_destino_ida is not None:
                id_o = int(self._id_origen_ida)
                id_d = int(self._id_destino_ida)
            else:
                id_o = self._resolver_id_ciudad_combo(self.combo_origen)
                id_d = self._resolver_id_ciudad_combo(self.combo_destino)
            res_act = None
            if isinstance(self._ultima_comp, dict):
                res_act = self._ultima_comp.get(self._criterio_enfocado)

            if self._modo_mapa_offline:
                self._asegurar_canvas_offline()
                self.gen_mapa.dibujar_mapa_vectorial_offline(
                    self.fig_offline,
                    grafo_snap,
                    res_act,
                    id_o,
                    id_d,
                    comparativa_tres=self._ultima_comp,
                    mostrar_todas_capas=self.chk_todas_capas_mapa.isChecked(),
                )
                self.canvas_offline.draw()
                self.stack_mapa.setCurrentIndex(1)
                self.lbl_info_mapa.setText("Mapa sin conexion (funciona sin internet)")
                if self._ultima_comp is not None:
                    self._guardar_captura_mapa_en_cache()
            else:
                mostrar_todas = self.chk_todas_capas_mapa.isChecked()
                if self._operaciones_sincronas:
                    html_ok = self.gen_mapa.generar_html_mapa(
                        grafo_snap,
                        self._ultima_comp,
                        self._criterio_enfocado,
                        self.ruta_html_mapa,
                        mostrar_todas,
                        id_o,
                        id_d,
                    )
                    if html_ok:
                        self._web_load_ok = False
                        self.web_view.load(qt_core.QUrl.fromLocalFile(str(self.ruta_html_mapa.resolve())))
                    self.stack_mapa.setCurrentIndex(0)
                    self.lbl_info_mapa.setText(
                        "Mapa interactivo de Colombia | OpenStreetMap"
                    )
                else:
                    comp_snap = self._ultima_comp
                    crit_snap = self._criterio_enfocado

                    def _gen_html():
                        return self.gen_mapa.generar_html_mapa(
                            grafo_snap,
                            comp_snap,
                            crit_snap,
                            self.ruta_html_mapa,
                            mostrar_todas,
                            id_o,
                            id_d,
                        )

                    def _cargar_html(html_ok):
                        if html_ok and (not self._modo_mapa_offline):
                            self._web_load_ok = False
                            self.web_view.load(qt_core.QUrl.fromLocalFile(str(self.ruta_html_mapa.resolve())))
                            self.stack_mapa.setCurrentIndex(0)
                            self.lbl_info_mapa.setText(
                                "Mapa interactivo de Colombia | OpenStreetMap"
                            )

                    self._ejecutar_tarea_con_carga(
                        "Generando mapa interactivo de Colombia...",
                        _gen_html,
                        _cargar_html,
                    )

        def alternar_modo_offline_mapa(self):
            """Conmuta entre mapa online Folium/Leaflet y respaldo vectorial offline."""
            self._modo_mapa_offline = not self._modo_mapa_offline
            if self._modo_mapa_offline:
                self.btn_toggle_offline_hdr.setText("Mapa: Sin conexion")
                self.btn_alternar_mapa.setText("Volver al mapa interactivo")
            else:
                self.btn_toggle_offline_hdr.setText("Mapa: Con conexion")
                self.btn_alternar_mapa.setText("Cambiar a mapa sin conexion")
            self._refrescar_solo_mapa()

        def _on_cambio_filtro_dashboard(self):
            """Actualiza automaticamente KPIs y graficas del Dashboard al cambiar cualquier filtro."""
            if (not self._actualizando_ui) and self._dashboard_inicializado:
                self._refrescar_dashboard_con_carga()

        def _refrescar_dashboard_con_carga(self):
            """Refresca el Dashboard mostrando la barra de carga superior de forma fluida."""
            if self._operaciones_sincronas:
                self.refrescar_dashboard()
            else:
                self._mostrar_carga("Actualizando Dashboard Estadistico...")

                def _paso_dash():
                    try:
                        self.refrescar_dashboard()
                    finally:
                        self._ocultar_carga()

                qt_core.QTimer.singleShot(25, _paso_dash)

        def _abrir_modal_grafica_dashboard(self, clave_grafica):
            """Abre en una ventana centrada (no maximizada) la grafica seleccionada de la cuadricula 2x2."""
            mpl_fig = importlib.import_module("matplotlib.figure")
            mpl_qt = importlib.import_module("matplotlib.backends.backend_qtagg")
            dep = self.combo_dash_depto.currentData()
            if dep is None:
                dep = "TODOS"
            cat = self.combo_dash_cat.currentData()
            if cat is None:
                cat = "I"
            grafo = self.ctrl.obtener_snapshot_grafo()
            datos = self.motor_est.calcular_kpis_y_series(grafo, dep, cat)

            titulos = {
                "comb_vs_peajes": "Combustible vs Peajes (Ultimas Consultas)",
                "dist_costos": "Distribucion de Costos Totales (COP)",
                "top_rutas": "Top Rutas Mas Consultadas",
                "conectividad": "Nodos Activos por Conectividad Terrestre",
            }
            titulo_v = titulos.get(clave_grafica, "Grafica Estadistica PERA")

            dlg_g = qt_widgets.QDialog(self)
            dlg_g.setWindowTitle("PERA — " + titulo_v)
            dlg_g.resize(940, 590)
            _estilizar_acentos_ventana(dlg_g, self._tema_efectivo)

            lay_g = qt_widgets.QVBoxLayout(dlg_g)
            lay_g.setContentsMargins(14, 14, 14, 14)
            lay_g.setSpacing(10)

            fig_m = mpl_fig.Figure(figsize=(9.0, 5.2), dpi=100)
            canvas_m = mpl_qt.FigureCanvasQTAgg(fig_m)
            if clave_grafica == "comb_vs_peajes":
                self.motor_est.dibujar_combustible_vs_peajes(fig_m, datos)
            elif clave_grafica == "dist_costos":
                self.motor_est.dibujar_distribucion_costos(fig_m, datos)
            elif clave_grafica == "top_rutas":
                self.motor_est.dibujar_top_rutas(fig_m, datos)
            else:
                self.motor_est.dibujar_conectividad_nodos(fig_m, datos)
            canvas_m.draw()
            lay_g.addWidget(canvas_m, 1)

            fila_b = qt_widgets.QHBoxLayout()
            fila_b.addStretch(1)
            btn_cerrar_g = qt_widgets.QPushButton("Cerrar")
            btn_cerrar_g.setObjectName("BtnSecundario")
            btn_cerrar_g.clicked.connect(dlg_g.close)
            fila_b.addWidget(btn_cerrar_g)
            lay_g.addLayout(fila_b)

            _centrar_ventana_en_monitor(dlg_g, self)
            self._ventanas_graficas.append(dlg_g)
            if not self._silenciar_dialogos:
                dlg_g.show()
                dlg_g.raise_()
                dlg_g.activateWindow()
            return dlg_g

        def refrescar_dashboard(self):
            """Calcula KPIs, actualiza los 6 paneles y redibuja los graficos del Dashboard."""
            self._asegurar_canvas_dashboard()
            dep = self.combo_dash_depto.currentData()
            if dep is None:
                dep = "TODOS"
            cat = self.combo_dash_cat.currentData()
            if cat is None:
                cat = "I"
            agr = self.combo_dash_agrupar.currentData()
            if agr is None:
                agr = "departamento"

            grafo = self.ctrl.obtener_snapshot_grafo()
            datos = self.motor_est.calcular_kpis_y_series(grafo, dep, cat)
            k = datos["kpis"]
            est = datos["estadisticas"]
            self.lbl_dash_cap.setText(str(k["capitales_activas"]) + " / " + str(k["ciudades_activas"]))
            self.lbl_dash_tramos.setText(str(k["tramos_activos"]) + " (" + str(k["tramos_con_geometria"]) + ")")
            self.lbl_dash_peajes.setText(str(k["peajes_activos"]) + " (" + str(k["peajes_georreferenciados"]) + " geo)")
            self.lbl_dash_hist.setText(str(k["consultas_historial"]))
            self.lbl_dash_mdist.setText(str(round(est["distancias"]["media"], 1)) + " km")
            self.lbl_dash_mtar.setText("$" + str(int(round(est["tarifas"]["media"]))) + " COP")

            if hasattr(self, "_resumenes_cards_hist"):
                n_h = int(k["consultas_historial"])
                n_r = len(datos["series"]["top_rutas"])
                n_c = int(k["ciudades_activas"])
                if "comb_vs_peajes" in self._resumenes_cards_hist:
                    self._resumenes_cards_hist["comb_vs_peajes"].setText(str(n_h) + " consultas disponibles")
                if "dist_costos" in self._resumenes_cards_hist:
                    self._resumenes_cards_hist["dist_costos"].setText("Media: $" + str(int(round(est["costos_viajes"]["media"]))) + " COP")
                if "top_rutas" in self._resumenes_cards_hist:
                    self._resumenes_cards_hist["top_rutas"].setText(str(n_r) + " rutas distintas registradas")
                if "conectividad" in self._resumenes_cards_hist:
                    self._resumenes_cards_hist["conectividad"].setText(str(n_c) + " nodos activos (depto: " + str(dep) + ")")

            self.motor_est.dibujar_histograma_distancias(self.fig_dash_dist, datos)
            self.canvas_dash_dist.draw()
            self.motor_est.dibujar_histograma_tiempos(self.fig_dash_tiem, datos)
            self.canvas_dash_tiem.draw()
            self.motor_est.dibujar_tarifas_categoria(self.fig_dash_tar, datos, cat)
            self.canvas_dash_tar.draw()
            self.motor_est.dibujar_peajes_agrupados(self.fig_dash_pj, datos, agr)
            self.canvas_dash_pj.draw()
            self._dashboard_sucio = False

        # --- Refrescos de tablas CRUD ---
        def _refrescar_tabla_ciudades(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            filtro = normalizar_texto_clave(self.txt_buscar_ciu.text())
            solo_act = self.chk_solo_act_ciu.isChecked()
            filas = []
            for cid in sorted(grafo.ciudades.keys()):
                c = grafo.ciudades[cid]
                if (not solo_act) or int(c.get("activo", 1)) == 1:
                    txt_busq = normalizar_texto_clave(str(cid) + " " + str(c["nombre"]) + " " + str(c["departamento"]))
                    if filtro == "" or (filtro in txt_busq):
                        filas.append(c)

            orden_prev = self.tabla_ciudades.isSortingEnabled()
            self.tabla_ciudades.setSortingEnabled(False)
            self.tabla_ciudades.setRowCount(len(filas))
            for i, c in enumerate(filas):
                self.tabla_ciudades.setItem(i, 0, qt_widgets.QTableWidgetItem(str(c["id_ciudad"])))
                self.tabla_ciudades.setItem(i, 1, qt_widgets.QTableWidgetItem(str(c["nombre"])))
                self.tabla_ciudades.setItem(i, 2, qt_widgets.QTableWidgetItem(str(c["departamento"])))
                self.tabla_ciudades.setItem(i, 3, qt_widgets.QTableWidgetItem(str(c["tipo_vertice"])))
                self.tabla_ciudades.setItem(i, 4, qt_widgets.QTableWidgetItem(str(round(float(c["latitud"]), 5))))
                self.tabla_ciudades.setItem(i, 5, qt_widgets.QTableWidgetItem(str(round(float(c["longitud"]), 5))))
                act_c_txt = "NO"
                if int(c.get("activo", 1)) == 1:
                    act_c_txt = "SÍ"
                self.tabla_ciudades.setItem(i, 6, qt_widgets.QTableWidgetItem(act_c_txt))
            self.tabla_ciudades.setSortingEnabled(orden_prev)

        def _refrescar_tabla_tramos(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            filtro = normalizar_texto_clave(self.txt_buscar_tramo.text())
            filas = []
            for tid in sorted(grafo.tramos.keys()):
                tr = grafo.tramos[tid]
                txt_b = normalizar_texto_clave(
                    str(tid) + " " + str(tr["id_origen"]) + " " + str(tr["id_destino"]) + " " + str(tr["nombre_corredor"])
                )
                if filtro == "" or (filtro in txt_b):
                    filas.append(tr)
            self.tabla_tramos.setRowCount(len(filas))
            for i, tr in enumerate(filas):
                tid = int(tr["id_tramo"])
                geom_txt = "Respaldo"
                if tid in grafo.geometrias_tramos:
                    geom_txt = "OSM Real"
                self.tabla_tramos.setItem(i, 0, qt_widgets.QTableWidgetItem(str(tid)))
                self.tabla_tramos.setItem(i, 1, qt_widgets.QTableWidgetItem(str(tr["id_origen"])))
                self.tabla_tramos.setItem(i, 2, qt_widgets.QTableWidgetItem(str(tr["id_destino"])))
                self.tabla_tramos.setItem(i, 3, qt_widgets.QTableWidgetItem(str(tr["nombre_corredor"])))
                self.tabla_tramos.setItem(i, 4, qt_widgets.QTableWidgetItem(str(tr["tipo_via"])))
                self.tabla_tramos.setItem(i, 5, qt_widgets.QTableWidgetItem(str(round(float(tr["distancia_km"]), 2))))
                self.tabla_tramos.setItem(i, 6, qt_widgets.QTableWidgetItem(str(round(float(tr["tiempo_estimado_min"]), 1))))
                self.tabla_tramos.setItem(i, 7, qt_widgets.QTableWidgetItem(geom_txt))

        def _refrescar_tabla_peajes(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            filtro = normalizar_texto_clave(self.txt_buscar_peaje.text())
            filas = []
            for pid in sorted(grafo.peajes.keys()):
                pj = grafo.peajes[pid]
                txt_b = normalizar_texto_clave(
                    str(pid) + " " + str(pj["nombre"]) + " " + str(pj["departamento"]) + " " + str(pj["concesion"])
                )
                if filtro == "" or (filtro in txt_b):
                    filas.append(pj)
            self.tabla_peajes.setRowCount(len(filas))
            for i, pj in enumerate(filas):
                coords_txt = "NULL"
                if pj.get("latitud") is not None and pj.get("longitud") is not None:
                    coords_txt = str(round(float(pj["latitud"]), 4)) + ", " + str(round(float(pj["longitud"]), 4))
                self.tabla_peajes.setItem(i, 0, qt_widgets.QTableWidgetItem(str(pj["id_peaje"])))
                self.tabla_peajes.setItem(i, 1, qt_widgets.QTableWidgetItem(str(pj["nombre"])))
                self.tabla_peajes.setItem(i, 2, qt_widgets.QTableWidgetItem(str(pj["departamento"])))
                self.tabla_peajes.setItem(i, 3, qt_widgets.QTableWidgetItem(str(pj["concesion"])))
                self.tabla_peajes.setItem(i, 4, qt_widgets.QTableWidgetItem(str(pj["sentido_cobro"])))
                self.tabla_peajes.setItem(i, 5, qt_widgets.QTableWidgetItem(coords_txt))
                act_p_txt = "NO"
                if int(pj.get("activo", 1)) == 1:
                    act_p_txt = "SÍ"
                self.tabla_peajes.setItem(i, 6, qt_widgets.QTableWidgetItem(act_p_txt))

        def _refrescar_tabla_tarifas(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            filtro = normalizar_texto_clave(self.txt_buscar_tarifa.text())
            filas = []
            for tfid in sorted(grafo.tarifas.keys()):
                tf = grafo.tarifas[tfid]
                pid = int(tf["id_peaje"])
                nom_p = str(pid)
                if pid in grafo.peajes:
                    nom_p = str(grafo.peajes[pid]["nombre"])
                txt_b = normalizar_texto_clave(str(tfid) + " " + nom_p + " " + str(tf["categoria"]))
                if filtro == "" or (filtro in txt_b):
                    filas.append((tf, nom_p))
            self.tabla_tarifas.setRowCount(len(filas))
            for i, (tf, nom_p) in enumerate(filas):
                self.tabla_tarifas.setItem(i, 0, qt_widgets.QTableWidgetItem(str(tf["id_tarifa"])))
                self.tabla_tarifas.setItem(i, 1, qt_widgets.QTableWidgetItem(str(tf["id_peaje"])))
                self.tabla_tarifas.setItem(i, 2, qt_widgets.QTableWidgetItem(nom_p))
                self.tabla_tarifas.setItem(i, 3, qt_widgets.QTableWidgetItem(str(tf["categoria"])))
                self.tabla_tarifas.setItem(i, 4, qt_widgets.QTableWidgetItem(str(tf["valor_cop"])))
                self.tabla_tarifas.setItem(i, 5, qt_widgets.QTableWidgetItem(str(tf["fecha_vigencia"])))

        def _refrescar_tabla_tramo_peajes(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            filtro = normalizar_texto_clave(self.txt_buscar_tramo_peaje.text())
            asocs = sorted(
                grafo.tramo_peajes,
                key=lambda x: (int(x["id_tramo"]), int(x["orden_en_tramo"]), int(x["id_peaje"])),
            )
            filas = []
            for tp in asocs:
                tid = int(tp["id_tramo"])
                pid = int(tp["id_peaje"])
                corr = str(tid)
                if tid in grafo.tramos:
                    corr = str(grafo.tramos[tid]["nombre_corredor"])
                nom_p = str(pid)
                if pid in grafo.peajes:
                    nom_p = str(grafo.peajes[pid]["nombre"])
                txt_b = normalizar_texto_clave(str(tid) + " " + corr + " " + str(pid) + " " + nom_p)
                if filtro == "" or (filtro in txt_b):
                    filas.append((tid, corr, pid, nom_p, tp["orden_en_tramo"]))
            self.tabla_tramo_peajes.setRowCount(len(filas))
            for i, (tid, corr, pid, nom_p, ord_v) in enumerate(filas):
                self.tabla_tramo_peajes.setItem(i, 0, qt_widgets.QTableWidgetItem(str(tid)))
                self.tabla_tramo_peajes.setItem(i, 1, qt_widgets.QTableWidgetItem(corr))
                self.tabla_tramo_peajes.setItem(i, 2, qt_widgets.QTableWidgetItem(str(pid)))
                self.tabla_tramo_peajes.setItem(i, 3, qt_widgets.QTableWidgetItem(nom_p))
                self.tabla_tramo_peajes.setItem(i, 4, qt_widgets.QTableWidgetItem(str(ord_v)))

        def _refrescar_tabla_perfiles(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            filtro = normalizar_texto_clave(self.txt_buscar_perfil.text())
            filas = []
            for pid in sorted(grafo.perfiles.keys()):
                pf = grafo.perfiles[pid]
                cid = int(pf["id_combustible"])
                nom_c = str(cid)
                costo_km = 0.0
                if cid in grafo.combustibles:
                    cb = grafo.combustibles[cid]
                    nom_c = str(cb["nombre"])
                    if float(pf["rendimiento_km_l"]) > 0.0:
                        costo_km = float(cb["precio_cop_litro"]) / float(pf["rendimiento_km_l"])
                txt_b = normalizar_texto_clave(
                    str(pid) + " " + str(pf["nombre"]) + " " + nom_c + " " + str(pf["categoria_peaje_sugerida"])
                )
                if filtro == "" or (filtro in txt_b):
                    filas.append((pid, pf, nom_c, costo_km))
            self.tabla_perfiles.setRowCount(len(filas))
            for i, (pid, pf, nom_c, costo_km) in enumerate(filas):
                self.tabla_perfiles.setItem(i, 0, qt_widgets.QTableWidgetItem(str(pid)))
                self.tabla_perfiles.setItem(i, 1, qt_widgets.QTableWidgetItem(str(pf["nombre"])))
                self.tabla_perfiles.setItem(i, 2, qt_widgets.QTableWidgetItem(nom_c))
                self.tabla_perfiles.setItem(i, 3, qt_widgets.QTableWidgetItem(str(pf["rendimiento_km_l"])))
                self.tabla_perfiles.setItem(i, 4, qt_widgets.QTableWidgetItem(str(round(costo_km, 2))))
                self.tabla_perfiles.setItem(i, 5, qt_widgets.QTableWidgetItem(str(pf["categoria_peaje_sugerida"])))
                act_pf_txt = "NO"
                if int(pf.get("activo", 1)) == 1:
                    act_pf_txt = "SÍ"
                self.tabla_perfiles.setItem(i, 6, qt_widgets.QTableWidgetItem(act_pf_txt))

        def _refrescar_tabla_combustibles(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            filtro = normalizar_texto_clave(self.txt_buscar_combustible.text())
            filas = []
            for cid in sorted(grafo.combustibles.keys()):
                cb = grafo.combustibles[cid]
                txt_b = normalizar_texto_clave(
                    str(cid) + " " + str(cb["nombre"]) + " " + str(cb["fuente"]) + " " + str(cb["unidad_origen"])
                )
                if filtro == "" or (filtro in txt_b):
                    filas.append((cid, cb))
            self.tabla_combustibles.setRowCount(len(filas))
            for i, (cid, cb) in enumerate(filas):
                self.tabla_combustibles.setItem(i, 0, qt_widgets.QTableWidgetItem(str(cid)))
                self.tabla_combustibles.setItem(i, 1, qt_widgets.QTableWidgetItem(str(cb["nombre"])))
                self.tabla_combustibles.setItem(i, 2, qt_widgets.QTableWidgetItem(str(round(float(cb["precio_cop_litro"]), 2))))
                self.tabla_combustibles.setItem(i, 3, qt_widgets.QTableWidgetItem(str(cb["unidad_origen"])))
                self.tabla_combustibles.setItem(i, 4, qt_widgets.QTableWidgetItem(str(cb["fecha_actualizacion"])))
                self.tabla_combustibles.setItem(i, 5, qt_widgets.QTableWidgetItem(str(cb["estado_dato"])))

        # --- Carga en formularios (reactiva a seleccion en tabla) ---
        def _cargar_ciudad_en_formulario(self, item):
            fila = item.row()
            id_txt = self.tabla_ciudades.item(fila, 0).text()
            grafo = self.ctrl.obtener_snapshot_grafo()
            ok_i, cid = convertir_entero_estricto(id_txt)
            if ok_i and cid in grafo.ciudades:
                c = grafo.ciudades[cid]
                self._actualizando_ui = True
                self.c_id.setText(str(c["id_ciudad"]))
                self.c_id.setReadOnly(True)
                self.c_nombre.setText(str(c["nombre"]))
                self.c_depto.setText(str(c["departamento"]))
                if self.c_tipo.findData(c["tipo_vertice"]) >= 0:
                    self.c_tipo.setCurrentIndex(self.c_tipo.findData(c["tipo_vertice"]))
                self.c_lat.setText(str(c["latitud"]))
                self.c_lon.setText(str(c["longitud"]))
                if self.c_con.findData(c["estado_conectividad"]) >= 0:
                    self.c_con.setCurrentIndex(self.c_con.findData(c["estado_conectividad"]))
                self.c_fuente.setText(str(c["fuente_coordenadas"]))
                if self.c_activo.findData(int(c["activo"])) >= 0:
                    self.c_activo.setCurrentIndex(self.c_activo.findData(int(c["activo"])))
                self._actualizando_ui = False
                self._form_dirty["ciudades"] = False
                self._seleccion_crud["ciudades"] = cid
                self._actualizar_botones_crud("ciudades")

        def _limpiar_form_ciudad(self):
            self._actualizando_ui = True
            self.c_id.setReadOnly(False)
            self.c_id.setText("")
            self.c_nombre.setText("")
            self.c_depto.setText("")
            self.c_lat.setText("")
            self.c_lon.setText("")
            self.c_fuente.setText("USUARIO_GUI")
            self._actualizando_ui = False
            self._form_dirty["ciudades"] = False
            self._seleccion_crud["ciudades"] = None
            self.tabla_ciudades.clearSelection()
            self._actualizar_botones_crud("ciudades")

        def _cargar_tramo_en_formulario(self, item):
            fila = item.row()
            grafo = self.ctrl.obtener_snapshot_grafo()
            ok_i, tid = convertir_entero_estricto(self.tabla_tramos.item(fila, 0).text())
            if ok_i and tid in grafo.tramos:
                tr = grafo.tramos[tid]
                self._actualizando_ui = True
                self.t_id.setText(str(tid))
                self.t_id.setReadOnly(True)
                if self.t_orig.findData(int(tr["id_origen"])) >= 0:
                    self.t_orig.setCurrentIndex(self.t_orig.findData(int(tr["id_origen"])))
                if self.t_dest.findData(int(tr["id_destino"])) >= 0:
                    self.t_dest.setCurrentIndex(self.t_dest.findData(int(tr["id_destino"])))
                self.t_corredor.setText(str(tr["nombre_corredor"]))
                if self.t_tipo_via.findData(tr["tipo_via"]) >= 0:
                    self.t_tipo_via.setCurrentIndex(self.t_tipo_via.findData(tr["tipo_via"]))
                self.t_dist.setText(str(tr["distancia_km"]))
                self.t_tiem.setText(str(tr["tiempo_estimado_min"]))
                self.t_fuente.setText(str(tr["fuente_datos"]))
                if self.t_estado.findData(tr["estado_dato"]) >= 0:
                    self.t_estado.setCurrentIndex(self.t_estado.findData(tr["estado_dato"]))
                if self.t_activo.findData(int(tr["activo"])) >= 0:
                    self.t_activo.setCurrentIndex(self.t_activo.findData(int(tr["activo"])))
                self._actualizando_ui = False
                self._form_dirty["tramos_viales"] = False
                self._seleccion_crud["tramos_viales"] = tid
                self._actualizar_botones_crud("tramos_viales")

        def _limpiar_form_tramo(self):
            self._actualizando_ui = True
            self.t_id.setReadOnly(False)
            self.t_id.setText("")
            self.t_corredor.setText("")
            self.t_dist.setText("")
            self.t_tiem.setText("")
            self.t_fuente.setText("USUARIO_GUI")
            self.t_bidir.setChecked(False)
            self._actualizando_ui = False
            self._form_dirty["tramos_viales"] = False
            self._seleccion_crud["tramos_viales"] = None
            self.tabla_tramos.clearSelection()
            self._actualizar_botones_crud("tramos_viales")

        def _estimar_tiempo_tramo_gui(self):
            ok_d, km = convertir_flotante_estricto(self.t_dist.text())
            if ok_d and km > 0.0:
                tm = calcular_tiempo_respaldo_min(km, self.t_tipo_via.currentData())
                self.t_tiem.setText(str(round(tm, 1)))
                self.t_fuente.setText("ESTIMACION_INVIAS")
                self._mostrar_toast(
                    "Tiempo estimado INVIAS: " + str(round(tm, 1)) + " min (" + str(km) + " km)."
                )
            else:
                self._mostrar_alerta(
                    "aviso",
                    "Estimar Tiempo INVIAS",
                    "Ingrese primero una Distancia en km valida y mayor a 0 para estimar el tiempo.",
                )

        def _cargar_peaje_en_formulario(self, item):
            fila = item.row()
            grafo = self.ctrl.obtener_snapshot_grafo()
            ok_i, pid = convertir_entero_estricto(self.tabla_peajes.item(fila, 0).text())
            if ok_i and pid in grafo.peajes:
                pj = grafo.peajes[pid]
                self._actualizando_ui = True
                self.p_id.setText(str(pid))
                self.p_id.setReadOnly(True)
                self.p_nombre.setText(str(pj["nombre"]))
                self.p_depto.setText(str(pj["departamento"]))
                self.p_corr.setText(str(pj["corredor_vial"]))
                self.p_conc.setText(str(pj["concesion"]))
                if pj.get("latitud") is not None:
                    self.p_lat.setText(str(pj["latitud"]))
                else:
                    self.p_lat.setText("")
                if pj.get("longitud") is not None:
                    self.p_lon.setText(str(pj["longitud"]))
                else:
                    self.p_lon.setText("")
                if self.p_sent.findData(pj["sentido_cobro"]) >= 0:
                    self.p_sent.setCurrentIndex(self.p_sent.findData(pj["sentido_cobro"]))
                self.p_fuente.setText(str(pj["fuente"]))
                if self.p_est.findData(pj["estado_dato"]) >= 0:
                    self.p_est.setCurrentIndex(self.p_est.findData(pj["estado_dato"]))
                if self.p_activo.findData(int(pj["activo"])) >= 0:
                    self.p_activo.setCurrentIndex(self.p_activo.findData(int(pj["activo"])))
                self._actualizando_ui = False
                self._form_dirty["peajes"] = False
                self._seleccion_crud["peajes"] = pid
                self._actualizar_botones_crud("peajes")

        def _limpiar_form_peaje(self):
            self._actualizando_ui = True
            self.p_id.setReadOnly(False)
            self.p_id.setText("")
            self.p_nombre.setText("")
            self.p_depto.setText("")
            self.p_corr.setText("")
            self.p_conc.setText("")
            self.p_lat.setText("")
            self.p_lon.setText("")
            self.p_fuente.setText("USUARIO_GUI")
            self._actualizando_ui = False
            self._form_dirty["peajes"] = False
            self._seleccion_crud["peajes"] = None
            self.tabla_peajes.clearSelection()
            self._actualizar_botones_crud("peajes")

        def _cargar_tarifa_en_formulario(self, item):
            fila = item.row()
            grafo = self.ctrl.obtener_snapshot_grafo()
            ok_i, tfid = convertir_entero_estricto(self.tabla_tarifas.item(fila, 0).text())
            if ok_i and tfid in grafo.tarifas:
                tf = grafo.tarifas[tfid]
                self._actualizando_ui = True
                self.tf_id.setText(str(tfid))
                self.tf_id.setReadOnly(True)
                if self.tf_peaje.findData(int(tf["id_peaje"])) >= 0:
                    self.tf_peaje.setCurrentIndex(self.tf_peaje.findData(int(tf["id_peaje"])))
                if self.tf_cat.findData(tf["categoria"]) >= 0:
                    self.tf_cat.setCurrentIndex(self.tf_cat.findData(tf["categoria"]))
                self.tf_val.setText(str(tf["valor_cop"]))
                self.tf_vig.setText(str(tf["fecha_vigencia"]))
                self.tf_fuente.setText(str(tf["fuente"]))
                self._actualizando_ui = False
                self._form_dirty["tarifas_peaje"] = False
                self._seleccion_crud["tarifas_peaje"] = tfid
                self._actualizar_botones_crud("tarifas_peaje")

        def _limpiar_form_tarifa(self):
            self._actualizando_ui = True
            self.tf_id.setReadOnly(False)
            self.tf_id.setText("")
            self.tf_val.setText("")
            self.tf_vig.setText("2026-01-16")
            self.tf_fuente.setText("USUARIO_GUI")
            self._actualizando_ui = False
            self._form_dirty["tarifas_peaje"] = False
            self._seleccion_crud["tarifas_peaje"] = None
            self.tabla_tarifas.clearSelection()
            self._actualizar_botones_crud("tarifas_peaje")

        def _cargar_tramo_peaje_en_formulario(self, item):
            fila = item.row()
            ok_t, tid = convertir_entero_estricto(self.tabla_tramo_peajes.item(fila, 0).text())
            ok_p, pid = convertir_entero_estricto(self.tabla_tramo_peajes.item(fila, 2).text())
            if ok_t and ok_p:
                if self.tp_tramo.findData(tid) >= 0:
                    self.tp_tramo.setCurrentIndex(self.tp_tramo.findData(tid))
                if self.tp_peaje.findData(pid) >= 0:
                    self.tp_peaje.setCurrentIndex(self.tp_peaje.findData(pid))
                self.tp_orden.setText(self.tabla_tramo_peajes.item(fila, 4).text())
                self._seleccion_crud["tramo_peajes"] = (tid, pid)
                self._actualizar_botones_crud("tramo_peajes")

        def _limpiar_form_tramo_peaje(self):
            self.tp_orden.setText("1")
            self._seleccion_crud["tramo_peajes"] = None
            self.tabla_tramo_peajes.clearSelection()
            self._actualizar_botones_crud("tramo_peajes")

        def _cargar_perfil_en_formulario(self, item):
            fila = item.row()
            grafo = self.ctrl.obtener_snapshot_grafo()
            ok_i, pid = convertir_entero_estricto(self.tabla_perfiles.item(fila, 0).text())
            if ok_i and pid in grafo.perfiles:
                pf = grafo.perfiles[pid]
                self._actualizando_ui = True
                self.pf_id.setText(str(pid))
                self.pf_id.setReadOnly(True)
                self.pf_nombre.setText(str(pf["nombre"]))
                if self.pf_comb.findData(int(pf["id_combustible"])) >= 0:
                    self.pf_comb.setCurrentIndex(self.pf_comb.findData(int(pf["id_combustible"])))
                self.pf_rend.setText(str(pf["rendimiento_km_l"]))
                if self.pf_cat.findData(pf["categoria_peaje_sugerida"]) >= 0:
                    self.pf_cat.setCurrentIndex(self.pf_cat.findData(pf["categoria_peaje_sugerida"]))
                self.pf_fuente.setText(str(pf["fuente_rendimiento"]))
                if self.pf_activo.findData(int(pf["activo"])) >= 0:
                    self.pf_activo.setCurrentIndex(self.pf_activo.findData(int(pf["activo"])))
                self._actualizando_ui = False
                self._form_dirty["perfiles_vehiculares"] = False
                self._seleccion_crud["perfiles_vehiculares"] = pid
                self._actualizar_botones_crud("perfiles_vehiculares")

        def _limpiar_form_perfil(self):
            self._actualizando_ui = True
            self.pf_id.setReadOnly(False)
            self.pf_id.setText("")
            self.pf_nombre.setText("")
            self.pf_rend.setText("")
            self.pf_fuente.setText("ESTIMACION_TECNICA")
            self._actualizando_ui = False
            self._form_dirty["perfiles_vehiculares"] = False
            self._seleccion_crud["perfiles_vehiculares"] = None
            self.tabla_perfiles.clearSelection()
            self._actualizar_botones_crud("perfiles_vehiculares")

        def _cargar_combustible_en_formulario(self, item):
            fila = item.row()
            grafo = self.ctrl.obtener_snapshot_grafo()
            ok_i, cid = convertir_entero_estricto(self.tabla_combustibles.item(fila, 0).text())
            if ok_i and cid in grafo.combustibles:
                cb = grafo.combustibles[cid]
                self._actualizando_ui = True
                self.cb_id.setText(str(cid))
                self.cb_id.setReadOnly(True)
                self.cb_nombre.setText(str(cb["nombre"]))
                self.cb_galon.setText("")
                self.cb_litro.setText(str(round(float(cb["precio_cop_litro"]), 2)))
                if self.cb_unidad.findData(cb["unidad_origen"]) >= 0:
                    self.cb_unidad.setCurrentIndex(self.cb_unidad.findData(cb["unidad_origen"]))
                self.cb_fecha.setText(str(cb["fecha_actualizacion"]))
                self.cb_fuente.setText(str(cb["fuente"]))
                if self.cb_est.findData(cb["estado_dato"]) >= 0:
                    self.cb_est.setCurrentIndex(self.cb_est.findData(cb["estado_dato"]))
                self._actualizando_ui = False
                self._form_dirty["combustibles"] = False
                self._seleccion_crud["combustibles"] = cid
                self._actualizar_botones_crud("combustibles")

        def _limpiar_form_combustible(self):
            self._actualizando_ui = True
            self.cb_id.setReadOnly(False)
            self.cb_id.setText("")
            self.cb_nombre.setText("")
            self.cb_galon.setText("")
            self.cb_litro.setText("")
            self.cb_fecha.setText(datetime.datetime.now().strftime("%Y-%m-%d"))
            self.cb_fuente.setText("CREG / MinMinas")
            self._actualizando_ui = False
            self._form_dirty["combustibles"] = False
            self._seleccion_crud["combustibles"] = None
            self.tabla_combustibles.clearSelection()
            self._actualizar_botones_crud("combustibles")

        def _convertir_galon_en_form(self):
            ok_g, gal = convertir_flotante_estricto(self.cb_galon.text())
            if ok_g and gal > 0.0:
                litro = convertir_galon_us_a_litro(gal)
                self.cb_litro.setText(str(round(litro, 2)))
                idx_g = self.cb_unidad.findData("GALON_US")
                if idx_g >= 0:
                    self.cb_unidad.setCurrentIndex(idx_g)
                self._mostrar_toast(
                    "Conversion aplicada: " + str(gal) + " COP/gal -> " + str(round(litro, 2)) + " COP/L"
                )
            else:
                self._mostrar_alerta(
                    "aviso",
                    "Conversion Galon US a Litro",
                    "Ingrese un precio valido y mayor a 0 en COP/galon US para realizar la conversion.",
                )

        # --- Acciones CRUD unificadas (siempre via ControladorPERA) ---
        def _texto_amigable_resultado(self, codigo):
            """Traduce codigos internos de resultado a mensajes claros para el usuario final."""
            mapa = {
                "REGISTRO_EXITOSO": "Registro guardado correctamente",
                "MODIFICACION_EXITOSA": "Cambios actualizados correctamente",
                "ELIMINACION_EXITOSA": "Registro eliminado correctamente",
                "DUPLICADO": "Ya existe un registro con los mismos datos",
                "NO_ENCONTRADO": "El registro seleccionado ya no existe",
                "ELIMINACION_RESTRINGIDA": "No se puede eliminar porque esta siendo utilizado por otros registros",
                "CONFLICTO_IDENTIDAD": "Hubo un conflicto con un registro existente",
                "CONFLICTO_CONCURRENTE": "El registro fue modificado recientemente desde otra ventana",
                "CONFLICTO_ELIMINACION_CONCURRENTE": "El registro fue eliminado recientemente",
                "ERROR": "No se pudo completar la operacion en este momento",
            }
            return mapa.get(str(codigo), "Operacion procesada")

        def _aplicar_resultado_crud(self, entidad, res, limpiar_fn=None, accion_txt="Operacion"):
            """Procesa la respuesta definitiva mostrando avisos claros para el usuario final."""
            cod_res = str(res["resultado"])
            txt_res = self._texto_amigable_resultado(cod_res)
            escritura_ok = bool(res.get("escritura_confirmada", res.get("exito", False)))
            sync_pend = bool(res.get("sincronizacion_pendiente", False))
            if escritura_ok:
                self._form_dirty[entidad] = False
                if limpiar_fn is not None:
                    limpiar_fn()
                if sync_pend:
                    self._registrar_evento_sync(
                        str(accion_txt) + " guardada; la pantalla se actualizara en breve."
                    )
                    self._mostrar_toast(
                        str(accion_txt) + " guardada. La vista se actualizara automaticamente en un momento."
                    )
                else:
                    self.refrescar_toda_la_ui(recalcular_ruta=(self._ultima_comp is not None))
                    if self.ctrl.modo_actual == "PERSISTENTE":
                        self._registrar_evento_sync(str(accion_txt) + ": " + txt_res + ".")
                    self._mostrar_toast(str(accion_txt) + ": " + txt_res + ".")
            else:
                det_extra = ""
                det = res.get("detalle")
                if isinstance(det, dict) and str(det.get("mensaje", "")).strip() != "":
                    det_extra = "\n" + str(det.get("mensaje"))
                self._mostrar_alerta(
                    "aviso",
                    "No se pudo completar: " + str(accion_txt),
                    txt_res + "." + det_extra,
                )

        def _leer_payload_ciudad(self, exigir_id=False):
            errores = []
            id_txt = self.c_id.text().strip()
            ok_id, cid = convertir_entero_estricto(id_txt)
            if id_txt != "" and (not ok_id):
                errores.append("• El ID de ciudad debe ser un numero entero valido (o dejarse vacio).")
            elif exigir_id and (not ok_id):
                errores.append("• Seleccione una ciudad de la tabla.")

            nombre = self.c_nombre.text().strip()
            depto = self.c_depto.text().strip()
            fuente = self.c_fuente.text().strip()
            if nombre == "":
                errores.append("• El Nombre de la ciudad es obligatorio.")
            if depto == "":
                errores.append("• El Departamento es obligatorio.")
            if fuente == "":
                errores.append("• La Fuente de coordenadas es obligatoria.")

            ok_lat, lat = convertir_flotante_estricto(self.c_lat.text().strip())
            ok_lon, lon = convertir_flotante_estricto(self.c_lon.text().strip())
            if not ok_lat:
                errores.append("• La Latitud debe ser un numero decimal valido (ej. 4.6097).")
            if not ok_lon:
                errores.append("• La Longitud debe ser un numero decimal valido (ej. -74.0817).")
            if ok_lat and ok_lon and (not es_coordenada_colombia(lat, lon)):
                errores.append("• Las coordenadas deben estar dentro de Colombia (Lat [-4.5..13.8], Lon [-82.0..-66.5]).")

            datos = {
                "nombre": nombre,
                "departamento": depto,
                "tipo_vertice": str(self.c_tipo.currentData()),
                "latitud": lat,
                "longitud": lon,
                "estado_conectividad": str(self.c_con.currentData()),
                "fuente_coordenadas": fuente,
                "activo": int(self.c_activo.currentData()),
            }
            if ok_id and cid != 0:
                datos["id_ciudad"] = cid
            return (len(errores) == 0, datos, "\n".join(errores))

        def _crud_crear_ciudad(self):
            val, datos, err = self._leer_payload_ciudad(False)
            if not val:
                self._mostrar_alerta("aviso", "Validacion de Ciudad", "Corrija los siguientes campos:\n" + err)
            else:
                self._ejecutar_crud_con_carga(
                    "ciudades",
                    "Creacion de ciudad",
                    lambda: self.ctrl.crear_registro("ciudades", datos),
                    self._limpiar_form_ciudad,
                )

        def _crud_actualizar_ciudad(self):
            cid = self._seleccion_crud.get("ciudades")
            if cid is None:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero una ciudad de la tabla para actualizar.")
            else:
                val, datos, err = self._leer_payload_ciudad(True)
                if not val:
                    self._mostrar_alerta("aviso", "Validacion de Ciudad", "Corrija los siguientes campos:\n" + err)
                else:
                    self._ejecutar_crud_con_carga(
                        "ciudades",
                        "Actualizacion de ciudad",
                        lambda: self.ctrl.actualizar_registro("ciudades", cid, datos),
                        None,
                    )

        def _crud_toggle_ciudad(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            cid = self._seleccion_crud.get("ciudades")
            if cid is None or cid not in grafo.ciudades:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero una ciudad de la tabla para activar o desactivar.")
            else:
                act_actual = int(grafo.ciudades[cid]["activo"])
                nuevo = 0
                if act_actual == 0:
                    nuevo = 1
                self._ejecutar_crud_con_carga(
                    "ciudades",
                    "Cambio de estado de ciudad",
                    lambda: self.ctrl.cambiar_estado_activo("ciudades", cid, nuevo),
                    None,
                )

        def _crud_eliminar_ciudad(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            cid = self._seleccion_crud.get("ciudades")
            if cid is None or cid not in grafo.ciudades:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero una ciudad de la tabla para eliminar.")
            else:
                nom = str(grafo.ciudades[cid]["nombre"])
                if self._confirmar_accion(
                    "Confirmar eliminacion de ciudad",
                    "Desea eliminar la ciudad '" + nom + "' (ID " + str(cid) + ")?",
                ):
                    self._ejecutar_crud_con_carga(
                        "ciudades",
                        "Eliminacion de ciudad",
                        lambda: self.ctrl.eliminar_registro("ciudades", cid),
                        self._limpiar_form_ciudad,
                    )

        def _leer_payload_tramo(self, exigir_id=False):
            errores = []
            id_txt = self.t_id.text().strip()
            ok_id, tid = convertir_entero_estricto(id_txt)
            if id_txt != "" and (not ok_id):
                errores.append("• El ID de tramo debe ser un numero entero valido (o dejarse vacio).")
            elif exigir_id and (not ok_id):
                errores.append("• Seleccione un tramo de la tabla.")

            id_o = self.t_orig.currentData()
            id_d = self.t_dest.currentData()
            corredor = self.t_corredor.text().strip()
            fuente = self.t_fuente.text().strip()
            ok_d, km = convertir_flotante_estricto(self.t_dist.text().strip())
            ok_t, tm = convertir_flotante_estricto(self.t_tiem.text().strip())

            if id_o is None or id_d is None:
                errores.append("• Debe seleccionar Ciudad Origen y Ciudad Destino.")
            elif int(id_o) == int(id_d):
                errores.append("• La Ciudad Origen y la Ciudad Destino del tramo deben ser diferentes.")
            if corredor == "":
                errores.append("• El nombre del Corredor vial es obligatorio.")
            if (not ok_d) or km <= 0.0:
                errores.append("• La Distancia (km) debe ser un numero mayor a 0.")
            if (not ok_t) or tm <= 0.0:
                errores.append("• El Tiempo (min) debe ser un numero mayor a 0 (puede usar 'Estimar tiempo INVIAS').")
            if fuente == "":
                errores.append("• La Fuente de datos es obligatoria.")

            datos = {
                "id_origen": id_o,
                "id_destino": id_d,
                "nombre_corredor": corredor,
                "tipo_via": str(self.t_tipo_via.currentData()),
                "distancia_km": km,
                "tiempo_estimado_min": tm,
                "fuente_datos": fuente,
                "estado_dato": str(self.t_estado.currentData()),
                "activo": int(self.t_activo.currentData()),
            }
            if ok_id and tid != 0:
                datos["id_tramo"] = tid
            return (len(errores) == 0, datos, "\n".join(errores))

        def _crud_crear_tramo(self):
            val, datos, err = self._leer_payload_tramo(False)
            if not val:
                self._mostrar_alerta("aviso", "Validacion de Tramo Vial", "Corrija los siguientes campos:\n" + err)
            else:
                es_bidir = self.t_bidir.isChecked()

                def _op_crear_tramo():
                    res_t = self.ctrl.crear_registro("tramos_viales", datos)
                    if res_t["exito"] and es_bidir:
                        datos_inv = dict(datos)
                        if "id_tramo" in datos_inv:
                            if int(datos_inv["id_tramo"]) > 0:
                                datos_inv["id_tramo"] = int(datos_inv["id_tramo"]) + 1
                            else:
                                del datos_inv["id_tramo"]
                        datos_inv["id_origen"] = datos["id_destino"]
                        datos_inv["id_destino"] = datos["id_origen"]
                        self.ctrl.crear_registro("tramos_viales", datos_inv)
                    return res_t

                self._ejecutar_crud_con_carga(
                    "tramos_viales",
                    "Creacion de tramo vial",
                    _op_crear_tramo,
                    self._limpiar_form_tramo,
                )

        def _crud_actualizar_tramo(self):
            tid = self._seleccion_crud.get("tramos_viales")
            if tid is None:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un tramo de la tabla para actualizar.")
            else:
                val, datos, err = self._leer_payload_tramo(True)
                if not val:
                    self._mostrar_alerta("aviso", "Validacion de Tramo Vial", "Corrija los siguientes campos:\n" + err)
                else:
                    self._ejecutar_crud_con_carga(
                        "tramos_viales",
                        "Actualizacion de tramo vial",
                        lambda: self.ctrl.actualizar_registro("tramos_viales", tid, datos),
                        None,
                    )

        def _crud_toggle_tramo(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            tid = self._seleccion_crud.get("tramos_viales")
            if tid is None or tid not in grafo.tramos:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un tramo de la tabla para activar o desactivar.")
            else:
                nuevo = 0
                if int(grafo.tramos[tid]["activo"]) == 0:
                    nuevo = 1
                self._ejecutar_crud_con_carga(
                    "tramos_viales",
                    "Cambio de estado de tramo vial",
                    lambda: self.ctrl.cambiar_estado_activo("tramos_viales", tid, nuevo),
                    None,
                )

        def _crud_eliminar_tramo(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            tid = self._seleccion_crud.get("tramos_viales")
            if tid is None or tid not in grafo.tramos:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un tramo de la tabla para eliminar.")
            else:
                corr = str(grafo.tramos[tid]["nombre_corredor"])
                if self._confirmar_accion(
                    "Confirmar eliminacion de tramo",
                    "Desea eliminar el tramo '" + corr + "' (ID " + str(tid) + ")?",
                ):
                    self._ejecutar_crud_con_carga(
                        "tramos_viales",
                        "Eliminacion de tramo vial",
                        lambda: self.ctrl.eliminar_registro("tramos_viales", tid),
                        self._limpiar_form_tramo,
                    )

        def _leer_payload_peaje(self, exigir_id=False):
            errores = []
            id_txt = self.p_id.text().strip()
            ok_id, pid = convertir_entero_estricto(id_txt)
            if id_txt != "" and (not ok_id):
                errores.append("• El ID de peaje debe ser un numero entero valido (o dejarse vacio).")
            elif exigir_id and (not ok_id):
                errores.append("• Seleccione un peaje de la tabla.")

            nombre = self.p_nombre.text().strip()
            depto = self.p_depto.text().strip()
            corr = self.p_corr.text().strip()
            conc = self.p_conc.text().strip()
            fuente = self.p_fuente.text().strip()
            if nombre == "":
                errores.append("• El Nombre del peaje es obligatorio.")
            if depto == "":
                errores.append("• El Departamento es obligatorio.")
            if corr == "":
                errores.append("• El Corredor vial es obligatorio.")
            if conc == "":
                errores.append("• La Concesion es obligatoria.")
            if fuente == "":
                errores.append("• La Fuente es obligatoria.")

            lat_txt = self.p_lat.text().strip()
            lon_txt = self.p_lon.text().strip()
            lat_v = None
            lon_v = None
            if lat_txt != "" or lon_txt != "":
                ok_la, la_n = convertir_flotante_estricto(lat_txt)
                ok_lo, lo_n = convertir_flotante_estricto(lon_txt)
                if (not ok_la) or (not ok_lo):
                    errores.append("• Si ingresa coordenadas del peaje, tanto Latitud como Longitud deben ser numeros validos.")
                elif not es_coordenada_colombia(la_n, lo_n):
                    errores.append("• Las coordenadas del peaje estan fuera de Colombia (Lat [-4.5..13.8], Lon [-82.0..-66.5]).")
                else:
                    lat_v = la_n
                    lon_v = lo_n

            datos = {
                "nombre": nombre,
                "departamento": depto,
                "corredor_vial": corr,
                "concesion": conc,
                "latitud": lat_v,
                "longitud": lon_v,
                "sentido_cobro": str(self.p_sent.currentData()),
                "fuente": fuente,
                "estado_dato": str(self.p_est.currentData()),
                "activo": int(self.p_activo.currentData()),
            }
            if ok_id and pid != 0:
                datos["id_peaje"] = pid
            return (len(errores) == 0, datos, "\n".join(errores))

        def _crud_crear_peaje(self):
            val, datos, err = self._leer_payload_peaje(False)
            if not val:
                self._mostrar_alerta("aviso", "Validacion de Peaje", "Corrija los siguientes campos:\n" + err)
            else:
                self._ejecutar_crud_con_carga(
                    "peajes",
                    "Creacion de peaje",
                    lambda: self.ctrl.crear_registro("peajes", datos),
                    self._limpiar_form_peaje,
                )

        def _crud_actualizar_peaje(self):
            pid = self._seleccion_crud.get("peajes")
            if pid is None:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un peaje de la tabla para actualizar.")
            else:
                val, datos, err = self._leer_payload_peaje(True)
                if not val:
                    self._mostrar_alerta("aviso", "Validacion de Peaje", "Corrija los siguientes campos:\n" + err)
                else:
                    self._ejecutar_crud_con_carga(
                        "peajes",
                        "Actualizacion de peaje",
                        lambda: self.ctrl.actualizar_registro("peajes", pid, datos),
                        None,
                    )

        def _crud_toggle_peaje(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            pid = self._seleccion_crud.get("peajes")
            if pid is None or pid not in grafo.peajes:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un peaje de la tabla para activar o desactivar.")
            else:
                nuevo = 0
                if int(grafo.peajes[pid]["activo"]) == 0:
                    nuevo = 1
                self._ejecutar_crud_con_carga(
                    "peajes",
                    "Cambio de estado de peaje",
                    lambda: self.ctrl.cambiar_estado_activo("peajes", pid, nuevo),
                    None,
                )

        def _crud_eliminar_peaje(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            pid = self._seleccion_crud.get("peajes")
            if pid is None or pid not in grafo.peajes:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un peaje de la tabla para eliminar.")
            else:
                nom = str(grafo.peajes[pid]["nombre"])
                if self._confirmar_accion(
                    "Confirmar eliminacion de peaje",
                    "Desea eliminar el peaje '" + nom + "' (ID " + str(pid) + ")?",
                ):
                    self._ejecutar_crud_con_carga(
                        "peajes",
                        "Eliminacion de peaje",
                        lambda: self.ctrl.eliminar_registro("peajes", pid),
                        self._limpiar_form_peaje,
                    )

        def _leer_payload_tarifa(self, exigir_id=False):
            errores = []
            id_txt = self.tf_id.text().strip()
            ok_id, tfid = convertir_entero_estricto(id_txt)
            if id_txt != "" and (not ok_id):
                errores.append("• El ID de tarifa debe ser un numero entero valido (o dejarse vacio).")
            elif exigir_id and (not ok_id):
                errores.append("• Seleccione una tarifa de la tabla.")

            id_p = self.tf_peaje.currentData()
            ok_v, val = convertir_flotante_estricto(self.tf_val.text().strip())
            vig = self.tf_vig.text().strip()
            fuente = self.tf_fuente.text().strip()

            if id_p is None:
                errores.append("• Debe seleccionar un Peaje.")
            if (not ok_v) or (not (val >= 0.0 or abs(val - (-1.0)) <= 1e-6)):
                errores.append("• El Valor COP debe ser un numero >= 0 (o -1 para marcar pendiente de validacion).")
            if vig == "":
                errores.append("• La Fecha de vigencia es obligatoria (ej. 2026-01-16).")
            if fuente == "":
                errores.append("• La Fuente es obligatoria.")

            datos = {
                "id_peaje": id_p,
                "categoria": str(self.tf_cat.currentData()),
                "valor_cop": val,
                "fecha_vigencia": vig,
                "fuente": fuente,
            }
            if ok_id and tfid != 0:
                datos["id_tarifa"] = tfid
            return (len(errores) == 0, datos, "\n".join(errores))

        def _crud_crear_tarifa(self):
            val, datos, err = self._leer_payload_tarifa(False)
            if not val:
                self._mostrar_alerta("aviso", "Validacion de Tarifa", "Corrija los siguientes campos:\n" + err)
            else:
                self._ejecutar_crud_con_carga(
                    "tarifas_peaje",
                    "Creacion de tarifa",
                    lambda: self.ctrl.crear_registro("tarifas_peaje", datos),
                    self._limpiar_form_tarifa,
                )

        def _crud_actualizar_tarifa(self):
            tfid = self._seleccion_crud.get("tarifas_peaje")
            if tfid is None:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero una tarifa de la tabla para actualizar.")
            else:
                val, datos, err = self._leer_payload_tarifa(True)
                if not val:
                    self._mostrar_alerta("aviso", "Validacion de Tarifa", "Corrija los siguientes campos:\n" + err)
                else:
                    self._ejecutar_crud_con_carga(
                        "tarifas_peaje",
                        "Actualizacion de tarifa",
                        lambda: self.ctrl.actualizar_registro("tarifas_peaje", tfid, datos),
                        None,
                    )

        def _crud_eliminar_tarifa(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            tfid = self._seleccion_crud.get("tarifas_peaje")
            if tfid is None or tfid not in grafo.tarifas:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero una tarifa de la tabla para eliminar.")
            else:
                tf = grafo.tarifas[tfid]
                if self._confirmar_accion(
                    "Confirmar eliminacion de tarifa",
                    "Desea eliminar la tarifa ID " + str(tfid) + " (Categoria " + str(tf["categoria"]) + ")?",
                ):
                    self._ejecutar_crud_con_carga(
                        "tarifas_peaje",
                        "Eliminacion de tarifa",
                        lambda: self.ctrl.eliminar_registro("tarifas_peaje", tfid),
                        self._limpiar_form_tarifa,
                    )

        def _crud_asociar_tramo_peaje(self):
            tid = self.tp_tramo.currentData()
            pid = self.tp_peaje.currentData()
            ok_o, ord_v = convertir_entero_estricto(self.tp_orden.text().strip())
            errores = []
            if tid is None:
                errores.append("• Debe seleccionar un Tramo dirigido.")
            if pid is None:
                errores.append("• Debe seleccionar un Peaje.")
            if (not ok_o) or ord_v < 1:
                errores.append("• El Orden en tramo debe ser un numero entero >= 1.")
            if len(errores) > 0:
                self._mostrar_alerta("aviso", "Validacion de Asociacion", "Corrija los siguientes campos:\n" + "\n".join(errores))
            else:
                self._ejecutar_crud_con_carga(
                    "tramo_peajes",
                    "Asociacion tramo-peaje",
                    lambda: self.ctrl.crear_registro(
                        "tramo_peajes",
                        {"id_tramo": int(tid), "id_peaje": int(pid), "orden_en_tramo": int(ord_v)},
                    ),
                    self._limpiar_form_tramo_peaje,
                )

        def _crud_desasociar_tramo_peaje(self):
            sel = self._seleccion_crud.get("tramo_peajes")
            if sel is None:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero una asociacion de la tabla para desasociar.")
            else:
                tid, pid = sel
                if self._confirmar_accion(
                    "Confirmar desasociacion",
                    "Desea desasociar el peaje ID " + str(pid) + " del tramo ID " + str(tid) + "?",
                ):
                    self._ejecutar_crud_con_carga(
                        "tramo_peajes",
                        "Desasociacion tramo-peaje",
                        lambda: self.ctrl.eliminar_registro(
                            "tramo_peajes", {"id_tramo": int(tid), "id_peaje": int(pid)}
                        ),
                        self._limpiar_form_tramo_peaje,
                    )

        def _leer_payload_perfil(self, exigir_id=False):
            errores = []
            id_txt = self.pf_id.text().strip()
            ok_id, pid = convertir_entero_estricto(id_txt)
            if id_txt != "" and (not ok_id):
                errores.append("• El ID de perfil debe ser un numero entero valido (o dejarse vacio).")
            elif exigir_id and (not ok_id):
                errores.append("• Seleccione un perfil de la tabla.")

            nombre = self.pf_nombre.text().strip()
            id_c = self.pf_comb.currentData()
            ok_r, rnd = convertir_flotante_estricto(self.pf_rend.text().strip())
            fuente = self.pf_fuente.text().strip()

            if nombre == "":
                errores.append("• El Nombre del perfil vehicular es obligatorio.")
            if id_c is None:
                errores.append("• Debe seleccionar un Combustible.")
            if (not ok_r) or rnd <= 0.0:
                errores.append("• El Rendimiento (km/L) debe ser un numero mayor a 0.")
            if fuente == "":
                errores.append("• La Fuente del rendimiento es obligatoria.")

            datos = {
                "nombre": nombre,
                "id_combustible": id_c,
                "rendimiento_km_l": rnd,
                "categoria_peaje_sugerida": str(self.pf_cat.currentData()),
                "fuente_rendimiento": fuente,
                "activo": int(self.pf_activo.currentData()),
            }
            if ok_id and pid != 0:
                datos["id_perfil"] = pid
            return (len(errores) == 0, datos, "\n".join(errores))

        def _crud_crear_perfil(self):
            val, datos, err = self._leer_payload_perfil(False)
            if not val:
                self._mostrar_alerta("aviso", "Validacion de Perfil Vehicular", "Corrija los siguientes campos:\n" + err)
            else:
                self._ejecutar_crud_con_carga(
                    "perfiles_vehiculares",
                    "Creacion de perfil",
                    lambda: self.ctrl.crear_registro("perfiles_vehiculares", datos),
                    self._limpiar_form_perfil,
                )

        def _crud_actualizar_perfil(self):
            pid = self._seleccion_crud.get("perfiles_vehiculares")
            if pid is None:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un perfil de la tabla para actualizar.")
            else:
                val, datos, err = self._leer_payload_perfil(True)
                if not val:
                    self._mostrar_alerta("aviso", "Validacion de Perfil Vehicular", "Corrija los siguientes campos:\n" + err)
                else:
                    self._ejecutar_crud_con_carga(
                        "perfiles_vehiculares",
                        "Actualizacion de perfil",
                        lambda: self.ctrl.actualizar_registro("perfiles_vehiculares", pid, datos),
                        None,
                    )

        def _crud_toggle_perfil(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            pid = self._seleccion_crud.get("perfiles_vehiculares")
            if pid is None or pid not in grafo.perfiles:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un perfil de la tabla para activar o desactivar.")
            else:
                nuevo = 0
                if int(grafo.perfiles[pid]["activo"]) == 0:
                    nuevo = 1
                self._ejecutar_crud_con_carga(
                    "perfiles_vehiculares",
                    "Cambio de estado de perfil",
                    lambda: self.ctrl.cambiar_estado_activo("perfiles_vehiculares", pid, nuevo),
                    None,
                )

        def _crud_eliminar_perfil(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            pid = self._seleccion_crud.get("perfiles_vehiculares")
            if pid is None or pid not in grafo.perfiles:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un perfil de la tabla para eliminar.")
            else:
                nom = str(grafo.perfiles[pid]["nombre"])
                if self._confirmar_accion(
                    "Confirmar eliminacion de perfil",
                    "Desea eliminar el perfil vehicular '" + nom + "' (ID " + str(pid) + ")?",
                ):
                    self._ejecutar_crud_con_carga(
                        "perfiles_vehiculares",
                        "Eliminacion de perfil",
                        lambda: self.ctrl.eliminar_registro("perfiles_vehiculares", pid),
                        self._limpiar_form_perfil,
                    )

        def _leer_payload_combustible(self, exigir_id=False):
            errores = []
            id_txt = self.cb_id.text().strip()
            ok_id, cid = convertir_entero_estricto(id_txt)
            if id_txt != "" and (not ok_id):
                errores.append("• El ID de combustible debe ser un numero entero valido (o dejarse vacio).")
            elif exigir_id and (not ok_id):
                errores.append("• Seleccione un combustible de la tabla.")

            nombre = self.cb_nombre.text().strip()
            ok_p, pr = convertir_flotante_estricto(self.cb_litro.text().strip())
            fecha = self.cb_fecha.text().strip()
            fuente = self.cb_fuente.text().strip()

            if nombre == "":
                errores.append("• El Nombre del combustible es obligatorio.")
            if (not ok_p) or pr <= 0.0:
                errores.append("• El Precio COP/Litro debe ser un numero mayor a 0.")
            if fecha == "":
                errores.append("• La Fecha de actualizacion es obligatoria (ej. 2026-11-24).")
            if fuente == "":
                errores.append("• La Fuente es obligatoria.")

            datos = {
                "nombre": nombre,
                "precio_cop_litro": pr,
                "unidad_origen": str(self.cb_unidad.currentData()),
                "fecha_actualizacion": fecha,
                "fuente": fuente,
                "estado_dato": str(self.cb_est.currentData()),
            }
            if ok_id and cid != 0:
                datos["id_combustible"] = cid
            return (len(errores) == 0, datos, "\n".join(errores))

        def _crud_crear_combustible(self):
            val, datos, err = self._leer_payload_combustible(False)
            if not val:
                self._mostrar_alerta("aviso", "Validacion de Combustible", "Corrija los siguientes campos:\n" + err)
            else:
                self._ejecutar_crud_con_carga(
                    "combustibles",
                    "Creacion de combustible",
                    lambda: self.ctrl.crear_registro("combustibles", datos),
                    self._limpiar_form_combustible,
                )

        def _crud_actualizar_combustible(self):
            cid = self._seleccion_crud.get("combustibles")
            if cid is None:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un combustible de la tabla para actualizar.")
            else:
                val, datos, err = self._leer_payload_combustible(True)
                if not val:
                    self._mostrar_alerta("aviso", "Validacion de Combustible", "Corrija los siguientes campos:\n" + err)
                else:
                    self._ejecutar_crud_con_carga(
                        "combustibles",
                        "Actualizacion de combustible",
                        lambda: self.ctrl.actualizar_registro("combustibles", cid, datos),
                        None,
                    )

        def _crud_eliminar_combustible(self):
            grafo = self.ctrl.obtener_snapshot_grafo()
            cid = self._seleccion_crud.get("combustibles")
            if cid is None or cid not in grafo.combustibles:
                self._mostrar_alerta("aviso", "Seleccion Requerida", "Seleccione primero un combustible de la tabla para eliminar.")
            else:
                nom = str(grafo.combustibles[cid]["nombre"])
                if self._confirmar_accion(
                    "Confirmar eliminacion de combustible",
                    "Desea eliminar el combustible '" + nom + "' (ID " + str(cid) + ")?",
                ):
                    self._ejecutar_crud_con_carga(
                        "combustibles",
                        "Eliminacion de combustible",
                        lambda: self.ctrl.eliminar_registro("combustibles", cid),
                        self._limpiar_form_combustible,
                    )

        # --- Servicio, Guardar Lote Temporal, Exportacion CSV y Sincronizacion ---
        def _aplicar_estado_servicio_ui(self, est):
            """Aplica en hilo principal Qt el estado de conexion en lenguaje natural."""
            self._refresco_srv_en_curso = False
            if (not self._sesion_cerrada) and isinstance(est, dict):
                h = est.get("health", {})
                c = est.get("cola", {})
                est_txt = str(h.get("estado", ""))
                if est_txt in ("OK", "INICIANDO_GRACIA"):
                    pend = int(c.get("pendientes", 0))
                    self.lbl_estado_servicio_det.setText(
                        "Estado: Conectado y al dia | Cambios en espera: " + str(pend)
                    )
                else:
                    self.lbl_estado_servicio_det.setText(
                        "Estado: Sin conexion temporal (tus datos en pantalla siguen disponibles)"
                    )

        def refrescar_estado_servicio(self):
            """Actualiza el panel de estado del backend sin bloquear el hilo principal Qt."""
            if self._operaciones_sincronas or self.ctrl.modo_actual != "PERSISTENTE":
                est = self.ctrl.consultar_estado_servicio()
                self._aplicar_estado_servicio_ui(est)
            elif not self._refresco_srv_en_curso:
                self._refresco_srv_en_curso = True
                self.lbl_estado_servicio_det.setText("Comprobando conexion...")

                def _worker_srv():
                    est_bg = None
                    try:
                        est_bg = self.ctrl.consultar_estado_servicio()
                    except Exception:
                        est_bg = {
                            "health": {"estado": "ERROR_CONEXION", "state_cpp": "?", "state_py": "?"},
                            "cola": {"pendientes": 0},
                            "revision_sincronizada": self.ctrl.ultima_revision_sincronizada,
                            "revision_remota": self.ctrl.ultima_revision_sincronizada,
                        }
                    self.puente_srv.senal_estado.emit(est_bg)

                hilo_srv = threading.Thread(target=_worker_srv, daemon=True)
                hilo_srv.start()

        def _formatear_resumen_guardado(self, res):
            """Construye el resumen legible en espanol natural del guardado de cambios."""
            est_txt = self._texto_amigable_resultado(res.get("resultado", "ERROR"))
            lineas = [
                "Estado: " + est_txt,
                "Nuevos registros guardados: " + str(res["insertados"]),
                "Registros actualizados: " + str(res["actualizados"]),
                "Registros sin cambios: " + str(res["identicos"]),
            ]
            if len(res["conflictos"]) > 0:
                lineas.append("Conflictos detectados: " + str(len(res["conflictos"])))
            if len(res["errores"]) > 0:
                lineas.append("Avisos adicionales: " + str(len(res["errores"])))
            lineas.append("Puedes seguir trabajando en esta sesion con normalidad.")
            return "\n".join(lineas)

        def _mostrar_resultado_lote_ui(self, res):
            """Renderiza resumen del guardado y notifica al usuario en lenguaje natural."""
            self.txt_resumen_lote.setPlainText(self._formatear_resumen_guardado(res))
            if res["exito"]:
                self._mostrar_toast(
                    "Datos guardados correctamente ("
                    + str(res["insertados"])
                    + " nuevos, "
                    + str(res["actualizados"])
                    + " actualizados)."
                )
            else:
                self._mostrar_alerta(
                    "aviso",
                    "Guardar datos",
                    self._texto_amigable_resultado(res.get("resultado", "ERROR")) + ".",
                )

        def _on_click_guardar_lote_temporal(self):
            """Ejecuta 'Guardar datos' en modo TEMPORAL protegiendo escrituras CRUD durante el envio."""
            if self._guardado_lote_en_curso:
                self._mostrar_toast("Ya hay un guardado masivo en curso...")
            elif self._operaciones_sincronas:
                self._establecer_bloqueo_escritura_lote(True)
                try:
                    res = self.guardar_lote_temporal_desde_ui()
                finally:
                    self._establecer_bloqueo_escritura_lote(False)
                    self._configurar_visibilidad_modo()
                self._mostrar_resultado_lote_ui(res)
            else:
                self._establecer_bloqueo_escritura_lote(True)

                def _al_fin(res):
                    self._establecer_bloqueo_escritura_lote(False)
                    self._configurar_visibilidad_modo()
                    self._mostrar_resultado_lote_ui(res)

                def _al_err(err_s):
                    self._establecer_bloqueo_escritura_lote(False)
                    self._configurar_visibilidad_modo()
                    self._mostrar_alerta("error", "Error en Guardado Masivo", str(err_s))

                self._ejecutar_tarea_con_carga(
                    "Guardando tus cambios...",
                    self.ctrl.guardar_datos_lote_temporal,
                    _al_fin,
                    _al_err,
                )

        def guardar_lote_temporal_desde_ui(self):
            """Invoca guardar_datos_lote_temporal() y renderiza reporte legible en el panel."""
            res = self.ctrl.guardar_datos_lote_temporal()
            self.txt_resumen_lote.setPlainText(self._formatear_resumen_guardado(res))
            return res

        def _formatear_cop_pdf(self, valor):
            """Formatea valores en pesos colombianos con separador de miles legible."""
            ent_v = int(round(float(valor)))
            return "$" + "{:,}".format(ent_v).replace(",", ".") + " COP"

        def _formatear_tiempo_pdf(self, mins):
            """Convierte minutos en formato legible X h Y min."""
            tot = int(round(float(mins)))
            h = tot // 60
            m = tot % 60
            if h > 0:
                return str(h) + " h " + str(m) + " min"
            return str(m) + " min"

        def _nombre_criterio_amigable(self, clave):
            """Devuelve etiqueta clara para cada criterio de ruta."""
            mapa = {
                "TODOS": "Comparar las 3 opciones",
                "DISTANCIA": "Ruta mas corta (distancia)",
                "TIEMPO": "Ruta mas rapida (tiempo)",
                "COSTO": "Ruta mas economica (costo)",
            }
            return mapa.get(str(clave).upper(), str(clave))

        def _nombre_clase_peaje_amigable(self, clase_cod):
            """Traduce codigo de clase fisica de peaje a texto comprensible."""
            mapa = {
                "LIVIANO_2E": "Automovil / Campero / Camioneta (Liviano 2 ejes)",
                "BUS_2E": "Bus o buseta (2 ejes)",
                "CAMION_2E_PEQUENO": "Camion pequeno (2 ejes, menor a 10,1 t)",
                "CAMION_2E_GRANDE": "Camion grande (2 ejes, 10,1 t o mas)",
                "CARGA_3_4E": "Vehiculo de carga (3 o 4 ejes)",
                "CARGA_5E": "Vehiculo de carga (5 ejes)",
                "CARGA_6E_MAS": "Vehiculo de carga pesada (6 o mas ejes)",
            }
            return mapa.get(str(clase_cod).upper(), str(clase_cod))

        def _capturar_widget_mapa_actual_qimage(self):
            """Toma captura directa del widget de mapa visible (online u offline) si tiene contenido valido."""
            img_final = None
            pixmap_cap = None
            try:
                if self._modo_mapa_offline and self.canvas_offline is not None:
                    pixmap_cap = self.canvas_offline.grab()
                elif hasattr(self, "web_view") and self.web_view is not None and self.web_view.isVisible():
                    pixmap_cap = self.web_view.grab()
                if pixmap_cap is not None and (not pixmap_cap.isNull()):
                    img_q = pixmap_cap.toImage()
                    if img_q.width() >= 120 and img_q.height() >= 80 and _contar_colores_muestra_qimage(img_q) > 5:
                        img_final = img_q
            except Exception:
                img_final = None
            return img_final

        def _renderizar_mapa_matplotlib_qimage(self, grafo_snap, comp_mapa, res_act, mostrar_todas):
            """Genera respaldo cartografico vectorial (Matplotlib) como QImage."""
            img_final = None
            try:
                qt_gui = importlib.import_module("PySide6.QtGui")
                mpl_fig = importlib.import_module("matplotlib.figure")
                mpl_agg = importlib.import_module("matplotlib.backends.backend_agg")
                fig_pdf = mpl_fig.Figure(figsize=(7.6, 4.4), dpi=140)
                mpl_agg.FigureCanvasAgg(fig_pdf)
                id_o_m = int(res_act["id_origen"])
                id_d_m = int(res_act["id_destino"])
                self.gen_mapa.dibujar_mapa_vectorial_offline(
                    fig_pdf,
                    grafo_snap,
                    res_act,
                    id_o_m,
                    id_d_m,
                    comparativa_tres=comp_mapa,
                    mostrar_todas_capas=bool(mostrar_todas),
                )
                bio = io.BytesIO()
                fig_pdf.savefig(bio, format="png", bbox_inches="tight", dpi=140)
                raw_png = bio.getvalue()
                if len(raw_png) > 500:
                    img_tmp = qt_gui.QImage()
                    if img_tmp.loadFromData(raw_png, "PNG") and (not img_tmp.isNull()):
                        img_final = img_tmp
            except Exception:
                img_final = None
            return img_final

        def _renderizar_mapa_offscreen_qimage(self, grafo_snap, comp_mapa, crit_enf, mostrar_todas, id_o, id_d):
            """Renderiza Folium/OpenStreetMap en un QWebEngineView oculto (sin tocar el mapa visible) y captura QImage."""
            img_final = None
            res_act = None
            if isinstance(comp_mapa, dict):
                res_act = comp_mapa.get(crit_enf)

            if (not self._modo_mapa_offline) and res_act is not None and res_act.get("valido"):
                web_tmp = None
                try:
                    ruta_off = Path(self.tmp_dir_mapa.name) / "mapa_pera_offscreen_pdf.html"
                    ok_html = self.gen_mapa.generar_html_mapa(
                        grafo_snap,
                        comp_mapa,
                        crit_enf,
                        ruta_off,
                        bool(mostrar_todas),
                        id_o,
                        id_d,
                    )
                    if ok_html and ruta_off.exists():
                        web_tmp = qt_web.QWebEngineView()
                        web_tmp.setAttribute(qt_core.Qt.WidgetAttribute.WA_DontShowOnScreen, True)
                        web_tmp.resize(900, 580)
                        w_attr = qt_web_core.QWebEngineSettings.WebAttribute
                        w_cfg = web_tmp.page().settings()
                        w_cfg.setAttribute(w_attr.JavascriptEnabled, True)
                        w_cfg.setAttribute(w_attr.LocalContentCanAccessRemoteUrls, True)
                        w_cfg.setAttribute(w_attr.LocalContentCanAccessFileUrls, True)

                        estado_carga = {"listo": False, "ok": False}

                        def _on_off_fin(ok_f):
                            estado_carga["ok"] = bool(ok_f)
                            estado_carga["listo"] = True

                        web_tmp.loadFinished.connect(_on_off_fin)
                        web_tmp.show()
                        web_tmp.load(qt_core.QUrl.fromLocalFile(str(ruta_off.resolve())))

                        app_inst = qt_widgets.QApplication.instance()
                        t_ini = time.monotonic()
                        while (not estado_carga["listo"]) and (time.monotonic() - t_ini) < 8.0:
                            if app_inst is not None:
                                app_inst.processEvents()
                            time.sleep(0.05)

                        if estado_carga["ok"]:
                            # Dar breve tiempo para que terminen de pintarse los tiles de OpenStreetMap
                            espera_tiles = 1.6
                            if self._operaciones_sincronas:
                                espera_tiles = 0.8
                            t_t = time.monotonic()
                            while (time.monotonic() - t_t) < espera_tiles:
                                if app_inst is not None:
                                    app_inst.processEvents()
                                time.sleep(0.05)
                            pix_off = web_tmp.grab()
                            if pix_off is not None and (not pix_off.isNull()):
                                img_q = pix_off.toImage()
                                if img_q.width() >= 120 and img_q.height() >= 80 and _contar_colores_muestra_qimage(img_q) > 5:
                                    img_final = img_q
                except Exception:
                    img_final = None
                finally:
                    if web_tmp is not None:
                        try:
                            web_tmp.close()
                            web_tmp.deleteLater()
                        except Exception:
                            pass

            if img_final is None and res_act is not None and res_act.get("valido"):
                img_final = self._renderizar_mapa_matplotlib_qimage(
                    grafo_snap, comp_mapa, res_act, mostrar_todas
                )
            return img_final

        def _capturar_mapa_qimage(self, grafo_snap, res_act, mostrar_todas):
            """Captura el mapa actual (online u offline) como QImage para incrustar en PDF con QTextDocument."""
            img_final = self._capturar_widget_mapa_actual_qimage()
            if img_final is None:
                img_final = self._renderizar_mapa_matplotlib_qimage(
                    grafo_snap, self._ultima_comp, res_act, mostrar_todas
                )
            return img_final

        def _construir_tabla_tramos_html_pdf(self, grafo_snap, res_ruta, max_filas=None):
            """Construye tabla HTML estilizada con los tramos especificos de una ruta."""
            verts_nom = []
            for vid in res_ruta.get("secuencia_vertices", []):
                vid_i = int(vid)
                if vid_i in grafo_snap.ciudades:
                    verts_nom.append(html.escape(str(grafo_snap.ciudades[vid_i]["nombre"])))
                else:
                    verts_nom.append(str(vid_i))
            itin_txt = " &rarr; ".join(verts_nom)

            tramos_src = res_ruta.get("secuencia_tramos", [])
            if max_filas is not None:
                tramos_src = tramos_src[: int(max_filas)]

            filas_tr = []
            for idx_t, tr in enumerate(tramos_src):
                co_i = int(tr["id_origen"])
                cd_i = int(tr["id_destino"])
                nom_o = str(co_i)
                nom_d = str(cd_i)
                if co_i in grafo_snap.ciudades:
                    nom_o = str(grafo_snap.ciudades[co_i]["nombre"])
                if cd_i in grafo_snap.ciudades:
                    nom_d = str(grafo_snap.ciudades[cd_i]["nombre"])
                bg_row = "#FFFFFF"
                if idx_t % 2 == 1:
                    bg_row = "#F8FAFC"
                filas_tr.append(
                    '<tr style="background-color:' + bg_row + ';">'
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:center;">' + str(idx_t + 1) + "</td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1;"><b>'
                    + html.escape(nom_o) + " &rarr; " + html.escape(nom_d) + "</b></td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1;">' + html.escape(str(tr["nombre_corredor"])) + "</td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:center;">' + html.escape(str(tr.get("tipo_via", ""))) + "</td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:right;">' + str(round(float(tr["distancia_km"]), 2)) + " km</td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:right;">' + self._formatear_tiempo_pdf(tr["tiempo_estimado_min"]) + "</td>"
                    "</tr>"
                )
            return (
                '<p style="margin:4px 0 6px 0; font-size:9.5pt; color:#334155;"><b>Recorrido:</b> ' + itin_txt + "</p>"
                '<table width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse; font-size:9pt; margin-bottom:10px;">'
                '<thead><tr style="background-color:#1565C0; color:#FFFFFF;">'
                '<th style="padding:6px; border:1px solid #0F2D52; width:5%;">#</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:30%;">Tramo (Origen &rarr; Destino)</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:31%;">Corredor vial</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:12%;">Tipo de via</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:11%;">Distancia</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:11%;">Tiempo</th>'
                "</tr></thead><tbody>"
                + "".join(filas_tr)
                + "</tbody></table>"
            )

        def _construir_tabla_peajes_html_pdf(self, res_ruta, max_filas=None):
            """Construye tabla HTML estilizada con los peajes del recorrido."""
            peajes_l = res_ruta.get("detalle_peajes", [])
            if len(peajes_l) == 0:
                return (
                    '<p style="margin:4px 0 10px 0; padding:8px; background-color:#E8F5E9; border:1px solid #A5D6A7; color:#1B5E20; font-size:9.5pt;">'
                    "Este recorrido no presenta estaciones de peaje registradas.</p>"
                )
            if max_filas is not None:
                peajes_l = peajes_l[: int(max_filas)]
            filas_pj = []
            for idx_p, pj in enumerate(peajes_l):
                bg_row = "#FFFFFF"
                if idx_p % 2 == 1:
                    bg_row = "#F8FAFC"
                if pj.get("tarifa_disponible"):
                    val_p = self._formatear_cop_pdf(pj["valor_cop"])
                else:
                    val_p = "Pendiente por confirmar"
                filas_pj.append(
                    '<tr style="background-color:' + bg_row + ';">'
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:center;">' + str(idx_p + 1) + "</td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1;"><b>' + html.escape(str(pj["nombre_peaje"])) + "</b></td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1;">' + html.escape(str(pj.get("concesion", ""))) + "</td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:center;">' + html.escape(str(pj.get("sentido_cobro", ""))) + "</td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:center;">Cat. ' + html.escape(str(pj.get("categoria_resuelta", ""))) + "</td>"
                    '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:right;"><b>' + html.escape(val_p) + "</b></td>"
                    "</tr>"
                )
            return (
                '<table width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse; font-size:9pt; margin-bottom:10px;">'
                '<thead><tr style="background-color:#0F2D52; color:#FFFFFF;">'
                '<th style="padding:6px; border:1px solid #0F2D52; width:5%;">#</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:26%;">Estacion de peaje</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:24%;">Concesion</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:15%;">Sentido</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:13%;">Categoria</th>'
                '<th style="padding:6px; border:1px solid #0F2D52; width:17%;">Tarifa</th>'
                "</tr></thead><tbody>"
                + "".join(filas_pj)
                + "</tbody></table>"
            )

        def _aplicar_salto_pagina_primer_tag(self, fragmento_html):
            """Inyecta page-break-before:always directamente en el style del primer bloque HTML."""
            idx_st = fragmento_html.find('style="')
            if idx_st >= 0:
                pos_in = idx_st + len('style="')
                return fragmento_html[:pos_in] + "page-break-before:always; " + fragmento_html[pos_in:]
            return '<p style="page-break-before:always; margin:0; padding:0;">&nbsp;</p>' + fragmento_html

        def _crear_documento_medido_pdf(self, qt_gui, escritor, tam_pagina, mapa_recursos, html_str):
            """Construye QTextDocument con el mismo paintDevice, tamano de pagina y recursos de imagen."""
            doc_m = qt_gui.QTextDocument()
            doc_m.setDocumentMargin(0.0)
            doc_m.documentLayout().setPaintDevice(escritor)
            if isinstance(mapa_recursos, dict):
                for nom_rec, img_rec in mapa_recursos.items():
                    if img_rec is not None and (not img_rec.isNull()):
                        doc_m.addResource(
                            qt_gui.QTextDocument.ResourceType.ImageResource,
                            qt_core.QUrl(str(nom_rec)),
                            img_rec,
                        )
            doc_m.setHtml(html_str)
            doc_m.setPageSize(tam_pagina)
            return doc_m

        def _construir_bloques_sentido_pdf(
            self,
            grafo_snap,
            comp_sentido,
            crit_sol,
            crit_enf,
            mostrar_todas,
            nom_recurso_img,
            img_mapa,
            titulo_banner,
            subtitulo_banner,
            perfil_txt,
            clase_txt,
        ):
            """Construye (bloque_cabecera_y_mapa, bloque_comparativa, html_detalle_flexible) para un sentido."""
            res_act = comp_sentido.get(crit_enf)
            id_o = int(res_act["id_origen"])
            id_d = int(res_act["id_destino"])
            nom_o = str(id_o)
            dep_o = ""
            if id_o in grafo_snap.ciudades:
                nom_o = str(grafo_snap.ciudades[id_o]["nombre"])
                dep_o = str(grafo_snap.ciudades[id_o].get("departamento", ""))
            nom_d = str(id_d)
            dep_d = ""
            if id_d in grafo_snap.ciudades:
                nom_d = str(grafo_snap.ciudades[id_d]["nombre"])
                dep_d = str(grafo_snap.ciudades[id_d].get("departamento", ""))

            es_comp_3 = str(crit_sol).upper() == "TODOS"
            est_color = "#1B5E20"
            est_bg = "#E8F5E9"
            est_txt = "Costo completo verificado"
            if res_act.get("costo_incompleto"):
                est_color = "#B45309"
                est_bg = "#FEF3C7"
                est_txt = "Costo estimado (algunas tarifas estan pendientes por confirmar)"

            bloque_mapa = ""
            if img_mapa is not None and (not img_mapa.isNull()):
                ley_mapa = "Mapa del recorrido — " + self._nombre_criterio_amigable(crit_enf)
                if mostrar_todas:
                    ley_mapa = (
                        "Mapa comparativo de las 3 opciones — "
                        "Azul: Mas corta | Verde: Mas rapida | Terracota: Mas economica"
                    )
                bloque_mapa = (
                    '<h2 style="color:#0F2D52; font-size:12pt; border-bottom:2px solid #1565C0; padding-bottom:3px; margin-top:12px;">'
                    "Mapa del Recorrido</h2>"
                    '<div style="text-align:center; padding:6px; border:1px solid #CBD5E1; background-color:#F8FAFC;">'
                    '<img src="' + html.escape(nom_recurso_img) + '" width="520" />'
                    '<p style="margin:4px 0 0 0; font-size:8.5pt; color:#475569;">' + html.escape(ley_mapa) + "</p>"
                    "</div>"
                )

            bloque_cabecera = (
                '<table width="100%" cellspacing="0" cellpadding="10" style="background-color:#0F2D52; color:#FFFFFF; margin-bottom:10px;">'
                '<tr><td>'
                '<div style="font-size:14.5pt; font-weight:bold;">' + html.escape(titulo_banner) + "</div>"
                '<div style="font-size:9.5pt; color:#CBD5E1; margin-top:2px;">' + html.escape(subtitulo_banner) + "</div>"
                "</td></tr></table>"
                '<table width="100%" cellspacing="0" cellpadding="6" style="border-collapse:collapse; font-size:9.5pt; margin-bottom:10px; background-color:#F8FAFC;">'
                '<tr>'
                '<td style="border:1px solid #CBD5E1; width:50%;"><b>Origen:</b> ' + html.escape(nom_o) + " (" + html.escape(dep_o) + ")</td>"
                '<td style="border:1px solid #CBD5E1; width:50%;"><b>Destino:</b> ' + html.escape(nom_d) + " (" + html.escape(dep_d) + ")</td>"
                "</tr>"
                '<tr>'
                '<td style="border:1px solid #CBD5E1;"><b>Criterio consultado:</b> ' + html.escape(self._nombre_criterio_amigable(crit_sol)) + "</td>"
                '<td style="border:1px solid #CBD5E1;"><b>Perfil vehicular:</b> ' + html.escape(perfil_txt) + "</td>"
                "</tr>"
                '<tr>'
                '<td style="border:1px solid #CBD5E1;"><b>Clase de peaje:</b> ' + html.escape(clase_txt) + "</td>"
                '<td style="border:1px solid #CBD5E1; background-color:' + est_bg + '; color:' + est_color + ';"><b>Estado:</b> ' + html.escape(est_txt) + "</td>"
                "</tr></table>"
                '<table width="100%" cellspacing="4" cellpadding="8" style="margin-bottom:10px;">'
                '<tr>'
                '<td style="background-color:#EFF6FF; border:1px solid #93C5FD; text-align:center; width:20%;">'
                '<div style="font-size:8pt; color:#1E40AF;">DISTANCIA</div>'
                '<div style="font-size:12pt; font-weight:bold; color:#0F2D52;">' + str(round(float(res_act["distancia_total_km"]), 2)) + " km</div></td>"
                '<td style="background-color:#EFF6FF; border:1px solid #93C5FD; text-align:center; width:20%;">'
                '<div style="font-size:8pt; color:#1E40AF;">TIEMPO ESTIMADO</div>'
                '<div style="font-size:12pt; font-weight:bold; color:#0F2D52;">' + self._formatear_tiempo_pdf(res_act["tiempo_total_min"]) + "</div></td>"
                '<td style="background-color:#EFF6FF; border:1px solid #93C5FD; text-align:center; width:20%;">'
                '<div style="font-size:8pt; color:#1E40AF;">COMBUSTIBLE</div>'
                '<div style="font-size:10.5pt; font-weight:bold; color:#0F2D52;">' + str(round(float(res_act["combustible_litros"]), 1)) + " L</div>"
                '<div style="font-size:8pt; color:#334155;">' + self._formatear_cop_pdf(res_act["costo_combustible_cop"]) + "</div></td>"
                '<td style="background-color:#EFF6FF; border:1px solid #93C5FD; text-align:center; width:20%;">'
                '<div style="font-size:8pt; color:#1E40AF;">PEAJES (' + str(len(res_act["detalle_peajes"])) + ")</div>"
                '<div style="font-size:10.5pt; font-weight:bold; color:#0F2D52;">' + self._formatear_cop_pdf(res_act["costo_peajes_cop"]) + "</div></td>"
                '<td style="background-color:#0F2D52; border:1px solid #0F2D52; text-align:center; width:20%; color:#FFFFFF;">'
                '<div style="font-size:8pt; color:#93C5FD;">COSTO TOTAL</div>'
                '<div style="font-size:11.5pt; font-weight:bold;">' + self._formatear_cop_pdf(res_act["costo_total_cop"]) + "</div></td>"
                "</tr></table>"
                + bloque_mapa
            )

            filas_cmp = []
            for ck_c in ("DISTANCIA", "TIEMPO", "COSTO"):
                rk_c = comp_sentido.get(ck_c)
                bg_c = "#FFFFFF"
                if ck_c == crit_enf:
                    bg_c = "#E3F2FD"
                if rk_c is not None and rk_c.get("valido"):
                    est_c_t = "Verificado"
                    if rk_c.get("costo_incompleto"):
                        est_c_t = "Estimado"
                    filas_cmp.append(
                        '<tr style="background-color:' + bg_c + ';">'
                        '<td style="padding:5px 6px; border:1px solid #CBD5E1;"><b>' + html.escape(self._nombre_criterio_amigable(ck_c)) + "</b></td>"
                        '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:right;">' + str(round(float(rk_c["distancia_total_km"]), 2)) + " km</td>"
                        '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:right;">' + self._formatear_tiempo_pdf(rk_c["tiempo_total_min"]) + "</td>"
                        '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:right;">' + str(round(float(rk_c["combustible_litros"]), 1)) + " L (" + self._formatear_cop_pdf(rk_c["costo_combustible_cop"]) + ")</td>"
                        '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:right;">' + str(len(rk_c["detalle_peajes"])) + " (" + self._formatear_cop_pdf(rk_c["costo_peajes_cop"]) + ")</td>"
                        '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:right;"><b>' + self._formatear_cop_pdf(rk_c["costo_total_cop"]) + "</b></td>"
                        '<td style="padding:5px 6px; border:1px solid #CBD5E1; text-align:center;">' + est_c_t + "</td>"
                        "</tr>"
                    )
                else:
                    filas_cmp.append(
                        '<tr><td style="padding:5px 6px; border:1px solid #CBD5E1;"><b>' + html.escape(self._nombre_criterio_amigable(ck_c)) + '</b></td>'
                        '<td colspan="6" style="padding:5px 6px; border:1px solid #CBD5E1; text-align:center; color:#B91C1C;">Sin ruta disponible bajo las condiciones actuales</td></tr>'
                    )
            bloque_comp = (
                '<h2 style="color:#0F2D52; font-size:12pt; border-bottom:2px solid #1565C0; padding-bottom:3px; margin-top:12px;">'
                "Comparativa de Opciones de Viaje</h2>"
                '<table width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse; font-size:8.5pt; margin-bottom:10px;">'
                '<thead><tr style="background-color:#1565C0; color:#FFFFFF;">'
                '<th style="padding:6px; border:1px solid #0F2D52;">Opcion</th>'
                '<th style="padding:6px; border:1px solid #0F2D52;">Distancia</th>'
                '<th style="padding:6px; border:1px solid #0F2D52;">Tiempo</th>'
                '<th style="padding:6px; border:1px solid #0F2D52;">Combustible</th>'
                '<th style="padding:6px; border:1px solid #0F2D52;">Peajes</th>'
                '<th style="padding:6px; border:1px solid #0F2D52;">Costo Total</th>'
                '<th style="padding:6px; border:1px solid #0F2D52;">Estado</th>'
                "</tr></thead><tbody>"
                + "".join(filas_cmp)
                + "</tbody></table>"
            )

            partes_det = [
                '<h2 style="color:#0F2D52; font-size:12pt; border-bottom:2px solid #1565C0; padding-bottom:3px; margin-top:14px;">'
                "Detalle de Rutas y Tramos del Viaje</h2>"
            ]
            if es_comp_3:
                tramos_ya = {}
                for ck_d in ("COSTO", "DISTANCIA", "TIEMPO"):
                    rk_d = comp_sentido.get(ck_d)
                    if rk_d is not None and rk_d.get("valido"):
                        firma_tr = tuple(int(t["id_tramo"]) for t in rk_d.get("secuencia_tramos", []))
                        tit_opt = self._nombre_criterio_amigable(ck_d)
                        if firma_tr in tramos_ya:
                            partes_det.append(
                                '<h3 style="color:#1565C0; font-size:10.5pt; margin:10px 0 4px 0;">'
                                + html.escape(tit_opt) + "</h3>"
                                '<p style="font-size:9pt; color:#475569; margin:0 0 8px 0;">'
                                "Sigue exactamente los mismos tramos y peajes que <b>"
                                + html.escape(tramos_ya[firma_tr]) + "</b>.</p>"
                            )
                        else:
                            tramos_ya[firma_tr] = tit_opt
                            partes_det.append(
                                '<h3 style="color:#1565C0; font-size:10.5pt; margin:10px 0 4px 0;">'
                                + html.escape(tit_opt)
                                + " — " + str(round(float(rk_d["distancia_total_km"]), 2)) + " km · "
                                + self._formatear_tiempo_pdf(rk_d["tiempo_total_min"]) + " · "
                                + self._formatear_cop_pdf(rk_d["costo_total_cop"]) + "</h3>"
                                + self._construir_tabla_tramos_html_pdf(grafo_snap, rk_d)
                                + '<p style="margin:6px 0 4px 0; font-size:9.5pt; color:#0F2D52;"><b>Peajes de esta opcion:</b></p>'
                                + self._construir_tabla_peajes_html_pdf(rk_d)
                            )
            else:
                partes_det.append(
                    '<h3 style="color:#1565C0; font-size:10.5pt; margin:8px 0 4px 0;">'
                    + html.escape(self._nombre_criterio_amigable(crit_enf)) + "</h3>"
                    + self._construir_tabla_tramos_html_pdf(grafo_snap, res_act)
                    + '<h2 style="color:#0F2D52; font-size:12pt; border-bottom:2px solid #1565C0; padding-bottom:3px; margin-top:12px;">'
                    "Estaciones de Peaje del Recorrido</h2>"
                    + self._construir_tabla_peajes_html_pdf(res_act)
                )

            return (bloque_cabecera, bloque_comp, "".join(partes_det))

        def _construir_resumen_consolidado_html_pdf(
            self,
            grafo_snap,
            res_ida,
            res_reg,
            crit_sol_ida,
            crit_sol_reg,
            perfil_txt,
            clase_txt,
            fecha_gen,
        ):
            """Construye la pagina 1 de Resumen Consolidado (Ida y Regreso)."""
            id_o = int(res_ida["id_origen"])
            id_d = int(res_ida["id_destino"])
            nom_o = str(id_o)
            dep_o = ""
            if id_o in grafo_snap.ciudades:
                nom_o = str(grafo_snap.ciudades[id_o]["nombre"])
                dep_o = str(grafo_snap.ciudades[id_o].get("departamento", ""))
            nom_d = str(id_d)
            dep_d = ""
            if id_d in grafo_snap.ciudades:
                nom_d = str(grafo_snap.ciudades[id_d]["nombre"])
                dep_d = str(grafo_snap.ciudades[id_d].get("departamento", ""))

            dist_tot = float(res_ida["distancia_total_km"]) + float(res_reg["distancia_total_km"])
            tiem_tot = float(res_ida["tiempo_total_min"]) + float(res_reg["tiempo_total_min"])
            lit_tot = float(res_ida["combustible_litros"]) + float(res_reg["combustible_litros"])
            comb_tot = float(res_ida["costo_combustible_cop"]) + float(res_reg["costo_combustible_cop"])
            cnt_pj_ida = len(res_ida.get("detalle_peajes", []))
            cnt_pj_reg = len(res_reg.get("detalle_peajes", []))
            cnt_pj_tot = cnt_pj_ida + cnt_pj_reg
            peaj_tot = float(res_ida["costo_peajes_cop"]) + float(res_reg["costo_peajes_cop"])
            costo_tot = float(res_ida["costo_total_cop"]) + float(res_reg["costo_total_cop"])

            incomp = bool(res_ida.get("costo_incompleto")) or bool(res_reg.get("costo_incompleto"))
            est_color = "#1B5E20"
            est_bg = "#E8F5E9"
            est_txt = "Costo completo verificado (ida y regreso)"
            if incomp:
                est_color = "#B45309"
                est_bg = "#FEF3C7"
                est_txt = "Costo estimado (algunas tarifas estan pendientes por confirmar)"

            nota_dif = ""
            if (
                cnt_pj_ida != cnt_pj_reg
                or abs(float(res_ida["costo_peajes_cop"]) - float(res_reg["costo_peajes_cop"])) > 0.5
                or abs(float(res_ida["distancia_total_km"]) - float(res_reg["distancia_total_km"])) > 0.5
            ):
                nota_dif = (
                    '<div style="margin-top:10px; padding:10px; background-color:#EFF6FF; border:1px solid #93C5FD; color:#1E3A8A; font-size:9pt;">'
                    "<b>Nota sobre diferencias entre ida y regreso:</b> Los valores de ida y regreso difieren debido a "
                    "peajes con cobro unidireccional, diferencias de sentido vial o al criterio seleccionado para cada trayecto."
                    "</div>"
                )

            return (
                '<table width="100%" cellspacing="0" cellpadding="11" style="background-color:#0F2D52; color:#FFFFFF; margin-bottom:12px;">'
                '<tr><td>'
                '<div style="font-size:15.5pt; font-weight:bold;">PERA — Resumen Consolidado de Viaje (Ida y Regreso)</div>'
                '<div style="font-size:9.5pt; color:#CBD5E1; margin-top:2px;">Programa Estadistico de Rutas de Automoviles (Colombia) · Generado: ' + html.escape(fecha_gen) + "</div>"
                "</td></tr></table>"
                '<table width="100%" cellspacing="0" cellpadding="6" style="border-collapse:collapse; font-size:9.5pt; margin-bottom:12px; background-color:#F8FAFC;">'
                '<tr>'
                '<td style="border:1px solid #CBD5E1; width:50%;"><b>Ciudad de origen:</b> ' + html.escape(nom_o) + " (" + html.escape(dep_o) + ")</td>"
                '<td style="border:1px solid #CBD5E1; width:50%;"><b>Ciudad de destino:</b> ' + html.escape(nom_d) + " (" + html.escape(dep_d) + ")</td>"
                "</tr>"
                '<tr>'
                '<td style="border:1px solid #CBD5E1;"><b>Criterio de ida:</b> ' + html.escape(self._nombre_criterio_amigable(crit_sol_ida)) + "</td>"
                '<td style="border:1px solid #CBD5E1;"><b>Criterio de regreso:</b> ' + html.escape(self._nombre_criterio_amigable(crit_sol_reg)) + "</td>"
                "</tr>"
                '<tr>'
                '<td style="border:1px solid #CBD5E1;"><b>Perfil vehicular:</b> ' + html.escape(perfil_txt) + "</td>"
                '<td style="border:1px solid #CBD5E1;"><b>Clase de peaje:</b> ' + html.escape(clase_txt) + "</td>"
                "</tr>"
                '<tr>'
                '<td colspan="2" style="border:1px solid #CBD5E1; background-color:' + est_bg + '; color:' + est_color + ';"><b>Estado tarifario del viaje redondo:</b> ' + html.escape(est_txt) + "</td>"
                "</tr></table>"
                '<h2 style="color:#0F2D52; font-size:12pt; border-bottom:2px solid #1565C0; padding-bottom:3px; margin-top:10px;">'
                "Totales Consolidados (Ida + Regreso)</h2>"
                '<table width="100%" cellspacing="4" cellpadding="9" style="margin-bottom:14px;">'
                '<tr>'
                '<td style="background-color:#EFF6FF; border:1px solid #93C5FD; text-align:center; width:20%;">'
                '<div style="font-size:8pt; color:#1E40AF;">DISTANCIA TOTAL</div>'
                '<div style="font-size:12pt; font-weight:bold; color:#0F2D52;">' + str(round(dist_tot, 2)) + " km</div></td>"
                '<td style="background-color:#EFF6FF; border:1px solid #93C5FD; text-align:center; width:20%;">'
                '<div style="font-size:8pt; color:#1E40AF;">TIEMPO TOTAL</div>'
                '<div style="font-size:12pt; font-weight:bold; color:#0F2D52;">' + self._formatear_tiempo_pdf(tiem_tot) + "</div></td>"
                '<td style="background-color:#EFF6FF; border:1px solid #93C5FD; text-align:center; width:20%;">'
                '<div style="font-size:8pt; color:#1E40AF;">COMBUSTIBLE</div>'
                '<div style="font-size:10.5pt; font-weight:bold; color:#0F2D52;">' + str(round(lit_tot, 1)) + " L</div>"
                '<div style="font-size:8pt; color:#334155;">' + self._formatear_cop_pdf(comb_tot) + "</div></td>"
                '<td style="background-color:#EFF6FF; border:1px solid #93C5FD; text-align:center; width:20%;">'
                '<div style="font-size:8pt; color:#1E40AF;">PEAJES (' + str(cnt_pj_tot) + ")</div>"
                '<div style="font-size:10.5pt; font-weight:bold; color:#0F2D52;">' + self._formatear_cop_pdf(peaj_tot) + "</div></td>"
                '<td style="background-color:#0F2D52; border:1px solid #0F2D52; text-align:center; width:20%; color:#FFFFFF;">'
                '<div style="font-size:8pt; color:#93C5FD;">TOTAL VIAJE REDONDO</div>'
                '<div style="font-size:11.5pt; font-weight:bold;">' + self._formatear_cop_pdf(costo_tot) + "</div></td>"
                "</tr></table>"
                '<h2 style="color:#0F2D52; font-size:12pt; border-bottom:2px solid #1565C0; padding-bottom:3px; margin-top:12px;">'
                "Desglose por Trayecto</h2>"
                '<table width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse; font-size:9pt; margin-bottom:10px;">'
                '<thead><tr style="background-color:#1565C0; color:#FFFFFF;">'
                '<th style="padding:7px 6px; border:1px solid #0F2D52;">Trayecto</th>'
                '<th style="padding:7px 6px; border:1px solid #0F2D52;">Distancia</th>'
                '<th style="padding:7px 6px; border:1px solid #0F2D52;">Tiempo</th>'
                '<th style="padding:7px 6px; border:1px solid #0F2D52;">Combustible</th>'
                '<th style="padding:7px 6px; border:1px solid #0F2D52;">Peajes</th>'
                '<th style="padding:7px 6px; border:1px solid #0F2D52;">Costo Total</th>'
                "</tr></thead><tbody>"
                '<tr style="background-color:#FFFFFF;">'
                '<td style="padding:6px; border:1px solid #CBD5E1;"><b>Seccion 1 — Viaje de Ida</b><br><span style="font-size:8.5pt; color:#475569;">' + html.escape(nom_o) + " &rarr; " + html.escape(nom_d) + "</span></td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;">' + str(round(float(res_ida["distancia_total_km"]), 2)) + " km</td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;">' + self._formatear_tiempo_pdf(res_ida["tiempo_total_min"]) + "</td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;">' + str(round(float(res_ida["combustible_litros"]), 1)) + " L (" + self._formatear_cop_pdf(res_ida["costo_combustible_cop"]) + ")</td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;">' + str(cnt_pj_ida) + " (" + self._formatear_cop_pdf(res_ida["costo_peajes_cop"]) + ")</td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;"><b>' + self._formatear_cop_pdf(res_ida["costo_total_cop"]) + "</b></td>"
                "</tr>"
                '<tr style="background-color:#F8FAFC;">'
                '<td style="padding:6px; border:1px solid #CBD5E1;"><b>Seccion 2 — Viaje de Regreso</b><br><span style="font-size:8.5pt; color:#475569;">' + html.escape(nom_d) + " &rarr; " + html.escape(nom_o) + "</span></td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;">' + str(round(float(res_reg["distancia_total_km"]), 2)) + " km</td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;">' + self._formatear_tiempo_pdf(res_reg["tiempo_total_min"]) + "</td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;">' + str(round(float(res_reg["combustible_litros"]), 1)) + " L (" + self._formatear_cop_pdf(res_reg["costo_combustible_cop"]) + ")</td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;">' + str(cnt_pj_reg) + " (" + self._formatear_cop_pdf(res_reg["costo_peajes_cop"]) + ")</td>"
                '<td style="padding:6px; border:1px solid #CBD5E1; text-align:right;"><b>' + self._formatear_cop_pdf(res_reg["costo_total_cop"]) + "</b></td>"
                "</tr>"
                '<tr style="background-color:#E3F2FD;">'
                '<td style="padding:7px 6px; border:1px solid #93C5FD;"><b>TOTAL CONSOLIDADO (IDA + REGRESO)</b></td>'
                '<td style="padding:7px 6px; border:1px solid #93C5FD; text-align:right;"><b>' + str(round(dist_tot, 2)) + " km</b></td>"
                '<td style="padding:7px 6px; border:1px solid #93C5FD; text-align:right;"><b>' + self._formatear_tiempo_pdf(tiem_tot) + "</b></td>"
                '<td style="padding:7px 6px; border:1px solid #93C5FD; text-align:right;"><b>' + str(round(lit_tot, 1)) + " L (" + self._formatear_cop_pdf(comb_tot) + ")</b></td>"
                '<td style="padding:7px 6px; border:1px solid #93C5FD; text-align:right;"><b>' + str(cnt_pj_tot) + " (" + self._formatear_cop_pdf(peaj_tot) + ")</b></td>"
                '<td style="padding:7px 6px; border:1px solid #93C5FD; text-align:right;"><b>' + self._formatear_cop_pdf(costo_tot) + "</b></td>"
                "</tr></tbody></table>"
                + nota_dif
                + '<p style="margin-top:14px; font-size:9pt; color:#475569;">'
                "En las paginas siguientes encontraras el detalle completo de cada trayecto por separado: "
                "<b>Seccion 1 — Viaje de Ida</b> y <b>Seccion 2 — Viaje de Regreso</b>, cada uno con su mapa, comparativa, tramos y peajes.</p>"
            )

        def _ensamblar_html_paginado_pdf(self, qt_gui, escritor, tam_pagina, mapa_recursos, bloques_ordenados, bloque_pie):
            """Ensambla bloques del PDF con control exacto 1:1 de pagina nueva y proteccion de tabla comparativa.

            Cada elemento de bloques_ordenados es una tupla (modo, html_bloque):
              - 'INICIO': primer bloque del documento (sin salto previo).
              - 'NUEVA_PAGINA': inicia obligatoriamente en pagina nueva evitando doble salto si el bloque
                anterior ya termino exactamente en el borde de pagina (cero paginas en blanco).
              - 'PROTEGIDO': bloque corto (Comparativa debajo del mapa); si cruza pagina, salta entero junto con su titulo.
              - 'LIBRE': flujo natural flexible para el resto de tablas y detalles.
            """
            env_ini = '<html><body style="font-family:Segoe UI, Arial, sans-serif; color:#1E293B; font-size:9.5pt;">'
            env_fin = "</body></html>"

            def _contar_paginas(cuerpo_html):
                doc_c = self._crear_documento_medido_pdf(
                    qt_gui, escritor, tam_pagina, mapa_recursos, env_ini + cuerpo_html + env_fin
                )
                return int(doc_c.pageCount())

            acumulado = ""
            for modo_b, html_b in bloques_ordenados:
                if modo_b == "INICIO" or acumulado == "":
                    acumulado = acumulado + html_b
                elif modo_b == "NUEVA_PAGINA":
                    pags_antes = _contar_paginas(acumulado)
                    pags_sonda = _contar_paginas(
                        acumulado + '<p style="margin:0; padding:0; font-size:1pt;">.</p>'
                    )
                    if pags_sonda > pags_antes:
                        # El bloque anterior ya termino en el borde exacto: ya estamos al tope de nueva pagina
                        acumulado = acumulado + html_b
                    else:
                        acumulado = acumulado + self._aplicar_salto_pagina_primer_tag(html_b)
                elif modo_b == "PROTEGIDO":
                    pags_antes = _contar_paginas(acumulado)
                    pags_con_b = _contar_paginas(acumulado + html_b)
                    if pags_con_b > pags_antes:
                        acumulado = acumulado + self._aplicar_salto_pagina_primer_tag(html_b)
                    else:
                        acumulado = acumulado + html_b
                else:
                    acumulado = acumulado + html_b

            if bloque_pie != "":
                acumulado = acumulado + bloque_pie
            return env_ini + acumulado + env_fin

        def exportar_reporte_viaje_pdf(
            self,
            ruta_archivo,
            incluir_regreso=False,
            comp_regreso_ext=None,
            crit_sol_regreso_ext=None,
            crit_enf_regreso_ext=None,
        ):
            """Genera reporte PDF estilizado (1 sentido o Ida + Regreso en 3 apartados diferenciados)."""
            ok = False
            mensaje = "No hay una ruta valida calculada para exportar."

            comp_ida = self._ultima_comp_ida
            crit_sol_ida = self._criterio_solicitado_ida
            crit_enf_ida = self._criterio_enfocado_ida
            if comp_ida is None and isinstance(self._ultima_comp, dict):
                comp_ida = self._ultima_comp
                crit_sol_ida = str(self._ultimo_criterio_solicitado or self._criterio_enfocado).upper()
                crit_enf_ida = self._criterio_enfocado

            res_ida = None
            if isinstance(comp_ida, dict):
                res_ida = comp_ida.get(crit_enf_ida)

            if res_ida is not None and res_ida.get("valido"):
                try:
                    qt_gui = importlib.import_module("PySide6.QtGui")
                    grafo_snap = self.ctrl.obtener_snapshot_grafo()
                    ruta_p = Path(ruta_archivo)
                    if ruta_p.suffix.lower() != ".pdf":
                        ruta_p = ruta_p.with_suffix(".pdf")
                    ruta_p.parent.mkdir(parents=True, exist_ok=True)

                    # Datos de perfil vehicular y combustible
                    id_pf_u = self._ultimo_id_perfil
                    if id_pf_u is None:
                        id_pf_u = self.combo_perfil_ruta.currentData()
                    perfil_txt = "No especificado"
                    if id_pf_u is not None and int(id_pf_u) in grafo_snap.perfiles:
                        pf_o = grafo_snap.perfiles[int(id_pf_u)]
                        comb_nom = ""
                        cid_cb = int(pf_o.get("id_combustible", 0))
                        if cid_cb in grafo_snap.combustibles:
                            comb_nom = str(grafo_snap.combustibles[cid_cb]["nombre"])
                        perfil_txt = (
                            str(pf_o["nombre"])
                            + " ("
                            + comb_nom
                            + ", "
                            + str(pf_o["rendimiento_km_l"])
                            + " km/L)"
                        )
                    clase_u = self._ultima_clase_peaje
                    if clase_u == "":
                        clase_u = str(self.combo_clase_peaje.currentData() or "")
                    clase_txt = self._nombre_clase_peaje_amigable(clase_u)

                    # Resolver datos de regreso si aplica
                    comp_reg = comp_regreso_ext
                    crit_sol_reg = crit_sol_regreso_ext
                    crit_enf_reg = crit_enf_regreso_ext
                    if incluir_regreso and comp_reg is None and isinstance(self._ultima_comp_regreso, dict):
                        comp_reg = self._ultima_comp_regreso
                        crit_sol_reg = self._criterio_solicitado_regreso
                        crit_enf_reg = self._criterio_enfocado_regreso
                    res_reg = None
                    if incluir_regreso and isinstance(comp_reg, dict):
                        if crit_sol_reg is None:
                            crit_sol_reg = str(crit_sol_ida).upper()
                        if crit_enf_reg is None:
                            if str(crit_sol_reg).upper() in ("DISTANCIA", "TIEMPO", "COSTO"):
                                crit_enf_reg = str(crit_sol_reg).upper()
                            else:
                                crit_enf_reg = "COSTO"
                        res_reg = comp_reg.get(crit_enf_reg)
                    es_ida_y_regreso = bool(incluir_regreso) and (res_reg is not None) and bool(res_reg.get("valido"))

                    # Obtener capturas de mapas (Opcion 1: cache en memoria + QWebEngineView oculto sin parpadeo)
                    mostrar_todas_ida = str(crit_sol_ida).upper() == "TODOS"
                    if not self._viendo_regreso:
                        mostrar_todas_ida = bool(self.chk_todas_capas_mapa.isChecked())

                    img_ida = None
                    if not self._viendo_regreso:
                        img_ida = self._capturar_widget_mapa_actual_qimage()
                    if img_ida is None:
                        img_ida = self._cache_img_mapa_ida
                    if img_ida is None:
                        img_ida = self._renderizar_mapa_offscreen_qimage(
                            grafo_snap,
                            comp_ida,
                            crit_enf_ida,
                            mostrar_todas_ida,
                            int(res_ida["id_origen"]),
                            int(res_ida["id_destino"]),
                        )

                    mapa_recursos = {"mapa_pera_ida.png": img_ida}
                    fecha_gen = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                    bloque_pie = (
                        '<p style="margin-top:14px; font-size:8pt; color:#64748B; border-top:1px solid #CBD5E1; padding-top:6px;">'
                        "Reporte generado por PERA (Programa Estadistico de Rutas de Automoviles — Colombia). "
                        "Cartografia de referencia: OpenStreetMap. Los costos y tiempos son estimaciones basadas en los datos vigentes de la sesion.</p>"
                    )

                    id_o = int(res_ida["id_origen"])
                    id_d = int(res_ida["id_destino"])
                    nom_o = str(id_o)
                    nom_d = str(id_d)
                    if id_o in grafo_snap.ciudades:
                        nom_o = str(grafo_snap.ciudades[id_o]["nombre"])
                    if id_d in grafo_snap.ciudades:
                        nom_d = str(grafo_snap.ciudades[id_d]["nombre"])

                    bloques_ordenados = []
                    if es_ida_y_regreso:
                        mostrar_todas_reg = str(crit_sol_reg).upper() == "TODOS"
                        if self._viendo_regreso and comp_reg is self._ultima_comp_regreso:
                            mostrar_todas_reg = bool(self.chk_todas_capas_mapa.isChecked())

                        img_reg = None
                        if self._viendo_regreso and comp_reg is self._ultima_comp_regreso:
                            img_reg = self._capturar_widget_mapa_actual_qimage()
                        if img_reg is None and comp_reg is self._ultima_comp_regreso:
                            img_reg = self._cache_img_mapa_regreso
                        if img_reg is None:
                            img_reg = self._renderizar_mapa_offscreen_qimage(
                                grafo_snap,
                                comp_reg,
                                crit_enf_reg,
                                mostrar_todas_reg,
                                int(res_reg["id_origen"]),
                                int(res_reg["id_destino"]),
                            )
                        mapa_recursos["mapa_pera_reg.png"] = img_reg

                        # Apartado 0 (Pagina 1): Resumen Consolidado
                        html_resumen = self._construir_resumen_consolidado_html_pdf(
                            grafo_snap,
                            res_ida,
                            res_reg,
                            crit_sol_ida,
                            crit_sol_reg,
                            perfil_txt,
                            clase_txt,
                            fecha_gen,
                        )
                        bloques_ordenados.append(("INICIO", html_resumen))

                        # Apartado 1 (Pagina nueva obligatoria): Seccion 1 — Viaje de Ida
                        cab_ida, cmp_ida, det_ida = self._construir_bloques_sentido_pdf(
                            grafo_snap,
                            comp_ida,
                            crit_sol_ida,
                            crit_enf_ida,
                            mostrar_todas_ida,
                            "mapa_pera_ida.png",
                            img_ida,
                            "Seccion 1 — Viaje de Ida: " + nom_o + " -> " + nom_d,
                            "PERA (Colombia) · Trayecto de ida · Generado: " + fecha_gen,
                            perfil_txt,
                            clase_txt,
                        )
                        bloques_ordenados.append(("NUEVA_PAGINA", cab_ida))
                        bloques_ordenados.append(("PROTEGIDO", cmp_ida))
                        bloques_ordenados.append(("LIBRE", det_ida))

                        # Apartado 2 (Pagina nueva obligatoria): Seccion 2 — Viaje de Regreso
                        cab_reg, cmp_reg, det_reg = self._construir_bloques_sentido_pdf(
                            grafo_snap,
                            comp_reg,
                            crit_sol_reg,
                            crit_enf_reg,
                            mostrar_todas_reg,
                            "mapa_pera_reg.png",
                            img_reg,
                            "Seccion 2 — Viaje de Regreso: " + nom_d + " -> " + nom_o,
                            "PERA (Colombia) · Trayecto de regreso · Generado: " + fecha_gen,
                            perfil_txt,
                            clase_txt,
                        )
                        bloques_ordenados.append(("NUEVA_PAGINA", cab_reg))
                        bloques_ordenados.append(("PROTEGIDO", cmp_reg))
                        bloques_ordenados.append(("LIBRE", det_reg))
                    else:
                        cab_1, cmp_1, det_1 = self._construir_bloques_sentido_pdf(
                            grafo_snap,
                            comp_ida,
                            crit_sol_ida,
                            crit_enf_ida,
                            mostrar_todas_ida,
                            "mapa_pera_ida.png",
                            img_ida,
                            "PERA — Reporte Detallado de Viaje",
                            "Programa Estadistico de Rutas de Automoviles (Colombia) · Generado: " + fecha_gen,
                            perfil_txt,
                            clase_txt,
                        )
                        bloques_ordenados.append(("INICIO", cab_1))
                        bloques_ordenados.append(("PROTEGIDO", cmp_1))
                        bloques_ordenados.append(("LIBRE", det_1))

                    escritor = qt_gui.QPdfWriter(str(ruta_p))
                    escritor.setResolution(96)
                    escritor.setPageSize(qt_gui.QPageSize(qt_gui.QPageSize.PageSizeId.A4))
                    escritor.setPageMargins(
                        qt_core.QMarginsF(14.0, 14.0, 14.0, 14.0),
                        qt_gui.QPageLayout.Unit.Millimeter,
                    )
                    tit_doc = "PERA - Reporte de Viaje " + nom_o + " a " + nom_d
                    if es_ida_y_regreso:
                        tit_doc = tit_doc + " (Ida y Regreso)"
                    escritor.setTitle(tit_doc)

                    rect_px = escritor.pageLayout().paintRectPixels(escritor.resolution())
                    alto_footer_px = 26.0
                    tam_pagina = qt_core.QSizeF(
                        float(rect_px.width()),
                        max(200.0, float(rect_px.height()) - alto_footer_px),
                    )
                    html_doc = self._ensamblar_html_paginado_pdf(
                        qt_gui,
                        escritor,
                        tam_pagina,
                        mapa_recursos,
                        bloques_ordenados,
                        bloque_pie,
                    )

                    doc_pdf = self._crear_documento_medido_pdf(
                        qt_gui, escritor, tam_pagina, mapa_recursos, html_doc
                    )
                    total_pags = max(1, int(doc_pdf.pageCount()))
                    painter = qt_gui.QPainter(escritor)
                    try:
                        fuente_pie = qt_gui.QFont("Segoe UI", 8)
                        color_pie = qt_gui.QColor("#64748B")
                        ancho_p = float(tam_pagina.width())
                        alto_p = float(tam_pagina.height())
                        for idx_pg in range(total_pags):
                            if idx_pg > 0:
                                escritor.newPage()
                            painter.save()
                            painter.translate(0.0, -float(idx_pg) * alto_p)
                            clip_r = qt_core.QRectF(0.0, float(idx_pg) * alto_p, ancho_p, alto_p)
                            doc_pdf.drawContents(painter, clip_r)
                            painter.restore()

                            painter.save()
                            painter.setFont(fuente_pie)
                            painter.setPen(color_pie)
                            rect_pie = qt_core.QRectF(0.0, alto_p + 4.0, ancho_p, alto_footer_px - 4.0)
                            painter.drawText(
                                rect_pie,
                                qt_core.Qt.AlignmentFlag.AlignRight | qt_core.Qt.AlignmentFlag.AlignVCenter,
                                "Pagina " + str(idx_pg + 1) + " de " + str(total_pags),
                            )
                            painter.restore()
                    finally:
                        painter.end()

                    if ruta_p.exists() and ruta_p.stat().st_size > 1000:
                        ok = True
                        mensaje = "Reporte PDF guardado correctamente en: " + str(ruta_p)
                    else:
                        mensaje = "No se pudo generar el archivo PDF."
                except Exception as exc_pdf:
                    mensaje = "Error generando el reporte PDF: " + str(exc_pdf)
            return (ok, mensaje)

        def _preguntar_incluir_regreso_pdf(self):
            """Pregunta si desea incluir tambien la ruta de regreso cuando solo se calculo la ida."""
            box = qt_widgets.QMessageBox(self)
            box.setIcon(qt_widgets.QMessageBox.Icon.Question)
            box.setWindowTitle("Exportar Reporte de Viaje")
            box.setText("¿Deseas incluir tambien la ruta de regreso en el reporte PDF?")
            box.setInformativeText(
                "Si la incluyes, el PDF contendra un resumen consolidado (ida + regreso) "
                "y las secciones completas de ambos trayectos con sus respectivos mapas."
            )
            btn_ambas = box.addButton("Incluir ida y regreso", qt_widgets.QMessageBox.ButtonRole.AcceptRole)
            btn_ida = box.addButton("Solo ida", qt_widgets.QMessageBox.ButtonRole.ActionRole)
            box.addButton("Cancelar", qt_widgets.QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(btn_ambas)
            _estilizar_acentos_ventana(box, self._tema_efectivo)
            box.exec()
            decision = None
            clic = box.clickedButton()
            if clic is btn_ambas:
                decision = "AMBAS"
            elif clic is btn_ida:
                decision = "SOLO_IDA"
            return decision

        def _on_click_exportar_viaje(self):
            comp_base = self._ultima_comp_ida
            crit_base = self._criterio_enfocado_ida
            if comp_base is None and isinstance(self._ultima_comp, dict):
                comp_base = self._ultima_comp
                crit_base = self._criterio_enfocado
            res_act = None
            if isinstance(comp_base, dict):
                res_act = comp_base.get(crit_base)

            if res_act is None or (not res_act.get("valido")):
                self._mostrar_alerta(
                    "aviso",
                    "Exportar Reporte de Viaje",
                    "Primero calcula una ruta valida para poder exportar el reporte en PDF.",
                )
            else:
                ya_tiene_regreso = (
                    isinstance(self._ultima_comp_regreso, dict)
                    and self._ultima_comp_regreso.get(self._criterio_enfocado_regreso) is not None
                    and bool(self._ultima_comp_regreso.get(self._criterio_enfocado_regreso).get("valido"))
                )
                incluir_reg = False
                comp_reg_tmp = None
                crit_sol_reg_tmp = None
                crit_enf_reg_tmp = None
                continuar_exp = True

                if ya_tiene_regreso:
                    # El usuario ya calculo manualmente ambas rutas: exportar ambas directamente sin preguntar
                    incluir_reg = True
                else:
                    dec = self._preguntar_incluir_regreso_pdf()
                    if dec is None:
                        continuar_exp = False
                    elif dec == "AMBAS":
                        crit_r = self._preguntar_criterio_regreso("Criterio del regreso para el PDF")
                        if crit_r is None:
                            continuar_exp = False
                        else:
                            crit_sol_reg_tmp = str(crit_r).upper()
                            crit_enf_reg_tmp = "COSTO"
                            if crit_sol_reg_tmp in ("DISTANCIA", "TIEMPO", "COSTO"):
                                crit_enf_reg_tmp = crit_sol_reg_tmp
                            comp_reg_tmp = self.ctrl.comparar_tres_criterios(
                                int(self._id_destino_ida),
                                int(self._id_origen_ida),
                                int(self._ultimo_id_perfil),
                                str(self._ultima_clase_peaje),
                                bool(self._ultimo_estricto_ida),
                            )
                            res_r_chk = comp_reg_tmp.get(crit_enf_reg_tmp)
                            if res_r_chk is None or (not res_r_chk.get("valido")):
                                self._mostrar_alerta(
                                    "aviso",
                                    "Ruta de Regreso No Disponible",
                                    "No existe una ruta terrestre valida para el regreso. Se exportara unicamente el viaje de ida.",
                                )
                                incluir_reg = False
                                comp_reg_tmp = None
                            else:
                                incluir_reg = True

                if continuar_exp:
                    nom_sug = "reporte_viaje_pera.pdf"
                    if incluir_reg:
                        nom_sug = "reporte_viaje_ida_y_regreso_pera.pdf"
                    ruta, _ = qt_widgets.QFileDialog.getSaveFileName(
                        self,
                        "Guardar Reporte de Viaje en PDF",
                        nom_sug,
                        "Documento PDF (*.pdf)",
                    )
                    if ruta != "":
                        self._mostrar_carga("Generando reporte PDF...")
                        try:
                            app_inst = qt_widgets.QApplication.instance()
                            if app_inst is not None:
                                app_inst.processEvents()
                            ok, msg = self.exportar_reporte_viaje_pdf(
                                ruta,
                                incluir_regreso=incluir_reg,
                                comp_regreso_ext=comp_reg_tmp,
                                crit_sol_regreso_ext=crit_sol_reg_tmp,
                                crit_enf_regreso_ext=crit_enf_reg_tmp,
                            )
                        finally:
                            self._ocultar_carga()
                        if ok:
                            self._mostrar_toast("Reporte PDF exportado correctamente.")
                            self._mostrar_alerta("info", "Reporte PDF Guardado", msg)
                        else:
                            self._mostrar_alerta("aviso", "Error al Exportar PDF", msg)

        def _preguntar_formato_exportacion_tabla(self, nombre_tabla):
            """Pregunta al usuario si desea exportar en Excel (.xlsx) o CSV (.csv) antes del explorador."""
            box = qt_widgets.QMessageBox(self)
            box.setIcon(qt_widgets.QMessageBox.Icon.Question)
            box.setWindowTitle("Elegir formato de exportacion")
            box.setText("¿En que formato deseas exportar la tabla «" + str(nombre_tabla) + "»?")
            box.setInformativeText(
                "Excel (.xlsx) abre directamente con columnas y encabezados formateados; "
                "CSV (.csv) es un archivo de texto separado por punto y coma."
            )
            btn_xlsx = box.addButton("Excel (.xlsx)", qt_widgets.QMessageBox.ButtonRole.AcceptRole)
            btn_csv = box.addButton("Archivo CSV (.csv)", qt_widgets.QMessageBox.ButtonRole.ActionRole)
            box.addButton("Cancelar", qt_widgets.QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(btn_xlsx)
            _estilizar_acentos_ventana(box, self._tema_efectivo)
            box.exec()
            elegido = None
            clic = box.clickedButton()
            if clic is btn_xlsx:
                elegido = "XLSX"
            elif clic is btn_csv:
                elegido = "CSV"
            return elegido

        def _on_click_exportar_entidad(self):
            ent = self.combo_exportar_entidad.currentData()
            nom_amig = self.combo_exportar_entidad.currentText()
            if ent is None or str(ent).strip() == "":
                self._mostrar_alerta("aviso", "Exportar Tabla", "Selecciona una tabla valida para exportar.")
            else:
                formato = self._preguntar_formato_exportacion_tabla(nom_amig)
                ent_s = str(ent)
                if formato == "XLSX":
                    ruta, _ = qt_widgets.QFileDialog.getSaveFileName(
                        self,
                        "Guardar tabla en Excel",
                        ent_s + "_pera.xlsx",
                        "Libro de Excel (*.xlsx)",
                    )
                    if ruta != "":
                        ok, msg = self.ctrl.exportar_entidad_xlsx(ent_s, ruta)
                        if ok:
                            self._mostrar_toast("Tabla exportada a Excel (.xlsx) correctamente.")
                            self._mostrar_alerta("info", "Exportacion Exitosa", msg)
                        else:
                            self._mostrar_alerta("aviso", "Error al Exportar", msg)
                elif formato == "CSV":
                    ruta, _ = qt_widgets.QFileDialog.getSaveFileName(
                        self,
                        "Guardar tabla en CSV",
                        ent_s + "_pera.csv",
                        "Archivo CSV (*.csv)",
                    )
                    if ruta != "":
                        ok, msg = self.ctrl.exportar_entidad_csv(ent_s, ruta)
                        if ok:
                            self._mostrar_toast("Tabla exportada a CSV correctamente.")
                            self._mostrar_alerta("info", "Exportacion Exitosa", msg)
                        else:
                            self._mostrar_alerta("aviso", "Error al Exportar", msg)

        def _disparar_sync_fondo(self):
            """Dispara verificacion de revision_datos fuera del hilo principal Qt."""
            if self.ctrl.modo_actual == "PERSISTENTE" and (not self._sync_en_curso):
                self._sync_en_curso = True
                hilo = threading.Thread(target=self._worker_sync_fondo, daemon=True)
                hilo.start()

        def _worker_sync_fondo(self):
            """Hilo daemon que consulta revision_datos sin tocar widgets Qt."""
            hubo = False
            desc = False
            msg = ""
            try:
                hubo, desc, msg = self.ctrl.verificar_y_sincronizar()
            except Exception as exc:
                desc = True
                msg = str(exc)
            finally:
                self._sync_en_curso = False
                self.puente_sync.senal_sync.emit(bool(hubo), bool(desc), str(msg))

        def _manejar_resultado_sync(self, hubo_cambio, desconectado, mensaje):
            """Refresca UI en hilo principal tras polling protegiendo formularios sucios."""
            if self._sesion_cerrada:
                pass
            elif desconectado:
                self.lbl_badge_sync.setText("Sincronizacion pendiente")
                self.lbl_badge_sync.setStyleSheet(
                    "background-color: #B45309; color: #FFFFFF; padding: 5px 10px; border-radius: 4px;"
                )
                if not self._desconectado_sync_prev:
                    self._desconectado_sync_prev = True
                    self._registrar_evento_sync("Conexion pausada temporalmente (tus datos locales siguen disponibles).")
                    self._mostrar_toast("Conexion pausada temporalmente. Tus datos en pantalla siguen seguros.")
            elif hubo_cambio:
                self._desconectado_sync_prev = False
                self.lbl_badge_sync.setText("Sync rev. " + str(self.ctrl.ultima_revision_sincronizada))
                self.lbl_badge_sync.setStyleSheet(
                    "background-color: #1E3A5F; color: #E2E8F0; padding: 5px 10px; border-radius: 4px;"
                )
                hay_dirty = False
                for val_d in self._form_dirty.values():
                    if val_d:
                        hay_dirty = True
                self.refrescar_toda_la_ui(recalcular_ruta=(self._ultima_comp is not None))
                aviso = str(mensaje)
                if hay_dirty:
                    aviso = aviso + " (formulario en edicion preservado sin sobrescribir)"
                self._registrar_evento_sync(aviso)
            else:
                self.lbl_badge_sync.setText("Sync rev. " + str(self.ctrl.ultima_revision_sincronizada))

        def _centrar_en_monitor(self):
            """Centra la ventana respecto al area disponible del monitor actual."""
            pant = self.screen()
            if pant is None:
                app_inst = qt_widgets.QApplication.instance()
                if app_inst is not None:
                    pant = app_inst.primaryScreen()
            if pant is not None:
                disp = pant.availableGeometry()
                geo = self.frameGeometry()
                if geo.width() > disp.width() or geo.height() > disp.height():
                    nuevo_w = min(1360, max(960, disp.width() - 80))
                    nuevo_h = min(840, max(640, disp.height() - 80))
                    self.resize(nuevo_w, nuevo_h)
                    geo = self.frameGeometry()
                geo.moveCenter(disp.center())
                self.move(geo.topLeft())

        def changeEvent(self, evento):
            """Centra automaticamente la ventana cuando se restablece desde modo maximizado."""
            super().changeEvent(evento)
            if evento.type() == qt_core.QEvent.Type.WindowStateChange:
                est_act = self.windowState()
                es_max = bool(est_act & qt_core.Qt.WindowState.WindowMaximized)
                es_min = bool(est_act & qt_core.Qt.WindowState.WindowMinimized)
                es_full = bool(est_act & qt_core.Qt.WindowState.WindowFullScreen)
                if self._estaba_maximizada and (not es_max) and (not es_min) and (not es_full):
                    qt_core.QTimer.singleShot(0, self._centrar_en_monitor)
                self._estaba_maximizada = es_max

        def resizeEvent(self, evento):
            """Mantiene posicionada la notificacion flotante arriba a la derecha al redimensionar."""
            super().resizeEvent(evento)
            if hasattr(self, "toast_pera") and self.toast_pera is not None:
                self.toast_pera.reposicionar_si_visible()

        def _ir_a_configuracion(self):
            """Abre de inmediato la ventana de Configuracion centrada y consulta servicio en segundo plano."""
            _estilizar_acentos_ventana(self.dlg_configuracion, self._tema_efectivo)
            _centrar_ventana_en_monitor(self.dlg_configuracion, self)
            self.dlg_configuracion.show()
            self.dlg_configuracion.raise_()
            self.dlg_configuracion.activateWindow()
            if self.ctrl.modo_actual == "PERSISTENTE":
                self.refrescar_estado_servicio()

        def _on_radio_tema_toggled(self, marcado):
            """Aplica el tema elegido al pulsar cualquiera de los botones de modo visual."""
            if marcado and (not self._actualizando_ui):
                modo_nuevo = "SISTEMA"
                if self.rb_tema_claro.isChecked():
                    modo_nuevo = "CLARO"
                elif self.rb_tema_oscuro.isChecked():
                    modo_nuevo = "OSCURO"
                self.cambiar_tema_aplicacion(modo_nuevo, persistir=True)

        def _on_tema_sistema_cambiado(self, *_args):
            """Reacciona en vivo si el usuario cambia el tema de Windows estando en Modo Sistema."""
            if (not self._cambiando_tema_interno) and (self._modo_tema == "SISTEMA"):
                self.cambiar_tema_aplicacion("SISTEMA", persistir=False)

        def cambiar_tema_aplicacion(self, modo_tema, persistir=True, mostrar_toast=True):
            """Cambia el tema visual (SISTEMA, CLARO u OSCURO) al instante y notifica con Toast."""
            app_inst = qt_widgets.QApplication.instance()
            modo_norm = str(modo_tema).strip().upper()
            if modo_norm not in MODOS_TEMA_PERA:
                modo_norm = TEMA_DEFECTO_PERA
            tema_ef = "CLARO"
            self._cambiando_tema_interno = True
            try:
                if app_inst is not None:
                    modo_norm, tema_ef = _aplicar_tema_qt(app_inst, modo_norm)
                if self.styleSheet() != _obtener_qss_ventana_pera(tema_ef):
                    _estilizar_acentos_ventana(self, tema_ef)
            finally:
                self._cambiando_tema_interno = False
            self._modo_tema = modo_norm
            self._tema_efectivo = tema_ef
            if persistir:
                _guardar_tema_pera(modo_norm)

            prev_upd = self._actualizando_ui
            self._actualizando_ui = True
            if modo_norm == "CLARO":
                self.rb_tema_claro.setChecked(True)
            elif modo_norm == "OSCURO":
                self.rb_tema_oscuro.setChecked(True)
            else:
                self.rb_tema_sistema.setChecked(True)
            self._actualizando_ui = prev_upd

            etq_modo = "Modo Sistema (Predeterminado)"
            origen_txt = "detectado del sistema operativo"
            if modo_norm == "CLARO":
                etq_modo = "Modo Claro"
                origen_txt = "seleccion manual"
            elif modo_norm == "OSCURO":
                etq_modo = "Modo Oscuro"
                origen_txt = "seleccion manual"
            etq_ef = "Claro"
            if tema_ef == "OSCURO":
                etq_ef = "Oscuro"
            self.lbl_estado_tema.setText(
                "Configuracion activa: "
                + etq_modo
                + " | Tema aplicado: "
                + etq_ef
                + " ("
                + origen_txt
                + ")."
            )
            if hasattr(self, "dlg_configuracion") and self.dlg_configuracion is not None:
                _estilizar_acentos_ventana(self.dlg_configuracion, tema_ef)
            if mostrar_toast:
                self._mostrar_toast("Apariencia aplicada: " + etq_modo + " (" + etq_ef + ").")

        def solicitar_salida_app(self):
            """Dispara el cierre ordenado de la aplicacion (igual que pulsar la X de Windows)."""
            self.close()

        def _crear_dialogo_cierre(self):
            """Construye el cuadro modal redondeado con barra de carga dinamica al salir."""
            dlg = qt_widgets.QDialog(self)
            dlg.setWindowTitle("Saliendo de PERA")
            dlg.setModal(True)
            dlg.setFixedSize(430, 145)
            dlg.setWindowFlags(
                qt_core.Qt.WindowType.Dialog
                | qt_core.Qt.WindowType.CustomizeWindowHint
                | qt_core.Qt.WindowType.WindowTitleHint
            )
            _estilizar_acentos_ventana(dlg, self._tema_efectivo)

            lay = qt_widgets.QVBoxLayout(dlg)
            lay.setContentsMargins(16, 14, 16, 14)
            lay.setSpacing(10)

            card = qt_widgets.QFrame()
            card.setObjectName("CardPERA")
            lay_c = qt_widgets.QVBoxLayout(card)
            lay_c.setContentsMargins(16, 14, 16, 14)
            lay_c.setSpacing(8)

            lbl_tit = qt_widgets.QLabel("Saliendo del programa...")
            lbl_tit.setObjectName("KpiValor")
            lbl_sub = qt_widgets.QLabel("Cerrando sesion y finalizando PERA de forma segura.")
            lbl_sub.setObjectName("KpiTitulo")

            barra = qt_widgets.QProgressBar()
            barra.setObjectName("ProgresoPERA")
            barra.setRange(0, 0)
            barra.setTextVisible(False)
            barra.setFixedHeight(12)

            lay_c.addWidget(lbl_tit)
            lay_c.addWidget(lbl_sub)
            lay_c.addWidget(barra)
            lay.addWidget(card)

            _centrar_ventana_en_monitor(dlg, self)
            return (dlg, barra)

        def _guardar_preferencias_usuario(self):
            """Guarda modo de color, modo estricto y filtro solo activas en pera_config.json."""
            if not (self._silenciar_dialogos or self._operaciones_sincronas):
                _guardar_config_json_pera(
                    {
                        "modo_tema": self._modo_tema,
                        "modo_estricto_rutas": self.chk_modo_estricto.isChecked(),
                        "solo_ciudades_activas": self.chk_solo_act_ciu.isChecked(),
                    }
                )

        def _ejecutar_limpieza_final(self):
            """Guarda configuraciones JSON, detiene temporizadores y cierra recursos de la sesion."""
            self._guardar_preferencias_usuario()
            self.timer_sync.stop()
            for v_g in self._ventanas_graficas:
                try:
                    v_g.close()
                except Exception:
                    pass
            if hasattr(self, "dlg_configuracion") and self.dlg_configuracion is not None:
                try:
                    self.dlg_configuracion.close()
                except Exception:
                    pass
            app_inst = qt_widgets.QApplication.instance()
            if app_inst is not None:
                hints = app_inst.styleHints()
                if hints is not None and hasattr(hints, "colorSchemeChanged"):
                    try:
                        hints.colorSchemeChanged.disconnect(self._on_tema_sistema_cambiado)
                    except (TypeError, RuntimeError):
                        pass
            if not self._sesion_cerrada:
                self._sesion_cerrada = True
                self.ctrl.cerrar_sesion()
            try:
                self.tmp_dir_mapa.cleanup()
            except OSError:
                pass

        def closeEvent(self, evento):
            """Intercepta el boton Salir y la X de Windows para mostrar el cuadro de salida (1 s)."""
            if self._silenciar_dialogos or self._operaciones_sincronas or self._cierre_autorizado:
                self._ejecutar_limpieza_final()
                evento.accept()
            else:
                evento.ignore()
                if (not self._cierre_en_progreso) and self._confirmar_accion(
                    "Confirmar salida",
                    "¿Está seguro de que desea salir de PERA?",
                ):
                    self._cierre_en_progreso = True
                    self.timer_sync.stop()
                    dlg_cierre, _ = self._crear_dialogo_cierre()
                    self._dlg_cierre_activo = dlg_cierre
                    dlg_cierre.show()

                    estado_cierre = {"sesion_ok": False}

                    def _cerrar_sesion_bg():
                        try:
                            if not self._sesion_cerrada:
                                self._sesion_cerrada = True
                                self.ctrl.cerrar_sesion()
                        except Exception:
                            pass
                        estado_cierre["sesion_ok"] = True

                    hilo_c = threading.Thread(target=_cerrar_sesion_bg, daemon=True)
                    hilo_c.start()

                    t_inicio_cierre = time.monotonic()

                    def _verificar_fin_cierre():
                        trans = time.monotonic() - t_inicio_cierre
                        listo_tiempo = trans >= 1.0
                        listo_red = estado_cierre["sesion_ok"] or (trans >= 2.5)
                        if listo_tiempo and listo_red:
                            if self._dlg_cierre_activo is not None:
                                self._dlg_cierre_activo.close()
                                self._dlg_cierre_activo = None
                            self._cierre_autorizado = True
                            self.close()
                        else:
                            qt_core.QTimer.singleShot(50, _verificar_fin_cierre)

                    qt_core.QTimer.singleShot(1000, _verificar_fin_cierre)

    return (qt_core, qt_widgets, DialogoModoInicioPERA, InterfazPERA)


def lanzar_interfaz_pera(puerto_api=PUERTO_LOCAL_DEFECTO, modo_inicial=None, auto_verificar=False):
    """Lanza la aplicacion de escritorio completa InterfazPERA (Etapa 5)."""
    reporte = {
        "exito": False,
        "modo": "",
        "pestanas": 0,
        "leaflet_dom_ok": False,
        "tiles_cargados": 0,
        "colores_mapa": 0,
        "ram_mb": 0.0,
        "errores": [],
    }
    try:
        qt_core, qt_widgets, DialogoModoInicioPERA, DialogoInicioCargaPERA = _construir_dialogo_inicio_pera()
    except Exception as exc:
        reporte["errores"].append("Error cargando PySide6: " + str(exc))
        print("ERROR UI:", reporte["errores"][0])
        return reporte

    # Registrar AppUserModelID en Windows antes de QApplication para que la barra de tareas use el icono de PERA
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PERA.Colombia.Desktop.1.0")
        except Exception:
            pass

    app = qt_widgets.QApplication.instance()
    if app is None:
        app = qt_widgets.QApplication(["PERA"])
    _aplicar_icono_aplicacion_pera(app)
    _, tema_ef_ini = _aplicar_tema_qt(app, _leer_tema_guardado_pera())

    # Opcion 3: precarga silenciosa en hilo secundario de QtWebEngine y folium mientras el usuario elige modo
    estado_pre_web = {"web_fin": False, "fol_fin": False, "err": ""}
    ev_usuario_eligio = threading.Event()

    def _precargar_modulos_silencioso():
        try:
            importlib.import_module("PySide6.QtWebEngineCore")
            importlib.import_module("PySide6.QtWebEngineWidgets")
        except Exception as exc_w:
            estado_pre_web["err"] = str(exc_w)
        estado_pre_web["web_fin"] = True
        if not ev_usuario_eligio.is_set():
            try:
                importlib.import_module("folium")
            except Exception:
                pass
        estado_pre_web["fol_fin"] = True

    if not auto_verificar:
        hilo_sil = threading.Thread(target=_precargar_modulos_silencioso, daemon=True)
        hilo_sil.start()
    else:
        estado_pre_web["web_fin"] = True
        estado_pre_web["fol_fin"] = True

    modo_sel = modo_inicial
    if modo_sel not in ("PERSISTENTE", "TEMPORAL"):
        dlg = DialogoModoInicioPERA(puerto_api)
        if dlg.exec() == qt_widgets.QDialog.DialogCode.Accepted:
            modo_sel = dlg.modo_elegido
    ev_usuario_eligio.set()

    if modo_sel in ("PERSISTENTE", "TEMPORAL"):
        dlg_splash = None
        if not auto_verificar:
            dlg_splash = DialogoInicioCargaPERA(modo_sel, tema_ef_ini)
            dlg_splash.show()
            dlg_splash.raise_()
            dlg_splash.activateWindow()
            for _ in range(4):
                app.processEvents()
                dlg_splash.repaint()
                time.sleep(0.02)

        cli = ClienteHTTPPython(HOST_LOCAL, int(puerto_api))
        ctrl = ControladorPERA(cli)
        motor_est = MotorEstadistico()
        gen_mapa = GeneradorMapaFolium()
        tmp_dir_pre = tempfile.TemporaryDirectory()
        ruta_html_pre = Path(tmp_dir_pre.name) / "mapa_pera_etapa5.html"

        # Opcion 2: cargar datos/persistencia (I/O) EN PARALELO con InterfazPERA sin contencion de import lock
        estado_pre_datos = {"fin": False, "ok": False, "msg": ""}

        def _worker_precarga_datos():
            try:
                if modo_sel == "PERSISTENTE":
                    ok_w, msg_w = ctrl.iniciar_modo_persistente()
                else:
                    ok_w, msg_w = ctrl.iniciar_modo_temporal()
                estado_pre_datos["ok"] = bool(ok_w)
                estado_pre_datos["msg"] = str(msg_w)
            except Exception as exc_d:
                estado_pre_datos["ok"] = False
                estado_pre_datos["msg"] = str(exc_d)
            estado_pre_datos["fin"] = True

        if not auto_verificar:
            hilo_datos = threading.Thread(target=_worker_precarga_datos, daemon=True)
            hilo_datos.start()

        try:
            # Esperar a que termine cualquier import activo en hilo_sil para evitar contencion de GIL/import-lock
            while (not estado_pre_web["web_fin"]) or (not estado_pre_web["fol_fin"]):
                app.processEvents()
                time.sleep(0.015)
            if estado_pre_web["err"] != "":
                raise RuntimeError(estado_pre_web["err"])
            qt_core, qt_widgets, DialogoModoInicioPERA, InterfazPERA = _construir_clases_ui_pera()
            if dlg_splash is not None:
                app.processEvents()
        except Exception as exc:
            if dlg_splash is not None:
                dlg_splash.close()
            try:
                tmp_dir_pre.cleanup()
            except OSError:
                pass
            reporte["errores"].append("Error cargando PySide6 WebEngine/UI: " + str(exc))
            print("ERROR UI:", reporte["errores"][0])
            return reporte

        ventana = InterfazPERA(ctrl, motor_est, gen_mapa, tmp_dir_mapa=tmp_dir_pre)
        if auto_verificar:
            ventana.show()
            app.processEvents()
            ok_ini, msg_ini = ventana.iniciar_sesion_y_cargar(modo_sel)
        else:
            if not estado_pre_datos["fin"]:
                if dlg_splash is not None:
                    dlg_splash.actualizar_estado("Finalizando conexion y carga de red vial...")
                while not estado_pre_datos["fin"]:
                    app.processEvents()
                    time.sleep(0.015)
            ok_ini = estado_pre_datos["ok"]
            msg_ini = estado_pre_datos["msg"]
            if ok_ini:
                if dlg_splash is not None:
                    dlg_splash.actualizar_estado("Preparando mapa interactivo de Colombia...")
                estado_html = {"fin": False}

                def _worker_html_inicial():
                    try:
                        gen_mapa.generar_html_mapa(
                            ctrl.grafo,
                            None,
                            "COSTO",
                            ruta_html_pre,
                            False,
                            None,
                            None,
                        )
                    except Exception:
                        pass
                    estado_html["fin"] = True

                hilo_h = threading.Thread(target=_worker_html_inicial, daemon=True)
                hilo_h.start()
                while not estado_html["fin"]:
                    app.processEvents()
                    time.sleep(0.015)

                ventana.aplicar_sesion_precargada(msg_ini)
                ventana.setWindowState(qt_core.Qt.WindowState.WindowMaximized)
                ventana.showMaximized()
                app.processEvents()
                if dlg_splash is not None:
                    dlg_splash.close()
                ventana.cargar_mapa_html_pregenerado()
            else:
                if dlg_splash is not None:
                    dlg_splash.close()

        if not ok_ini:
            reporte["errores"].append(msg_ini)
            ventana.close()
        else:
            reporte["modo"] = ctrl.modo_actual
            reporte["pestanas"] = ventana.tabs_principales.count()
            if auto_verificar:
                t_ini = time.monotonic()
                while (not ventana._web_load_ok) and (time.monotonic() - t_ini) < 12.0:
                    app.processEvents()
                    time.sleep(0.05)
                t_tiles = time.monotonic()
                while (time.monotonic() - t_tiles) < 2.2:
                    app.processEvents()
                    time.sleep(0.05)

                js_res = {"listo": False, "datos": None}

                def _cb_js(val):
                    js_res["datos"] = val
                    js_res["listo"] = True

                ventana.web_view.page().runJavaScript(
                    "JSON.stringify({hasL: typeof L !== 'undefined', tilesLoaded: document.querySelectorAll('img.leaflet-tile-loaded').length, paths: document.querySelectorAll('path.leaflet-interactive').length})",
                    _cb_js,
                )
                t_j = time.monotonic()
                while (not js_res["listo"]) and (time.monotonic() - t_j) < 4.0:
                    app.processEvents()
                    time.sleep(0.05)
                if isinstance(js_res["datos"], str):
                    try:
                        d_js = json.loads(js_res["datos"])
                        reporte["leaflet_dom_ok"] = bool(d_js.get("hasL", False)) and int(d_js.get("paths", 0)) >= 1
                        reporte["tiles_cargados"] = int(d_js.get("tilesLoaded", 0))
                    except ValueError:
                        pass
                reporte["colores_mapa"] = _contar_colores_muestra_qimage(ventana.web_view.grab().toImage())
                reporte["ram_mb"] = _medir_ram_proceso_mb()
                reporte["exito"] = (
                    reporte["pestanas"] == 4
                    and reporte["leaflet_dom_ok"]
                    and reporte["colores_mapa"] > 1
                )
                ventana.close()
                app.processEvents()
            else:
                app.exec()
                reporte["exito"] = True
                reporte["ram_mb"] = _medir_ram_proceso_mb()
    else:
        reporte["exito"] = True
    return reporte


# ============================================================================
# SECCION 12: AUTOVERIFICACION DE FASE 4B (NUCLEO CLIENTE + PARIDAD C++98 + PoC)
# ============================================================================

def _parsear_moneda_cop_cpp(texto_val):
    """Convierte formato '67.490' o '0' de formatearMonedaCop() de C++98 a float."""
    limpio = str(texto_val).replace(".", "").replace(",", ".").strip()
    ok_f, num = convertir_flotante_estricto(limpio)
    if not ok_f:
        num = -1.0
    return num


def _parsear_tiempo_cpp_a_min(texto_t):
    """Convierte formato '1 h 52 min' o '45 min' de C++98 a minutos enteros."""
    txt = str(texto_t).strip()
    m_hm = re.search(r"(\d+)\s*h\s*(\d+)\s*min", txt)
    if m_hm is not None:
        mins = int(m_hm.group(1)) * 60 + int(m_hm.group(2))
    else:
        m_m = re.search(r"(\d+)\s*min", txt)
        if m_m is not None:
            mins = int(m_m.group(1))
        else:
            mins = -1
    return mins


def _parsear_bloque_ruta_cpp(bloque_txt, id_inactivo_esperado=None):
    """Interpreta con estados explicitos la salida de DLDD-MAFF-JDLA.exe (sin usar el grafo Python)."""
    res = {
        "estado_parseo": "SIN_RESPUESTA",
        "error_parseo": "",
        "valido": False,
        "distancia_km": -1.0,
        "tiempo_min": -1,
        "combustible_l": -1.0,
        "costo_comb_cop": -1.0,
        "peajes_n": -1,
        "costo_peajes_cop": -1.0,
        "costo_total_cop": -1.0,
        "costo_incompleto": False,
        "tramos_ids": [],
        "vertices_nombres": [],
        "peajes_ids": [],
        "inactivo_rechazado": False,
    }
    txt = ""
    if bloque_txt is not None:
        txt = str(bloque_txt)

    if txt.strip() == "":
        res["estado_parseo"] = "SIN_RESPUESTA"
        res["error_parseo"] = "Bloque de salida C++98 vacio"
    elif id_inactivo_esperado is not None:
        patron_inac = "Sin coincidencias para '" + str(id_inactivo_esperado) + "'."
        if patron_inac in txt:
            res["estado_parseo"] = "VERTICE_INACTIVO"
            res["inactivo_rechazado"] = True
        else:
            res["estado_parseo"] = "ERROR_INTERPRETACION"
            res["error_parseo"] = "No se encontro rechazo explicito: " + patron_inac
    elif "RUTA NO DISPONIBLE" in txt:
        res["estado_parseo"] = "RUTA_NO_DISPONIBLE"
        res["valido"] = False
    elif "RESULTADO DE CALCULO DE RUTA" in txt:
        pos_ini = txt.find("RESULTADO DE CALCULO DE RUTA")
        pos_fin = txt.find("Desea calcular tambien", pos_ini)
        if pos_fin > pos_ini:
            seg = txt[pos_ini:pos_fin]
        else:
            seg = txt[pos_ini:]

        faltantes = []
        m_dist = re.search(r"Distancia:\s*([0-9]+(?:\.[0-9]+)?)\s*km", seg)
        if m_dist is not None:
            res["distancia_km"] = float(m_dist.group(1))
        else:
            faltantes.append("Distancia")

        m_time = re.search(r"Tiempo:\s*((?:\d+\s*h\s*)?\d+\s*min)", seg)
        if m_time is not None:
            res["tiempo_min"] = _parsear_tiempo_cpp_a_min(m_time.group(1))
        if res["tiempo_min"] < 0:
            faltantes.append("Tiempo")

        m_comb = re.search(r"Combustible:\s*([0-9]+(?:\.[0-9]+)?)\s*L\s*\(([0-9\.]+)\s*COP\)", seg)
        if m_comb is not None:
            res["combustible_l"] = float(m_comb.group(1))
            res["costo_comb_cop"] = _parsear_moneda_cop_cpp(m_comb.group(2))
        if res["combustible_l"] < 0.0 or res["costo_comb_cop"] < 0.0:
            faltantes.append("Combustible")

        m_peaj = re.search(r"Peajes\s*\((\d+)\):\s*([0-9\.]+)\s*COP", seg)
        if m_peaj is not None:
            res["peajes_n"] = int(m_peaj.group(1))
            res["costo_peajes_cop"] = _parsear_moneda_cop_cpp(m_peaj.group(2))
        if res["peajes_n"] < 0 or res["costo_peajes_cop"] < 0.0:
            faltantes.append("Peajes")

        m_tot = re.search(r"Costo TOTAL:\s*([0-9\.]+)\s*COP", seg)
        if m_tot is not None:
            res["costo_total_cop"] = _parsear_moneda_cop_cpp(m_tot.group(1))
        if res["costo_total_cop"] < 0.0:
            faltantes.append("Costo TOTAL")

        es_incomp_seg = ("COSTO_INCOMPLETO" in seg) or ("COSTO ESTIMADO" in seg)
        tiene_badge_costo = es_incomp_seg or ("COSTO COMPLETO VERIFICADO" in seg)
        if not tiene_badge_costo:
            faltantes.append("BadgeEstadoCosto")
        res["costo_incompleto"] = es_incomp_seg

        # Extraccion independiente de tramos y nombres de vertices impresos por C++98
        tr_det = re.findall(r"^\s*\d+\.\s*\[T(\d+)\]\s+(.+?)\s*->\s*(.+?)\s*\|", seg, re.MULTILINE)
        vistos_tr = set()
        continuidad_ok = True
        ultimo_dest = None
        for tid_s, nom_o_s, nom_d_s in tr_det:
            tid_i = int(tid_s)
            if tid_i not in vistos_tr:
                vistos_tr.add(tid_i)
                res["tramos_ids"].append(tid_i)
                o_clean = nom_o_s.strip()
                d_clean = nom_d_s.strip()
                if len(res["vertices_nombres"]) == 0:
                    res["vertices_nombres"].append(o_clean)
                elif ultimo_dest is not None and ultimo_dest != o_clean:
                    continuidad_ok = False
                res["vertices_nombres"].append(d_clean)
                ultimo_dest = d_clean
        if len(res["tramos_ids"]) == 0:
            faltantes.append("Tramos")
        elif not continuidad_ok:
            faltantes.append("ContinuidadVertices")

        idx_p_sec = seg.find("PEAJES CONTABILIZADOS")
        if idx_p_sec >= 0:
            idx_p_fin = seg.find("Detalle de tarifas o correspondencias pendientes:", idx_p_sec)
            if idx_p_fin > idx_p_sec:
                sec_pj = seg[idx_p_sec:idx_p_fin]
            else:
                sec_pj = seg[idx_p_sec:]
            pj_matches = re.findall(r"^\s*-\s+[^\n]*?\(ID\s+(\d+),", sec_pj, re.MULTILINE)
            for pid_s in pj_matches:
                res["peajes_ids"].append(int(pid_s))
            if res["peajes_n"] >= 0 and len(res["peajes_ids"]) != res["peajes_n"]:
                faltantes.append("ConteoPeajes")
        else:
            faltantes.append("SeccionPeajes")

        if len(faltantes) == 0:
            res["estado_parseo"] = "RUTA_VALIDA"
            res["valido"] = True
        else:
            res["estado_parseo"] = "ERROR_INTERPRETACION"
            res["valido"] = False
            res["error_parseo"] = "Campos faltantes o no interpretables: " + ", ".join(faltantes)
    else:
        res["estado_parseo"] = "ERROR_INTERPRETACION"
        res["error_parseo"] = "Salida C++98 sin encabezado ni estado reconocible"
    return res


def _evaluar_paridad_escenario_cpp_py(res_cpp, res_py, grafo_py, es_inactivo):
    """Evalua coincidencia entre salida interpretada de C++98 y Python usando estados explicitos y tolerancias."""
    coincide = False
    motivo_dif = ""
    est_cpp = str(res_cpp.get("estado_parseo", "SIN_RESPUESTA"))

    if est_cpp in ("SIN_RESPUESTA", "ERROR_INTERPRETACION"):
        motivo_dif = "Fallo interpretacion C++98 (" + est_cpp + "): " + str(res_cpp.get("error_parseo", ""))
    elif es_inactivo:
        coincide = (est_cpp == "VERTICE_INACTIVO") and (not res_py["valido"])
        if not coincide:
            motivo_dif = "Inactivo divergente: estado_cpp=" + est_cpp + " py_valido=" + str(res_py["valido"])
    elif not res_py["valido"]:
        coincide = est_cpp == "RUTA_NO_DISPONIBLE"
        if not coincide:
            motivo_dif = "Se esperaba RUTA_NO_DISPONIBLE en C++98 y se obtuvo estado=" + est_cpp
    elif est_cpp == "RUTA_VALIDA":
        tr_py = [int(t["id_tramo"]) for t in res_py["secuencia_tramos"]]
        v_nom_py = [
            str(grafo_py.ciudades[int(vid)]["nombre"])
            for vid in res_py["secuencia_vertices"]
            if int(vid) in grafo_py.ciudades
        ]
        pj_py = [int(p["id_peaje"]) for p in res_py["detalle_peajes"]]
        t_py_min = int(round(float(res_py["tiempo_total_min"])))
        # Comprobar continuidad topologica de tramos en referencia
        cont_top_ok = True
        idx_c = 0
        while idx_c + 1 < len(tr_py):
            ta = grafo_py.tramos.get(tr_py[idx_c])
            tb = grafo_py.tramos.get(tr_py[idx_c + 1])
            if ta is None or tb is None or int(ta["id_destino"]) != int(tb["id_origen"]):
                cont_top_ok = False
            idx_c = idx_c + 1
        coincide = (
            cont_top_ok
            and tr_py == res_cpp["tramos_ids"]
            and v_nom_py == res_cpp["vertices_nombres"]
            and pj_py == res_cpp["peajes_ids"]
            and abs(float(res_py["distancia_total_km"]) - res_cpp["distancia_km"]) <= 0.02
            and abs(t_py_min - res_cpp["tiempo_min"]) <= 1
            and abs(float(res_py["combustible_litros"]) - res_cpp["combustible_l"]) <= 0.02
            and abs(float(res_py["costo_combustible_cop"]) - res_cpp["costo_comb_cop"]) <= 2.0
            and abs(float(res_py["costo_peajes_cop"]) - res_cpp["costo_peajes_cop"]) <= 2.0
            and abs(float(res_py["costo_total_cop"]) - res_cpp["costo_total_cop"]) <= 2.0
            and bool(res_py["costo_incompleto"]) == bool(res_cpp["costo_incompleto"])
        )
        if not coincide:
            motivo_dif = (
                "tr=" + str(tr_py) + "/" + str(res_cpp["tramos_ids"])
                + " | vNom=" + str(v_nom_py) + "/" + str(res_cpp["vertices_nombres"])
                + " | pj=" + str(pj_py) + "/" + str(res_cpp["peajes_ids"])
                + " | dist=" + str(round(res_py["distancia_total_km"], 2)) + "/" + str(res_cpp["distancia_km"])
                + " | t=" + str(t_py_min) + "/" + str(res_cpp["tiempo_min"])
                + " | combL=" + str(round(res_py["combustible_litros"], 2)) + "/" + str(res_cpp["combustible_l"])
                + " | cComb=" + str(round(res_py["costo_combustible_cop"], 0)) + "/" + str(res_cpp["costo_comb_cop"])
                + " | cPj=" + str(round(res_py["costo_peajes_cop"], 0)) + "/" + str(res_cpp["costo_peajes_cop"])
                + " | tot=" + str(round(res_py["costo_total_cop"], 0)) + "/" + str(res_cpp["costo_total_cop"])
                + " | inc=" + str(res_py["costo_incompleto"]) + "/" + str(res_cpp["costo_incompleto"])
            )
    else:
        motivo_dif = "Python devolvio ruta valida pero C++98 devolvio estado=" + est_cpp
    return (coincide, motivo_dif)


def ejecutar_comparacion_paridad_cpp98_vs_python(grafo_py):
    """Ejecuta DLDD-MAFF-JDLA.exe SIN modificar via Windows ConPTY y compara 18 escenarios contra Python."""
    reporte = {
        "ejecutado": False,
        "etapa2_cpp_ok": False,
        "escenarios_totales": 0,
        "escenarios_coincidentes": 0,
        "diferencias": [],
        "detalle_escenarios": [],
        "error": "",
    }
    exe_cpp = resolver_raiz_proyecto() / "Aplicativo_de_C++" / "DLDD-MAFF-JDLA.exe"
    if os.name != "nt" or (not exe_cpp.exists()):
        reporte["error"] = "Ejecutable C++98 no disponible en " + str(exe_cpp)
        return reporte

    # 1. Ejecutar --test-etapa2 del binario C++98 (valida Perfil 4 sin clase y reglas de negocio base)
    try:
        proc_e2 = subprocess.run(
            [str(exe_cpp), "--test-etapa2"],
            cwd=str(exe_cpp.parent),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        reporte["etapa2_cpp_ok"] = (proc_e2.returncode == 0) and ("9/9 OK" in proc_e2.stdout)
    except Exception as exc_e2:
        reporte["error"] = "Error ejecutando --test-etapa2 C++98: " + str(exc_e2)
        return reporte

    # 2. Definir los 18 escenarios nacionales (mismos casos en ambos motores)
    escenarios = [
        ("S01_Baq_Ctg_Gd", 8001, 13001, "DISTANCIA", 1, "", True, False),
        ("S02_Baq_Ctg_Gc", 8001, 13001, "COSTO", 1, "", True, False),
        ("S03_Val_Ctg_Gd", 20001, 13001, "DISTANCIA", 1, "", True, False),
        ("S04_Ctg_Val_Gc_Inv", 13001, 20001, "COSTO", 1, "", True, False),
        ("S05_Val_Agu_Ida_Gd", 20001, 20011, "DISTANCIA", 1, "", True, False),
        ("S06_Agu_Val_Vue_Gd", 20011, 20001, "DISTANCIA", 1, "", True, False),
        ("S07_Cali_Buga_Estambul", 76001, 76111, "COSTO", 1, "", True, False),
        ("S08_Buga_Cali_SinEstambul", 76111, 76001, "COSTO", 1, "", True, False),
        ("S09_Bog_Cuc_Estricto", 11001, 54001, "COSTO", 1, "", True, False),
        ("S10_Bog_Cuc_Exploratorio", 11001, 54001, "COSTO", 1, "", False, False),
        ("S11_Med_Cali_Gd", 5001, 76001, "DISTANCIA", 1, "", True, False),
        ("S12_Med_Cali_Gc_Alterna", 5001, 76001, "COSTO", 1, "", True, False),
        ("S13_Baq_Ctg_P4_C34", 8001, 13001, "COSTO", 4, "CARGA_3_4E", True, False),
        ("S14_Bog_Tun_Accenorte_Est", 11001, 15001, "COSTO", 3, "", True, False),
        ("S15_Bog_Tun_Accenorte_Exp", 11001, 15001, "COSTO", 3, "", False, False),
        ("S16_YeCien_StaMarta_0Peajes", 100002, 47001, "COSTO", 1, "", True, False),
        ("S17_Bog_Leticia_SinConexion", 11001, 91001, "DISTANCIA", 1, "", True, False),
        ("S18_Med_Barbosa_Inactivo", 5001, 5079, "DISTANCIA", 1, "", True, True),
    ]
    reporte["escenarios_totales"] = len(escenarios)

    # 3. Conducir DLDD-MAFF-JDLA.exe SIN MODIFICAR via Windows ConPTY (Modo Temporal en memoria)
    wt = importlib.import_module("ctypes.wintypes")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    hpcon_t = ctypes.c_void_p

    class _CoordCon(ctypes.Structure):
        _fields_ = [("X", ctypes.c_short), ("Y", ctypes.c_short)]

    class _StartupInfoW(ctypes.Structure):
        _fields_ = [
            ("cb", wt.DWORD),
            ("lpReserved", wt.LPWSTR),
            ("lpDesktop", wt.LPWSTR),
            ("lpTitle", wt.LPWSTR),
            ("dwX", wt.DWORD),
            ("dwY", wt.DWORD),
            ("dwXSize", wt.DWORD),
            ("dwYSize", wt.DWORD),
            ("dwXCountChars", wt.DWORD),
            ("dwYCountChars", wt.DWORD),
            ("dwFillAttribute", wt.DWORD),
            ("dwFlags", wt.DWORD),
            ("wShowWindow", wt.WORD),
            ("cbReserved2", wt.WORD),
            ("lpReserved2", ctypes.POINTER(wt.BYTE)),
            ("hStdInput", wt.HANDLE),
            ("hStdOutput", wt.HANDLE),
            ("hStdError", wt.HANDLE),
        ]

    class _StartupInfoExW(ctypes.Structure):
        _fields_ = [("StartupInfo", _StartupInfoW), ("lpAttributeList", ctypes.c_void_p)]

    class _ProcInfo(ctypes.Structure):
        _fields_ = [
            ("hProcess", wt.HANDLE),
            ("hThread", wt.HANDLE),
            ("dwProcessId", wt.DWORD),
            ("dwThreadId", wt.DWORD),
        ]

    kernel32.CreatePipe.argtypes = [ctypes.POINTER(wt.HANDLE), ctypes.POINTER(wt.HANDLE), ctypes.c_void_p, wt.DWORD]
    kernel32.CreatePipe.restype = wt.BOOL
    kernel32.CreatePseudoConsole.argtypes = [_CoordCon, wt.HANDLE, wt.HANDLE, wt.DWORD, ctypes.POINTER(hpcon_t)]
    kernel32.CreatePseudoConsole.restype = ctypes.c_long
    kernel32.ClosePseudoConsole.argtypes = [hpcon_t]
    kernel32.ClosePseudoConsole.restype = None
    kernel32.InitializeProcThreadAttributeList.argtypes = [
        ctypes.c_void_p, wt.DWORD, wt.DWORD, ctypes.POINTER(ctypes.c_size_t)
    ]
    kernel32.InitializeProcThreadAttributeList.restype = wt.BOOL
    kernel32.UpdateProcThreadAttribute.argtypes = [
        ctypes.c_void_p, wt.DWORD, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p
    ]
    kernel32.UpdateProcThreadAttribute.restype = wt.BOOL
    kernel32.DeleteProcThreadAttributeList.argtypes = [ctypes.c_void_p]
    kernel32.DeleteProcThreadAttributeList.restype = None
    kernel32.CreateProcessW.argtypes = [
        wt.LPCWSTR, wt.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wt.BOOL, wt.DWORD, ctypes.c_void_p, wt.LPCWSTR,
        ctypes.POINTER(_StartupInfoW), ctypes.POINTER(_ProcInfo)
    ]
    kernel32.CreateProcessW.restype = wt.BOOL
    kernel32.ReadFile.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD), ctypes.c_void_p]
    kernel32.ReadFile.restype = wt.BOOL
    kernel32.WriteFile.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD), ctypes.c_void_p]
    kernel32.WriteFile.restype = wt.BOOL
    kernel32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
    kernel32.WaitForSingleObject.restype = wt.DWORD
    kernel32.CloseHandle.argtypes = [wt.HANDLE]
    kernel32.CloseHandle.restype = wt.BOOL
    kernel32.TerminateProcess.argtypes = [wt.HANDLE, wt.UINT]
    kernel32.TerminateProcess.restype = wt.BOOL

    in_r, in_w = wt.HANDLE(), wt.HANDLE()
    out_r, out_w = wt.HANDLE(), wt.HANDLE()
    if (not kernel32.CreatePipe(ctypes.byref(in_r), ctypes.byref(in_w), None, 0)) or (
        not kernel32.CreatePipe(ctypes.byref(out_r), ctypes.byref(out_w), None, 0)
    ):
        reporte["error"] = "No se pudieron crear pipes ConPTY"
        return reporte

    hpc = hpcon_t()
    hr = kernel32.CreatePseudoConsole(_CoordCon(160, 120), in_r, out_w, 0, ctypes.byref(hpc))
    kernel32.CloseHandle(in_r)
    kernel32.CloseHandle(out_w)
    if hr != 0:
        kernel32.CloseHandle(in_w)
        kernel32.CloseHandle(out_r)
        reporte["error"] = "CreatePseudoConsole devolvio HRESULT=" + str(hr)
        return reporte

    attr_size = ctypes.c_size_t(0)
    kernel32.InitializeProcThreadAttributeList(None, 1, 0, ctypes.byref(attr_size))
    attr_buf = ctypes.create_string_buffer(attr_size.value)
    kernel32.InitializeProcThreadAttributeList(attr_buf, 1, 0, ctypes.byref(attr_size))
    kernel32.UpdateProcThreadAttribute(
        attr_buf, 0, 0x00020016, hpc, ctypes.sizeof(hpcon_t), None, None
    )

    si = _StartupInfoExW()
    si.StartupInfo.cb = ctypes.sizeof(_StartupInfoExW)
    si.StartupInfo.dwFlags = 0x00000100
    si.lpAttributeList = ctypes.cast(attr_buf, ctypes.c_void_p)
    pi = _ProcInfo()
    cmd_buf = ctypes.create_unicode_buffer('"' + str(exe_cpp) + '"')
    ok_proc = kernel32.CreateProcessW(
        None, cmd_buf, None, None, False, 0x00080000, None, str(exe_cpp.parent),
        ctypes.byref(si.StartupInfo), ctypes.byref(pi)
    )
    if not ok_proc:
        kernel32.ClosePseudoConsole(hpc)
        kernel32.CloseHandle(in_w)
        kernel32.CloseHandle(out_r)
        kernel32.DeleteProcThreadAttributeList(attr_buf)
        reporte["error"] = "CreateProcessW fallo al iniciar DLDD-MAFF-JDLA.exe"
        return reporte

    cols_vt = 160
    rows_vt = 120
    pantalla_vt = [[" "] * cols_vt for _ in range(rows_vt)]
    cur_vt = {"r": 0, "c": 0, "pend": ""}
    chunks = []
    lock_buf = threading.Lock()
    stop_read = threading.Event()

    def _aplicar_vt100(texto_in):
        s = cur_vt["pend"] + texto_in
        cur_vt["pend"] = ""
        i = 0
        n = len(s)
        while i < n:
            ch = s[i]
            if ch == "\x1b":
                if i + 1 >= n:
                    cur_vt["pend"] = s[i:]
                    i = n
                elif s[i + 1] == "[":
                    j = i + 2
                    while j < n and (s[j] in "0123456789;?"):
                        j = j + 1
                    if j >= n:
                        cur_vt["pend"] = s[i:]
                        i = n
                    else:
                        cmd = s[j]
                        params = s[i + 2 : j].lstrip("?")
                        partes = params.split(";")
                        if cmd in ("H", "f"):
                            r_p = 1
                            c_p = 1
                            if len(partes) >= 1 and partes[0].isdigit():
                                r_p = int(partes[0])
                            if len(partes) >= 2 and partes[1].isdigit():
                                c_p = int(partes[1])
                            cur_vt["r"] = max(0, min(rows_vt - 1, r_p - 1))
                            cur_vt["c"] = max(0, min(cols_vt - 1, c_p - 1))
                        elif cmd == "C":
                            stp = 1
                            if len(partes) >= 1 and partes[0].isdigit():
                                stp = max(1, int(partes[0]))
                            cur_vt["c"] = min(cols_vt - 1, cur_vt["c"] + stp)
                        elif cmd == "D":
                            stp = 1
                            if len(partes) >= 1 and partes[0].isdigit():
                                stp = max(1, int(partes[0]))
                            cur_vt["c"] = max(0, cur_vt["c"] - stp)
                        elif cmd == "A":
                            stp = 1
                            if len(partes) >= 1 and partes[0].isdigit():
                                stp = max(1, int(partes[0]))
                            cur_vt["r"] = max(0, cur_vt["r"] - stp)
                        elif cmd == "B":
                            stp = 1
                            if len(partes) >= 1 and partes[0].isdigit():
                                stp = max(1, int(partes[0]))
                            cur_vt["r"] = min(rows_vt - 1, cur_vt["r"] + stp)
                        elif cmd == "J":
                            modo_j = 0
                            if len(partes) >= 1 and partes[0].isdigit():
                                modo_j = int(partes[0])
                            if modo_j in (2, 3):
                                rr = 0
                                while rr < rows_vt:
                                    pantalla_vt[rr] = [" "] * cols_vt
                                    rr = rr + 1
                            elif modo_j == 0:
                                cc = cur_vt["c"]
                                while cc < cols_vt:
                                    pantalla_vt[cur_vt["r"]][cc] = " "
                                    cc = cc + 1
                                rr = cur_vt["r"] + 1
                                while rr < rows_vt:
                                    pantalla_vt[rr] = [" "] * cols_vt
                                    rr = rr + 1
                        elif cmd == "K":
                            modo_k = 0
                            if len(partes) >= 1 and partes[0].isdigit():
                                modo_k = int(partes[0])
                            if modo_k == 0:
                                cc = cur_vt["c"]
                                while cc < cols_vt:
                                    pantalla_vt[cur_vt["r"]][cc] = " "
                                    cc = cc + 1
                            elif modo_k == 2:
                                pantalla_vt[cur_vt["r"]] = [" "] * cols_vt
                        i = j + 1
                elif s[i + 1] == "]":
                    j = i + 2
                    while j < n and s[j] != "\x07":
                        j = j + 1
                    if j >= n:
                        cur_vt["pend"] = s[i:]
                        i = n
                    else:
                        i = j + 1
                else:
                    i = i + 2
            elif ch == "\r":
                cur_vt["c"] = 0
                i = i + 1
            elif ch == "\n":
                if cur_vt["r"] + 1 < rows_vt:
                    cur_vt["r"] = cur_vt["r"] + 1
                else:
                    pantalla_vt.pop(0)
                    pantalla_vt.append([" "] * cols_vt)
                i = i + 1
            elif ch == "\x08":
                cur_vt["c"] = max(0, cur_vt["c"] - 1)
                i = i + 1
            elif ord(ch) >= 32:
                pantalla_vt[cur_vt["r"]][cur_vt["c"]] = ch
                if cur_vt["c"] + 1 < cols_vt:
                    cur_vt["c"] = cur_vt["c"] + 1
                i = i + 1
            else:
                i = i + 1

    def _leer_salida_conpty():
        buf_r = ctypes.create_string_buffer(8192)
        nread = wt.DWORD(0)
        while not stop_read.is_set():
            ok_r = kernel32.ReadFile(out_r, buf_r, 8192, ctypes.byref(nread), None)
            if (not ok_r) or nread.value == 0:
                stop_read.set()
            else:
                datos_c = buf_r.raw[: nread.value]
                with lock_buf:
                    chunks.append(datos_c)
                    _aplicar_vt100(datos_c.decode("utf-8", errors="replace"))

    hilo_lec = threading.Thread(target=_leer_salida_conpty, daemon=True)
    hilo_lec.start()

    def _texto_limpio():
        with lock_buf:
            crudo = b"".join(chunks).decode("utf-8", errors="replace")
        lim = re.sub(r"\x1b\][^\x07]*\x07", "", crudo)
        lim = re.sub(r"\x1b\[[0-9;]*m", "", lim)
        lim = re.sub(r"\x1b\[[0-9;]*[Hf]", "\n", lim)
        lim = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", " ", lim)
        return lim

    def _snapshot_pantalla_vt():
        with lock_buf:
            return "\n".join("".join(fila).rstrip() for fila in pantalla_vt)

    def _esperar_cualquiera(patrones, pos_ini, max_s=6.0):
        t0 = time.monotonic()
        hallado_pat = ""
        pos_fin = -1
        while pos_fin < 0 and (time.monotonic() - t0) < max_s:
            txt_a = _texto_limpio()
            for pat in patrones:
                idx_p = txt_a.find(pat, pos_ini)
                if idx_p >= 0 and (pos_fin < 0 or idx_p < pos_fin):
                    pos_fin = idx_p + len(pat)
                    hallado_pat = pat
            if pos_fin < 0:
                time.sleep(0.025)
        return (hallado_pat, pos_fin)

    def _resumen_pantalla_diag():
        lineas_no_vac = [ln.strip() for ln in _snapshot_pantalla_vt().splitlines() if ln.strip() != ""]
        return " | ".join(lineas_no_vac[-5:])

    def _esperar_estricto(patrones, pos_ini, paso_desc, max_s=6.0):
        pat_h, pos_h = _esperar_cualquiera(patrones, pos_ini, max_s)
        if pos_h < 0 or pat_h == "":
            raise TimeoutError(
                "Timeout ConPTY esperando "
                + str(patrones)
                + " en "
                + str(paso_desc)
                + " | pantalla: "
                + _resumen_pantalla_diag()
            )
        return (pat_h, pos_h)

    def _enviar(txt_s, paso_desc):
        datos_b = txt_s.encode("utf-8")
        nw = wt.DWORD(0)
        ok_w = bool(kernel32.WriteFile(in_w, datos_b, len(datos_b), ctypes.byref(nw), None))
        if (not ok_w) or int(nw.value) != len(datos_b):
            raise RuntimeError(
                "Error WriteFile ConPTY en "
                + str(paso_desc)
                + " (ok="
                + str(ok_w)
                + ", bytes="
                + str(nw.value)
                + "/"
                + str(len(datos_b))
                + ")"
            )

    try:
        # Ingresar a Modo Temporal (2) -> Menu 1 (Consulta y calculo de viajes)
        _, pos = _esperar_estricto(["Seleccione opcion (0-4):"], 0, "inicio:modo", 8.0)
        _enviar("2\r", "inicio:elegir_temporal")
        _, pos = _esperar_estricto(["Presione una tecla"], pos, "inicio:pausa_temporal", 8.0)
        _enviar(" ", "inicio:tecla_temporal")
        _, pos = _esperar_estricto(["Opcion:"], pos, "inicio:menu_principal", 6.0)
        _enviar("1\r", "inicio:abrir_calculo")
        _, pos = _esperar_estricto(["Opcion:"], pos, "inicio:menu_calculo", 6.0)

        validos_previos_cpp = 0
        for nom_esc, id_o, id_d, crit, id_pf, clase_f, estricto, es_inactivo in escenarios:
            _enviar("1\r", nom_esc + ":iniciar_consulta")
            _, pos = _esperar_estricto(["Ciudad Origen"], pos, nom_esc + ":prompt_origen", 5.0)
            _enviar(str(id_o) + "\r", nom_esc + ":enviar_origen")
            _, pos = _esperar_estricto(["Ciudad Destino"], pos, nom_esc + ":prompt_destino", 5.0)
            _enviar(str(id_d) + "\r", nom_esc + ":enviar_destino")

            bloque_cpp = ""
            id_inac_esp = None
            if es_inactivo:
                id_inac_esp = id_d
                _, pos = _esperar_estricto(
                    ["Sin coincidencias para '" + str(id_d) + "'."],
                    pos,
                    nom_esc + ":rechazo_inactivo",
                    5.0,
                )
                time.sleep(0.05)
                bloque_cpp = _snapshot_pantalla_vt()
                _enviar("0\r", nom_esc + ":cancelar_inactivo")
                _, pos = _esperar_estricto(["Opcion:"], pos, nom_esc + ":volver_menu_inactivo", 5.0)
            else:
                _, pos = _esperar_estricto(["Criterio (1-4):"], pos, nom_esc + ":prompt_criterio", 5.0)
                cod_c = "1"
                if crit == "TIEMPO":
                    cod_c = "2"
                elif crit == "COSTO":
                    cod_c = "3"
                _enviar(cod_c + "\r", nom_esc + ":enviar_criterio")
                _, pos = _esperar_estricto(["ID del perfil vehicular:"], pos, nom_esc + ":prompt_perfil", 5.0)
                _enviar(str(id_pf) + "\r", nom_esc + ":enviar_perfil")
                if int(id_pf) == 4:
                    _, pos = _esperar_estricto(["Clase fisica (1-5):"], pos, nom_esc + ":prompt_clase", 5.0)
                    _enviar("3\r", nom_esc + ":enviar_clase")
                if crit == "COSTO":
                    _, pos = _esperar_estricto(["Politica (1-2):"], pos, nom_esc + ":prompt_politica", 5.0)
                    if estricto:
                        _enviar("1\r", nom_esc + ":politica_estricta")
                    else:
                        _enviar("2\r", nom_esc + ":politica_exploratoria")

                pat_res, pos = _esperar_estricto(
                    ["Desea calcular tambien", "RUTA NO DISPONIBLE"],
                    pos,
                    nom_esc + ":resultado_ruta",
                    6.0,
                )
                time.sleep(0.06)
                if pat_res == "Desea calcular tambien":
                    bloque_cpp = _snapshot_pantalla_vt()
                    _enviar("n\r", nom_esc + ":sin_regreso")
                    _, pos = _esperar_estricto(["Presione una tecla"], pos, nom_esc + ":pausa_resumen", 5.0)
                    _enviar(" ", nom_esc + ":tecla_resumen")
                    if validos_previos_cpp > 0:
                        _, pos = _esperar_estricto(
                            ["Desea comparar este viaje"],
                            pos,
                            nom_esc + ":prompt_comparar_hist",
                            5.0,
                        )
                        _enviar("n\r", nom_esc + ":sin_comparar_hist")
                    validos_previos_cpp = validos_previos_cpp + 1
                    _, pos = _esperar_estricto(["Opcion:"], pos, nom_esc + ":volver_menu_valido", 5.0)
                else:
                    _, pos = _esperar_estricto(["Presione una tecla"], pos, nom_esc + ":pausa_no_disp", 5.0)
                    time.sleep(0.05)
                    bloque_cpp = _snapshot_pantalla_vt()
                    _enviar(" ", nom_esc + ":tecla_no_disp")
                    _, pos = _esperar_estricto(["Opcion:"], pos, nom_esc + ":volver_menu_no_disp", 5.0)

            res_cpp = _parsear_bloque_ruta_cpp(bloque_cpp, id_inactivo_esperado=id_inac_esp)
            res_py = grafo_py.ejecutar_dijkstra(id_o, id_d, crit, id_pf, clase_f, estricto)
            coincide, motivo_dif = _evaluar_paridad_escenario_cpp_py(res_cpp, res_py, grafo_py, es_inactivo)

            if coincide:
                reporte["escenarios_coincidentes"] = reporte["escenarios_coincidentes"] + 1
            else:
                reporte["diferencias"].append(nom_esc + ": " + motivo_dif)
            reporte["detalle_escenarios"].append(
                {
                    "escenario": nom_esc,
                    "coincide": coincide,
                    "estado_parseo_cpp": res_cpp["estado_parseo"],
                    "py_valido": bool(res_py["valido"]),
                    "cpp_valido": bool(res_cpp["valido"]),
                    "tramos": res_cpp["tramos_ids"],
                    "vertices_nombres": res_cpp["vertices_nombres"],
                    "peajes": res_cpp["peajes_ids"],
                    "distancia_km": res_cpp["distancia_km"],
                    "costo_total_cop": res_cpp["costo_total_cop"],
                    "costo_incompleto": bool(res_cpp["costo_incompleto"]),
                }
            )

        # Salir ordenadamente del binario C++98
        _enviar("0\r", "cierre:salir_calculo")
        _, pos = _esperar_estricto(["Opcion:"], pos, "cierre:menu_principal", 4.0)
        _enviar("0\r", "cierre:salir_app")
        kernel32.WaitForSingleObject(pi.hProcess, 3000)
        reporte["ejecutado"] = True
    except Exception as exc_c:
        reporte["error"] = "Error conduciendo C++98 via ConPTY: " + str(exc_c)
    finally:
        stop_read.set()
        kernel32.ClosePseudoConsole(hpc)
        kernel32.CloseHandle(in_w)
        kernel32.CloseHandle(out_r)
        kernel32.TerminateProcess(pi.hProcess, 0)
        kernel32.CloseHandle(pi.hThread)
        kernel32.CloseHandle(pi.hProcess)
        kernel32.DeleteProcThreadAttributeList(attr_buf)
        hilo_lec.join(timeout=2.0)

    return reporte


def ejecutar_pruebas_fase4b():
    """Valida ClienteHTTPPython, GrafoVialPERA, paridad C++98, ControladorPERA y PoC UI."""
    fallos = 0
    total_pruebas = 5
    print("=== AUTOVERIFICACION ETAPA 4 - FASE 4B (CLIENTE PYTHON, PARIDAD C++98 Y PoC UI) ===")

    with tempfile.TemporaryDirectory() as tmp_dir:
        ruta_bd_4b = Path(tmp_dir) / "Persistencia" / "pera_4b_test.db"
        arr, srv, puerto_4b, hilo_http = _arrancar_servidor_prueba(
            ruta_bd_4b,
            None,
            ventana_gracia_seg=10.0,
            timeout_heartbeat_seg=10.0,
            intervalo_supervision_seg=0.2,
        )
        try:
            cli_py = ClienteHTTPPython(HOST_LOCAL, puerto_4b)
            ctrl = ControladorPERA(cli_py)
            ok_p, msg_p = ctrl.iniciar_modo_persistente()
            res_red = ctrl.obtener_resumen_red()

            cli_ext = ClienteHTTPPython(HOST_LOCAL, puerto_4b)
            st_ext = cli_ext.enviar_post(
                "ciudades",
                {
                    "id_ciudad": 994001,
                    "nombre": "Sync Externo 4B",
                    "departamento": "Cesar",
                    "tipo_vertice": "INTERSECCION",
                    "latitud": 10.1,
                    "longitud": -73.5,
                    "estado_conectividad": "CONECTADA_TRONCAL",
                    "fuente_coordenadas": "TEST_4B",
                    "activo": 1,
                },
            )
            hubo_sync, desc_sync, _ = ctrl.verificar_y_sincronizar()
            cli_ext.enviar_delete("ciudades", 994001)
            ctrl.verificar_y_sincronizar()

            b1_ok = (
                arr
                and ok_p
                and res_red["ciudades"] == 87
                and res_red["tramos_viales"] == 148
                and res_red["geometrias_tramos"] == 148
                and res_red["peajes"] == 99
                and res_red["tarifas_peaje"] == 551
                and res_red["tramo_peajes"] == 187
                and res_red["combustibles"] == 2
                and res_red["perfiles_vehiculares"] == 4
                and st_ext.get("resultado") == "REGISTRO_EXITOSO"
                and hubo_sync
                and (not desc_sync)
                and (994001 not in ctrl.grafo.ciudades)
            )
            if b1_ok:
                print(
                    "[OK] B-01. ClienteHTTPPython + ControladorPERA persistente (1078 base + 148 geom + sincronizacion automatica) OK"
                )
            else:
                print("[FAIL] B-01. Fallo modo persistente o sincronizacion: " + str((ok_p, msg_p, res_red)))
                fallos = fallos + 1

            g = ctrl.grafo
            r_bq_ctg_gd = g.ejecutar_dijkstra(8001, 13001, "DISTANCIA", 1, "", True)
            r_bq_ctg_gc = g.ejecutar_dijkstra(8001, 13001, "COSTO", 1, "", True)
            r_val_ctg = g.ejecutar_dijkstra(20001, 13001, "DISTANCIA", 1, "", True)
            r_ctg_val = g.ejecutar_dijkstra(13001, 20001, "COSTO", 1, "", True)
            r_val_agu_ida = g.ejecutar_dijkstra(20001, 20011, "DISTANCIA", 1, "", True)
            r_val_agu_vue = g.ejecutar_dijkstra(20011, 20001, "DISTANCIA", 1, "", True)
            r_barbosa = g.ejecutar_dijkstra(5001, 5079, "DISTANCIA", 1, "", True)
            r_cali_buga = g.ejecutar_dijkstra(76001, 76111, "COSTO", 1, "", True)
            r_buga_cali = g.ejecutar_dijkstra(76111, 76001, "COSTO", 1, "", True)
            r_bog_cuc_est = g.ejecutar_dijkstra(11001, 54001, "COSTO", 1, "", True)
            r_bog_cuc_exp = g.ejecutar_dijkstra(11001, 54001, "COSTO", 1, "", False)
            r_med_cali_gd = g.ejecutar_dijkstra(5001, 76001, "DISTANCIA", 1, "", True)
            r_med_cali_gc = g.ejecutar_dijkstra(5001, 76001, "COSTO", 1, "", True)
            r_p4_sin = g.ejecutar_dijkstra(8001, 13001, "COSTO", 4, "", True)
            r_p4_c34 = g.ejecutar_dijkstra(8001, 13001, "COSTO", 4, "CARGA_3_4E", True)
            r_acc_est = g.ejecutar_dijkstra(11001, 15001, "COSTO", 3, "", True)
            r_acc_exp = g.ejecutar_dijkstra(11001, 15001, "COSTO", 3, "", False)
            r_sm = g.ejecutar_dijkstra(100002, 47001, "COSTO", 1, "", True)
            r_let = g.ejecutar_dijkstra(11001, 91001, "DISTANCIA", 1, "", True)
            bfs_bog = g.ejecutar_bfs_conectividad(11001)

            def _contiene_tramo(res_r, id_tr):
                hallado = False
                for tr_i in res_r["secuencia_tramos"]:
                    if int(tr_i["id_tramo"]) == int(id_tr):
                        hallado = True
                return hallado

            def _contiene_peaje(res_r, id_pj):
                hallado = False
                for pj_i in res_r["detalle_peajes"]:
                    if int(pj_i["id_peaje"]) == int(id_pj):
                        hallado = True
                return hallado

            b2_ok = (
                r_bq_ctg_gd["valido"]
                and len(r_bq_ctg_gd["secuencia_tramos"]) == 1
                and int(r_bq_ctg_gd["secuencia_tramos"][0]["id_tramo"]) == 17
                and abs(r_bq_ctg_gd["distancia_total_km"] - 133.69) < 0.05
                and r_bq_ctg_gc["valido"]
                and len(r_bq_ctg_gc["secuencia_tramos"]) == 1
                and int(r_bq_ctg_gc["secuencia_tramos"][0]["id_tramo"]) == 19
                and r_bq_ctg_gc["costo_total_cop"] < r_bq_ctg_gd["costo_total_cop"]
                and r_val_ctg["valido"]
                and r_ctg_val["valido"]
                and abs(r_val_ctg["distancia_total_km"] - 366.2) < 0.2
                and r_val_agu_ida["valido"]
                and (not _contiene_tramo(r_val_agu_ida, 49))
                and _contiene_tramo(r_val_agu_ida, 145)
                and _contiene_tramo(r_val_agu_ida, 147)
                and r_val_agu_vue["valido"]
                and (not _contiene_tramo(r_val_agu_vue, 50))
                and _contiene_tramo(r_val_agu_vue, 148)
                and _contiene_tramo(r_val_agu_vue, 146)
                and (not r_barbosa["valido"])
                and r_cali_buga["valido"]
                and _contiene_peaje(r_cali_buga, 82)
                and _contiene_peaje(r_cali_buga, 81)
                and r_buga_cali["valido"]
                and (not _contiene_peaje(r_buga_cali, 82))
                and _contiene_peaje(r_buga_cali, 81)
                and (not r_bog_cuc_est["valido"])
                and r_bog_cuc_exp["valido"]
                and r_bog_cuc_exp["costo_incompleto"]
                and r_med_cali_gd["valido"]
                and r_med_cali_gc["valido"]
                and (not r_med_cali_gc["costo_incompleto"])
                and r_med_cali_gc["distancia_total_km"] > r_med_cali_gd["distancia_total_km"]
                and (not r_p4_sin["valido"])
                and r_p4_c34["valido"]
                and (not r_p4_c34["costo_incompleto"])
                and r_acc_est["valido"]
                and (not r_acc_est["costo_incompleto"])
                and r_acc_exp["valido"]
                and r_acc_exp["costo_incompleto"]
                and len(r_acc_exp["secuencia_tramos"]) == 1
                and int(r_acc_exp["secuencia_tramos"][0]["id_tramo"]) == 5
                and r_sm["valido"]
                and len(r_sm["detalle_peajes"]) == 0
                and abs(r_sm["costo_peajes_cop"]) < 0.01
                and (not r_let["valido"])
                and bfs_bog["cantidad_activos"] == 69
                and bfs_bog["cantidad_alcanzables"] == 56
                and bfs_bog["componentes_conexos"] == 14
            )
            rep_cpp = ejecutar_comparacion_paridad_cpp98_vs_python(g)
            paridad_cpp_real_ok = (
                rep_cpp["ejecutado"]
                and rep_cpp["etapa2_cpp_ok"]
                and rep_cpp["escenarios_coincidentes"] == rep_cpp["escenarios_totales"]
                and rep_cpp["escenarios_totales"] == 18
                and len(rep_cpp["diferencias"]) == 0
            )
            if b2_ok and paridad_cpp_real_ok:
                print(
                    "[OK] B-02. Paridad REAL C++98 (DLDD-MAFF-JDLA.exe) vs Python dentro de tolerancias numericas explicitas ("
                    + str(rep_cpp["escenarios_coincidentes"])
                    + "/"
                    + str(rep_cpp["escenarios_totales"])
                    + " escenarios directos + --test-etapa2 9/9 + BFS 69/56/14) OK"
                )
            else:
                print(
                    "[FAIL] B-02. Divergencia en paridad C++98 vs Python: b2_py="
                    + str(b2_ok)
                    + " cpp_ok="
                    + str(paridad_cpp_real_ok)
                    + " difs="
                    + str(rep_cpp["diferencias"])
                    + " err="
                    + str(rep_cpp["error"])
                )
                fallos = fallos + 1

            seg_det_ok = (
                len(r_bq_ctg_gd["segmentos_geometria"]) >= 1
                and r_bq_ctg_gd["segmentos_geometria"][0]["geometria_detallada"] is True
                and len(r_med_cali_gd["segmentos_geometria"]) >= 1
                and all(
                    seg_m["geometria_detallada"] is True
                    for seg_m in r_med_cali_gd["segmentos_geometria"]
                )
            )
            seg_resp_ok = False
            geom_t17_bak = ctrl.grafo.geometrias_tramos.pop(17, None)
            try:
                r_bq_resp = ctrl.grafo.ejecutar_dijkstra(8001, 13001, "DISTANCIA", 1, "", True)
                if len(r_bq_resp["segmentos_geometria"]) >= 1:
                    seg_r0 = r_bq_resp["segmentos_geometria"][0]
                    seg_resp_ok = (
                        seg_r0["geometria_detallada"] is False
                        and seg_r0["fuente_geometria"] == "SEGMENTO_GUIADO_PEAJES_RESPALDO"
                        and len(seg_r0["puntos"]) == 4
                    )
            finally:
                if geom_t17_bak is not None:
                    ctrl.grafo.geometrias_tramos[17] = geom_t17_bak

            c_new = ctrl.crear_registro(
                "ciudades",
                {
                    "id_ciudad": 994010,
                    "nombre": "Prueba CRUD 4B",
                    "departamento": "Cesar",
                    "tipo_vertice": "INTERSECCION",
                    "latitud": 10.2,
                    "longitud": -73.4,
                    "estado_conectividad": "CONECTADA_TRONCAL",
                    "fuente_coordenadas": "TEST_4B",
                    "activo": 1,
                },
            )
            c_dup = ctrl.crear_registro(
                "ciudades",
                {
                    "id_ciudad": 994010,
                    "nombre": "Prueba CRUD 4B",
                    "departamento": "Cesar",
                    "tipo_vertice": "INTERSECCION",
                    "latitud": 10.2,
                    "longitud": -73.4,
                    "estado_conectividad": "CONECTADA_TRONCAL",
                    "fuente_coordenadas": "TEST_4B",
                    "activo": 1,
                },
            )
            c_upd = ctrl.actualizar_registro(
                "ciudades",
                994010,
                {
                    "nombre": "Prueba CRUD 4B Editada",
                    "departamento": "Cesar",
                    "tipo_vertice": "INTERSECCION",
                    "latitud": 10.2,
                    "longitud": -73.4,
                    "estado_conectividad": "CONECTADA_TRONCAL",
                    "fuente_coordenadas": "TEST_4B",
                    "activo": 1,
                },
            )
            c_fk_res = ctrl.eliminar_registro("ciudades", 11001)
            c_del = ctrl.eliminar_registro("ciudades", 994010)

            b3_ok = (
                seg_det_ok
                and seg_resp_ok
                and c_new["exito"]
                and c_dup["resultado"] == "DUPLICADO"
                and c_upd["exito"]
                and c_fk_res["resultado"] == "ELIMINACION_RESTRINGIDA"
                and c_del["exito"]
            )
            if b3_ok:
                print(
                    "[OK] B-03. Geometrias reales vs segmento directo de respaldo + CRUD FIFO via ControladorPERA OK"
                )
            else:
                print("[FAIL] B-03. Fallo geometrias o CRUD ControladorPERA")
                fallos = fallos + 1

            ctrl_temp = ControladorPERA(ClienteHTTPPython(HOST_LOCAL, puerto_4b))
            ok_t, _ = ctrl_temp.iniciar_modo_temporal()
            rev_antes_t = ctrl.ultima_revision_sincronizada
            r_tc = ctrl_temp.crear_registro(
                "combustibles",
                {
                    "nombre": "Combustible Temporal 4B",
                    "precio_cop_litro": 3800.0,
                    "unidad_origen": "LITRO",
                    "fecha_actualizacion": "2026-11-23",
                    "fuente": "TEST_4B",
                    "estado_dato": "ESTIMACION_TECNICA",
                },
            )
            id_comb_neg = r_tc["detalle"].get("id", 0)
            r_tp = ctrl_temp.crear_registro(
                "perfiles_vehiculares",
                {
                    "nombre": "Perfil Temporal 4B",
                    "id_combustible": id_comb_neg,
                    "rendimiento_km_l": 12.5,
                    "categoria_peaje_sugerida": "LIVIANO_2E",
                    "fuente_rendimiento": "ESTIMACION_TECNICA",
                    "activo": 1,
                },
            )
            res_lote = ctrl_temp.guardar_datos_lote_temporal()
            hubo_sync_tras_lote, _, _ = ctrl.verificar_y_sincronizar()

            b4_ok = (
                ok_t
                and id_comb_neg < 0
                and r_tp["exito"]
                and res_lote["exito"]
                and res_lote["insertados"] == 2
                and res_lote["identicos"] == 1078
                and ctrl_temp.modo_actual == "TEMPORAL"
                and hubo_sync_tras_lote
                and ctrl.ultima_revision_sincronizada == rev_antes_t + 1
            )
            if b4_ok:
                print(
                    "[OK] B-04. Modo temporal (IDs negativos, POST /api/datos/lote ins=2/id=1078, permanece TEMPORAL y sincroniza persistente) OK"
                )
            else:
                print("[FAIL] B-04. Fallo modo temporal o guardado masivo: " + str(res_lote))
                fallos = fallos + 1

            rep_poc = ejecutar_poc_fase4b(auto_verificar=True)
            if rep_poc["exito"] and rep_poc["backend_aislado"] and rep_poc["puerto_utilizado"] != PUERTO_LOCAL_DEFECTO:
                print(
                    "[OK] B-05. PoC PySide6 + QWebEngineView + Folium/Leaflet + Matplotlib + API FIFO aislada OK "
                    + "(puerto="
                    + str(rep_poc["puerto_utilizado"])
                    + ", Leaflet="
                    + str(rep_poc["leaflet_dom_ok"])
                    + ", tiles="
                    + str(rep_poc["mapa_tiles_cargados"])
                    + ", colores="
                    + str(rep_poc["mapa_colores_muestra"])
                    + ", offline_real="
                    + str(rep_poc["offline_real_ok"])
                    + ", RAM pico proc="
                    + str(rep_poc["ram_mb_pico"])
                    + " MB, aux WebEngine="
                    + str(rep_poc["ram_mb_auxiliares_webengine"])
                    + " MB, max simult="
                    + str(rep_poc["ram_mb_combinada_simultanea_max"])
                    + " MB, suma picos indiv="
                    + str(rep_poc["ram_mb_suma_picos_individuales"])
                    + " MB)"
                )
            else:
                print("[FAIL] B-05. Fallo PoC representativa PySide6: " + str(rep_poc))
                fallos = fallos + 1

            ctrl.cerrar_sesion()
        finally:
            srv.cerrar_en_prueba()
            if hilo_http is not None:
                hilo_http.join(timeout=4.0)

    print(
        "=== RESULTADO AUTOVERIFICACION FASE 4B: "
        + str(total_pruebas - fallos)
        + "/"
        + str(total_pruebas)
        + " OK (fallos="
        + str(fallos)
        + ") ==="
    )
    return fallos


# ============================================================================
# SECCION 12B: AUTOVERIFICACION INTEGRAL DE ETAPA 5 (UI, DASHBOARD, MAPA, SYNC)
# ============================================================================

def ejecutar_pruebas_etapa5():
    """Valida MotorEstadistico, GeneradorMapaFolium, InterfazPERA, Sync/Dirty y CSV."""
    fallos = 0
    total_pruebas = 7
    print("=== AUTOVERIFICACION ETAPA 5 (INTERFAZ GRAFICA, DASHBOARD, MAPA FOLIUM, CRUD Y SYNC) ===")

    try:
        mpl_fig = importlib.import_module("matplotlib.figure")
        qt_core, qt_widgets, DialogoModoInicioPERA, InterfazPERA = _construir_clases_ui_pera()
    except Exception as exc:
        print("[FAIL] E5-00. No se pudo importar stack UI Etapa 5: " + str(exc))
        return 1

    app = qt_widgets.QApplication.instance()
    if app is None:
        app = qt_widgets.QApplication(["PERA_Test_Etapa5"])
    _aplicar_tema_claro_qt(app)

    with tempfile.TemporaryDirectory() as tmp_dir:
        ruta_bd_5 = Path(tmp_dir) / "Persistencia" / "pera_etapa5_test.db"
        arr, srv, puerto_5, hilo_http = _arrancar_servidor_prueba(
            ruta_bd_5,
            None,
            ventana_gracia_seg=60.0,
            timeout_heartbeat_seg=60.0,
            intervalo_supervision_seg=0.5,
        )
        try:
            _peticion_http_prueba(puerto_5, "POST", "/api/aplicativos/iniciar", {"aplicativo": "cpp"})

            grafo_est = GrafoVialPERA()
            ok_csv_e, _ = grafo_est.cargar_semilla_base_desde_csv()
            motor = MotorEstadistico()
            d_vacio = motor.calcular_kpis_y_series(grafo_est, "TODOS", "I")
            fig_e = mpl_fig.Figure(figsize=(6, 4), dpi=80)
            motor.dibujar_histograma_distancias(fig_e, d_vacio)
            motor.dibujar_histograma_tiempos(fig_e, d_vacio)
            motor.dibujar_tarifas_categoria(fig_e, d_vacio, "I")
            motor.dibujar_peajes_agrupados(fig_e, d_vacio, "departamento")
            motor.dibujar_costos_historial(fig_e, d_vacio)
            motor.dibujar_top_rutas_y_conectividad(fig_e, d_vacio)

            ruta_e = grafo_est.ejecutar_dijkstra(8001, 13001, "COSTO", 1, "LIVIANO_2E", True)
            grafo_est.historial.append(
                {
                    "id_consulta": 1,
                    "fecha_hora": "2026-11-24 16:40:00",
                    "id_origen": 8001,
                    "id_destino": 13001,
                    "criterio": "COSTO",
                    "id_perfil": 1,
                    "categoria_peaje": "LIVIANO_2E",
                    "distancia_km": ruta_e["distancia_total_km"],
                    "tiempo_min": ruta_e["tiempo_total_min"],
                    "costo_comb_cop": ruta_e["costo_combustible_cop"],
                    "costo_peajes_cop": ruta_e["costo_peajes_cop"],
                    "costo_total_cop": ruta_e["costo_total_cop"],
                }
            )
            d_lleno = motor.calcular_kpis_y_series(grafo_est, "TODOS", "I")
            motor.dibujar_costos_historial(fig_e, d_lleno)
            motor.dibujar_top_rutas_y_conectividad(fig_e, d_lleno)
            e5_1_ok = (
                arr
                and ok_csv_e
                and d_vacio["kpis"]["consultas_historial"] == 0
                and d_vacio["estadisticas"]["distancias"]["n"] == 146
                and d_lleno["kpis"]["consultas_historial"] == 1
                and len(fig_e.axes) >= 2
            )
            if e5_1_ok:
                print("[OK] E5-01. MotorEstadistico (KPIs, 6 graficos Matplotlib, estado vacio e historial) OK")
            else:
                print("[FAIL] E5-01. Fallo MotorEstadistico")
                fallos = fallos + 1

            gen_map = GeneradorMapaFolium()
            comp_m = grafo_est.comparar_tres_criterios(8001, 11001, 1, "LIVIANO_2E", True)
            html_m = Path(tmp_dir) / "mapa_multicapa_e5.html"
            ok_html = gen_map.generar_html_mapa(grafo_est, comp_m, "COSTO", html_m, True, 8001, 11001)
            txt_html = ""
            if html_m.exists():
                txt_html = html_m.read_text(encoding="utf-8")
            fig_off = mpl_fig.Figure(figsize=(6, 4), dpi=80)
            gen_map.dibujar_mapa_vectorial_offline(fig_off, grafo_est, comp_m["COSTO"], 8001, 11001)
            e5_2_ok = (
                ok_html
                and ("Ruta mas corta (Azul)" in txt_html)
                and ("Ruta mas rapida (Verde)" in txt_html)
                and ("Ruta mas economica (Terracota)" in txt_html)
                and ("Peajes del recorrido" in txt_html)
                and len(fig_off.axes) == 1
            )
            if e5_2_ok:
                print("[OK] E5-02. GeneradorMapaFolium (3 capas Gd/Gt/Gc, LayerControl, popups y visor offline) OK")
            else:
                print("[FAIL] E5-02. Fallo GeneradorMapaFolium")
                fallos = fallos + 1

            ctrl_ui = ControladorPERA(ClienteHTTPPython(HOST_LOCAL, puerto_5))
            win = InterfazPERA(ctrl_ui, motor, gen_map)
            win._silenciar_dialogos = True
            win._operaciones_sincronas = True
            dash_lazy_antes = not win._dashboard_inicializado
            barra_indet_ok = (
                win.progreso_operacion.minimum() == 0
                and win.progreso_operacion.maximum() == 0
                and win.barra_carga_frame.isHidden()
            )
            ok_ini_p, _ = win.iniciar_sesion_y_cargar("PERSISTENTE")
            win.show()
            app.processEvents()
            inicio_sin_ruta = (
                win._ultima_comp is None
                and win.combo_origen.currentIndex() == -1
                and win.combo_destino.currentIndex() == -1
            )
            # Validar que calcular con campos vacios genera aviso y no calcula nada
            win.ejecutar_calculo_ruta(guardar_historial=False, mostrar_avisos=True)
            aviso_vacio_ok = (win._ultima_comp is None) and ("Origen" in win._ultimo_aviso_ui)
            # Probar busqueda por texto escrito en origen y destino (sin scroll)
            win.combo_origen.setEditText("Barranquilla")
            win.combo_destino.setEditText("Bogota")
            win.ejecutar_calculo_ruta(guardar_historial=True, mostrar_avisos=True)

            t_w = time.monotonic()
            while (not win._web_load_ok) and (time.monotonic() - t_w) < 12.0:
                app.processEvents()
                time.sleep(0.05)
            t_t = time.monotonic()
            while (time.monotonic() - t_t) < 2.2:
                app.processEvents()
                time.sleep(0.05)

            js_dom = {"listo": False, "datos": None}

            def _cb_e5(v):
                js_dom["datos"] = v
                js_dom["listo"] = True

            win.web_view.page().runJavaScript(
                "JSON.stringify({hasL: typeof L !== 'undefined', tilesLoaded: document.querySelectorAll('img.leaflet-tile-loaded').length, paths: document.querySelectorAll('path.leaflet-interactive').length})",
                _cb_e5,
            )
            t_j = time.monotonic()
            while (not js_dom["listo"]) and (time.monotonic() - t_j) < 4.0:
                app.processEvents()
                time.sleep(0.05)

            dom_ok = False
            tiles_e5 = 0
            if isinstance(js_dom["datos"], str):
                try:
                    dj = json.loads(js_dom["datos"])
                    dom_ok = bool(dj.get("hasL", False)) and int(dj.get("paths", 0)) >= 1
                    tiles_e5 = int(dj.get("tilesLoaded", 0))
                except ValueError:
                    dom_ok = False
            colores_e5 = _contar_colores_muestra_qimage(win.web_view.grab().toImage())
            web_load_antes_off = win._web_load_ok

            win.alternar_modo_offline_mapa()
            app.processEvents()
            idx_off_ok = win.stack_mapa.currentIndex() == 1 and len(win.fig_offline.axes) == 1
            win._volver_al_mapa_interactivo()
            win._centrar_en_monitor()
            win.cambiar_tema_aplicacion("OSCURO", persistir=False)
            app.processEvents()
            img_osc = win.tabs_principales.grab().toImage()
            px_osc = img_osc.pixelColor(10, img_osc.height() - 10).name()
            tema_osc_ok = (win._modo_tema == "OSCURO") and (win._tema_efectivo == "OSCURO") and win.rb_tema_oscuro.isChecked()
            win.cambiar_tema_aplicacion("CLARO", persistir=False)
            app.processEvents()
            img_cla = win.tabs_principales.grab().toImage()
            px_cla = img_cla.pixelColor(10, img_cla.height() - 10).name()
            tema_cla_ok = (win._modo_tema == "CLARO") and (win._tema_efectivo == "CLARO") and win.rb_tema_claro.isChecked()
            win.cambiar_tema_aplicacion("SISTEMA", persistir=False)
            app.processEvents()
            tema_sis_ok = (win._modo_tema == "SISTEMA") and (win._tema_efectivo in ("CLARO", "OSCURO")) and win.rb_tema_sistema.isChecked()
            temas_ui_ok = tema_osc_ok and tema_cla_ok and tema_sis_ok and (px_osc != px_cla)
            win._on_cambio_tab_principal(1)
            dash_lazy_despues = win._dashboard_inicializado and (not win._dashboard_sucio)
            # H-06: verificar apertura de ventana independiente de Configuracion, badges y barra animada
            win._ir_a_configuracion()
            app.processEvents()
            cfg_ventana_ok = win.dlg_configuracion.isVisible() and (not win.dlg_configuracion.isMaximized())
            win.dlg_configuracion.close()
            app.processEvents()

            badges_hdr_ok = (
                ("Modo: Cargar con datos" == win.lbl_badge_modo.text())
                and win.lbl_badge_sync.isHidden()
            )
            win._mostrar_carga("Prueba barra animada H-06...")
            barra_vis_ok = (
                (not win.barra_carga_frame.isHidden())
                and win.progreso_operacion.minimum() == 0
                and win.progreso_operacion.maximum() == 0
                and ("H-06" in win.lbl_carga_operacion.text())
            )
            win._ocultar_carga()
            barra_oculta_fin = win.barra_carga_frame.isHidden()

            dlg_c_test, bar_c_test = win._crear_dialogo_cierre()
            dlg_g_test = win._abrir_modal_grafica_dashboard("top_rutas")
            salir_ui_ok = (
                hasattr(win, "btn_salir_hdr")
                and bar_c_test.minimum() == 0
                and bar_c_test.maximum() == 0
                and win.chk_todas_capas_mapa.isChecked()
                and win.btn_swap.width() <= 120
                and win.barra_estado.isHidden()
                and hasattr(win, "toast_pera")
                and hasattr(win, "dlg_configuracion")
                and cfg_ventana_ok
                and badges_hdr_ok
                and barra_vis_ok
                and barra_oculta_fin
                and (dlg_g_test is not None)
            )
            dlg_g_test.close()
            dlg_c_test.close()
            app.processEvents()
            volver_mapa_ok = (win.stack_mapa.currentIndex() == 0) and (not win._modo_mapa_offline)
            activo_si_no_ok = (
                win.tabla_ciudades.rowCount() > 0
                and win.tabla_ciudades.item(0, 6).text() in ("SÍ", "NO")
                and win.tabla_peajes.rowCount() > 0
                and win.tabla_peajes.item(0, 6).text() in ("SÍ", "NO")
                and win.tabla_perfiles.rowCount() > 0
                and win.tabla_perfiles.item(0, 6).text() in ("SÍ", "NO")
            )

            e5_3_ok = (
                ok_ini_p
                and inicio_sin_ruta
                and aviso_vacio_ok
                and win.tabs_principales.count() == 4
                and win.btn_guardar_lote.isHidden()
                and win.btn_guardar_lote_hdr.isHidden()
                and win.chk_registrar_hist.isChecked()
                and win.panel_temporal_lote.isHidden()
                and win.tabla_comp_3.item(2, 5) is not None
                and len(ctrl_ui.grafo.historial) >= 1
                and web_load_antes_off
                and dom_ok
                and colores_e5 > 1
                and idx_off_ok
                and volver_mapa_ok
                and activo_si_no_ok
                and temas_ui_ok
                and dash_lazy_antes
                and dash_lazy_despues
                and barra_indet_ok
                and salir_ui_ok
            )
            if e5_3_ok:
                print(
                    "[OK] E5-03. InterfazPERA PERSISTENTE (4 pestanas + ventana Configuracion, sin Guardar, historial, Leaflet="
                    + str(dom_ok)
                    + ", tiles="
                    + str(tiles_e5)
                    + ", colores="
                    + str(colores_e5)
                    + ") OK"
                )
            else:
                print("[FAIL] E5-03. Fallo InterfazPERA PERSISTENTE: " + str((ok_ini_p, dom_ok, tiles_e5, colores_e5, idx_off_ok)))
                fallos = fallos + 1

            botones_deshab_ini = (not win.btn_c_upd.isEnabled()) and (not win.btn_c_del.isEnabled())
            win._crud_crear_ciudad()
            validacion_crud_vacio_ok = "Nombre" in win._ultimo_aviso_ui

            win.c_id.setText("995050")
            win.c_nombre.setText("Ciudad UI Etapa5")
            win.c_depto.setText("Cesar")
            win.c_lat.setText("10.12")
            win.c_lon.setText("-73.44")
            win._crud_crear_ciudad()
            app.processEvents()
            creada_ok = 995050 in ctrl_ui.grafo.ciudades

            item_sel_c = None
            fila_i = 0
            while fila_i < win.tabla_ciudades.rowCount() and item_sel_c is None:
                it_c = win.tabla_ciudades.item(fila_i, 0)
                if it_c is not None and it_c.text().strip() == "995050":
                    item_sel_c = it_c
                fila_i = fila_i + 1
            if item_sel_c is not None:
                win._cargar_ciudad_en_formulario(item_sel_c)
            app.processEvents()
            botones_hab_sel = win.btn_c_upd.isEnabled() and win.btn_c_del.isEnabled()

            win.c_nombre.setText("Ciudad UI Editada")
            win._crud_actualizar_ciudad()
            app.processEvents()
            editada_ok = (
                995050 in ctrl_ui.grafo.ciudades
                and ctrl_ui.grafo.ciudades[995050]["nombre"] == "Ciudad UI Editada"
            )

            win._crud_eliminar_ciudad()
            app.processEvents()
            eliminada_ok = 995050 not in ctrl_ui.grafo.ciudades
            botones_deshab_fin = (not win.btn_c_upd.isEnabled()) and (not win.btn_c_del.isEnabled())

            e5_4_ok = (
                botones_deshab_ini
                and validacion_crud_vacio_ok
                and creada_ok
                and botones_hab_sel
                and editada_ok
                and eliminada_ok
                and botones_deshab_fin
            )
            if e5_4_ok:
                print("[OK] E5-04. CRUD completo desde UI via API FIFO (POST/PUT/DELETE + reflejo inmediato) OK")
            else:
                print("[FAIL] E5-04. Fallo CRUD desde UI: " + str((creada_ok, editada_ok, eliminada_ok)))
                fallos = fallos + 1

            win.c_nombre.setText("BORRADOR_NO_SOBRESCRIBIR")
            app.processEvents()
            dirty_antes = win._form_dirty["ciudades"] is True

            cli_ext_5 = ClienteHTTPPython(HOST_LOCAL, puerto_5)
            st_ext_5 = cli_ext_5.enviar_post(
                "ciudades",
                {
                    "id_ciudad": 995060,
                    "nombre": "Sync Externa Etapa5",
                    "departamento": "Magdalena",
                    "tipo_vertice": "INTERSECCION",
                    "latitud": 10.5,
                    "longitud": -74.2,
                    "estado_conectividad": "CONECTADA_TRONCAL",
                    "fuente_coordenadas": "TEST_E5",
                    "activo": 1,
                },
            )
            rev_prev = ctrl_ui.ultima_revision_sincronizada
            win._disparar_sync_fondo()
            t_sy = time.monotonic()
            while (ctrl_ui.ultima_revision_sincronizada == rev_prev or win._sync_en_curso) and (time.monotonic() - t_sy) < 5.0:
                app.processEvents()
                time.sleep(0.05)
            app.processEvents()

            borrador_intacto = win.c_nombre.text() == "BORRADOR_NO_SOBRESCRIBIR"
            sync_reflejada = 995060 in ctrl_ui.grafo.ciudades and ctrl_ui.ultima_revision_sincronizada > rev_prev
            cli_ext_5.enviar_delete("ciudades", 995060)
            win.ctrl.verificar_y_sincronizar()
            win.refrescar_toda_la_ui(False)

            e5_5_ok = st_ext_5.get("resultado") == "REGISTRO_EXITOSO" and dirty_antes and sync_reflejada and borrador_intacto
            if e5_5_ok:
                print("[OK] E5-05. Sincronizacion visual no bloqueante y proteccion de formulario con cambios sin guardar OK")
            else:
                print("[FAIL] E5-05. Fallo sincronizacion/proteccion dirty form: " + str((dirty_antes, sync_reflejada, borrador_intacto)))
                fallos = fallos + 1

            ruta_rep_csv = Path(tmp_dir) / "reporte_e5.csv"
            ruta_rep_pdf = Path(tmp_dir) / "reporte_e5.pdf"
            ruta_ent_csv = Path(tmp_dir) / "ciudades_e5.csv"
            ruta_ent_xlsx = Path(tmp_dir) / "ciudades_e5.xlsx"
            ok_exp_v, _ = ctrl_ui.exportar_reporte_viaje_csv(
                ruta_rep_csv, win._ultima_comp["COSTO"], win._ultima_comp
            )
            ok_exp_pdf, _ = win.exportar_reporte_viaje_pdf(ruta_rep_pdf)
            ok_exp_e, _ = ctrl_ui.exportar_entidad_csv("ciudades", ruta_ent_csv)
            ok_exp_x, _ = ctrl_ui.exportar_entidad_xlsx("ciudades", ruta_ent_xlsx)
            # Verificar tambien que consultar un solo criterio desactiva la superposicion de las 3 rutas
            idx_solo_dist = win.combo_criterio_ruta.findData("DISTANCIA")
            if idx_solo_dist >= 0:
                win.combo_criterio_ruta.setCurrentIndex(idx_solo_dist)
                win.ejecutar_calculo_ruta(guardar_historial=False, mostrar_avisos=False)
            solo_un_crit_ok = not win.chk_todas_capas_mapa.isChecked()
            # Verificar reseteo completo de consulta (campos, tablas, KPIs y mapa original)
            win.resetear_consulta_viaje()
            app.processEvents()
            reset_ok = (
                win._ultima_comp is None
                and win.combo_origen.currentIndex() == -1
                and win.combo_origen.currentText() == ""
                and win.combo_destino.currentIndex() == -1
                and win.combo_destino.currentText() == ""
                and win.combo_filtro_depto_ruta.currentIndex() == 0
                and win.combo_criterio_ruta.currentData() == "TODOS"
                and (not win.chk_todas_capas_mapa.isChecked())
                and win.lbl_kpi_dist.text() == "-- km"
                and win.lbl_kpi_est_ruta.text() == "--"
                and win.tabla_comp_3.item(0, 0) is None
                and win.tabla_detalle_tramos.rowCount() == 0
                and win.tabla_detalle_peajes.rowCount() == 0
            )
            win.close()
            app.processEvents()

            ctrl_tmp_ui = ControladorPERA(ClienteHTTPPython(HOST_LOCAL, puerto_5))
            win_t = InterfazPERA(ctrl_tmp_ui, motor, gen_map)
            win_t._silenciar_dialogos = True
            win_t._operaciones_sincronas = True
            ok_ini_t, _ = win_t.iniciar_sesion_y_cargar("TEMPORAL")
            win_t.show()
            app.processEvents()

            hist_cero_ok = (len(ctrl_tmp_ui.grafo.historial) == 0) and (not win_t.chk_registrar_hist.isChecked())
            btn_guardar_vis = (
                (not win_t.btn_guardar_lote.isHidden())
                and (not win_t.btn_guardar_lote_hdr.isHidden())
                and (not win_t.panel_temporal_lote.isHidden())
            )
            timer_apagado = not win_t.timer_sync.isActive()

            res_del_rest = ctrl_tmp_ui.eliminar_registro("ciudades", 11001)
            r_ct = ctrl_tmp_ui.crear_registro(
                "combustibles",
                {
                    "nombre": "Combustible UI Temporal E5",
                    "precio_cop_litro": 3950.0,
                    "unidad_origen": "LITRO",
                    "fecha_actualizacion": "2026-11-24",
                    "fuente": "TEST_E5",
                    "estado_dato": "ESTIMACION_TECNICA",
                },
            )
            res_lote_ui = win_t.guardar_lote_temporal_desde_ui()
            sigue_temporal = ctrl_tmp_ui.modo_actual == "TEMPORAL"
            app.processEvents()
            win_t.close()
            app.processEvents()

            e5_6_ok = (
                ok_ini_t
                and hist_cero_ok
                and btn_guardar_vis
                and timer_apagado
                and res_del_rest["resultado"] == "ELIMINACION_RESTRINGIDA"
                and r_ct["exito"]
                and res_lote_ui["exito"]
                and res_lote_ui["insertados"] == 1
                and sigue_temporal
            )
            if e5_6_ok:
                print("[OK] E5-06. InterfazPERA TEMPORAL (0 historial, Guardar datos, ELIMINACION_RESTRINGIDA, POST /api/datos/lote) OK")
            else:
                print("[FAIL] E5-06. Fallo InterfazPERA TEMPORAL: " + str((hist_cero_ok, btn_guardar_vis, res_del_rest, res_lote_ui)))
                fallos = fallos + 1

            pdf_valido = (
                ok_exp_pdf
                and ruta_rep_pdf.exists()
                and ruta_rep_pdf.stat().st_size > 5000
                and ruta_rep_pdf.read_bytes()[:5] == b"%PDF-"
            )
            xlsx_valido = (
                ok_exp_x
                and ruta_ent_xlsx.exists()
                and ruta_ent_xlsx.stat().st_size > 1000
                and zipfile.is_zipfile(str(ruta_ent_xlsx))
            )
            e5_7_ok = (
                ok_exp_v
                and ok_exp_e
                and pdf_valido
                and xlsx_valido
                and solo_un_crit_ok
                and reset_ok
                and ruta_rep_csv.exists()
                and ruta_rep_csv.stat().st_size > 100
                and ruta_ent_csv.exists()
                and ruta_ent_csv.stat().st_size > 1000
            )
            if e5_7_ok:
                print("[OK] E5-07. Exportacion PDF con mapa, Excel (.xlsx) y CSV + 1 criterio vs 3 opciones + cierre limpio OK")
            else:
                print("[FAIL] E5-07. Fallo exportacion CSV")
                fallos = fallos + 1

            _peticion_http_prueba(puerto_5, "POST", "/api/aplicativos/estado", {"aplicativo": "cpp", "estado": "INACTIVO"})
        finally:
            srv.cerrar_en_prueba()
            if hilo_http is not None:
                hilo_http.join(timeout=4.0)

    print(
        "=== RESULTADO AUTOVERIFICACION ETAPA 5: "
        + str(total_pruebas - fallos)
        + "/"
        + str(total_pruebas)
        + " OK (fallos="
        + str(fallos)
        + ") ==="
    )
    return fallos


# ============================================================================
# SECCION 13: PUNTO DE ENTRADA PRINCIPAL (--api / GUI / --test-*)
# ============================================================================

def _leer_arg_valor(argv, bandera, defecto):
    """Lee un argumento de la forma --bandera valor sin usar break ni continue."""
    valor = defecto
    idx = 0
    total = len(argv)
    while idx + 1 < total:
        if argv[idx] == bandera:
            valor = argv[idx + 1]
        idx = idx + 1
    return valor


def main():
    """Punto de entrada unico de DLDD-MAFF-JDLA.py (GUI por defecto, --api, --poc, --test-*)."""
    codigo_salida = 0
    args = sys.argv[1:]

    if "--test-fase4a" in args:
        codigo_salida = ejecutar_pruebas_fase4a()
    elif "--test-aisladas" in args:
        codigo_salida = ejecutar_pruebas_nivel1_aisladas()
    elif "--test-nacional" in args:
        codigo_salida = ejecutar_pruebas_nivel2_nacional()
    elif "--test-fase4b" in args:
        codigo_salida = ejecutar_pruebas_fase4b()
    elif "--test-etapa5" in args:
        codigo_salida = ejecutar_pruebas_etapa5()
    elif "--poc" in args or "--poc-check" in args:
        auto_chk = "--poc-check" in args
        usar_activo = "--usar-backend-activo" in args
        autorizar_activo = "--autorizar-escritura-poc" in args
        puerto_arg = None
        if usar_activo:
            ok_p, puerto_num = convertir_entero_estricto(_leer_arg_valor(args, "--puerto", PUERTO_LOCAL_DEFECTO))
            if ok_p and puerto_num > 0:
                puerto_arg = puerto_num
            else:
                puerto_arg = PUERTO_LOCAL_DEFECTO
            print(
                "[ADVERTENCIA H-12] Ejecutando PoC contra backend activo externo en 127.0.0.1:"
                + str(puerto_arg)
                + " (autorizar_escritura="
                + str(autorizar_activo)
                + ")."
            )
        rep = ejecutar_poc_fase4b(
            puerto_api=puerto_arg,
            auto_verificar=auto_chk,
            usar_backend_aislado=not usar_activo,
            autorizar_backend_activo=autorizar_activo,
        )
        print("POC_FASE4B_RESULTADO:", json.dumps(rep, ensure_ascii=False))
        if not rep.get("exito", False):
            codigo_salida = 1
    elif "--api" in args:
        ok_p, puerto = convertir_entero_estricto(_leer_arg_valor(args, "--puerto", PUERTO_LOCAL_DEFECTO))
        if not ok_p or puerto <= 0:
            puerto = PUERTO_LOCAL_DEFECTO
        ok_g, gracia = convertir_flotante_estricto(_leer_arg_valor(args, "--gracia", VENTANA_GRACIA_DEFECTO_SEG))
        if not ok_g or gracia < 0.0:
            gracia = VENTANA_GRACIA_DEFECTO_SEG
        ok_t, timeout_hb = convertir_flotante_estricto(_leer_arg_valor(args, "--timeout", TIMEOUT_HEARTBEAT_DEFECTO_SEG))
        if not ok_t or timeout_hb <= 0.0:
            timeout_hb = TIMEOUT_HEARTBEAT_DEFECTO_SEG

        servidor = ServidorApiPERA(
            host=HOST_LOCAL,
            puerto=puerto,
            ventana_gracia_seg=gracia,
            timeout_heartbeat_seg=timeout_hb,
        )
        # Si ya existe otra instancia en 127.0.0.1:puerto, termina silenciosamente (instancia unica)
        servidor.iniciar_servidor(bloqueante=True)
    elif "--help" in args or "-h" in args:
        print("PERA - Aplicativo Python (Backend --api + Interfaz Grafica PySide6 - Etapa 5).")
        print("Modos disponibles:")
        print("  python DLDD-MAFF-JDLA.py                     Inicia la interfaz grafica de escritorio PERA (modo por defecto)")
        print("  python DLDD-MAFF-JDLA.py --modo persistente  Inicia directamente en Modo Persistente")
        print("  python DLDD-MAFF-JDLA.py --modo temporal     Inicia directamente en Modo Temporal")
        print("  python DLDD-MAFF-JDLA.py --api               Inicia el backend HTTP local en 127.0.0.1:18450")
        print("  python DLDD-MAFF-JDLA.py --test-etapa5       Ejecuta autoverificacion integral de Etapa 5")
        print("  python DLDD-MAFF-JDLA.py --test-fase4b       Ejecuta pruebas Fase 4B")
        print("  python DLDD-MAFF-JDLA.py --test-fase4a       Ejecuta pruebas Fase 4A (Nivel 1 + Nivel 2)")
        print("  python DLDD-MAFF-JDLA.py --poc               Ejecuta la PoC de Fase 4B (backend y BD temporal aislados)")
        print("  python DLDD-MAFF-JDLA.py --poc-check         Ejecuta la PoC autoverificada en entorno temporal aislado")
    else:
        ok_p, puerto = convertir_entero_estricto(_leer_arg_valor(args, "--puerto", PUERTO_LOCAL_DEFECTO))
        if not ok_p or puerto <= 0:
            puerto = PUERTO_LOCAL_DEFECTO
        modo_raw = str(_leer_arg_valor(args, "--modo", "")).strip().upper()
        modo_ini = None
        if modo_raw in ("PERSISTENTE", "TEMPORAL"):
            modo_ini = modo_raw
        rep_ui = lanzar_interfaz_pera(puerto_api=puerto, modo_inicial=modo_ini, auto_verificar=False)
        if not rep_ui.get("exito", False):
            codigo_salida = 1

    return codigo_salida


if __name__ == "__main__":
    sys.exit(main())
