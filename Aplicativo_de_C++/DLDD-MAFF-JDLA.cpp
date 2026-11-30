// ============================================================================
// PERA - Programa Estadistico de Rutas de Automoviles (Colombia)
// Aplicativo Cliente C++98 (Archivo Fuente Unico)
// Integrantes: DLDD - MAFF - JDLA | Universidad Popular del Cesar
// Etapas 2 y 3: Nucleo de Grafos, Dijkstra Multi-criterio, Opcion 2 Tarifaria,
//               WinHTTP, MotorEstadistico (MergeSort) y ConsoleRenderer/CRUD
// Compilacion: g++ -g -std=c++98 -pedantic-errors -Wall -Wextra
//              DLDD-MAFF-JDLA.cpp -o DLDD-MAFF-JDLA.exe -lwinhttp
// ============================================================================

// ============================================================================
// SECCION 1: CABECERAS ESTANDAR C++98, APIS WINDOWS Y CONSTANTES GLOBALES
// ============================================================================

#define NOMINMAX
#include <cctype>
#include <cmath>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>
#include <vector>

#include <conio.h>
#include <windows.h>
#include <winhttp.h>

using namespace std;

// Constantes de red, temporizacion y contrato API (contrato_api_pera.md)
static const char* const API_HOST_ASCII = "127.0.0.1";
static const wchar_t* const API_HOST_WIDE = L"127.0.0.1";
static const INTERNET_PORT API_PUERTO = 18450;
static const DWORD INTERVALO_HEARTBEAT_MS = 5000;
static const DWORD INTERVALO_POLLING_MS = 1500;
static const int BACKOFF_MAX_REINTENTOS = 10;
static const DWORD BACKOFF_PAUSA_MS = 500;
static const int PAGINA_LIMITE_DEFAULT = 200;
static const int PAGINA_LIMITE_MAXIMO = 1000;
static const int SOLICITUD_MAX_POLLS = 150;
static const DWORD SOLICITUD_POLL_PAUSA_MS = 100;
static const int DESCARGA_MAX_REINTENTOS_REV = 3;

// Factores tecnicos de conversion y respaldo (Secciones 16 y 17)
static const double FACTOR_GALON_US_A_LITROS = 3.785411784;
static const double VELOCIDAD_RESPALDO_TRONCAL = 70.0;
static const double VELOCIDAD_RESPALDO_SECUNDARIA = 50.0;
static const double VELOCIDAD_RESPALDO_TERCIARIA = 30.0;

// Dimensiones minimas recomendadas de ventana de consola (Seccion 6)
static const int CONSOLA_ANCHO_MIN = 100;
static const int CONSOLA_ALTO_MIN = 30;

// Rango geografico oficial de Colombia (WGS84)
static const double LAT_MIN_COLOMBIA = -4.5;
static const double LAT_MAX_COLOMBIA = 13.8;
static const double LON_MIN_COLOMBIA = -82.0;
static const double LON_MAX_COLOMBIA = -66.5;

// Criterios de optimizacion de Dijkstra (Gd, Gt, Gc)
static const int CRITERIO_DISTANCIA = 1;
static const int CRITERIO_TIEMPO = 2;
static const int CRITERIO_COSTO = 3;

// Modos de operacion individuales por sesion
static const int MODO_SIN_SELECCION = 0;
static const int MODO_PERSISTENTE = 1;
static const int MODO_TEMPORAL = 2;

// Esquemas tarifarios de estaciones de peaje (Seccion 15 / Contrato 4.1)
static const int ESQUEMA_NO_RECONOCIDO = 0;
static const int ESQUEMA_5_CAT = 1;
static const int ESQUEMA_7_CAT = 2;
static const int ESQUEMA_7_SUB_II = 3;

// Niveles de evidencia de homologacion tarifaria (Seccion 15)
static const int EVIDENCIA_NO_VERIFICADA = 0;
static const int EVIDENCIA_ADOPTADA_MVP = 1;
static const int EVIDENCIA_VERIFICADA_OFICIAL = 2;

// Tipos de nodo JSON para el parser ligero C++98
static const int JSON_NULO = 0;
static const int JSON_BOOL = 1;
static const int JSON_NUMERO = 2;
static const int JSON_CADENA = 3;
static const int JSON_ARREGLO = 4;
static const int JSON_OBJETO = 5;

// Posicionamiento de cursor en consola Windows (conservado desde plantilla)
void gotoxy(SHORT x, SHORT y) {
    COORD pos = {x, y};
    SetConsoleCursorPosition(GetStdHandle(STD_OUTPUT_HANDLE), pos);
}

// ============================================================================
// SECCION 2: UTILIDADES DE CADENAS, CONVERSION C++98, VALIDACION Y JSON
// ============================================================================

string enteroATexto(int valor) {
    ostringstream oss;
    oss << valor;
    return oss.str();
}

string dobleATexto(double valor, int decimales) {
    ostringstream oss;
    oss << fixed << setprecision(decimales) << valor;
    return oss.str();
}

bool textoAEntero(const string& texto, int& salida) {
    bool valido = false;
    istringstream iss(texto);
    int temp = 0;
    char extra = '\0';
    if ((iss >> temp) && !(iss >> extra)) {
        salida = temp;
        valido = true;
    }
    return valido;
}

bool textoADoble(const string& texto, double& salida) {
    bool valido = false;
    istringstream iss(texto);
    double temp = 0.0;
    char extra = '\0';
    if ((iss >> temp) && !(iss >> extra)) {
        salida = temp;
        valido = true;
    }
    return valido;
}

string recortarEspacios(const string& texto) {
    size_t inicio = 0;
    size_t fin = texto.size();
    bool buscandoInicio = true;
    while (inicio < fin && buscandoInicio) {
        unsigned char ch = static_cast<unsigned char>(texto[inicio]);
        if (ch == ' ' || ch == '\t' || ch == '\r' || ch == '\n') {
            inicio = inicio + 1;
        } else {
            buscandoInicio = false;
        }
    }
    bool buscandoFin = true;
    while (fin > inicio && buscandoFin) {
        unsigned char ch = static_cast<unsigned char>(texto[fin - 1]);
        if (ch == ' ' || ch == '\t' || ch == '\r' || ch == '\n') {
            fin = fin - 1;
        } else {
            buscandoFin = false;
        }
    }
    return texto.substr(inicio, fin - inicio);
}

string aMayusculasAscii(const string& texto) {
    string resultado = texto;
    size_t i = 0;
    while (i < resultado.size()) {
        unsigned char ch = static_cast<unsigned char>(resultado[i]);
        if (ch >= 'a' && ch <= 'z') {
            resultado[i] = static_cast<char>(ch - ('a' - 'A'));
        }
        i = i + 1;
    }
    return resultado;
}

// Normaliza texto UTF-8 a minusculas ASCII basicas (tolera tildes y eñes)
string normalizarTextoComparacion(const string& texto) {
    string limpio;
    size_t i = 0;
    while (i < texto.size()) {
        unsigned char c1 = static_cast<unsigned char>(texto[i]);
        if (c1 == 0xC3 && (i + 1) < texto.size()) {
            unsigned char c2 = static_cast<unsigned char>(texto[i + 1]);
            if (c2 == 0x81 || c2 == 0xA1) {
                limpio.push_back('a');
            } else if (c2 == 0x89 || c2 == 0xA9) {
                limpio.push_back('e');
            } else if (c2 == 0x8D || c2 == 0xAD) {
                limpio.push_back('i');
            } else if (c2 == 0x93 || c2 == 0xB3) {
                limpio.push_back('o');
            } else if (c2 == 0x9A || c2 == 0xBA || c2 == 0x9C || c2 == 0xBC) {
                limpio.push_back('u');
            } else if (c2 == 0x91 || c2 == 0xB1) {
                limpio.push_back('n');
            } else {
                limpio.push_back(' ');
            }
            i = i + 2;
        } else {
            if (c1 >= 'A' && c1 <= 'Z') {
                limpio.push_back(static_cast<char>(c1 + ('a' - 'A')));
            } else {
                limpio.push_back(static_cast<char>(c1));
            }
            i = i + 1;
        }
    }
    return recortarEspacios(limpio);
}

string obtenerFechaHoraActualIso() {
    time_t ahora = time(NULL);
    tm* info = localtime(&ahora);
    string salida = "2026-01-01 00:00:00";
    if (info != NULL) {
        ostringstream oss;
        oss << (info->tm_year + 1900) << "-"
            << setw(2) << setfill('0') << (info->tm_mon + 1) << "-"
            << setw(2) << setfill('0') << info->tm_mday << " "
            << setw(2) << setfill('0') << info->tm_hour << ":"
            << setw(2) << setfill('0') << info->tm_min << ":"
            << setw(2) << setfill('0') << info->tm_sec;
        salida = oss.str();
    }
    return salida;
}

string obtenerFechaActualIso() {
    string fh = obtenerFechaHoraActualIso();
    string fecha = "2026-01-01";
    if (fh.size() >= 10) {
        fecha = fh.substr(0, 10);
    }
    return fecha;
}

string formatearTiempoHorasMin(double minutos) {
    int totalMin = 0;
    if (minutos > 0.0) {
        totalMin = static_cast<int>(minutos + 0.5);
    }
    int horas = totalMin / 60;
    int restoMin = totalMin % 60;
    string salida;
    if (horas > 0) {
        salida = enteroATexto(horas) + " h " + enteroATexto(restoMin) + " min";
    } else {
        salida = enteroATexto(restoMin) + " min";
    }
    return salida;
}

string formatearMonedaCop(double valor) {
    bool negativo = (valor < 0.0);
    double absVal = valor;
    if (negativo) {
        absVal = -valor;
    }
    ostringstream oss;
    oss << fixed << setprecision(0) << absVal;
    string digitos = oss.str();
    string conPuntos;
    size_t n = digitos.size();
    size_t i = 0;
    while (i < n) {
        if (i > 0 && ((n - i) % 3) == 0) {
            conPuntos.push_back('.');
        }
        conPuntos.push_back(digitos[i]);
        i = i + 1;
    }
    string salida = conPuntos + " COP";
    if (negativo) {
        salida = "-" + salida;
    }
    return salida;
}

size_t longitudVisualUtf8(const string& texto) {
    size_t cols = 0;
    size_t i = 0;
    while (i < texto.size()) {
        unsigned char uc = static_cast<unsigned char>(texto[i]);
        if ((uc & 0xC0) != 0x80) {
            cols = cols + 1;
        }
        i = i + 1;
    }
    return cols;
}

string truncarUtf8(const string& texto, size_t maxCols) {
    string salida = texto;
    if (maxCols == 0) {
        salida = "";
    } else if (longitudVisualUtf8(texto) > maxCols) {
        size_t limite = maxCols;
        bool conPuntos = false;
        if (maxCols > 3) {
            limite = maxCols - 3;
            conPuntos = true;
        }
        salida.clear();
        size_t cols = 0;
        size_t i = 0;
        bool continuar = true;
        while (i < texto.size() && continuar) {
            unsigned char uc = static_cast<unsigned char>(texto[i]);
            if ((uc & 0xC0) != 0x80) {
                if (cols >= limite) {
                    continuar = false;
                } else {
                    salida.push_back(texto[i]);
                    cols = cols + 1;
                    i = i + 1;
                }
            } else {
                salida.push_back(texto[i]);
                i = i + 1;
            }
        }
        if (conPuntos) {
            salida += "...";
        }
    }
    return salida;
}

double calcularTiempoRespaldoMin(double distanciaKm, const string& tipoVia) {
    double vel = VELOCIDAD_RESPALDO_SECUNDARIA;
    string tipo = aMayusculasAscii(recortarEspacios(tipoVia));
    if (tipo == "TRONCAL") {
        vel = VELOCIDAD_RESPALDO_TRONCAL;
    } else if (tipo == "TERCIARIA") {
        vel = VELOCIDAD_RESPALDO_TERCIARIA;
    }
    double minutos = 0.0;
    if (distanciaKm > 0.0 && vel > 0.0) {
        minutos = (distanciaKm / vel) * 60.0;
    }
    return minutos;
}

double convertirGalonUsALitro(double precioGalonUs) {
    double resultado = 0.0;
    if (precioGalonUs > 0.0) {
        resultado = precioGalonUs / FACTOR_GALON_US_A_LITROS;
    }
    return resultado;
}

bool esCoordenadaColombia(double latitud, double longitud) {
    bool latOk = (latitud >= LAT_MIN_COLOMBIA) && (latitud <= LAT_MAX_COLOMBIA);
    bool lonOk = (longitud >= LON_MIN_COLOMBIA) && (longitud <= LON_MAX_COLOMBIA);
    return latOk && lonOk;
}

string escaparJson(const string& texto) {
    string salida;
    size_t i = 0;
    while (i < texto.size()) {
        char c = texto[i];
        if (c == '\"') {
            salida += "\\\"";
        } else if (c == '\\') {
            salida += "\\\\";
        } else if (c == '\b') {
            salida += "\\b";
        } else if (c == '\f') {
            salida += "\\f";
        } else if (c == '\n') {
            salida += "\\n";
        } else if (c == '\r') {
            salida += "\\r";
        } else if (c == '\t') {
            salida += "\\t";
        } else {
            unsigned char uc = static_cast<unsigned char>(c);
            if (uc < 0x20) {
                salida += " ";
            } else {
                salida.push_back(c);
            }
        }
        i = i + 1;
    }
    return salida;
}

string codificarQueryParam(const string& valor) {
    static const char* const HEX = "0123456789ABCDEF";
    string salida;
    size_t i = 0;
    while (i < valor.size()) {
        unsigned char uc = static_cast<unsigned char>(valor[i]);
        bool seguro = (uc >= 'A' && uc <= 'Z') || (uc >= 'a' && uc <= 'z') ||
                      (uc >= '0' && uc <= '9') || uc == '-' || uc == '_' ||
                      uc == '.' || uc == '~';
        if (seguro) {
            salida.push_back(static_cast<char>(uc));
        } else {
            salida.push_back('%');
            salida.push_back(HEX[(uc >> 4) & 0x0F]);
            salida.push_back(HEX[uc & 0x0F]);
        }
        i = i + 1;
    }
    return salida;
}

wstring utf8AWide(const string& textoUtf8) {
    wstring salida;
    if (!textoUtf8.empty()) {
        int tam = MultiByteToWideChar(
            CP_UTF8, 0, textoUtf8.c_str(),
            static_cast<int>(textoUtf8.size()), NULL, 0
        );
        if (tam > 0) {
            salida.resize(static_cast<size_t>(tam));
            MultiByteToWideChar(
                CP_UTF8, 0, textoUtf8.c_str(),
                static_cast<int>(textoUtf8.size()), &salida[0], tam
            );
        }
    }
    return salida;
}

// Estructura ligera de valor JSON (100% C++98)
struct JsonValor {
    int tipo;
    bool valorBool;
    double valorNum;
    string valorStr;
    vector<JsonValor> arreglo;
    vector<string> claves;
    vector<JsonValor> valores;

    JsonValor() : tipo(JSON_NULO), valorBool(false), valorNum(0.0) {}

    bool esNulo() const {
        return tipo == JSON_NULO;
    }

    int buscarIndiceClave(const string& clave) const {
        int encontrado = -1;
        size_t i = 0;
        while (i < claves.size() && encontrado == -1) {
            if (claves[i] == clave) {
                encontrado = static_cast<int>(i);
            }
            i = i + 1;
        }
        return encontrado;
    }

    bool tieneClave(const string& clave) const {
        return buscarIndiceClave(clave) != -1;
    }

    JsonValor obtenerCampo(const string& clave) const {
        JsonValor resultado;
        int idx = buscarIndiceClave(clave);
        if (idx != -1) {
            resultado = valores[static_cast<size_t>(idx)];
        }
        return resultado;
    }

    string comoCadena(const string& defecto) const {
        string salida = defecto;
        if (tipo == JSON_CADENA) {
            salida = valorStr;
        } else if (tipo == JSON_NUMERO) {
            salida = dobleATexto(valorNum, 4);
        } else if (tipo == JSON_BOOL) {
            if (valorBool) {
                salida = "true";
            } else {
                salida = "false";
            }
        }
        return salida;
    }

    int comoEntero(int defecto) const {
        int salida = defecto;
        if (tipo == JSON_NUMERO) {
            if (valorNum >= 0.0) {
                salida = static_cast<int>(valorNum + 0.5);
            } else {
                salida = static_cast<int>(valorNum - 0.5);
            }
        } else if (tipo == JSON_CADENA) {
            int parsed = 0;
            if (textoAEntero(valorStr, parsed)) {
                salida = parsed;
            }
        } else if (tipo == JSON_BOOL) {
            if (valorBool) {
                salida = 1;
            } else {
                salida = 0;
            }
        }
        return salida;
    }

    double comoDoble(double defecto) const {
        double salida = defecto;
        if (tipo == JSON_NUMERO) {
            salida = valorNum;
        } else if (tipo == JSON_CADENA) {
            double parsed = 0.0;
            if (textoADoble(valorStr, parsed)) {
                salida = parsed;
            }
        }
        return salida;
    }

    bool comoBool(bool defecto) const {
        bool salida = defecto;
        if (tipo == JSON_BOOL) {
            salida = valorBool;
        } else if (tipo == JSON_NUMERO) {
            salida = (valorNum != 0.0);
        } else if (tipo == JSON_CADENA) {
            string up = aMayusculasAscii(valorStr);
            if (up == "TRUE" || up == "1") {
                salida = true;
            } else if (up == "FALSE" || up == "0") {
                salida = false;
            }
        }
        return salida;
    }
};

// Parser JSON recursivo descendente en C++98 (sin break, continue, switch ni ?:)
class ParserJson {
private:
    string src;
    size_t pos;

    void saltarEspacios() {
        bool seguir = true;
        while (pos < src.size() && seguir) {
            char c = src[pos];
            if (c == ' ' || c == '\t' || c == '\r' || c == '\n') {
                pos = pos + 1;
            } else {
                seguir = false;
            }
        }
    }

    int valorHex(char c) const {
        int v = -1;
        if (c >= '0' && c <= '9') {
            v = c - '0';
        } else if (c >= 'a' && c <= 'f') {
            v = 10 + (c - 'a');
        } else if (c >= 'A' && c <= 'F') {
            v = 10 + (c - 'A');
        }
        return v;
    }

    void anexarCodepointUtf8(string& destino, int cp) {
        if (cp <= 0x7F) {
            destino.push_back(static_cast<char>(cp));
        } else if (cp <= 0x7FF) {
            destino.push_back(static_cast<char>(0xC0 | ((cp >> 6) & 0x1F)));
            destino.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
        } else {
            destino.push_back(static_cast<char>(0xE0 | ((cp >> 12) & 0x0F)));
            destino.push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
            destino.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
        }
    }

    bool leerCadena(string& salida) {
        bool ok = false;
        salida.clear();
        if (pos < src.size() && src[pos] == '\"') {
            pos = pos + 1;
            bool dentro = true;
            bool error = false;
            while (pos < src.size() && dentro && !error) {
                char c = src[pos];
                if (c == '\"') {
                    pos = pos + 1;
                    dentro = false;
                } else if (c == '\\') {
                    pos = pos + 1;
                    if (pos < src.size()) {
                        char esc = src[pos];
                        pos = pos + 1;
                        if (esc == '\"' || esc == '\\' || esc == '/') {
                            salida.push_back(esc);
                        } else if (esc == 'b') {
                            salida.push_back('\b');
                        } else if (esc == 'f') {
                            salida.push_back('\f');
                        } else if (esc == 'n') {
                            salida.push_back('\n');
                        } else if (esc == 'r') {
                            salida.push_back('\r');
                        } else if (esc == 't') {
                            salida.push_back('\t');
                        } else if (esc == 'u' && (pos + 4) <= src.size()) {
                            int h1 = valorHex(src[pos]);
                            int h2 = valorHex(src[pos + 1]);
                            int h3 = valorHex(src[pos + 2]);
                            int h4 = valorHex(src[pos + 3]);
                            if (h1 >= 0 && h2 >= 0 && h3 >= 0 && h4 >= 0) {
                                int cp = (h1 << 12) | (h2 << 8) | (h3 << 4) | h4;
                                anexarCodepointUtf8(salida, cp);
                                pos = pos + 4;
                            } else {
                                error = true;
                            }
                        } else {
                            error = true;
                        }
                    } else {
                        error = true;
                    }
                } else {
                    salida.push_back(c);
                    pos = pos + 1;
                }
            }
            ok = (!dentro && !error);
        }
        return ok;
    }

    bool leerNumero(double& salida) {
        size_t inicio = pos;
        if (pos < src.size() && src[pos] == '-') {
            pos = pos + 1;
        }
        bool seguirEntero = true;
        while (pos < src.size() && seguirEntero) {
            if (src[pos] >= '0' && src[pos] <= '9') {
                pos = pos + 1;
            } else {
                seguirEntero = false;
            }
        }
        if (pos < src.size() && src[pos] == '.') {
            pos = pos + 1;
            bool seguirFrac = true;
            while (pos < src.size() && seguirFrac) {
                if (src[pos] >= '0' && src[pos] <= '9') {
                    pos = pos + 1;
                } else {
                    seguirFrac = false;
                }
            }
        }
        if (pos < src.size() && (src[pos] == 'e' || src[pos] == 'E')) {
            pos = pos + 1;
            if (pos < src.size() && (src[pos] == '+' || src[pos] == '-')) {
                pos = pos + 1;
            }
            bool seguirExp = true;
            while (pos < src.size() && seguirExp) {
                if (src[pos] >= '0' && src[pos] <= '9') {
                    pos = pos + 1;
                } else {
                    seguirExp = false;
                }
            }
        }
        string token = src.substr(inicio, pos - inicio);
        return textoADoble(token, salida);
    }

    bool leerArreglo(JsonValor& salida) {
        bool ok = false;
        salida = JsonValor();
        salida.tipo = JSON_ARREGLO;
        if (pos < src.size() && src[pos] == '[') {
            pos = pos + 1;
            saltarEspacios();
            if (pos < src.size() && src[pos] == ']') {
                pos = pos + 1;
                ok = true;
            } else {
                bool continuar = true;
                bool error = false;
                while (continuar && !error) {
                    JsonValor elem;
                    if (leerValor(elem)) {
                        salida.arreglo.push_back(elem);
                        saltarEspacios();
                        if (pos < src.size() && src[pos] == ',') {
                            pos = pos + 1;
                            saltarEspacios();
                        } else if (pos < src.size() && src[pos] == ']') {
                            pos = pos + 1;
                            continuar = false;
                        } else {
                            error = true;
                        }
                    } else {
                        error = true;
                    }
                }
                ok = (!continuar && !error);
            }
        }
        return ok;
    }

    bool leerObjeto(JsonValor& salida) {
        bool ok = false;
        salida = JsonValor();
        salida.tipo = JSON_OBJETO;
        if (pos < src.size() && src[pos] == '{') {
            pos = pos + 1;
            saltarEspacios();
            if (pos < src.size() && src[pos] == '}') {
                pos = pos + 1;
                ok = true;
            } else {
                bool continuar = true;
                bool error = false;
                while (continuar && !error) {
                    saltarEspacios();
                    string clave;
                    if (leerCadena(clave)) {
                        saltarEspacios();
                        if (pos < src.size() && src[pos] == ':') {
                            pos = pos + 1;
                            JsonValor val;
                            if (leerValor(val)) {
                                salida.claves.push_back(clave);
                                salida.valores.push_back(val);
                                saltarEspacios();
                                if (pos < src.size() && src[pos] == ',') {
                                    pos = pos + 1;
                                } else if (pos < src.size() && src[pos] == '}') {
                                    pos = pos + 1;
                                    continuar = false;
                                } else {
                                    error = true;
                                }
                            } else {
                                error = true;
                            }
                        } else {
                            error = true;
                        }
                    } else {
                        error = true;
                    }
                }
                ok = (!continuar && !error);
            }
        }
        return ok;
    }

    bool leerValor(JsonValor& salida) {
        bool ok = false;
        saltarEspacios();
        if (pos < src.size()) {
            char c = src[pos];
            if (c == '{') {
                ok = leerObjeto(salida);
            } else if (c == '[') {
                ok = leerArreglo(salida);
            } else if (c == '\"') {
                salida = JsonValor();
                salida.tipo = JSON_CADENA;
                ok = leerCadena(salida.valorStr);
            } else if (c == '-' || (c >= '0' && c <= '9')) {
                salida = JsonValor();
                salida.tipo = JSON_NUMERO;
                ok = leerNumero(salida.valorNum);
            } else if (src.compare(pos, 4, "true") == 0) {
                salida = JsonValor();
                salida.tipo = JSON_BOOL;
                salida.valorBool = true;
                pos = pos + 4;
                ok = true;
            } else if (src.compare(pos, 5, "false") == 0) {
                salida = JsonValor();
                salida.tipo = JSON_BOOL;
                salida.valorBool = false;
                pos = pos + 5;
                ok = true;
            } else if (src.compare(pos, 4, "null") == 0) {
                salida = JsonValor();
                salida.tipo = JSON_NULO;
                pos = pos + 4;
                ok = true;
            }
        }
        return ok;
    }

public:
    ParserJson() : pos(0) {}

    bool parsear(const string& texto, JsonValor& salida) {
        src = texto;
        pos = 0;
        bool ok = leerValor(salida);
        if (ok) {
            saltarEspacios();
            ok = (pos == src.size());
        }
        return ok;
    }
};

// ============================================================================
// SECCION 3: ENTIDADES DEL DOMINIO Y MOTOR TARIFARIO (OPCION 2)
// ============================================================================

struct PrecioCombustible {
    int idCombustible;
    string nombre;
    double precioCopLitro;
    string unidadOrigen;
    string fechaActualizacion;
    string fuente;
    string estadoDato;

    PrecioCombustible() : idCombustible(0), precioCopLitro(0.0) {}
};

struct PerfilVehicular {
    int idPerfil;
    string nombre;
    int idCombustible;
    double rendimientoKmL;
    string categoriaPeajeSugerida;
    string fuenteRendimiento;
    bool activo;

    PerfilVehicular()
        : idPerfil(0), idCombustible(0), rendimientoKmL(0.0), activo(true) {}
};

struct Ciudad {
    int idCiudad;
    string nombre;
    string departamento;
    string tipoVertice;
    double latitud;
    double longitud;
    string estadoConectividad;
    string fuenteCoordenadas;
    bool activo;

    Ciudad()
        : idCiudad(0), latitud(0.0), longitud(0.0), activo(true) {}
};

struct Peaje {
    int idPeaje;
    string nombre;
    string departamento;
    string corredorVial;
    string concesion;
    bool tieneCoordenadas;
    double latitud;
    double longitud;
    string sentidoCobro;
    string fuente;
    string estadoDato;
    bool activo;

    Peaje()
        : idPeaje(0), tieneCoordenadas(false), latitud(0.0), longitud(0.0),
          activo(true) {}
};

struct TarifaPeaje {
    int idTarifa;
    int idPeaje;
    string categoria;
    double valorCop;
    string fechaVigencia;
    string fuente;

    TarifaPeaje() : idTarifa(0), idPeaje(0), valorCop(-1.0) {}
};

struct AsociacionTramoPeaje {
    int idTramo;
    int idPeaje;
    int ordenEnTramo;

    AsociacionTramoPeaje() : idTramo(0), idPeaje(0), ordenEnTramo(1) {}
};

struct AristaVial {
    int idTramo;
    int idOrigen;
    int idDestino;
    string nombreCorredor;
    string tipoVia;
    double distanciaKm;
    double tiempoEstimadoMin;
    string fuenteDatos;
    string estadoDato;
    bool activo;
    vector<int> idsPeajes;

    AristaVial()
        : idTramo(0), idOrigen(0), idDestino(0), distanciaKm(0.0),
          tiempoEstimadoMin(0.0), activo(true) {}
};

struct RegistroConsulta {
    int idConsulta;
    string fechaHora;
    int idOrigen;
    int idDestino;
    string criterio;
    int idPerfil;
    string categoriaPeaje;
    double distanciaKm;
    double tiempoMin;
    double costoCombCop;
    double costoPeajesCop;
    double costoTotalCop;

    RegistroConsulta()
        : idConsulta(0), idOrigen(0), idDestino(0), idPerfil(0),
          distanciaKm(0.0), tiempoMin(0.0), costoCombCop(0.0),
          costoPeajesCop(0.0), costoTotalCop(0.0) {}
};

struct ResolucionTarifaPeaje {
    int esquema;
    string categoriaResuelta;
    int estadoEvidencia;
    bool tarifaDisponible;
    double valorCop;
    string motivoPendiente;

    ResolucionTarifaPeaje()
        : esquema(ESQUEMA_NO_RECONOCIDO),
          estadoEvidencia(EVIDENCIA_NO_VERIFICADA),
          tarifaDisponible(false),
          valorCop(-1.0) {}
};

struct DetallePeajeRuta {
    int idPeaje;
    string nombrePeaje;
    string concesion;
    string sentidoCobro;
    string categoriaResuelta;
    int estadoEvidencia;
    bool tarifaDisponible;
    double valorCop;
    string motivoPendiente;

    DetallePeajeRuta()
        : idPeaje(0), estadoEvidencia(EVIDENCIA_NO_VERIFICADA),
          tarifaDisponible(false), valorCop(-1.0) {}
};

struct ResultadoRuta {
    bool valido;
    bool costoIncompleto;
    string mensaje;
    int criterio;
    int idOrigen;
    int idDestino;
    int idPerfil;
    string claseFisica;
    vector<int> secuenciaVertices;
    vector<AristaVial> secuenciaTramos;
    vector<DetallePeajeRuta> detallePeajes;
    vector<string> pendientesCosto;
    double distanciaTotalKm;
    double tiempoTotalMin;
    double combustibleLitros;
    double costoCombustibleCop;
    double costoPeajesCop;
    double costoTotalCop;

    ResultadoRuta()
        : valido(false), costoIncompleto(false), criterio(CRITERIO_DISTANCIA),
          idOrigen(0), idDestino(0), idPerfil(0), distanciaTotalKm(0.0),
          tiempoTotalMin(0.0), combustibleLitros(0.0), costoCombustibleCop(0.0),
          costoPeajesCop(0.0), costoTotalCop(0.0) {}
};

struct ResultadoBFS {
    int cantidadActivos;
    int cantidadAlcanzables;
    int componentesConexos;
    vector<int> idsInalcanzables;

    ResultadoBFS()
        : cantidadActivos(0), cantidadAlcanzables(0), componentesConexos(0) {}
};

// Funciones del modelo de clasificacion fisica (Opcion 2 - Seccion 15)
bool esClaseFisicaValida(const string& clase) {
    return clase == "LIVIANO_2E" ||
           clase == "BUS_2E" ||
           clase == "CAMION_2E_PEQUENO" ||
           clase == "CAMION_2E_GRANDE" ||
           clase == "CARGA_3_4E" ||
           clase == "CARGA_5E" ||
           clase == "CARGA_6E";
}

bool esClaseFisicaCarga(const string& clase) {
    return clase == "CAMION_2E_PEQUENO" ||
           clase == "CAMION_2E_GRANDE" ||
           clase == "CARGA_3_4E" ||
           clase == "CARGA_5E" ||
           clase == "CARGA_6E";
}

bool requiereSeleccionObligatoria(const PerfilVehicular& perfil) {
    return perfil.categoriaPeajeSugerida == "SELECCION_OBLIGATORIA" ||
           !esClaseFisicaValida(perfil.categoriaPeajeSugerida);
}

string nombreEstadoEvidencia(int estadoEvidencia) {
    string nombre = "NO_VERIFICADA";
    if (estadoEvidencia == EVIDENCIA_VERIFICADA_OFICIAL) {
        nombre = "VERIFICADA_OFICIAL";
    } else if (estadoEvidencia == EVIDENCIA_ADOPTADA_MVP) {
        nombre = "ADOPTADA_MVP";
    }
    return nombre;
}

bool contieneEtiqueta(const vector<string>& lista,
                      const string& buscada) {
    bool encontrada = false;
    size_t i = 0;
    while (i < lista.size() && !encontrada) {
        if (lista[i] == buscada) {
            encontrada = true;
        }
        i = i + 1;
    }
    return encontrada;
}

int detectarEsquemaDesdeCategorias(const vector<string>& categorias) {
    int esquema = ESQUEMA_NO_RECONOCIDO;
    if (categorias.size() == 5) {
        bool ok5 = contieneEtiqueta(categorias, "I") &&
                   contieneEtiqueta(categorias, "II") &&
                   contieneEtiqueta(categorias, "III") &&
                   contieneEtiqueta(categorias, "IV") &&
                   contieneEtiqueta(categorias, "V");
        if (ok5) {
            esquema = ESQUEMA_5_CAT;
        }
    } else if (categorias.size() == 7) {
        bool ok7 = contieneEtiqueta(categorias, "I") &&
                   contieneEtiqueta(categorias, "II") &&
                   contieneEtiqueta(categorias, "III") &&
                   contieneEtiqueta(categorias, "IV") &&
                   contieneEtiqueta(categorias, "V") &&
                   contieneEtiqueta(categorias, "VI") &&
                   contieneEtiqueta(categorias, "VII");
        bool okSub = contieneEtiqueta(categorias, "I") &&
                     contieneEtiqueta(categorias, "IIA") &&
                     contieneEtiqueta(categorias, "IIB") &&
                     contieneEtiqueta(categorias, "IIC") &&
                     contieneEtiqueta(categorias, "III") &&
                     contieneEtiqueta(categorias, "IV") &&
                     contieneEtiqueta(categorias, "V");
        if (ok7) {
            esquema = ESQUEMA_7_CAT;
        } else if (okSub) {
            esquema = ESQUEMA_7_SUB_II;
        }
    }
    return esquema;
}

string traducirClaseFisicaACategoria(int esquema,
                                          const string& claseFisica) {
    string categoria = "";
    if (esquema == ESQUEMA_5_CAT) {
        if (claseFisica == "LIVIANO_2E") {
            categoria = "I";
        } else if (claseFisica == "BUS_2E" ||
                   claseFisica == "CAMION_2E_PEQUENO" ||
                   claseFisica == "CAMION_2E_GRANDE") {
            categoria = "II";
        } else if (claseFisica == "CARGA_3_4E") {
            categoria = "III";
        } else if (claseFisica == "CARGA_5E") {
            categoria = "IV";
        } else if (claseFisica == "CARGA_6E") {
            categoria = "V";
        }
    } else if (esquema == ESQUEMA_7_CAT) {
        if (claseFisica == "LIVIANO_2E") {
            categoria = "I";
        } else if (claseFisica == "BUS_2E") {
            categoria = "II";
        } else if (claseFisica == "CAMION_2E_PEQUENO") {
            categoria = "III";
        } else if (claseFisica == "CAMION_2E_GRANDE") {
            categoria = "IV";
        } else if (claseFisica == "CARGA_3_4E") {
            categoria = "V";
        } else if (claseFisica == "CARGA_5E") {
            categoria = "VI";
        } else if (claseFisica == "CARGA_6E") {
            categoria = "VII";
        }
    } else if (esquema == ESQUEMA_7_SUB_II) {
        if (claseFisica == "LIVIANO_2E") {
            categoria = "I";
        } else if (claseFisica == "BUS_2E") {
            categoria = "IIA";
        } else if (claseFisica == "CAMION_2E_PEQUENO") {
            categoria = "IIB";
        } else if (claseFisica == "CAMION_2E_GRANDE") {
            categoria = "IIC";
        } else if (claseFisica == "CARGA_3_4E") {
            categoria = "III";
        } else if (claseFisica == "CARGA_5E") {
            categoria = "IV";
        } else if (claseFisica == "CARGA_6E") {
            categoria = "V";
        }
    }
    return categoria;
}

// Matriz de estados de evidencia de la Seccion 15 de plan_maestro_pera.md
int obtenerEstadoEvidenciaConcesion(const string& concesion,
                                    int esquema,
                                    const string& claseFisica) {
    int estado = EVIDENCIA_NO_VERIFICADA;
    if (esquema != ESQUEMA_NO_RECONOCIDO && esClaseFisicaValida(claseFisica)) {
        string c = normalizarTextoComparacion(concesion);
        if (c.find("accenorte") != string::npos) {
            if (claseFisica == "LIVIANO_2E") {
                estado = EVIDENCIA_ADOPTADA_MVP;
            } else {
                estado = EVIDENCIA_NO_VERIFICADA;
            }
        } else if (c.find("coviandina") != string::npos) {
            if (claseFisica == "CAMION_2E_PEQUENO" ||
                claseFisica == "CAMION_2E_GRANDE") {
                estado = EVIDENCIA_VERIFICADA_OFICIAL;
            } else {
                estado = EVIDENCIA_ADOPTADA_MVP;
            }
        } else if (c.find("covioriente") != string::npos) {
            if (claseFisica == "LIVIANO_2E" ||
                claseFisica == "BUS_2E" ||
                claseFisica == "CAMION_2E_PEQUENO" ||
                claseFisica == "CAMION_2E_GRANDE") {
                estado = EVIDENCIA_VERIFICADA_OFICIAL;
            } else {
                estado = EVIDENCIA_ADOPTADA_MVP;
            }
        } else if (c.find("bts") != string::npos ||
                   c.find("yuma") != string::npos ||
                   c.find("autopistas del caribe") != string::npos ||
                   c.find("ruta costera") != string::npos ||
                   c.find("sierra mar") != string::npos) {
            estado = EVIDENCIA_VERIFICADA_OFICIAL;
        } else {
            // Estaciones nuevas creadas via CRUD con esquema completo reconocido
            estado = EVIDENCIA_ADOPTADA_MVP;
        }
    }
    return estado;
}

// ============================================================================
// SECCION 4: ESTRUCTURAS DE DATOS DEL GRAFO (IMPLEMENTACION MANUAL C++98)
// ============================================================================

struct NodoArista {
    AristaVial arista;
    NodoArista* siguiente;

    explicit NodoArista(const AristaVial& a) : arista(a), siguiente(NULL) {}
};

class ListaAdyacencia {
private:
    NodoArista* cabeza;

    ListaAdyacencia(const ListaAdyacencia&);
    ListaAdyacencia& operator=(const ListaAdyacencia&);

public:
    ListaAdyacencia() : cabeza(NULL) {}

    ~ListaAdyacencia() {
        vaciar();
    }

    void vaciar() {
        NodoArista* actual = cabeza;
        while (actual != NULL) {
            NodoArista* sig = actual->siguiente;
            delete actual;
            actual = sig;
        }
        cabeza = NULL;
    }

    void insertar(const AristaVial& arista) {
        NodoArista* nuevo = new NodoArista(arista);
        if (cabeza == NULL) {
            cabeza = nuevo;
        } else {
            NodoArista* actual = cabeza;
            while (actual->siguiente != NULL) {
                actual = actual->siguiente;
            }
            actual->siguiente = nuevo;
        }
    }

    NodoArista* obtenerCabeza() const {
        return cabeza;
    }

    AristaVial* buscarPorId(int idTramo) {
        AristaVial* encontrada = NULL;
        NodoArista* actual = cabeza;
        while (actual != NULL && encontrada == NULL) {
            if (actual->arista.idTramo == idTramo) {
                encontrada = &(actual->arista);
            }
            actual = actual->siguiente;
        }
        return encontrada;
    }

    bool eliminarPorId(int idTramo) {
        bool eliminada = false;
        NodoArista* actual = cabeza;
        NodoArista* previo = NULL;
        while (actual != NULL && !eliminada) {
            if (actual->arista.idTramo == idTramo) {
                if (previo == NULL) {
                    cabeza = actual->siguiente;
                } else {
                    previo->siguiente = actual->siguiente;
                }
                delete actual;
                eliminada = true;
            } else {
                previo = actual;
                actual = actual->siguiente;
            }
        }
        return eliminada;
    }
};

struct NodoHeap {
    int indiceVertice;
    int idVertice;
    double distancia;

    NodoHeap() : indiceVertice(-1), idVertice(0), distancia(0.0) {}
    NodoHeap(int idx, int idV, double dist)
        : indiceVertice(idx), idVertice(idV), distancia(dist) {}
};

// Monticulo binario minimo manual con desempate deterministico por menor idVertice
class ColaPrioridadMin {
private:
    vector<NodoHeap> datos;

    bool esMenor(const NodoHeap& a, const NodoHeap& b) const {
        bool menor = false;
        double diff = a.distancia - b.distancia;
        if (diff < -1e-9) {
            menor = true;
        } else if (diff <= 1e-9) {
            menor = (a.idVertice < b.idVertice);
        }
        return menor;
    }

    void intercambiar(size_t i, size_t j) {
        NodoHeap temp = datos[i];
        datos[i] = datos[j];
        datos[j] = temp;
    }

    void subir(size_t idx) {
        bool continuar = true;
        while (idx > 0 && continuar) {
            size_t padre = (idx - 1) / 2;
            if (esMenor(datos[idx], datos[padre])) {
                intercambiar(idx, padre);
                idx = padre;
            } else {
                continuar = false;
            }
        }
    }

    void bajar(size_t idx) {
        size_t n = datos.size();
        bool continuar = true;
        while (continuar) {
            size_t izq = 2 * idx + 1;
            size_t der = 2 * idx + 2;
            size_t menor = idx;
            if (izq < n && esMenor(datos[izq], datos[menor])) {
                menor = izq;
            }
            if (der < n && esMenor(datos[der], datos[menor])) {
                menor = der;
            }
            if (menor != idx) {
                intercambiar(idx, menor);
                idx = menor;
            } else {
                continuar = false;
            }
        }
    }

public:
    bool estaVacia() const {
        return datos.empty();
    }

    void insertar(int indiceVertice, int idVertice, double distancia) {
        datos.push_back(NodoHeap(indiceVertice, idVertice, distancia));
        subir(datos.size() - 1);
    }

    NodoHeap extraerMinimo() {
        NodoHeap minimo;
        if (!datos.empty()) {
            minimo = datos[0];
            datos[0] = datos[datos.size() - 1];
            datos.pop_back();
            if (!datos.empty()) {
                bajar(0);
            }
        }
        return minimo;
    }
};

// Gestor completo del grafo vial PERA en memoria (Regla de Tres C++98)
class GrafoVial {
private:
    vector<PrecioCombustible> combustibles;
    vector<PerfilVehicular> perfiles;
    vector<Ciudad> ciudades;
    vector<Peaje> peajes;
    vector<TarifaPeaje> tarifas;
    vector<AsociacionTramoPeaje> asociacionesTramoPeaje;
    vector<AristaVial> tramos;
    vector<RegistroConsulta> historial;
    vector<ListaAdyacencia*> adyacencia;

    GrafoVial(const GrafoVial&);
    GrafoVial& operator=(const GrafoVial&);

    void liberarAdyacencia() {
        size_t i = 0;
        while (i < adyacencia.size()) {
            if (adyacencia[i] != NULL) {
                delete adyacencia[i];
                adyacencia[i] = NULL;
            }
            i = i + 1;
        }
        adyacencia.clear();
    }

    void adjuntarPeajesOrdenadosATramo(AristaVial& tramo) const {
        tramo.idsPeajes.clear();
        vector<AsociacionTramoPeaje> delTramo;
        size_t i = 0;
        while (i < asociacionesTramoPeaje.size()) {
            if (asociacionesTramoPeaje[i].idTramo == tramo.idTramo) {
                delTramo.push_back(asociacionesTramoPeaje[i]);
            }
            i = i + 1;
        }
        // Ordenamiento por insercion por ordenEnTramo (pocos peajes por tramo)
        size_t j = 1;
        while (j < delTramo.size()) {
            AsociacionTramoPeaje clave = delTramo[j];
            size_t k = j;
            bool mover = true;
            while (k > 0 && mover) {
                if (delTramo[k - 1].ordenEnTramo > clave.ordenEnTramo) {
                    delTramo[k] = delTramo[k - 1];
                    k = k - 1;
                } else {
                    mover = false;
                }
            }
            delTramo[k] = clave;
            j = j + 1;
        }
        size_t m = 0;
        while (m < delTramo.size()) {
            tramo.idsPeajes.push_back(delTramo[m].idPeaje);
            m = m + 1;
        }
    }

public:
    GrafoVial() {}

    ~GrafoVial() {
        liberarAdyacencia();
    }

    void vaciarTodo() {
        liberarAdyacencia();
        combustibles.clear();
        perfiles.clear();
        ciudades.clear();
        peajes.clear();
        tarifas.clear();
        asociacionesTramoPeaje.clear();
        tramos.clear();
        historial.clear();
    }

    void reconstruirListasAdyacencia() {
        liberarAdyacencia();
        size_t n = ciudades.size();
        adyacencia.resize(n, NULL);
        size_t i = 0;
        while (i < n) {
            adyacencia[i] = new ListaAdyacencia();
            i = i + 1;
        }
        size_t t = 0;
        while (t < tramos.size()) {
            adjuntarPeajesOrdenadosATramo(tramos[t]);
            int idxOrigen = buscarIndiceCiudad(tramos[t].idOrigen);
            int idxDestino = buscarIndiceCiudad(tramos[t].idDestino);
            if (idxOrigen != -1 && idxDestino != -1 && idxOrigen != idxDestino) {
                adyacencia[static_cast<size_t>(idxOrigen)]->insertar(tramos[t]);
            }
            t = t + 1;
        }
    }

    // Consultas de colecciones (solo lectura)
    const vector<PrecioCombustible>& obtenerCombustibles() const { return combustibles; }
    const vector<PerfilVehicular>& obtenerPerfiles() const { return perfiles; }
    const vector<Ciudad>& obtenerCiudades() const { return ciudades; }
    const vector<Peaje>& obtenerPeajes() const { return peajes; }
    const vector<TarifaPeaje>& obtenerTarifas() const { return tarifas; }
    const vector<AsociacionTramoPeaje>& obtenerAsociacionesTramoPeaje() const { return asociacionesTramoPeaje; }
    const vector<AristaVial>& obtenerTramos() const { return tramos; }
    const vector<RegistroConsulta>& obtenerHistorial() const { return historial; }

    size_t cantidadCiudades() const { return ciudades.size(); }

    const ListaAdyacencia* obtenerListaAdyacencia(int indiceVertice) const {
        const ListaAdyacencia* lista = NULL;
        if (indiceVertice >= 0 &&
            static_cast<size_t>(indiceVertice) < adyacencia.size()) {
            lista = adyacencia[static_cast<size_t>(indiceVertice)];
        }
        return lista;
    }

    // Buscadores por ID
    int buscarIndiceCombustible(int idCombustible) const {
        int idx = -1;
        size_t i = 0;
        while (i < combustibles.size() && idx == -1) {
            if (combustibles[i].idCombustible == idCombustible) {
                idx = static_cast<int>(i);
            }
            i = i + 1;
        }
        return idx;
    }

    int buscarIndicePerfil(int idPerfil) const {
        int idx = -1;
        size_t i = 0;
        while (i < perfiles.size() && idx == -1) {
            if (perfiles[i].idPerfil == idPerfil) {
                idx = static_cast<int>(i);
            }
            i = i + 1;
        }
        return idx;
    }

    int buscarIndiceCiudad(int idCiudad) const {
        int idx = -1;
        size_t i = 0;
        while (i < ciudades.size() && idx == -1) {
            if (ciudades[i].idCiudad == idCiudad) {
                idx = static_cast<int>(i);
            }
            i = i + 1;
        }
        return idx;
    }

    int buscarIndicePeaje(int idPeaje) const {
        int idx = -1;
        size_t i = 0;
        while (i < peajes.size() && idx == -1) {
            if (peajes[i].idPeaje == idPeaje) {
                idx = static_cast<int>(i);
            }
            i = i + 1;
        }
        return idx;
    }

    int buscarIndiceTramo(int idTramo) const {
        int idx = -1;
        size_t i = 0;
        while (i < tramos.size() && idx == -1) {
            if (tramos[i].idTramo == idTramo) {
                idx = static_cast<int>(i);
            }
            i = i + 1;
        }
        return idx;
    }

    int buscarIndiceTarifa(int idTarifa) const {
        int idx = -1;
        size_t i = 0;
        while (i < tarifas.size() && idx == -1) {
            if (tarifas[i].idTarifa == idTarifa) {
                idx = static_cast<int>(i);
            }
            i = i + 1;
        }
        return idx;
    }

    vector<string> obtenerCategoriasDePeaje(int idPeaje) const {
        vector<string> cats;
        size_t i = 0;
        while (i < tarifas.size()) {
            if (tarifas[i].idPeaje == idPeaje) {
                if (!contieneEtiqueta(cats, tarifas[i].categoria)) {
                    cats.push_back(tarifas[i].categoria);
                }
            }
            i = i + 1;
        }
        return cats;
    }

    bool buscarTarifaExacta(int idPeaje, const string& categoria,
                            TarifaPeaje& salida) const {
        bool encontrada = false;
        size_t i = 0;
        while (i < tarifas.size() && !encontrada) {
            if (tarifas[i].idPeaje == idPeaje &&
                tarifas[i].categoria == categoria) {
                salida = tarifas[i];
                encontrada = true;
            }
            i = i + 1;
        }
        return encontrada;
    }

    // Validacion de invariante estructural: unicidad de peaje por sentido
    bool validarUnicidadPeajeEnTramo(int idTramo, int idPeaje,
                                     string& motivoError) const {
        bool valido = true;
        int idxPeaje = buscarIndicePeaje(idPeaje);
        int idxTramo = buscarIndiceTramo(idTramo);
        if (idxPeaje == -1 || idxTramo == -1) {
            valido = false;
            motivoError = "Tramo o peaje inexistente";
        } else {
            const Peaje& pj = peajes[static_cast<size_t>(idxPeaje)];
            const AristaVial& trNuevo = tramos[static_cast<size_t>(idxTramo)];
            vector<int> tramosExistentes;
            size_t i = 0;
            while (i < asociacionesTramoPeaje.size()) {
                if (asociacionesTramoPeaje[i].idPeaje == idPeaje) {
                    if (asociacionesTramoPeaje[i].idTramo == idTramo) {
                        valido = false;
                        motivoError = "Asociacion (id_tramo, id_peaje) duplicada";
                    } else {
                        tramosExistentes.push_back(asociacionesTramoPeaje[i].idTramo);
                    }
                }
                i = i + 1;
            }
            if (valido) {
                if (pj.sentidoCobro == "UNIDIRECCIONAL") {
                    if (!tramosExistentes.empty()) {
                        valido = false;
                        motivoError = "Peaje UNIDIRECCIONAL ya asociado a otra arista";
                    }
                } else if (pj.sentidoCobro == "BIDIRECCIONAL") {
                    if (tramosExistentes.size() >= 2) {
                        valido = false;
                        motivoError = "Peaje BIDIRECCIONAL ya asociado a ambos sentidos";
                    } else if (tramosExistentes.size() == 1) {
                        int idxExist = buscarIndiceTramo(tramosExistentes[0]);
                        if (idxExist != -1) {
                            const AristaVial& trEx = tramos[static_cast<size_t>(idxExist)];
                            bool esInverso = (trEx.idOrigen == trNuevo.idDestino) &&
                                             (trEx.idDestino == trNuevo.idOrigen);
                            if (!esInverso) {
                                valido = false;
                                motivoError = "Un peaje BIDIRECCIONAL solo puede asociarse al sentido inverso exacto (v -> u)";
                            }
                        }
                    }
                }
            }
        }
        return valido;
    }

    // Operaciones de carga / CRUD en memoria
    bool agregarCombustible(const PrecioCombustible& c, string& error) {
        bool ok = false;
        if (c.idCombustible == 0 || c.nombre.empty() || c.precioCopLitro <= 0.0) {
            error = "Datos de combustible invalidos";
        } else if (buscarIndiceCombustible(c.idCombustible) != -1) {
            error = "ID de combustible duplicado";
        } else {
            combustibles.push_back(c);
            ok = true;
        }
        return ok;
    }

    bool agregarPerfil(const PerfilVehicular& p, string& error) {
        bool ok = false;
        if (p.idPerfil == 0 || p.nombre.empty() || p.rendimientoKmL <= 0.0) {
            error = "Datos de perfil vehicular invalidos";
        } else if (buscarIndicePerfil(p.idPerfil) != -1) {
            error = "ID de perfil duplicado";
        } else if (buscarIndiceCombustible(p.idCombustible) == -1) {
            error = "Combustible referenciado por el perfil no existe";
        } else {
            perfiles.push_back(p);
            ok = true;
        }
        return ok;
    }

    bool agregarCiudad(const Ciudad& c, string& error) {
        bool ok = false;
        if (c.idCiudad == 0 || c.nombre.empty() || c.departamento.empty()) {
            error = "Datos obligatorios de ciudad incompletos";
        } else if (!esCoordenadaColombia(c.latitud, c.longitud)) {
            error = "Coordenadas fuera del rango geografico de Colombia";
        } else if (buscarIndiceCiudad(c.idCiudad) != -1) {
            error = "ID de ciudad duplicado";
        } else {
            ciudades.push_back(c);
            adyacencia.push_back(new ListaAdyacencia());
            ok = true;
        }
        return ok;
    }

    bool desactivarCiudad(int idCiudad, bool nuevoActivo) {
        bool ok = false;
        int idx = buscarIndiceCiudad(idCiudad);
        if (idx != -1) {
            ciudades[static_cast<size_t>(idx)].activo = nuevoActivo;
            ok = true;
        }
        return ok;
    }

    bool agregarPeaje(const Peaje& p, string& error) {
        bool ok = false;
        if (p.idPeaje == 0 || p.nombre.empty() || p.departamento.empty()) {
            error = "Datos obligatorios de peaje incompletos";
        } else if (p.tieneCoordenadas && !esCoordenadaColombia(p.latitud, p.longitud)) {
            error = "Coordenadas de peaje fuera del rango de Colombia";
        } else if (p.sentidoCobro != "BIDIRECCIONAL" &&
                   p.sentidoCobro != "UNIDIRECCIONAL") {
            error = "sentido_cobro invalido";
        } else if (buscarIndicePeaje(p.idPeaje) != -1) {
            error = "ID de peaje duplicado";
        } else {
            peajes.push_back(p);
            ok = true;
        }
        return ok;
    }

    bool agregarTarifa(const TarifaPeaje& t, string& error) {
        bool ok = false;
        if (t.idTarifa == 0 || t.categoria.empty()) {
            error = "Datos obligatorios de tarifa incompletos";
        } else if (buscarIndicePeaje(t.idPeaje) == -1) {
            error = "Peaje referenciado por tarifa no existe";
        } else if (buscarIndiceTarifa(t.idTarifa) != -1) {
            error = "ID de tarifa duplicado";
        } else {
            TarifaPeaje existente;
            if (buscarTarifaExacta(t.idPeaje, t.categoria, existente)) {
                error = "Ya existe tarifa para (id_peaje, categoria)";
            } else {
                tarifas.push_back(t);
                ok = true;
            }
        }
        return ok;
    }

    bool agregarTramo(const AristaVial& a, string& error) {
        bool ok = false;
        if (a.idTramo == 0 || a.idOrigen == a.idDestino ||
            a.distanciaKm <= 0.0 || a.tiempoEstimadoMin <= 0.0) {
            error = "Datos de tramo invalidos (id, bucle o valores <= 0)";
        } else if (buscarIndiceTramo(a.idTramo) != -1) {
            error = "ID de tramo duplicado";
        } else {
            int idxO = buscarIndiceCiudad(a.idOrigen);
            int idxD = buscarIndiceCiudad(a.idDestino);
            if (idxO == -1 || idxD == -1) {
                error = "Origen o destino del tramo no existe";
            } else {
                bool dupCorredor = false;
                size_t i = 0;
                while (i < tramos.size() && !dupCorredor) {
                    if (tramos[i].idOrigen == a.idOrigen &&
                        tramos[i].idDestino == a.idDestino &&
                        tramos[i].nombreCorredor == a.nombreCorredor) {
                        dupCorredor = true;
                    }
                    i = i + 1;
                }
                if (dupCorredor) {
                    error = "Tramo duplicado para (id_origen, id_destino, nombre_corredor)";
                } else {
                    AristaVial copia = a;
                    adjuntarPeajesOrdenadosATramo(copia);
                    tramos.push_back(copia);
                    if (static_cast<size_t>(idxO) < adyacencia.size() &&
                        adyacencia[static_cast<size_t>(idxO)] != NULL) {
                        adyacencia[static_cast<size_t>(idxO)]->insertar(copia);
                    }
                    ok = true;
                }
            }
        }
        return ok;
    }

    bool desactivarTramo(int idTramo, bool nuevoActivo) {
        bool ok = false;
        int idx = buscarIndiceTramo(idTramo);
        if (idx != -1) {
            tramos[static_cast<size_t>(idx)].activo = nuevoActivo;
            int idxO = buscarIndiceCiudad(tramos[static_cast<size_t>(idx)].idOrigen);
            if (idxO != -1 && adyacencia[static_cast<size_t>(idxO)] != NULL) {
                AristaVial* ptr = adyacencia[static_cast<size_t>(idxO)]->buscarPorId(idTramo);
                if (ptr != NULL) {
                    ptr->activo = nuevoActivo;
                }
            }
            ok = true;
        }
        return ok;
    }

    bool eliminarTramoFisico(int idTramo, string& error) {
        bool ok = false;
        int idx = buscarIndiceTramo(idTramo);
        if (idx == -1) {
            error = "Tramo no encontrado";
        } else {
            bool tienePeajes = false;
            size_t i = 0;
            while (i < asociacionesTramoPeaje.size() && !tienePeajes) {
                if (asociacionesTramoPeaje[i].idTramo == idTramo) {
                    tienePeajes = true;
                }
                i = i + 1;
            }
            if (tienePeajes) {
                error = "ELIMINACION_RESTRINGIDA: el tramo tiene peajes asociados";
            } else {
                int idxO = buscarIndiceCiudad(tramos[static_cast<size_t>(idx)].idOrigen);
                if (idxO != -1 && adyacencia[static_cast<size_t>(idxO)] != NULL) {
                    adyacencia[static_cast<size_t>(idxO)]->eliminarPorId(idTramo);
                }
                tramos.erase(tramos.begin() + idx);
                ok = true;
            }
        }
        return ok;
    }

    bool asociarPeajeATramo(const AsociacionTramoPeaje& asoc, string& error) {
        bool ok = false;
        if (asoc.ordenEnTramo < 1) {
            error = "orden_en_tramo debe ser >= 1";
        } else if (validarUnicidadPeajeEnTramo(asoc.idTramo, asoc.idPeaje, error)) {
            asociacionesTramoPeaje.push_back(asoc);
            int idxT = buscarIndiceTramo(asoc.idTramo);
            if (idxT != -1) {
                adjuntarPeajesOrdenadosATramo(tramos[static_cast<size_t>(idxT)]);
                int idxO = buscarIndiceCiudad(tramos[static_cast<size_t>(idxT)].idOrigen);
                if (idxO != -1 && adyacencia[static_cast<size_t>(idxO)] != NULL) {
                    AristaVial* ptr = adyacencia[static_cast<size_t>(idxO)]->buscarPorId(asoc.idTramo);
                    if (ptr != NULL) {
                        ptr->idsPeajes = tramos[static_cast<size_t>(idxT)].idsPeajes;
                    }
                }
            }
            ok = true;
        }
        return ok;
    }

    void agregarConsultaHistorial(const RegistroConsulta& consulta) {
        historial.push_back(consulta);
    }

    string obtenerNombreCiudadPorId(int idCiudad) const {
        string nombre = "ID " + enteroATexto(idCiudad);
        int idx = buscarIndiceCiudad(idCiudad);
        if (idx != -1) {
            nombre = ciudades[static_cast<size_t>(idx)].nombre;
        }
        return nombre;
    }

    string obtenerNombreCombustiblePorId(int idCombustible) const {
        string nombre = "ID " + enteroATexto(idCombustible);
        int idx = buscarIndiceCombustible(idCombustible);
        if (idx != -1) {
            nombre = combustibles[static_cast<size_t>(idx)].nombre;
        }
        return nombre;
    }

    int obtenerSiguienteIdCiudad() const {
        int maxId = 0;
        size_t i = 0;
        while (i < ciudades.size()) {
            if (ciudades[i].idCiudad > maxId) {
                maxId = ciudades[i].idCiudad;
            }
            i = i + 1;
        }
        return maxId + 1;
    }

    int obtenerSiguienteIdTramo() const {
        int maxId = 0;
        size_t i = 0;
        while (i < tramos.size()) {
            if (tramos[i].idTramo > maxId) {
                maxId = tramos[i].idTramo;
            }
            i = i + 1;
        }
        return maxId + 1;
    }

    int obtenerSiguienteIdPeaje() const {
        int maxId = 0;
        size_t i = 0;
        while (i < peajes.size()) {
            if (peajes[i].idPeaje > maxId) {
                maxId = peajes[i].idPeaje;
            }
            i = i + 1;
        }
        return maxId + 1;
    }

    int obtenerSiguienteIdTarifa() const {
        int maxId = 0;
        size_t i = 0;
        while (i < tarifas.size()) {
            if (tarifas[i].idTarifa > maxId) {
                maxId = tarifas[i].idTarifa;
            }
            i = i + 1;
        }
        return maxId + 1;
    }

    int obtenerSiguienteIdCombustible() const {
        int maxId = 0;
        size_t i = 0;
        while (i < combustibles.size()) {
            if (combustibles[i].idCombustible > maxId) {
                maxId = combustibles[i].idCombustible;
            }
            i = i + 1;
        }
        return maxId + 1;
    }

    int obtenerSiguienteIdPerfil() const {
        int maxId = 0;
        size_t i = 0;
        while (i < perfiles.size()) {
            if (perfiles[i].idPerfil > maxId) {
                maxId = perfiles[i].idPerfil;
            }
            i = i + 1;
        }
        return maxId + 1;
    }

    int obtenerSiguienteIdConsulta() const {
        int maxId = 0;
        size_t i = 0;
        while (i < historial.size()) {
            if (historial[i].idConsulta > maxId) {
                maxId = historial[i].idConsulta;
            }
            i = i + 1;
        }
        return maxId + 1;
    }

    vector<Ciudad> buscarCiudadesPorTexto(const string& consulta, bool soloActivas) const {
        vector<Ciudad> coincidencias;
        string limpia = recortarEspacios(consulta);
        int idNum = 0;
        bool esNumero = textoAEntero(limpia, idNum);
        string norm = normalizarTextoComparacion(limpia);

        size_t i = 0;
        while (i < ciudades.size()) {
            const Ciudad& c = ciudades[i];
            if (!soloActivas || c.activo) {
                if (limpia.empty()) {
                    coincidencias.push_back(c);
                } else if (esNumero && c.idCiudad == idNum) {
                    coincidencias.push_back(c);
                } else {
                    string nomNorm = normalizarTextoComparacion(c.nombre);
                    string depNorm = normalizarTextoComparacion(c.departamento);
                    if (nomNorm.find(norm) != string::npos ||
                        depNorm.find(norm) != string::npos) {
                        coincidencias.push_back(c);
                    }
                }
            }
            i = i + 1;
        }
        return coincidencias;
    }

    bool actualizarCiudad(const Ciudad& c, string& error) {
        bool ok = false;
        int idx = buscarIndiceCiudad(c.idCiudad);
        if (idx == -1) {
            error = "No se encontro: Ciudad inexistente";
        } else if (c.nombre.empty() || c.departamento.empty()) {
            error = "Datos obligatorios de ciudad incompletos";
        } else if (!esCoordenadaColombia(c.latitud, c.longitud)) {
            error = "Coordenadas fuera del rango geografico de Colombia";
        } else {
            ciudades[static_cast<size_t>(idx)] = c;
            ok = true;
        }
        return ok;
    }

    bool eliminarCiudadFisica(int idCiudad, string& error) {
        bool ok = false;
        int idx = buscarIndiceCiudad(idCiudad);
        if (idx == -1) {
            error = "No se encontro: Ciudad inexistente";
        } else {
            bool referenciada = false;
            size_t i = 0;
            while (i < tramos.size() && !referenciada) {
                if (tramos[i].idOrigen == idCiudad || tramos[i].idDestino == idCiudad) {
                    referenciada = true;
                }
                i = i + 1;
            }
            size_t h = 0;
            while (h < historial.size() && !referenciada) {
                if (historial[h].idOrigen == idCiudad || historial[h].idDestino == idCiudad) {
                    referenciada = true;
                }
                h = h + 1;
            }
            if (referenciada) {
                error = "ELIMINACION_RESTRINGIDA: La ciudad tiene tramos o consultas asociadas";
            } else {
                size_t u = static_cast<size_t>(idx);
                if (u < adyacencia.size() && adyacencia[u] != NULL) {
                    delete adyacencia[u];
                    adyacencia[u] = NULL;
                }
                if (u < adyacencia.size()) {
                    adyacencia.erase(adyacencia.begin() + idx);
                }
                ciudades.erase(ciudades.begin() + idx);
                ok = true;
            }
        }
        return ok;
    }

    bool actualizarTramo(const AristaVial& a, string& error) {
        bool ok = false;
        int idx = buscarIndiceTramo(a.idTramo);
        if (idx == -1) {
            error = "No se encontro: Tramo inexistente";
        } else if (a.idOrigen == a.idDestino || a.nombreCorredor.empty() ||
                   a.distanciaKm <= 0.0 || a.tiempoEstimadoMin <= 0.0) {
            error = "Datos de tramo invalidos";
        } else if (buscarIndiceCiudad(a.idOrigen) == -1 ||
                   buscarIndiceCiudad(a.idDestino) == -1) {
            error = "Origen o destino del tramo no existe";
        } else {
            bool dup = false;
            size_t i = 0;
            while (i < tramos.size() && !dup) {
                if (tramos[i].idTramo != a.idTramo &&
                    tramos[i].idOrigen == a.idOrigen &&
                    tramos[i].idDestino == a.idDestino &&
                    tramos[i].nombreCorredor == a.nombreCorredor) {
                    dup = true;
                }
                i = i + 1;
            }
            if (dup) {
                error = "Ya existe otro tramo con la misma terna (origen, destino, corredor)";
            } else {
                tramos[static_cast<size_t>(idx)] = a;
                reconstruirListasAdyacencia();
                ok = true;
            }
        }
        return ok;
    }

    bool actualizarPeaje(const Peaje& p, string& error) {
        bool ok = false;
        int idx = buscarIndicePeaje(p.idPeaje);
        if (idx == -1) {
            error = "No se encontro: Peaje inexistente";
        } else if (p.nombre.empty() || p.departamento.empty()) {
            error = "Datos obligatorios de peaje incompletos";
        } else if (p.tieneCoordenadas && !esCoordenadaColombia(p.latitud, p.longitud)) {
            error = "Coordenadas de peaje fuera del rango de Colombia";
        } else if (p.sentidoCobro != "BIDIRECCIONAL" &&
                   p.sentidoCobro != "UNIDIRECCIONAL") {
            error = "sentido_cobro invalido";
        } else {
            int conteoAsoc = 0;
            size_t i = 0;
            while (i < asociacionesTramoPeaje.size()) {
                if (asociacionesTramoPeaje[i].idPeaje == p.idPeaje) {
                    conteoAsoc = conteoAsoc + 1;
                }
                i = i + 1;
            }
            if (p.sentidoCobro == "UNIDIRECCIONAL" && conteoAsoc > 1) {
                error = "El peaje tiene ambos sentidos asociados y no puede pasar a UNIDIRECCIONAL";
            } else {
                peajes[static_cast<size_t>(idx)] = p;
                ok = true;
            }
        }
        return ok;
    }

    bool desactivarPeaje(int idPeaje, bool nuevoActivo) {
        bool ok = false;
        int idx = buscarIndicePeaje(idPeaje);
        if (idx != -1) {
            peajes[static_cast<size_t>(idx)].activo = nuevoActivo;
            ok = true;
        }
        return ok;
    }

    bool eliminarPeajeFisico(int idPeaje, string& error) {
        bool ok = false;
        int idx = buscarIndicePeaje(idPeaje);
        if (idx == -1) {
            error = "No se encontro: Peaje inexistente";
        } else {
            bool referenciado = false;
            size_t i = 0;
            while (i < tarifas.size() && !referenciado) {
                if (tarifas[i].idPeaje == idPeaje) {
                    referenciado = true;
                }
                i = i + 1;
            }
            size_t j = 0;
            while (j < asociacionesTramoPeaje.size() && !referenciado) {
                if (asociacionesTramoPeaje[j].idPeaje == idPeaje) {
                    referenciado = true;
                }
                j = j + 1;
            }
            if (referenciado) {
                error = "ELIMINACION_RESTRINGIDA: El peaje tiene tarifas o tramos asociados";
            } else {
                peajes.erase(peajes.begin() + idx);
                ok = true;
            }
        }
        return ok;
    }

    bool actualizarTarifa(const TarifaPeaje& t, string& error) {
        bool ok = false;
        int idx = buscarIndiceTarifa(t.idTarifa);
        if (idx == -1) {
            error = "No se encontro: Tarifa inexistente";
        } else if (t.categoria.empty() || buscarIndicePeaje(t.idPeaje) == -1) {
            error = "Peaje o categoria de tarifa invalidos";
        } else if (t.valorCop < 0.0 && fabs(t.valorCop + 1.0) > 0.001) {
            error = "El valor COP debe ser >= 0 o -1 (pendiente de validacion)";
        } else {
            bool colision = false;
            size_t i = 0;
            while (i < tarifas.size() && !colision) {
                if (tarifas[i].idTarifa != t.idTarifa &&
                    tarifas[i].idPeaje == t.idPeaje &&
                    tarifas[i].categoria == t.categoria) {
                    colision = true;
                }
                i = i + 1;
            }
            if (colision) {
                error = "Ya existe tarifa para (id_peaje, categoria)";
            } else {
                tarifas[static_cast<size_t>(idx)] = t;
                ok = true;
            }
        }
        return ok;
    }

    bool eliminarTarifaFisica(int idTarifa, string& error) {
        bool ok = false;
        int idx = buscarIndiceTarifa(idTarifa);
        if (idx == -1) {
            error = "No se encontro: Tarifa inexistente";
        } else {
            tarifas.erase(tarifas.begin() + idx);
            ok = true;
        }
        return ok;
    }

    bool desasociarPeajeDeTramo(int idTramo, int idPeaje, string& error) {
        bool ok = false;
        int idx = -1;
        size_t i = 0;
        while (i < asociacionesTramoPeaje.size() && idx == -1) {
            if (asociacionesTramoPeaje[i].idTramo == idTramo &&
                asociacionesTramoPeaje[i].idPeaje == idPeaje) {
                idx = static_cast<int>(i);
            }
            i = i + 1;
        }
        if (idx == -1) {
            error = "No se encontro: Asociacion tramo-peaje inexistente";
        } else {
            asociacionesTramoPeaje.erase(asociacionesTramoPeaje.begin() + idx);
            reconstruirListasAdyacencia();
            ok = true;
        }
        return ok;
    }

    bool actualizarCombustible(const PrecioCombustible& c, string& error) {
        bool ok = false;
        int idx = buscarIndiceCombustible(c.idCombustible);
        if (idx == -1) {
            error = "No se encontro: Combustible inexistente";
        } else if (c.nombre.empty() || c.precioCopLitro <= 0.0) {
            error = "Datos de combustible invalidos";
        } else {
            bool dupNombre = false;
            size_t i = 0;
            while (i < combustibles.size() && !dupNombre) {
                if (combustibles[i].idCombustible != c.idCombustible &&
                    normalizarTextoComparacion(combustibles[i].nombre) ==
                        normalizarTextoComparacion(c.nombre)) {
                    dupNombre = true;
                }
                i = i + 1;
            }
            if (dupNombre) {
                error = "Ya existe otro combustible con el mismo nombre";
            } else {
                combustibles[static_cast<size_t>(idx)] = c;
                ok = true;
            }
        }
        return ok;
    }

    bool eliminarCombustibleFisico(int idCombustible, string& error) {
        bool ok = false;
        int idx = buscarIndiceCombustible(idCombustible);
        if (idx == -1) {
            error = "No se encontro: Combustible inexistente";
        } else {
            bool referenciado = false;
            size_t i = 0;
            while (i < perfiles.size() && !referenciado) {
                if (perfiles[i].idCombustible == idCombustible) {
                    referenciado = true;
                }
                i = i + 1;
            }
            if (referenciado) {
                error = "ELIMINACION_RESTRINGIDA: El combustible tiene perfiles vehiculares asociados";
            } else {
                combustibles.erase(combustibles.begin() + idx);
                ok = true;
            }
        }
        return ok;
    }

    bool actualizarPerfil(const PerfilVehicular& p, string& error) {
        bool ok = false;
        int idx = buscarIndicePerfil(p.idPerfil);
        if (idx == -1) {
            error = "No se encontro: Perfil vehicular inexistente";
        } else if (p.nombre.empty() || p.rendimientoKmL <= 0.0) {
            error = "Datos de perfil vehicular invalidos";
        } else if (buscarIndiceCombustible(p.idCombustible) == -1) {
            error = "Combustible referenciado por el perfil no existe";
        } else {
            bool dupNombre = false;
            size_t i = 0;
            while (i < perfiles.size() && !dupNombre) {
                if (perfiles[i].idPerfil != p.idPerfil &&
                    normalizarTextoComparacion(perfiles[i].nombre) ==
                        normalizarTextoComparacion(p.nombre)) {
                    dupNombre = true;
                }
                i = i + 1;
            }
            if (dupNombre) {
                error = "Ya existe otro perfil vehicular con el mismo nombre";
            } else {
                perfiles[static_cast<size_t>(idx)] = p;
                ok = true;
            }
        }
        return ok;
    }

    bool desactivarPerfil(int idPerfil, bool nuevoActivo) {
        bool ok = false;
        int idx = buscarIndicePerfil(idPerfil);
        if (idx != -1) {
            perfiles[static_cast<size_t>(idx)].activo = nuevoActivo;
            ok = true;
        }
        return ok;
    }

    bool eliminarPerfilFisico(int idPerfil, string& error) {
        bool ok = false;
        int idx = buscarIndicePerfil(idPerfil);
        if (idx == -1) {
            error = "No se encontro: Perfil vehicular inexistente";
        } else {
            bool referenciado = false;
            size_t i = 0;
            while (i < historial.size() && !referenciado) {
                if (historial[i].idPerfil == idPerfil) {
                    referenciado = true;
                }
                i = i + 1;
            }
            if (referenciado) {
                error = "ELIMINACION_RESTRINGIDA: El perfil tiene consultas registradas en historial";
            } else {
                perfiles.erase(perfiles.begin() + idx);
                ok = true;
            }
        }
        return ok;
    }
};

// ============================================================================
// SECCION 5: ALGORITMOS DE CALCULO, OPTIMIZACION (DIJKSTRA) Y CONECTIVIDAD
// ============================================================================

ResolucionTarifaPeaje resolverTarifaPeajeEnGrafo(const GrafoVial& grafo,
                                                 int idPeaje,
                                                 const string& claseFisica) {
    ResolucionTarifaPeaje res;
    int idxPeaje = grafo.buscarIndicePeaje(idPeaje);
    if (idxPeaje == -1) {
        res.motivoPendiente = "Peaje ID " + enteroATexto(idPeaje) + " inexistente";
    } else {
        const Peaje& pj = grafo.obtenerPeajes()[static_cast<size_t>(idxPeaje)];
        vector<string> cats = grafo.obtenerCategoriasDePeaje(idPeaje);
        res.esquema = detectarEsquemaDesdeCategorias(cats);
        if (res.esquema == ESQUEMA_NO_RECONOCIDO) {
            res.estadoEvidencia = EVIDENCIA_NO_VERIFICADA;
            res.motivoPendiente = "Estacion " + pj.nombre + " (ID " +
                                  enteroATexto(idPeaje) +
                                  "): esquema tarifario incompleto o no reconocido";
        } else {
            res.categoriaResuelta = traducirClaseFisicaACategoria(res.esquema, claseFisica);
            res.estadoEvidencia = obtenerEstadoEvidenciaConcesion(
                pj.concesion, res.esquema, claseFisica
            );
            if (res.estadoEvidencia == EVIDENCIA_NO_VERIFICADA) {
                res.motivoPendiente = "Estacion " + pj.nombre + " (ID " +
                                      enteroATexto(idPeaje) + ", " + pj.concesion +
                                      "): correspondencia NO_VERIFICADA para " +
                                      claseFisica + " -> Cat. " + res.categoriaResuelta;
            } else {
                TarifaPeaje tarifa;
                bool hallada = grafo.buscarTarifaExacta(
                    idPeaje, res.categoriaResuelta, tarifa
                );
                if (!hallada || tarifa.valorCop < 0.0) {
                    res.motivoPendiente = "Estacion " + pj.nombre + " (ID " +
                                          enteroATexto(idPeaje) +
                                          "): tarifa pendiente o ausente para Cat. " +
                                          res.categoriaResuelta;
                } else {
                    res.tarifaDisponible = true;
                    res.valorCop = tarifa.valorCop;
                }
            }
        }
    }
    return res;
}

double calcularCostoCombustibleTramo(double distanciaKm,
                                     const PerfilVehicular& perfil,
                                     const PrecioCombustible& combustible) {
    double costo = 0.0;
    if (distanciaKm > 0.0 && perfil.rendimientoKmL > 0.0 &&
        combustible.precioCopLitro > 0.0) {
        double litros = distanciaKm / perfil.rendimientoKmL;
        costo = litros * combustible.precioCopLitro;
    }
    return costo;
}

double obtenerPesoArista(const GrafoVial& grafo,
                         const AristaVial& arista,
                         int criterio,
                         const PerfilVehicular& perfil,
                         const PrecioCombustible& combustible,
                         const string& claseFisica,
                         bool modoEstricto,
                         bool& aristaHabilitadaOut) {
    double peso = -1.0;
    aristaHabilitadaOut = false;
    if (criterio == CRITERIO_DISTANCIA) {
        if (arista.distanciaKm >= 0.0) {
            peso = arista.distanciaKm;
            aristaHabilitadaOut = true;
        }
    } else if (criterio == CRITERIO_TIEMPO) {
        if (arista.tiempoEstimadoMin >= 0.0) {
            peso = arista.tiempoEstimadoMin;
            aristaHabilitadaOut = true;
        }
    } else if (criterio == CRITERIO_COSTO) {
        double costoComb = calcularCostoCombustibleTramo(
            arista.distanciaKm, perfil, combustible
        );
        double sumaPeajes = 0.0;
        bool bloqueoEstricto = false;
        size_t i = 0;
        while (i < arista.idsPeajes.size() && !bloqueoEstricto) {
            int idPj = arista.idsPeajes[i];
            int idxPj = grafo.buscarIndicePeaje(idPj);
            if (idxPj != -1 &&
                grafo.obtenerPeajes()[static_cast<size_t>(idxPj)].activo) {
                ResolucionTarifaPeaje res = resolverTarifaPeajeEnGrafo(
                    grafo, idPj, claseFisica
                );
                if (res.tarifaDisponible &&
                    res.estadoEvidencia != EVIDENCIA_NO_VERIFICADA) {
                    sumaPeajes = sumaPeajes + res.valorCop;
                } else {
                    if (modoEstricto) {
                        bloqueoEstricto = true;
                    }
                    // En modo exploratorio no se sustituye por categoria inferior;
                    // se marca COSTO_INCOMPLETO al reconstruir el desglose.
                }
            }
            i = i + 1;
        }
        if (!bloqueoEstricto) {
            peso = costoComb + sumaPeajes;
            aristaHabilitadaOut = (peso >= 0.0);
        }
    }
    return peso;
}

ResultadoRuta ejecutarDijkstra(const GrafoVial& grafo,
                               int idOrigen,
                               int idDestino,
                               int criterio,
                               int idPerfil,
                               const string& claseFisicaEntrada,
                               bool modoEstricto) {
    ResultadoRuta resultado;
    resultado.criterio = criterio;
    resultado.idOrigen = idOrigen;
    resultado.idDestino = idDestino;
    resultado.idPerfil = idPerfil;

    int idxOrigen = grafo.buscarIndiceCiudad(idOrigen);
    int idxDestino = grafo.buscarIndiceCiudad(idDestino);
    int idxPerfil = grafo.buscarIndicePerfil(idPerfil);
    int idxComb = -1;
    string claseFisica = claseFisicaEntrada;

    bool parametrosValidos = true;
    if (idxOrigen == -1 || idxDestino == -1) {
        parametrosValidos = false;
        resultado.mensaje = "Origen o destino inexistente en el grafo";
    } else if (!grafo.obtenerCiudades()[static_cast<size_t>(idxOrigen)].activo ||
               !grafo.obtenerCiudades()[static_cast<size_t>(idxDestino)].activo) {
        parametrosValidos = false;
        resultado.mensaje = "Origen o destino desactivado";
    } else if (idxPerfil == -1 ||
               !grafo.obtenerPerfiles()[static_cast<size_t>(idxPerfil)].activo) {
        parametrosValidos = false;
        resultado.mensaje = "Perfil vehicular inexistente o inactivo";
    } else {
        const PerfilVehicular& pf = grafo.obtenerPerfiles()[static_cast<size_t>(idxPerfil)];
        idxComb = grafo.buscarIndiceCombustible(pf.idCombustible);
        if (idxComb == -1) {
            parametrosValidos = false;
            resultado.mensaje = "Combustible del perfil vehicular no encontrado";
        } else {
            if (claseFisica.empty()) {
                if (requiereSeleccionObligatoria(pf)) {
                    parametrosValidos = false;
                    resultado.mensaje = "El perfil de carga requiere seleccionar obligatoriamente la clase fisica (CAMION_2E_PEQUENO, CAMION_2E_GRANDE, CARGA_3_4E, CARGA_5E o CARGA_6E)";
                } else {
                    claseFisica = pf.categoriaPeajeSugerida;
                }
            } else if (!esClaseFisicaValida(claseFisica)) {
                parametrosValidos = false;
                resultado.mensaje = "Clase fisica de peaje no reconocida: " + claseFisica;
            } else if (requiereSeleccionObligatoria(pf) && !esClaseFisicaCarga(claseFisica)) {
                parametrosValidos = false;
                resultado.mensaje = "El perfil de carga debe utilizar una clase fisica de carga valida";
            }
        }
    }

    resultado.claseFisica = claseFisica;

    if (parametrosValidos) {
        const PerfilVehicular& perfil = grafo.obtenerPerfiles()[static_cast<size_t>(idxPerfil)];
        const PrecioCombustible& comb = grafo.obtenerCombustibles()[static_cast<size_t>(idxComb)];
        size_t n = grafo.cantidadCiudades();
        double inf = numeric_limits<double>::max();

        vector<double> dist(n, inf);
        vector<bool> visitado(n, false);
        vector<int> prevVertice(n, -1);
        vector<const AristaVial*> prevArista(n, NULL);

        dist[static_cast<size_t>(idxOrigen)] = 0.0;
        ColaPrioridadMin cola;
        cola.insertar(idxOrigen, idOrigen, 0.0);

        bool continuarBusqueda = true;
        while (!cola.estaVacia() && continuarBusqueda) {
            NodoHeap actual = cola.extraerMinimo();
            int u = actual.indiceVertice;
            if (u == idxDestino) {
                continuarBusqueda = false;
            } else if (!visitado[static_cast<size_t>(u)]) {
                visitado[static_cast<size_t>(u)] = true;
                const ListaAdyacencia* lista = grafo.obtenerListaAdyacencia(u);
                if (lista != NULL) {
                    NodoArista* nodo = lista->obtenerCabeza();
                    while (nodo != NULL) {
                        const AristaVial& ar = nodo->arista;
                        int v = grafo.buscarIndiceCiudad(ar.idDestino);
                        if (ar.activo && v != -1 &&
                            grafo.obtenerCiudades()[static_cast<size_t>(v)].activo &&
                            !visitado[static_cast<size_t>(v)]) {
                            bool habilitada = false;
                            double peso = obtenerPesoArista(
                                grafo, ar, criterio, perfil, comb,
                                claseFisica, modoEstricto, habilitada
                            );
                            if (habilitada && peso >= 0.0) {
                                double candidato = dist[static_cast<size_t>(u)] + peso;
                                double actualV = dist[static_cast<size_t>(v)];
                                bool mejora = (candidato < actualV - 1e-9);
                                bool empateMejorId = (fabs(candidato - actualV) <= 1e-9) &&
                                    (prevVertice[static_cast<size_t>(v)] != -1) &&
                                    (grafo.obtenerCiudades()[static_cast<size_t>(u)].idCiudad <
                                     grafo.obtenerCiudades()[static_cast<size_t>(prevVertice[static_cast<size_t>(v)])].idCiudad);
                                if (mejora || empateMejorId) {
                                    dist[static_cast<size_t>(v)] = candidato;
                                    prevVertice[static_cast<size_t>(v)] = u;
                                    prevArista[static_cast<size_t>(v)] = &ar;
                                    cola.insertar(
                                        v,
                                        grafo.obtenerCiudades()[static_cast<size_t>(v)].idCiudad,
                                        candidato
                                    );
                                }
                            }
                        }
                        nodo = nodo->siguiente;
                    }
                }
            }
        }

        if (dist[static_cast<size_t>(idxDestino)] < inf) {
            vector<int> revVertices;
            vector<AristaVial> revTramos;
            int cursor = idxDestino;
            while (cursor != -1) {
                revVertices.push_back(grafo.obtenerCiudades()[static_cast<size_t>(cursor)].idCiudad);
                if (prevArista[static_cast<size_t>(cursor)] != NULL) {
                    revTramos.push_back(*(prevArista[static_cast<size_t>(cursor)]));
                }
                cursor = prevVertice[static_cast<size_t>(cursor)];
            }
            size_t iv = revVertices.size();
            while (iv > 0) {
                iv = iv - 1;
                resultado.secuenciaVertices.push_back(revVertices[iv]);
            }
            size_t it = revTramos.size();
            while (it > 0) {
                it = it - 1;
                const AristaVial& tr = revTramos[it];
                resultado.secuenciaTramos.push_back(tr);
                resultado.distanciaTotalKm = resultado.distanciaTotalKm + tr.distanciaKm;
                resultado.tiempoTotalMin = resultado.tiempoTotalMin + tr.tiempoEstimadoMin;

                size_t ip = 0;
                while (ip < tr.idsPeajes.size()) {
                    int idPj = tr.idsPeajes[ip];
                    int idxPj = grafo.buscarIndicePeaje(idPj);
                    if (idxPj != -1 &&
                        grafo.obtenerPeajes()[static_cast<size_t>(idxPj)].activo) {
                        const Peaje& pj = grafo.obtenerPeajes()[static_cast<size_t>(idxPj)];
                        ResolucionTarifaPeaje resTar = resolverTarifaPeajeEnGrafo(
                            grafo, idPj, claseFisica
                        );
                        DetallePeajeRuta det;
                        det.idPeaje = pj.idPeaje;
                        det.nombrePeaje = pj.nombre;
                        det.concesion = pj.concesion;
                        det.sentidoCobro = pj.sentidoCobro;
                        det.categoriaResuelta = resTar.categoriaResuelta;
                        det.estadoEvidencia = resTar.estadoEvidencia;
                        det.tarifaDisponible = resTar.tarifaDisponible;
                        det.valorCop = resTar.valorCop;
                        det.motivoPendiente = resTar.motivoPendiente;
                        resultado.detallePeajes.push_back(det);

                        if (resTar.tarifaDisponible &&
                            resTar.estadoEvidencia != EVIDENCIA_NO_VERIFICADA) {
                            resultado.costoPeajesCop = resultado.costoPeajesCop + resTar.valorCop;
                        } else {
                            resultado.costoIncompleto = true;
                            resultado.pendientesCosto.push_back(resTar.motivoPendiente);
                        }
                    }
                    ip = ip + 1;
                }
            }
            if (perfil.rendimientoKmL > 0.0) {
                resultado.combustibleLitros = resultado.distanciaTotalKm / perfil.rendimientoKmL;
                resultado.costoCombustibleCop = resultado.combustibleLitros * comb.precioCopLitro;
            }
            resultado.costoTotalCop = resultado.costoCombustibleCop + resultado.costoPeajesCop;
            resultado.valido = true;
            if (resultado.costoIncompleto) {
                resultado.mensaje = "COSTO_INCOMPLETO (no certificada como optima por tarifas o correspondencias pendientes)";
            } else {
                resultado.mensaje = "Ruta optima calculada correctamente";
            }
        } else {
            resultado.valido = false;
            const Ciudad& cd = grafo.obtenerCiudades()[static_cast<size_t>(idxDestino)];
            const Ciudad& co = grafo.obtenerCiudades()[static_cast<size_t>(idxOrigen)];
            if (co.estadoConectividad == "SIN_CONEXION_TERRESTRE" ||
                cd.estadoConectividad == "SIN_CONEXION_TERRESTRE") {
                resultado.mensaje = "No existe ruta terrestre disponible: una de las capitales no posee conexion terrestre continua";
            } else if (criterio == CRITERIO_COSTO && modoEstricto) {
                resultado.mensaje = "No existe ruta certificada en modo estricto (posible desconexion o peaje con correspondencia NO_VERIFICADA/tarifa pendiente)";
            } else {
                resultado.mensaje = "No existe ruta terrestre disponible entre los vertices seleccionados";
            }
        }
    }

    return resultado;
}

// Verificacion de conectividad (BFS desde un origen y conteo de componentes conexos)
ResultadoBFS ejecutarBFSConectividad(const GrafoVial& grafo, int idOrigen) {
    ResultadoBFS res;
    size_t n = grafo.cantidadCiudades();
    const vector<Ciudad>& ciudades = grafo.obtenerCiudades();

    size_t i = 0;
    while (i < n) {
        if (ciudades[i].activo) {
            res.cantidadActivos = res.cantidadActivos + 1;
        }
        i = i + 1;
    }

    int idxOrigen = grafo.buscarIndiceCiudad(idOrigen);
    if (idxOrigen != -1 && ciudades[static_cast<size_t>(idxOrigen)].activo) {
        vector<bool> vis(n, false);
        vector<int> cola;
        cola.push_back(idxOrigen);
        vis[static_cast<size_t>(idxOrigen)] = true;
        size_t frente = 0;
        while (frente < cola.size()) {
            int u = cola[frente];
            frente = frente + 1;
            const ListaAdyacencia* lista = grafo.obtenerListaAdyacencia(u);
            if (lista != NULL) {
                NodoArista* nodo = lista->obtenerCabeza();
                while (nodo != NULL) {
                    if (nodo->arista.activo) {
                        int v = grafo.buscarIndiceCiudad(nodo->arista.idDestino);
                        if (v != -1 && ciudades[static_cast<size_t>(v)].activo &&
                            !vis[static_cast<size_t>(v)]) {
                            vis[static_cast<size_t>(v)] = true;
                            cola.push_back(v);
                        }
                    }
                    nodo = nodo->siguiente;
                }
            }
        }
        res.cantidadAlcanzables = static_cast<int>(cola.size());
        size_t k = 0;
        while (k < n) {
            if (ciudades[k].activo && !vis[k]) {
                res.idsInalcanzables.push_back(ciudades[k].idCiudad);
            }
            k = k + 1;
        }
    }

    // Conteo de componentes debilmente conexos sobre la red activa
    vector<vector<int> > noDirigido(n);
    size_t uIdx = 0;
    while (uIdx < n) {
        if (ciudades[uIdx].activo) {
            const ListaAdyacencia* lista = grafo.obtenerListaAdyacencia(static_cast<int>(uIdx));
            if (lista != NULL) {
                NodoArista* nodo = lista->obtenerCabeza();
                while (nodo != NULL) {
                    if (nodo->arista.activo) {
                        int vIdx = grafo.buscarIndiceCiudad(nodo->arista.idDestino);
                        if (vIdx != -1 && ciudades[static_cast<size_t>(vIdx)].activo) {
                            noDirigido[uIdx].push_back(vIdx);
                            noDirigido[static_cast<size_t>(vIdx)].push_back(static_cast<int>(uIdx));
                        }
                    }
                    nodo = nodo->siguiente;
                }
            }
        }
        uIdx = uIdx + 1;
    }

    vector<bool> visComp(n, false);
    size_t s = 0;
    while (s < n) {
        if (ciudades[s].activo && !visComp[s]) {
            res.componentesConexos = res.componentesConexos + 1;
            vector<int> q;
            q.push_back(static_cast<int>(s));
            visComp[s] = true;
            size_t head = 0;
            while (head < q.size()) {
                int curr = q[head];
                head = head + 1;
                const vector<int>& vecinos = noDirigido[static_cast<size_t>(curr)];
                size_t vi = 0;
                while (vi < vecinos.size()) {
                    int nxt = vecinos[vi];
                    if (!visComp[static_cast<size_t>(nxt)]) {
                        visComp[static_cast<size_t>(nxt)] = true;
                        q.push_back(nxt);
                    }
                    vi = vi + 1;
                }
            }
        }
        s = s + 1;
    }

    return res;
}

struct ResumenViajeIdaVuelta {
    ResultadoRuta ida;
    ResultadoRuta vuelta;
    bool ambosValidos;
    bool costoIncompletoTotal;
    int cantidadTramosTotal;
    double distanciaTotalKm;
    double tiempoTotalMin;
    double combustibleTotalLitros;
    double costoCombustibleTotalCop;
    int cantidadPeajesTotal;
    double costoPeajesTotalCop;
    double costoTotalGeneralCop;

    ResumenViajeIdaVuelta()
        : ambosValidos(false), costoIncompletoTotal(false),
          cantidadTramosTotal(0), distanciaTotalKm(0.0), tiempoTotalMin(0.0),
          combustibleTotalLitros(0.0), costoCombustibleTotalCop(0.0),
          cantidadPeajesTotal(0), costoPeajesTotalCop(0.0),
          costoTotalGeneralCop(0.0) {}
};

ResumenViajeIdaVuelta calcularResumenIdaVuelta(const ResultadoRuta& ida,
                                               const ResultadoRuta& vuelta) {
    ResumenViajeIdaVuelta rv;
    rv.ida = ida;
    rv.vuelta = vuelta;
    rv.ambosValidos = (ida.valido && vuelta.valido);
    if (rv.ambosValidos) {
        rv.costoIncompletoTotal = (ida.costoIncompleto || vuelta.costoIncompleto);
        rv.cantidadTramosTotal = static_cast<int>(
            ida.secuenciaTramos.size() + vuelta.secuenciaTramos.size()
        );
        rv.distanciaTotalKm = ida.distanciaTotalKm + vuelta.distanciaTotalKm;
        rv.tiempoTotalMin = ida.tiempoTotalMin + vuelta.tiempoTotalMin;
        rv.combustibleTotalLitros = ida.combustibleLitros + vuelta.combustibleLitros;
        rv.costoCombustibleTotalCop = ida.costoCombustibleCop + vuelta.costoCombustibleCop;
        rv.cantidadPeajesTotal = static_cast<int>(
            ida.detallePeajes.size() + vuelta.detallePeajes.size()
        );
        rv.costoPeajesTotalCop = ida.costoPeajesCop + vuelta.costoPeajesCop;
        rv.costoTotalGeneralCop = ida.costoTotalCop + vuelta.costoTotalCop;
    }
    return rv;
}

// ============================================================================
// SECCION 6: CLIENTE HTTP WINHTTP, SERIALIZACION JSON, CONCURRENCIA Y SESION
// ============================================================================

struct EstadoSaludBackend {
    bool alcanzable;
    int codigoHttp;
    string estado;
    string stateCpp;
    string statePy;

    EstadoSaludBackend() : alcanzable(false), codigoHttp(0) {}
};

struct EstadoSolicitudApi {
    bool consultaOk;
    int codigoHttp;
    string idSolicitud;
    string operacion;
    string entidad;
    string estado;
    string resultado;
    int revisionDatos;
    JsonValor detalle;
    string mensajeError;

    EstadoSolicitudApi() : consultaOk(false), codigoHttp(0), revisionDatos(-1) {}
};

struct ResultadoOperacionCrud {
    bool exito;
    string codigoResultado;
    string mensaje;
    int revisionDatos;

    ResultadoOperacionCrud() : exito(false), revisionDatos(-1) {}
};

struct ResumenLoteGuardado {
    bool exito;
    string resultado;
    int revisionDatos;
    int insertados;
    int actualizados;
    int identicos;
    vector<string> conflictos;
    vector<string> errores;
    string mensaje;

    ResumenLoteGuardado()
        : exito(false), revisionDatos(-1), insertados(0),
          actualizados(0), identicos(0) {}
};

// Serializadores JSON por entidad (formato contrato_api_pera.md)
string serializarCombustibleJson(const PrecioCombustible& c) {
    ostringstream oss;
    oss << "{\"id_combustible\":" << c.idCombustible
        << ",\"nombre\":\"" << escaparJson(c.nombre) << "\""
        << ",\"precio_cop_litro\":" << dobleATexto(c.precioCopLitro, 2)
        << ",\"unidad_origen\":\"" << escaparJson(c.unidadOrigen) << "\""
        << ",\"fecha_actualizacion\":\"" << escaparJson(c.fechaActualizacion) << "\""
        << ",\"fuente\":\"" << escaparJson(c.fuente) << "\""
        << ",\"estado_dato\":\"" << escaparJson(c.estadoDato) << "\"}";
    return oss.str();
}

string serializarPerfilJson(const PerfilVehicular& p) {
    int act = 0;
    if (p.activo) {
        act = 1;
    }
    ostringstream oss;
    oss << "{\"id_perfil\":" << p.idPerfil
        << ",\"nombre\":\"" << escaparJson(p.nombre) << "\""
        << ",\"id_combustible\":" << p.idCombustible
        << ",\"rendimiento_km_l\":" << dobleATexto(p.rendimientoKmL, 2)
        << ",\"categoria_peaje_sugerida\":\"" << escaparJson(p.categoriaPeajeSugerida) << "\""
        << ",\"fuente_rendimiento\":\"" << escaparJson(p.fuenteRendimiento) << "\""
        << ",\"activo\":" << act << "}";
    return oss.str();
}

string serializarCiudadJson(const Ciudad& c) {
    int act = 0;
    if (c.activo) {
        act = 1;
    }
    ostringstream oss;
    oss << "{\"id_ciudad\":" << c.idCiudad
        << ",\"nombre\":\"" << escaparJson(c.nombre) << "\""
        << ",\"departamento\":\"" << escaparJson(c.departamento) << "\""
        << ",\"tipo_vertice\":\"" << escaparJson(c.tipoVertice) << "\""
        << ",\"latitud\":" << dobleATexto(c.latitud, 6)
        << ",\"longitud\":" << dobleATexto(c.longitud, 6)
        << ",\"estado_conectividad\":\"" << escaparJson(c.estadoConectividad) << "\""
        << ",\"fuente_coordenadas\":\"" << escaparJson(c.fuenteCoordenadas) << "\""
        << ",\"activo\":" << act << "}";
    return oss.str();
}

string serializarTramoJson(const AristaVial& t) {
    int act = 0;
    if (t.activo) {
        act = 1;
    }
    ostringstream oss;
    oss << "{\"id_tramo\":" << t.idTramo
        << ",\"id_origen\":" << t.idOrigen
        << ",\"id_destino\":" << t.idDestino
        << ",\"nombre_corredor\":\"" << escaparJson(t.nombreCorredor) << "\""
        << ",\"tipo_via\":\"" << escaparJson(t.tipoVia) << "\""
        << ",\"distancia_km\":" << dobleATexto(t.distanciaKm, 2)
        << ",\"tiempo_estimado_min\":" << dobleATexto(t.tiempoEstimadoMin, 1)
        << ",\"fuente_datos\":\"" << escaparJson(t.fuenteDatos) << "\""
        << ",\"estado_dato\":\"" << escaparJson(t.estadoDato) << "\""
        << ",\"activo\":" << act << "}";
    return oss.str();
}

string serializarPeajeJson(const Peaje& p) {
    int act = 0;
    if (p.activo) {
        act = 1;
    }
    ostringstream oss;
    oss << "{\"id_peaje\":" << p.idPeaje
        << ",\"nombre\":\"" << escaparJson(p.nombre) << "\""
        << ",\"departamento\":\"" << escaparJson(p.departamento) << "\""
        << ",\"corredor_vial\":\"" << escaparJson(p.corredorVial) << "\""
        << ",\"concesion\":\"" << escaparJson(p.concesion) << "\"";
    if (p.tieneCoordenadas) {
        oss << ",\"latitud\":" << dobleATexto(p.latitud, 6)
            << ",\"longitud\":" << dobleATexto(p.longitud, 6);
    } else {
        oss << ",\"latitud\":null,\"longitud\":null";
    }
    oss << ",\"sentido_cobro\":\"" << escaparJson(p.sentidoCobro) << "\""
        << ",\"fuente\":\"" << escaparJson(p.fuente) << "\""
        << ",\"estado_dato\":\"" << escaparJson(p.estadoDato) << "\""
        << ",\"activo\":" << act << "}";
    return oss.str();
}

string serializarTarifaJson(const TarifaPeaje& t) {
    ostringstream oss;
    oss << "{\"id_tarifa\":" << t.idTarifa
        << ",\"id_peaje\":" << t.idPeaje
        << ",\"categoria\":\"" << escaparJson(t.categoria) << "\""
        << ",\"valor_cop\":" << dobleATexto(t.valorCop, 2)
        << ",\"fecha_vigencia\":\"" << escaparJson(t.fechaVigencia) << "\""
        << ",\"fuente\":\"" << escaparJson(t.fuente) << "\"}";
    return oss.str();
}

string serializarTramoPeajeJson(const AsociacionTramoPeaje& tp) {
    ostringstream oss;
    oss << "{\"id_tramo\":" << tp.idTramo
        << ",\"id_peaje\":" << tp.idPeaje
        << ",\"orden_en_tramo\":" << tp.ordenEnTramo << "}";
    return oss.str();
}

string serializarConsultaJson(const RegistroConsulta& h) {
    ostringstream oss;
    oss << "{\"id_consulta\":" << h.idConsulta
        << ",\"fecha_hora\":\"" << escaparJson(h.fechaHora) << "\""
        << ",\"id_origen\":" << h.idOrigen
        << ",\"id_destino\":" << h.idDestino
        << ",\"criterio\":\"" << escaparJson(h.criterio) << "\""
        << ",\"id_perfil\":" << h.idPerfil
        << ",\"categoria_peaje\":\"" << escaparJson(h.categoriaPeaje) << "\""
        << ",\"distancia_km\":" << dobleATexto(h.distanciaKm, 2)
        << ",\"tiempo_min\":" << dobleATexto(h.tiempoMin, 1)
        << ",\"costo_comb_cop\":" << dobleATexto(h.costoCombCop, 2)
        << ",\"costo_peajes_cop\":" << dobleATexto(h.costoPeajesCop, 2)
        << ",\"costo_total_cop\":" << dobleATexto(h.costoTotalCop, 2) << "}";
    return oss.str();
}

// Serializa el paquete completo en memoria para POST /api/datos/lote (8 colecciones)
string serializarPaqueteLoteJson(const GrafoVial& grafo,
                                      bool tieneRevisionBase,
                                      int revisionBase) {
    ostringstream oss;
    oss << "{\"revision_base\":";
    if (tieneRevisionBase) {
        oss << revisionBase;
    } else {
        oss << "null";
    }
    oss << ",\"colecciones\":{";

    oss << "\"combustibles\":[";
    const vector<PrecioCombustible>& combs = grafo.obtenerCombustibles();
    size_t i = 0;
    while (i < combs.size()) {
        if (i > 0) {
            oss << ",";
        }
        oss << serializarCombustibleJson(combs[i]);
        i = i + 1;
    }

    oss << "],\"perfiles_vehiculares\":[";
    const vector<PerfilVehicular>& perfs = grafo.obtenerPerfiles();
    i = 0;
    while (i < perfs.size()) {
        if (i > 0) {
            oss << ",";
        }
        oss << serializarPerfilJson(perfs[i]);
        i = i + 1;
    }

    oss << "],\"ciudades\":[";
    const vector<Ciudad>& cius = grafo.obtenerCiudades();
    i = 0;
    while (i < cius.size()) {
        if (i > 0) {
            oss << ",";
        }
        oss << serializarCiudadJson(cius[i]);
        i = i + 1;
    }

    oss << "],\"tramos_viales\":[";
    const vector<AristaVial>& trs = grafo.obtenerTramos();
    i = 0;
    while (i < trs.size()) {
        if (i > 0) {
            oss << ",";
        }
        oss << serializarTramoJson(trs[i]);
        i = i + 1;
    }

    oss << "],\"peajes\":[";
    const vector<Peaje>& pjs = grafo.obtenerPeajes();
    i = 0;
    while (i < pjs.size()) {
        if (i > 0) {
            oss << ",";
        }
        oss << serializarPeajeJson(pjs[i]);
        i = i + 1;
    }

    oss << "],\"tarifas_peaje\":[";
    const vector<TarifaPeaje>& tars = grafo.obtenerTarifas();
    i = 0;
    while (i < tars.size()) {
        if (i > 0) {
            oss << ",";
        }
        oss << serializarTarifaJson(tars[i]);
        i = i + 1;
    }

    oss << "],\"tramo_peajes\":[";
    const vector<AsociacionTramoPeaje>& tps = grafo.obtenerAsociacionesTramoPeaje();
    i = 0;
    while (i < tps.size()) {
        if (i > 0) {
            oss << ",";
        }
        oss << serializarTramoPeajeJson(tps[i]);
        i = i + 1;
    }

    oss << "],\"historial_consultas\":[";
    const vector<RegistroConsulta>& hist = grafo.obtenerHistorial();
    i = 0;
    while (i < hist.size()) {
        if (i > 0) {
            oss << ",";
        }
        oss << serializarConsultaJson(hist[i]);
        i = i + 1;
    }
    oss << "]}}";
    return oss.str();
}

// Cliente HTTP nativo de Windows (WinHTTP) hacia 127.0.0.1:18450
class ClienteHttpWinHTTP {
private:
    wstring hostWide;
    INTERNET_PORT puerto;

    string resolverRaizProyecto() const {
        char rutaExe[MAX_PATH];
        DWORD len = GetModuleFileNameA(NULL, rutaExe, MAX_PATH);
        string raiz = "..";
        if (len > 0 && len < MAX_PATH) {
            string dirExe(rutaExe, len);
            size_t posUlt = dirExe.find_last_of("\\/");
            if (posUlt != string::npos) {
                string carpetaCpp = dirExe.substr(0, posUlt);
                size_t posRaiz = carpetaCpp.find_last_of("\\/");
                if (posRaiz != string::npos) {
                    raiz = carpetaCpp.substr(0, posRaiz);
                }
            }
        }
        return raiz;
    }

    string resolverRutaEjecutableBackend() const {
        string raiz = resolverRaizProyecto();
        string rutaDir = raiz + "\\PERA_App\\PERA.exe";
        if (archivoExisteLocal(rutaDir)) {
            return rutaDir;
        }
        return raiz + "\\PERA.exe";
    }

    string resolverRutaScriptBackend() const {
        return resolverRaizProyecto() + "\\Aplicativo_de_Python\\DLDD-MAFF-JDLA.py";
    }

    bool archivoExisteLocal(const string& ruta) const {
        DWORD attrs = GetFileAttributesA(ruta.c_str());
        return (attrs != INVALID_FILE_ATTRIBUTES) &&
               ((attrs & FILE_ATTRIBUTE_DIRECTORY) == 0);
    }

    bool lanzarComandoBackendOculto(const string& cmd) const {
        bool lanzado = false;
        vector<char> cmdBuf(cmd.begin(), cmd.end());
        cmdBuf.push_back('\0');

        STARTUPINFOA si;
        PROCESS_INFORMATION pi;
        ZeroMemory(&si, sizeof(si));
        si.cb = sizeof(si);
        ZeroMemory(&pi, sizeof(pi));

        BOOL creado = CreateProcessA(
            NULL,
            &cmdBuf[0],
            NULL,
            NULL,
            FALSE,
            CREATE_NO_WINDOW,
            NULL,
            NULL,
            &si,
            &pi
        );
        if (creado == TRUE) {
            lanzado = true;
            CloseHandle(pi.hThread);
            CloseHandle(pi.hProcess);
        }
        return lanzado;
    }

    bool esperarDisponibilidadHealth(int maxIntentos) const {
        bool disponible = false;
        int intento = 0;
        while (intento < maxIntentos && !disponible) {
            Sleep(BACKOFF_PAUSA_MS);
            EstadoSaludBackend salud = consultarHealth();
            if (salud.alcanzable && salud.codigoHttp == 200 &&
                (salud.estado == "OK" || salud.estado == "INICIANDO_GRACIA")) {
                disponible = true;
            }
            intento = intento + 1;
        }
        return disponible;
    }

    bool cargarRegistrosEntidadEnGrafo(const string& entidad,
                                       const vector<JsonValor>& registros,
                                       GrafoVial& grafo) const {
        bool ok = true;
        size_t i = 0;
        while (i < registros.size()) {
            const JsonValor& r = registros[i];
            string err;
            if (entidad == "combustibles") {
                PrecioCombustible c;
                c.idCombustible = r.obtenerCampo("id_combustible").comoEntero(0);
                c.nombre = r.obtenerCampo("nombre").comoCadena("");
                c.precioCopLitro = r.obtenerCampo("precio_cop_litro").comoDoble(0.0);
                c.unidadOrigen = r.obtenerCampo("unidad_origen").comoCadena("");
                c.fechaActualizacion = r.obtenerCampo("fecha_actualizacion").comoCadena("");
                c.fuente = r.obtenerCampo("fuente").comoCadena("");
                c.estadoDato = r.obtenerCampo("estado_dato").comoCadena("");
                grafo.agregarCombustible(c, err);
            } else if (entidad == "perfiles_vehiculares") {
                PerfilVehicular p;
                p.idPerfil = r.obtenerCampo("id_perfil").comoEntero(0);
                p.nombre = r.obtenerCampo("nombre").comoCadena("");
                p.idCombustible = r.obtenerCampo("id_combustible").comoEntero(0);
                p.rendimientoKmL = r.obtenerCampo("rendimiento_km_l").comoDoble(0.0);
                p.categoriaPeajeSugerida = r.obtenerCampo("categoria_peaje_sugerida").comoCadena("");
                p.fuenteRendimiento = r.obtenerCampo("fuente_rendimiento").comoCadena("");
                p.activo = r.obtenerCampo("activo").comoBool(true);
                grafo.agregarPerfil(p, err);
            } else if (entidad == "ciudades") {
                Ciudad c;
                c.idCiudad = r.obtenerCampo("id_ciudad").comoEntero(0);
                c.nombre = r.obtenerCampo("nombre").comoCadena("");
                c.departamento = r.obtenerCampo("departamento").comoCadena("");
                c.tipoVertice = r.obtenerCampo("tipo_vertice").comoCadena("");
                c.latitud = r.obtenerCampo("latitud").comoDoble(0.0);
                c.longitud = r.obtenerCampo("longitud").comoDoble(0.0);
                c.estadoConectividad = r.obtenerCampo("estado_conectividad").comoCadena("");
                c.fuenteCoordenadas = r.obtenerCampo("fuente_coordenadas").comoCadena("");
                c.activo = r.obtenerCampo("activo").comoBool(true);
                grafo.agregarCiudad(c, err);
            } else if (entidad == "peajes") {
                Peaje p;
                p.idPeaje = r.obtenerCampo("id_peaje").comoEntero(0);
                p.nombre = r.obtenerCampo("nombre").comoCadena("");
                p.departamento = r.obtenerCampo("departamento").comoCadena("");
                p.corredorVial = r.obtenerCampo("corredor_vial").comoCadena("");
                p.concesion = r.obtenerCampo("concesion").comoCadena("");
                JsonValor jLat = r.obtenerCampo("latitud");
                JsonValor jLon = r.obtenerCampo("longitud");
                if (!jLat.esNulo() && !jLon.esNulo() &&
                    !jLat.comoCadena("").empty() && !jLon.comoCadena("").empty()) {
                    p.tieneCoordenadas = true;
                    p.latitud = jLat.comoDoble(0.0);
                    p.longitud = jLon.comoDoble(0.0);
                }
                p.sentidoCobro = r.obtenerCampo("sentido_cobro").comoCadena("");
                p.fuente = r.obtenerCampo("fuente").comoCadena("");
                p.estadoDato = r.obtenerCampo("estado_dato").comoCadena("");
                p.activo = r.obtenerCampo("activo").comoBool(true);
                grafo.agregarPeaje(p, err);
            } else if (entidad == "tarifas_peaje") {
                TarifaPeaje t;
                t.idTarifa = r.obtenerCampo("id_tarifa").comoEntero(0);
                t.idPeaje = r.obtenerCampo("id_peaje").comoEntero(0);
                t.categoria = r.obtenerCampo("categoria").comoCadena("");
                t.valorCop = r.obtenerCampo("valor_cop").comoDoble(-1.0);
                t.fechaVigencia = r.obtenerCampo("fecha_vigencia").comoCadena("");
                t.fuente = r.obtenerCampo("fuente").comoCadena("");
                grafo.agregarTarifa(t, err);
            } else if (entidad == "tramos_viales") {
                AristaVial a;
                a.idTramo = r.obtenerCampo("id_tramo").comoEntero(0);
                a.idOrigen = r.obtenerCampo("id_origen").comoEntero(0);
                a.idDestino = r.obtenerCampo("id_destino").comoEntero(0);
                a.nombreCorredor = r.obtenerCampo("nombre_corredor").comoCadena("");
                a.tipoVia = r.obtenerCampo("tipo_via").comoCadena("");
                a.distanciaKm = r.obtenerCampo("distancia_km").comoDoble(0.0);
                a.tiempoEstimadoMin = r.obtenerCampo("tiempo_estimado_min").comoDoble(0.0);
                a.fuenteDatos = r.obtenerCampo("fuente_datos").comoCadena("");
                a.estadoDato = r.obtenerCampo("estado_dato").comoCadena("");
                a.activo = r.obtenerCampo("activo").comoBool(true);
                grafo.agregarTramo(a, err);
            } else if (entidad == "tramo_peajes") {
                AsociacionTramoPeaje tp;
                tp.idTramo = r.obtenerCampo("id_tramo").comoEntero(0);
                tp.idPeaje = r.obtenerCampo("id_peaje").comoEntero(0);
                tp.ordenEnTramo = r.obtenerCampo("orden_en_tramo").comoEntero(1);
                grafo.asociarPeajeATramo(tp, err);
            } else if (entidad == "historial_consultas") {
                RegistroConsulta h;
                h.idConsulta = r.obtenerCampo("id_consulta").comoEntero(0);
                h.fechaHora = r.obtenerCampo("fecha_hora").comoCadena("");
                h.idOrigen = r.obtenerCampo("id_origen").comoEntero(0);
                h.idDestino = r.obtenerCampo("id_destino").comoEntero(0);
                h.criterio = r.obtenerCampo("criterio").comoCadena("");
                h.idPerfil = r.obtenerCampo("id_perfil").comoEntero(0);
                h.categoriaPeaje = r.obtenerCampo("categoria_peaje").comoCadena("");
                h.distanciaKm = r.obtenerCampo("distancia_km").comoDoble(0.0);
                h.tiempoMin = r.obtenerCampo("tiempo_min").comoDoble(0.0);
                h.costoCombCop = r.obtenerCampo("costo_comb_cop").comoDoble(0.0);
                h.costoPeajesCop = r.obtenerCampo("costo_peajes_cop").comoDoble(0.0);
                h.costoTotalCop = r.obtenerCampo("costo_total_cop").comoDoble(0.0);
                grafo.agregarConsultaHistorial(h);
            }
            i = i + 1;
        }
        return ok;
    }

public:
    ClienteHttpWinHTTP() : hostWide(API_HOST_WIDE), puerto(API_PUERTO) {}

    bool verificarDisponibilidadWinHttp() const {
        bool ok = false;
        HINTERNET hSession = WinHttpOpen(
            L"PERA-ClienteCpp98/1.0",
            WINHTTP_ACCESS_TYPE_NO_PROXY,
            WINHTTP_NO_PROXY_NAME,
            WINHTTP_NO_PROXY_BYPASS,
            0
        );
        if (hSession != NULL) {
            ok = true;
            WinHttpCloseHandle(hSession);
        }
        return ok;
    }

    bool ejecutarPeticionHttp(const string& metodo,
                              const string& ruta,
                              const string& cuerpoJson,
                              int& codigoHttpOut,
                              string& respuestaOut) const {
        bool exito = false;
        codigoHttpOut = 0;
        respuestaOut.clear();

        HINTERNET hSession = WinHttpOpen(
            L"PERA-ClienteCpp98/1.0",
            WINHTTP_ACCESS_TYPE_NO_PROXY,
            WINHTTP_NO_PROXY_NAME,
            WINHTTP_NO_PROXY_BYPASS,
            0
        );
        HINTERNET hConnect = NULL;
        HINTERNET hRequest = NULL;

        if (hSession != NULL) {
            WinHttpSetTimeouts(hSession, 2000, 2000, 5000, 8000);
            hConnect = WinHttpConnect(hSession, hostWide.c_str(), puerto, 0);
        }

        if (hConnect != NULL) {
            wstring metodoW = utf8AWide(metodo);
            wstring rutaW = utf8AWide(ruta);
            hRequest = WinHttpOpenRequest(
                hConnect,
                metodoW.c_str(),
                rutaW.c_str(),
                NULL,
                WINHTTP_NO_REFERER,
                WINHTTP_DEFAULT_ACCEPT_TYPES,
                0
            );
        }

        if (hRequest != NULL) {
            const wchar_t* cabeceras = L"Content-Type: application/json; charset=utf-8\r\n";
            LPVOID ptrCuerpo = WINHTTP_NO_REQUEST_DATA;
            DWORD tamCuerpo = 0;
            if (!cuerpoJson.empty()) {
                ptrCuerpo = const_cast<char*>(cuerpoJson.c_str());
                tamCuerpo = static_cast<DWORD>(cuerpoJson.size());
            }
            BOOL enviado = WinHttpSendRequest(
                hRequest,
                cabeceras,
                static_cast<DWORD>(-1),
                ptrCuerpo,
                tamCuerpo,
                tamCuerpo,
                0
            );
            if (enviado == TRUE) {
                BOOL recibido = WinHttpReceiveResponse(hRequest, NULL);
                if (recibido == TRUE) {
                    DWORD statusCode = 0;
                    DWORD statusSize = sizeof(statusCode);
                    if (WinHttpQueryHeaders(
                            hRequest,
                            WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                            WINHTTP_HEADER_NAME_BY_INDEX,
                            &statusCode,
                            &statusSize,
                            WINHTTP_NO_HEADER_INDEX) == TRUE) {
                        codigoHttpOut = static_cast<int>(statusCode);
                    }

                    bool leyendo = true;
                    while (leyendo) {
                        DWORD disponibles = 0;
                        if (WinHttpQueryDataAvailable(hRequest, &disponibles) == TRUE &&
                            disponibles > 0) {
                            vector<char> buffer(static_cast<size_t>(disponibles), '\0');
                            DWORD leidos = 0;
                            if (WinHttpReadData(hRequest, &buffer[0], disponibles, &leidos) == TRUE &&
                                leidos > 0) {
                                respuestaOut.append(&buffer[0], static_cast<size_t>(leidos));
                            } else {
                                leyendo = false;
                            }
                        } else {
                            leyendo = false;
                        }
                    }
                    exito = true;
                }
            }
        }

        if (hRequest != NULL) {
            WinHttpCloseHandle(hRequest);
        }
        if (hConnect != NULL) {
            WinHttpCloseHandle(hConnect);
        }
        if (hSession != NULL) {
            WinHttpCloseHandle(hSession);
        }
        return exito;
    }

    EstadoSaludBackend consultarHealth() const {
        EstadoSaludBackend salud;
        string body;
        int code = 0;
        if (ejecutarPeticionHttp("GET", "/health", "", code, body)) {
            salud.alcanzable = true;
            salud.codigoHttp = code;
            ParserJson parser;
            JsonValor json;
            if (parser.parsear(body, json)) {
                salud.estado = json.obtenerCampo("estado").comoCadena("");
                salud.stateCpp = json.obtenerCampo("state_cpp").comoCadena("");
                salud.statePy = json.obtenerCampo("state_py").comoCadena("");
            }
        }
        return salud;
    }

    bool lanzarBackendLocalExe() const {
        bool lanzado = false;
        string rutaExe = resolverRutaEjecutableBackend();
        if (archivoExisteLocal(rutaExe)) {
            string cmd = "\"" + rutaExe + "\" --api";
            lanzado = lanzarComandoBackendOculto(cmd);
        }
        return lanzado;
    }

    bool lanzarBackendLocalScript() const {
        bool lanzado = false;
        string script = resolverRutaScriptBackend();
        if (archivoExisteLocal(script)) {
            string cmd = "python \"" + script + "\" --api";
            lanzado = lanzarComandoBackendOculto(cmd);
        }
        return lanzado;
    }

    bool lanzarBackendLocal() const {
        bool lanzado = lanzarBackendLocalExe();
        if (!lanzado) {
            lanzado = lanzarBackendLocalScript();
        }
        return lanzado;
    }

    // Maneja SHUTTING_DOWN (503) con backoff acotado y lanza PERA.exe --api (respaldo .py)
    bool asegurarBackendDisponible(bool& fueLanzadoPorCliente,
                                   string& mensajeOut) const {
        bool disponible = false;
        fueLanzadoPorCliente = false;

        EstadoSaludBackend salud = consultarHealth();
        if (salud.alcanzable && salud.codigoHttp == 200 &&
            (salud.estado == "OK" || salud.estado == "INICIANDO_GRACIA")) {
            disponible = true;
            mensajeOut = "Backend local activo en 127.0.0.1";
        } else {
            if (salud.alcanzable &&
                (salud.codigoHttp == 503 || salud.estado == "SHUTTING_DOWN")) {
                int intento = 0;
                bool esperando = true;
                while (intento < BACKOFF_MAX_REINTENTOS && esperando) {
                    Sleep(BACKOFF_PAUSA_MS);
                    salud = consultarHealth();
                    if (!salud.alcanzable) {
                        esperando = false;
                    } else if (salud.codigoHttp == 200 &&
                               (salud.estado == "OK" || salud.estado == "INICIANDO_GRACIA")) {
                        disponible = true;
                        esperando = false;
                    }
                    intento = intento + 1;
                }
            }
            if (!disponible) {
                // Ruta principal: ejecutable PERA.exe en la raiz (sin ventana via CREATE_NO_WINDOW)
                if (lanzarBackendLocalExe()) {
                    fueLanzadoPorCliente = true;
                    if (esperarDisponibilidadHealth(24)) {
                        disponible = true;
                        mensajeOut = "Backend local iniciado automaticamente (PERA.exe --api)";
                    }
                }
                // Ruta de respaldo: script DLDD-MAFF-JDLA.py --api si PERA.exe no existe o fallo
                if (!disponible) {
                    if (lanzarBackendLocalScript()) {
                        fueLanzadoPorCliente = true;
                        if (esperarDisponibilidadHealth(20)) {
                            disponible = true;
                            mensajeOut = "Backend local iniciado automaticamente (respaldo DLDD-MAFF-JDLA.py --api)";
                        } else {
                            mensajeOut = "El backend fue lanzado pero no respondio /health a tiempo";
                        }
                    } else if (fueLanzadoPorCliente) {
                        mensajeOut = "PERA.exe --api no respondio /health y el script .py de respaldo no pudo lanzarse";
                    } else {
                        mensajeOut = "No fue posible lanzar PERA.exe ni el script Python de respaldo (--api)";
                    }
                }
            }
        }
        return disponible;
    }

    bool registrarAplicativoActivo() const {
        int code = 0;
        string body;
        bool ok = ejecutarPeticionHttp(
            "POST", "/api/aplicativos/iniciar", "{\"aplicativo\":\"cpp\"}", code, body
        );
        return ok && (code == 200);
    }

    bool notificarEstadoInactivo() const {
        int code = 0;
        string body;
        bool ok = ejecutarPeticionHttp(
            "POST",
            "/api/aplicativos/estado",
            "{\"aplicativo\":\"cpp\",\"estado\":\"INACTIVO\"}",
            code,
            body
        );
        return ok && (code == 200);
    }

    bool enviarHeartbeat() const {
        int code = 0;
        string body;
        bool ok = ejecutarPeticionHttp(
            "POST", "/api/aplicativos/heartbeat", "{\"aplicativo\":\"cpp\"}", code, body
        );
        return ok && (code == 200);
    }

    bool consultarEstadoSincronizacion(int& revisionOut,
                                       string& timestampOut) const {
        bool ok = false;
        int code = 0;
        string body;
        if (ejecutarPeticionHttp("GET", "/api/sincronizacion/estado", "", code, body) &&
            code == 200) {
            ParserJson parser;
            JsonValor json;
            if (parser.parsear(body, json) && json.tieneClave("revision_datos")) {
                revisionOut = json.obtenerCampo("revision_datos").comoEntero(0);
                timestampOut = json.obtenerCampo("timestamp").comoCadena("");
                ok = true;
            }
        }
        return ok;
    }

    bool descargarEntidadPaginadaConLimite(const string& entidad,
                                            int limitePagina,
                                            vector<JsonValor>& acumuladosOut) const {
        bool ok = true;
        acumuladosOut.clear();
        int limiteEfectivo = limitePagina;
        if (limiteEfectivo < 1) {
            limiteEfectivo = 1;
        } else if (limiteEfectivo > PAGINA_LIMITE_MAXIMO) {
            limiteEfectivo = PAGINA_LIMITE_MAXIMO;
        }
        int desplazamiento = 0;
        int totalEsperado = -1;
        bool continuar = true;

        while (continuar && ok) {
            string ruta = "/api/datos?entidad=" + codificarQueryParam(entidad) +
                               "&limite=" + enteroATexto(limiteEfectivo) +
                               "&desplazamiento=" + enteroATexto(desplazamiento);
            int code = 0;
            string body;
            if (ejecutarPeticionHttp("GET", ruta, "", code, body) && code == 200) {
                ParserJson parser;
                JsonValor json;
                if (parser.parsear(body, json)) {
                    totalEsperado = json.obtenerCampo("total").comoEntero(0);
                    JsonValor regs = json.obtenerCampo("registros");
                    if (regs.tipo == JSON_ARREGLO) {
                        size_t i = 0;
                        while (i < regs.arreglo.size()) {
                            acumuladosOut.push_back(regs.arreglo[i]);
                            i = i + 1;
                        }
                        if (static_cast<int>(acumuladosOut.size()) >= totalEsperado ||
                            regs.arreglo.empty()) {
                            continuar = false;
                        } else {
                            desplazamiento = desplazamiento + static_cast<int>(regs.arreglo.size());
                        }
                    } else {
                        ok = false;
                    }
                } else {
                    ok = false;
                }
            } else {
                ok = false;
            }
        }
        if (ok && totalEsperado >= 0) {
            ok = (static_cast<int>(acumuladosOut.size()) == totalEsperado);
        }
        return ok;
    }

    bool descargarEntidadPaginada(const string& entidad,
                                  vector<JsonValor>& acumuladosOut) const {
        return descargarEntidadPaginadaConLimite(
            entidad, PAGINA_LIMITE_DEFAULT, acumuladosOut
        );
    }

    bool consultarEntidadConFiltro(const string& entidad,
                                   const string& campoFiltro,
                                   const string& valorFiltro,
                                   vector<JsonValor>& registrosOut,
                                   int& totalOut,
                                   int& codigoHttpOut) const {
        bool ok = false;
        registrosOut.clear();
        totalOut = 0;
        codigoHttpOut = 0;
        string ruta = "/api/datos?entidad=" + codificarQueryParam(entidad) +
                           "&" + codificarQueryParam(campoFiltro) + "=" +
                           codificarQueryParam(valorFiltro) +
                           "&limite=" + enteroATexto(PAGINA_LIMITE_DEFAULT) +
                           "&desplazamiento=0";
        string body;
        if (ejecutarPeticionHttp("GET", ruta, "", codigoHttpOut, body) &&
            codigoHttpOut == 200) {
            ParserJson parser;
            JsonValor json;
            if (parser.parsear(body, json)) {
                totalOut = json.obtenerCampo("total").comoEntero(0);
                JsonValor regs = json.obtenerCampo("registros");
                if (regs.tipo == JSON_ARREGLO) {
                    size_t i = 0;
                    while (i < regs.arreglo.size()) {
                        registrosOut.push_back(regs.arreglo[i]);
                        i = i + 1;
                    }
                    ok = true;
                }
            }
        }
        return ok;
    }

    bool consultarEstadoCola(int& pendientesOut,
                             int& enProcesoOut,
                             string& estadoTrabajadorOut,
                             bool& admisionAbiertaOut) const {
        bool ok = false;
        pendientesOut = 0;
        enProcesoOut = 0;
        estadoTrabajadorOut = "DESCONOCIDO";
        admisionAbiertaOut = false;
        int code = 0;
        string body;
        if (ejecutarPeticionHttp("GET", "/api/cola/estado", "", code, body) &&
            code == 200) {
            ParserJson parser;
            JsonValor json;
            if (parser.parsear(body, json)) {
                pendientesOut = json.obtenerCampo("pendientes").comoEntero(0);
                enProcesoOut = json.obtenerCampo("en_proceso").comoEntero(0);
                estadoTrabajadorOut = json.obtenerCampo("estado_trabajador").comoCadena("DESCONOCIDO");
                admisionAbiertaOut = json.obtenerCampo("admision_abierta").comoBool(false);
                ok = true;
            }
        }
        return ok;
    }

    // Protocolo de descarga paginada completa y consistente con verificacion de revision_datos
    bool descargarTodoConsistente(GrafoVial& grafoDestino,
                                  int& revisionSincronizadaOut,
                                  string& mensajeOut) const {
        bool exito = false;
        vector<string> ordenEntidades;
        ordenEntidades.push_back("combustibles");
        ordenEntidades.push_back("perfiles_vehiculares");
        ordenEntidades.push_back("ciudades");
        ordenEntidades.push_back("peajes");
        ordenEntidades.push_back("tarifas_peaje");
        ordenEntidades.push_back("tramos_viales");
        ordenEntidades.push_back("tramo_peajes");
        ordenEntidades.push_back("historial_consultas");

        int intento = 0;
        while (intento < DESCARGA_MAX_REINTENTOS_REV && !exito) {
            int revAntes = -1;
            int revDespues = -1;
            string ts;
            if (consultarEstadoSincronizacion(revAntes, ts)) {
                vector<vector<JsonValor> > lotes(ordenEntidades.size());
                bool descargaOk = true;
                size_t e = 0;
                while (e < ordenEntidades.size() && descargaOk) {
                    descargaOk = descargarEntidadPaginada(ordenEntidades[e], lotes[e]);
                    e = e + 1;
                }
                if (descargaOk && consultarEstadoSincronizacion(revDespues, ts)) {
                    if (revAntes == revDespues) {
                        grafoDestino.vaciarTodo();
                        size_t k = 0;
                        while (k < ordenEntidades.size()) {
                            cargarRegistrosEntidadEnGrafo(
                                ordenEntidades[k], lotes[k], grafoDestino
                            );
                            k = k + 1;
                        }
                        grafoDestino.reconstruirListasAdyacencia();
                        revisionSincronizadaOut = revDespues;
                        mensajeOut = "Descarga completa y consistente (revision " +
                                     enteroATexto(revDespues) + ")";
                        exito = true;
                    } else {
                        mensajeOut = "revision_datos cambio durante descarga; reintentando";
                    }
                } else {
                    mensajeOut = "Fallo al descargar entidades paginadas desde /api/datos";
                }
            } else {
                mensajeOut = "No se pudo leer /api/sincronizacion/estado";
            }
            intento = intento + 1;
        }
        return exito;
    }

    EstadoSolicitudApi consultarSolicitud(const string& idSolicitud) const {
        EstadoSolicitudApi st;
        st.idSolicitud = idSolicitud;
        int code = 0;
        string body;
        string ruta = "/api/solicitudes/" + codificarQueryParam(idSolicitud);
        if (ejecutarPeticionHttp("GET", ruta, "", code, body)) {
            st.codigoHttp = code;
            if (code == 200) {
                ParserJson parser;
                JsonValor json;
                if (parser.parsear(body, json)) {
                    st.consultaOk = true;
                    st.operacion = json.obtenerCampo("operacion").comoCadena("");
                    st.entidad = json.obtenerCampo("entidad").comoCadena("");
                    st.estado = json.obtenerCampo("estado").comoCadena("");
                    st.resultado = json.obtenerCampo("resultado").comoCadena("");
                    if (json.tieneClave("revision_datos")) {
                        st.revisionDatos = json.obtenerCampo("revision_datos").comoEntero(-1);
                    }
                    st.detalle = json.obtenerCampo("detalle");
                    if (st.detalle.tieneClave("mensaje")) {
                        st.mensajeError = st.detalle.obtenerCampo("mensaje").comoCadena("");
                    }
                }
            } else {
                ParserJson parser;
                JsonValor json;
                if (parser.parsear(body, json) && json.tieneClave("mensaje")) {
                    st.mensajeError = json.obtenerCampo("mensaje").comoCadena("");
                }
            }
        }
        return st;
    }

    // Espera el resultado definitivo tras recibir 202 Accepted (nunca asume cambio antes)
    EstadoSolicitudApi esperarResultadoDefinitivo(const string& idSolicitud) const {
        EstadoSolicitudApi st;
        int intento = 0;
        bool esperando = true;
        while (intento < SOLICITUD_MAX_POLLS && esperando) {
            st = consultarSolicitud(idSolicitud);
            if (!st.consultaOk) {
                esperando = false;
            } else if (st.estado == "COMPLETADA" ||
                       st.estado == "DUPLICADA" ||
                       st.estado == "ERROR") {
                esperando = false;
            } else {
                Sleep(SOLICITUD_POLL_PAUSA_MS);
            }
            intento = intento + 1;
        }
        return st;
    }

    EstadoSolicitudApi enviarEscrituraFifo(const string& metodo,
                                           const string& ruta,
                                           const string& cuerpoJson) const {
        EstadoSolicitudApi finalSt;
        int code = 0;
        string body;
        if (ejecutarPeticionHttp(metodo, ruta, cuerpoJson, code, body)) {
            finalSt.codigoHttp = code;
            if (code == 202) {
                ParserJson parser;
                JsonValor json;
                if (parser.parsear(body, json) && json.tieneClave("id_solicitud")) {
                    string idSol = json.obtenerCampo("id_solicitud").comoCadena("");
                    finalSt = esperarResultadoDefinitivo(idSol);
                } else {
                    finalSt.estado = "ERROR";
                    finalSt.resultado = "ERROR";
                    finalSt.mensajeError = "Respuesta 202 sin id_solicitud valido";
                }
            } else {
                finalSt.estado = "ERROR";
                finalSt.resultado = "ERROR";
                ParserJson parserErr;
                JsonValor jsonErr;
                if (parserErr.parsear(body, jsonErr) && jsonErr.tieneClave("mensaje")) {
                    finalSt.mensajeError = jsonErr.obtenerCampo("mensaje").comoCadena("");
                } else {
                    finalSt.mensajeError = "Error HTTP " + enteroATexto(code);
                }
            }
        } else {
            finalSt.estado = "ERROR";
            finalSt.resultado = "ERROR";
            finalSt.mensajeError = "No fue posible comunicarse con el backend local";
        }
        return finalSt;
    }

    EstadoSolicitudApi enviarPostDatos(const string& entidad,
                                       const string& datosJson) const {
        string payload = "{\"entidad\":\"" + escaparJson(entidad) +
                              "\",\"datos\":" + datosJson + "}";
        return enviarEscrituraFifo("POST", "/api/datos", payload);
    }

    EstadoSolicitudApi enviarPutDatos(const string& entidad,
                                      int idRegistro,
                                      const string& datosJson) const {
        string payload = "{\"entidad\":\"" + escaparJson(entidad) +
                              "\",\"id\":" + enteroATexto(idRegistro) +
                              ",\"datos\":" + datosJson + "}";
        return enviarEscrituraFifo("PUT", "/api/datos", payload);
    }

    EstadoSolicitudApi enviarDeleteDatos(const string& entidad,
                                         int idRegistro) const {
        string ruta = "/api/datos?entidad=" + codificarQueryParam(entidad) +
                           "&id=" + enteroATexto(idRegistro);
        return enviarEscrituraFifo("DELETE", ruta, "");
    }

    EstadoSolicitudApi enviarDeleteTramoPeaje(int idTramo,
                                              int idPeaje) const {
        string ruta = "/api/datos?entidad=tramo_peajes&id_tramo=" +
                           enteroATexto(idTramo) + "&id_peaje=" +
                           enteroATexto(idPeaje);
        return enviarEscrituraFifo("DELETE", ruta, "");
    }

    ResumenLoteGuardado enviarLoteDatos(const GrafoVial& grafo,
                                        bool tieneRevisionBase,
                                        int revisionBase) const {
        ResumenLoteGuardado resumen;
        string payload = serializarPaqueteLoteJson(
            grafo, tieneRevisionBase, revisionBase
        );
        EstadoSolicitudApi st = enviarEscrituraFifo("POST", "/api/datos/lote", payload);
        resumen.resultado = st.resultado;
        resumen.revisionDatos = st.revisionDatos;

        if (st.consultaOk && st.estado == "COMPLETADA") {
            resumen.insertados = st.detalle.obtenerCampo("insertados").comoEntero(0);
            resumen.actualizados = st.detalle.obtenerCampo("actualizados").comoEntero(0);
            resumen.identicos = st.detalle.obtenerCampo("identicos").comoEntero(0);

            JsonValor confs = st.detalle.obtenerCampo("conflictos");
            if (confs.tipo == JSON_ARREGLO) {
                size_t i = 0;
                while (i < confs.arreglo.size()) {
                    resumen.conflictos.push_back(confs.arreglo[i].comoCadena("CONFLICTO"));
                    i = i + 1;
                }
            }
            JsonValor errs = st.detalle.obtenerCampo("errores");
            if (errs.tipo == JSON_ARREGLO) {
                size_t i = 0;
                while (i < errs.arreglo.size()) {
                    resumen.errores.push_back(errs.arreglo[i].comoCadena("ERROR"));
                    i = i + 1;
                }
            }
            resumen.exito = (st.resultado == "REGISTRO_EXITOSO" ||
                             st.resultado == "MODIFICACION_EXITOSA");
            resumen.mensaje = "Guardado masivo procesado (" + st.resultado + ")";
        } else if (st.codigoHttp == 413) {
            resumen.mensaje = "Payload del lote excede el limite permitido por el backend (HTTP 413)";
        } else {
            resumen.mensaje = "Error al enviar o procesar el lote en el backend";
        }
        return resumen;
    }
};

// Hilo nativo de Windows (CreateThread + CRITICAL_SECTION) para heartbeat y polling
// Regla estricta: NUNCA escribe en consola ni modifica GrafoVial
class MonitorSegundoPlano {
private:
    const ClienteHttpWinHTTP* cliente;
    CRITICAL_SECTION seccionCritica;
    HANDLE eventoDetener;
    HANDLE hilo;
    bool activo;
    int ultimaRevisionConocida;
    int revisionRemotaDetectada;
    bool banderaCambioPendiente;
    bool desconexionTemporal;

    MonitorSegundoPlano(const MonitorSegundoPlano&);
    MonitorSegundoPlano& operator=(const MonitorSegundoPlano&);

    static DWORD WINAPI procedimientoHilo(LPVOID parametro) {
        MonitorSegundoPlano* self = static_cast<MonitorSegundoPlano*>(parametro);
        if (self != NULL) {
            self->ejecutarCiclo();
        }
        return 0;
    }

    void ejecutarCiclo() {
        DWORD acumuladoHeartbeat = 0;
        bool continuar = true;
        while (continuar) {
            DWORD espera = WaitForSingleObject(eventoDetener, INTERVALO_POLLING_MS);
            if (espera == WAIT_OBJECT_0) {
                continuar = false;
            } else {
                acumuladoHeartbeat = acumuladoHeartbeat + INTERVALO_POLLING_MS;
                bool okSync = false;
                int revRemota = -1;
                string ts;
                if (cliente != NULL) {
                    okSync = cliente->consultarEstadoSincronizacion(revRemota, ts);
                    if (acumuladoHeartbeat >= INTERVALO_HEARTBEAT_MS) {
                        cliente->enviarHeartbeat();
                        acumuladoHeartbeat = 0;
                    }
                }
                EnterCriticalSection(&seccionCritica);
                if (okSync) {
                    desconexionTemporal = false;
                    revisionRemotaDetectada = revRemota;
                    if (revRemota != ultimaRevisionConocida) {
                        banderaCambioPendiente = true;
                    }
                } else {
                    desconexionTemporal = true;
                }
                LeaveCriticalSection(&seccionCritica);
            }
        }
    }

public:
    MonitorSegundoPlano()
        : cliente(NULL), eventoDetener(NULL), hilo(NULL), activo(false),
          ultimaRevisionConocida(0), revisionRemotaDetectada(0),
          banderaCambioPendiente(false), desconexionTemporal(false) {
        InitializeCriticalSection(&seccionCritica);
    }

    ~MonitorSegundoPlano() {
        detener();
        DeleteCriticalSection(&seccionCritica);
    }

    bool iniciar(const ClienteHttpWinHTTP* cli, int revisionInicial) {
        bool iniciado = false;
        if (!activo && cli != NULL) {
            cliente = cli;
            EnterCriticalSection(&seccionCritica);
            ultimaRevisionConocida = revisionInicial;
            revisionRemotaDetectada = revisionInicial;
            banderaCambioPendiente = false;
            desconexionTemporal = false;
            LeaveCriticalSection(&seccionCritica);

            eventoDetener = CreateEventA(NULL, TRUE, FALSE, NULL);
            if (eventoDetener != NULL) {
                hilo = CreateThread(
                    NULL, 0, &MonitorSegundoPlano::procedimientoHilo, this, 0, NULL
                );
                if (hilo != NULL) {
                    activo = true;
                    iniciado = true;
                } else {
                    CloseHandle(eventoDetener);
                    eventoDetener = NULL;
                }
            }
        }
        return iniciado;
    }

    void detener() {
        if (activo) {
            if (eventoDetener != NULL) {
                SetEvent(eventoDetener);
            }
            if (hilo != NULL) {
                WaitForSingleObject(hilo, 3000);
                CloseHandle(hilo);
                hilo = NULL;
            }
            if (eventoDetener != NULL) {
                CloseHandle(eventoDetener);
                eventoDetener = NULL;
            }
            activo = false;
        }
    }

    void actualizarRevisionSincronizada(int nuevaRevision) {
        EnterCriticalSection(&seccionCritica);
        ultimaRevisionConocida = nuevaRevision;
        if (revisionRemotaDetectada == nuevaRevision) {
            banderaCambioPendiente = false;
        }
        LeaveCriticalSection(&seccionCritica);
    }

    void leerEstado(bool& hayCambioOut, int& revRemotaOut, bool& desconectadoOut) {
        EnterCriticalSection(&seccionCritica);
        hayCambioOut = banderaCambioPendiente;
        revRemotaOut = revisionRemotaDetectada;
        desconectadoOut = desconexionTemporal;
        LeaveCriticalSection(&seccionCritica);
    }
};

// Carga de solo lectura del dataset base de Colombia (datos_iniciales/*.csv)
// utilizada en Modo sin datos (temporal en memoria) sin cargar historial ni SQLite
// Parser CSV compatible con RFC-4180 en C++98 estricto (comillas, "" escapado y ; interno)
vector<string> dividirLineaCsv(const string& linea, char delimitador) {
    vector<string> campos;
    string actual;
    bool enComillas = false;
    bool campoEntrecomillado = false;
    size_t i = 0;
    while (i < linea.size()) {
        char c = linea[i];
        if (enComillas) {
            if (c == '"') {
                if (i + 1 < linea.size() && linea[i + 1] == '"') {
                    actual.push_back('"');
                    i = i + 2;
                } else {
                    enComillas = false;
                    i = i + 1;
                }
            } else {
                actual.push_back(c);
                i = i + 1;
            }
        } else {
            if (c == '"' && actual.empty() && !campoEntrecomillado) {
                enComillas = true;
                campoEntrecomillado = true;
                i = i + 1;
            } else if (c == delimitador) {
                if (campoEntrecomillado) {
                    campos.push_back(actual);
                } else {
                    campos.push_back(recortarEspacios(actual));
                }
                actual.clear();
                campoEntrecomillado = false;
                i = i + 1;
            } else if (c == '\r') {
                i = i + 1;
            } else {
                actual.push_back(c);
                i = i + 1;
            }
        }
    }
    if (campoEntrecomillado) {
        campos.push_back(actual);
    } else {
        campos.push_back(recortarEspacios(actual));
    }
    return campos;
}

bool archivoCsvExiste(const string& rutaCompleta) {
    ifstream f(rutaCompleta.c_str());
    bool existe = f.is_open();
    if (existe) {
        f.close();
    }
    return existe;
}

string resolverDirectorioSemillaCsv() {
    string dirEncontrado;
    vector<string> candidatos;
    char rutaExe[MAX_PATH];
    DWORD len = GetModuleFileNameA(NULL, rutaExe, MAX_PATH);
    if (len > 0 && len < MAX_PATH) {
        string dirExe(rutaExe, len);
        size_t posUlt = dirExe.find_last_of("\\/");
        if (posUlt != string::npos) {
            string carpetaCpp = dirExe.substr(0, posUlt);
            size_t posRaiz = carpetaCpp.find_last_of("\\/");
            if (posRaiz != string::npos) {
                string raiz = carpetaCpp.substr(0, posRaiz);
                candidatos.push_back(raiz + "\\datos_iniciales\\");
            }
            candidatos.push_back(carpetaCpp + "\\datos_iniciales\\");
        }
    }
    candidatos.push_back("..\\datos_iniciales\\");
    candidatos.push_back("datos_iniciales\\");

    size_t i = 0;
    while (i < candidatos.size() && dirEncontrado.empty()) {
        if (archivoCsvExiste(candidatos[i] + "ciudades.csv")) {
            dirEncontrado = candidatos[i];
        }
        i = i + 1;
    }
    return dirEncontrado;
}

bool leerFilasCsvSemilla(const string& rutaArchivo,
                         vector<vector<string> >& filasOut) {
    bool ok = false;
    filasOut.clear();
    ifstream archivo(rutaArchivo.c_str());
    if (archivo.is_open()) {
        string linea;
        bool esPrimera = true;
        while (getline(archivo, linea)) {
            if (esPrimera) {
                if (linea.size() >= 3 &&
                    static_cast<unsigned char>(linea[0]) == 0xEF &&
                    static_cast<unsigned char>(linea[1]) == 0xBB &&
                    static_cast<unsigned char>(linea[2]) == 0xBF) {
                    linea = linea.substr(3);
                }
                esPrimera = false;
            } else {
                string limpia = recortarEspacios(linea);
                if (!limpia.empty()) {
                    filasOut.push_back(dividirLineaCsv(linea, ';'));
                }
            }
        }
        archivo.close();
        ok = true;
    }
    return ok;
}

bool cargarSemillaBaseColombiaDesdeCsv(GrafoVial& grafo, string& detalleOut) {
    bool ok = false;
    string dir = resolverDirectorioSemillaCsv();
    if (dir.empty()) {
        detalleOut = "No se encontro la carpeta datos_iniciales/ para cargar el dataset base de Colombia";
    } else {
        grafo.vaciarTodo();
        vector<vector<string> > filas;
        string err;

        if (leerFilasCsvSemilla(dir + "combustibles.csv", filas)) {
            size_t i = 0;
            while (i < filas.size()) {
                if (filas[i].size() >= 7) {
                    PrecioCombustible c;
                    if (textoAEntero(filas[i][0], c.idCombustible) &&
                        textoADoble(filas[i][2], c.precioCopLitro)) {
                        c.nombre = filas[i][1];
                        c.unidadOrigen = filas[i][3];
                        c.fechaActualizacion = filas[i][4];
                        c.fuente = filas[i][5];
                        c.estadoDato = filas[i][6];
                        grafo.agregarCombustible(c, err);
                    }
                }
                i = i + 1;
            }
        }

        if (leerFilasCsvSemilla(dir + "perfiles_vehiculares.csv", filas)) {
            size_t i = 0;
            while (i < filas.size()) {
                if (filas[i].size() >= 7) {
                    PerfilVehicular p;
                    int act = 1;
                    if (textoAEntero(filas[i][0], p.idPerfil) &&
                        textoAEntero(filas[i][2], p.idCombustible) &&
                        textoADoble(filas[i][3], p.rendimientoKmL)) {
                        textoAEntero(filas[i][6], act);
                        p.nombre = filas[i][1];
                        p.categoriaPeajeSugerida = filas[i][4];
                        p.fuenteRendimiento = filas[i][5];
                        p.activo = (act != 0);
                        grafo.agregarPerfil(p, err);
                    }
                }
                i = i + 1;
            }
        }

        if (leerFilasCsvSemilla(dir + "ciudades.csv", filas)) {
            size_t i = 0;
            while (i < filas.size()) {
                if (filas[i].size() >= 9) {
                    Ciudad c;
                    int act = 1;
                    if (textoAEntero(filas[i][0], c.idCiudad) &&
                        textoADoble(filas[i][4], c.latitud) &&
                        textoADoble(filas[i][5], c.longitud)) {
                        textoAEntero(filas[i][8], act);
                        c.nombre = filas[i][1];
                        c.departamento = filas[i][2];
                        c.tipoVertice = filas[i][3];
                        c.estadoConectividad = filas[i][6];
                        c.fuenteCoordenadas = filas[i][7];
                        c.activo = (act != 0);
                        grafo.agregarCiudad(c, err);
                    }
                }
                i = i + 1;
            }
        }

        if (leerFilasCsvSemilla(dir + "peajes.csv", filas)) {
            size_t i = 0;
            while (i < filas.size()) {
                if (filas[i].size() >= 11) {
                    Peaje p;
                    int act = 1;
                    if (textoAEntero(filas[i][0], p.idPeaje)) {
                        p.nombre = filas[i][1];
                        p.departamento = filas[i][2];
                        p.corredorVial = filas[i][3];
                        p.concesion = filas[i][4];
                        if (!filas[i][5].empty() && !filas[i][6].empty()) {
                            double lat = 0.0;
                            double lon = 0.0;
                            if (textoADoble(filas[i][5], lat) &&
                                textoADoble(filas[i][6], lon)) {
                                p.tieneCoordenadas = true;
                                p.latitud = lat;
                                p.longitud = lon;
                            }
                        }
                        p.sentidoCobro = filas[i][7];
                        p.fuente = filas[i][8];
                        p.estadoDato = filas[i][9];
                        textoAEntero(filas[i][10], act);
                        p.activo = (act != 0);
                        grafo.agregarPeaje(p, err);
                    }
                }
                i = i + 1;
            }
        }

        if (leerFilasCsvSemilla(dir + "tarifas_peaje.csv", filas)) {
            size_t i = 0;
            while (i < filas.size()) {
                if (filas[i].size() >= 6) {
                    TarifaPeaje t;
                    if (textoAEntero(filas[i][0], t.idTarifa) &&
                        textoAEntero(filas[i][1], t.idPeaje) &&
                        textoADoble(filas[i][3], t.valorCop)) {
                        t.categoria = filas[i][2];
                        t.fechaVigencia = filas[i][4];
                        t.fuente = filas[i][5];
                        grafo.agregarTarifa(t, err);
                    }
                }
                i = i + 1;
            }
        }

        if (leerFilasCsvSemilla(dir + "tramos_viales.csv", filas)) {
            size_t i = 0;
            while (i < filas.size()) {
                if (filas[i].size() >= 10) {
                    AristaVial tr;
                    int act = 1;
                    if (textoAEntero(filas[i][0], tr.idTramo) &&
                        textoAEntero(filas[i][1], tr.idOrigen) &&
                        textoAEntero(filas[i][2], tr.idDestino) &&
                        textoADoble(filas[i][5], tr.distanciaKm) &&
                        textoADoble(filas[i][6], tr.tiempoEstimadoMin)) {
                        textoAEntero(filas[i][9], act);
                        tr.nombreCorredor = filas[i][3];
                        tr.tipoVia = filas[i][4];
                        tr.fuenteDatos = filas[i][7];
                        tr.estadoDato = filas[i][8];
                        tr.activo = (act != 0);
                        grafo.agregarTramo(tr, err);
                    }
                }
                i = i + 1;
            }
        }

        if (leerFilasCsvSemilla(dir + "tramo_peajes.csv", filas)) {
            size_t i = 0;
            while (i < filas.size()) {
                if (filas[i].size() >= 3) {
                    AsociacionTramoPeaje tp;
                    if (textoAEntero(filas[i][0], tp.idTramo) &&
                        textoAEntero(filas[i][1], tp.idPeaje) &&
                        textoAEntero(filas[i][2], tp.ordenEnTramo)) {
                        grafo.asociarPeajeATramo(tp, err);
                    }
                }
                i = i + 1;
            }
        }

        grafo.reconstruirListasAdyacencia();
        ok = (grafo.cantidadCiudades() > 0);
        detalleOut = "Dataset base de Colombia cargado (" +
                     enteroATexto(static_cast<int>(grafo.obtenerCiudades().size())) + " vertices, " +
                     enteroATexto(static_cast<int>(grafo.obtenerTramos().size())) + " tramos, " +
                     enteroATexto(static_cast<int>(grafo.obtenerPeajes().size())) + " peajes, " +
                     enteroATexto(static_cast<int>(grafo.obtenerTarifas().size())) + " tarifas; sin datos de usuario)";
    }
    return ok;
}

// Coordinador de sesion: Modo Persistente vs Modo Temporal en memoria
class GestorSesionPERA {
private:
    int modoActual;
    int ultimaRevisionSincronizada;
    bool tieneRevisionBaseTemporal;
    int revisionBaseTemporal;
    bool conectadoPersistente;
    GrafoVial grafo;
    ClienteHttpWinHTTP clienteHttp;
    MonitorSegundoPlano monitor;

    GestorSesionPERA(const GestorSesionPERA&);
    GestorSesionPERA& operator=(const GestorSesionPERA&);

    string codigoDesdeErrorLocal(const string& error) const {
        string codigo = "ERROR";
        if (error.find("ELIMINACION_RESTRINGIDA") != string::npos) {
            codigo = "ELIMINACION_RESTRINGIDA";
        } else if (error.find("NO_ENCONTRADO") != string::npos) {
            codigo = "NO_ENCONTRADO";
        } else if (error.find("duplicad") != string::npos ||
                   error.find("Duplicad") != string::npos ||
                   error.find("Ya existe") != string::npos ||
                   error.find("ya asociado") != string::npos) {
            codigo = "DUPLICADO";
        }
        return codigo;
    }

    ResultadoOperacionCrud procesarEscrituraPersistente(const EstadoSolicitudApi& st,
                                                      const string& descOperacion) {
        ResultadoOperacionCrud res;
        res.revisionDatos = st.revisionDatos;
        if (st.resultado == "REGISTRO_EXITOSO" ||
            st.resultado == "MODIFICACION_EXITOSA" ||
            st.resultado == "ELIMINACION_EXITOSA") {
            string msgRecarga;
            bool recargado = recargarDesdeApiAhora(msgRecarga);
            res.exito = true;
            res.codigoResultado = st.resultado;
            res.revisionDatos = ultimaRevisionSincronizada;
            if (recargado) {
                res.mensaje = descOperacion + ": " + st.resultado +
                              " (rev. " + enteroATexto(ultimaRevisionSincronizada) + ")";
            } else {
                res.mensaje = descOperacion + ": " + st.resultado +
                              " (recarga diferida: " + msgRecarga + ")";
            }
        } else if (!st.resultado.empty()) {
            res.exito = false;
            res.codigoResultado = st.resultado;
            if (st.mensajeError.empty()) {
                res.mensaje = descOperacion + " no completada (" + st.resultado + ")";
            } else {
                res.mensaje = st.resultado + ": " + st.mensajeError;
            }
        } else {
            res.exito = false;
            res.codigoResultado = "ERROR";
            if (st.mensajeError.empty()) {
                res.mensaje = descOperacion + ": sin respuesta definitiva del backend";
            } else {
                res.mensaje = st.mensajeError;
            }
        }
        return res;
    }

public:
    GestorSesionPERA()
        : modoActual(MODO_SIN_SELECCION),
          ultimaRevisionSincronizada(0),
          tieneRevisionBaseTemporal(false),
          revisionBaseTemporal(0),
          conectadoPersistente(false) {}

    ~GestorSesionPERA() {
        cerrarSesion();
    }

    int obtenerModo() const { return modoActual; }
    int obtenerUltimaRevision() const { return ultimaRevisionSincronizada; }
    bool obtenerTieneRevisionBaseTemporal() const { return tieneRevisionBaseTemporal; }
    int obtenerRevisionBaseTemporal() const { return revisionBaseTemporal; }
    GrafoVial& obtenerGrafo() { return grafo; }
    const GrafoVial& obtenerGrafo() const { return grafo; }
    const ClienteHttpWinHTTP& obtenerClienteHttp() const { return clienteHttp; }

    bool iniciarModoPersistente(string& mensajeOut) {
        bool ok = false;
        cerrarSesion();
        bool lanzado = false;
        if (clienteHttp.asegurarBackendDisponible(lanzado, mensajeOut)) {
            if (clienteHttp.registrarAplicativoActivo()) {
                int rev = 0;
                if (clienteHttp.descargarTodoConsistente(grafo, rev, mensajeOut)) {
                    modoActual = MODO_PERSISTENTE;
                    ultimaRevisionSincronizada = rev;
                    conectadoPersistente = true;
                    monitor.iniciar(&clienteHttp, rev);
                    ok = true;
                } else {
                    clienteHttp.notificarEstadoInactivo();
                }
            } else {
                mensajeOut = "No se pudo registrar el aplicativo C++ en /api/aplicativos/iniciar";
            }
        }
        return ok;
    }

    // Modo temporal: carga dataset base de Colombia (sin historial ni datos de usuario en SQLite)
    // No activa polling; consulta puntual de revision_base solo si backend ya esta activo
    void iniciarModoTemporal(string& mensajeOut) {
        cerrarSesion();
        grafo.vaciarTodo();
        modoActual = MODO_TEMPORAL;
        tieneRevisionBaseTemporal = false;
        revisionBaseTemporal = 0;

        string detalleBase;
        cargarSemillaBaseColombiaDesdeCsv(grafo, detalleBase);

        EstadoSaludBackend salud = clienteHttp.consultarHealth();
        if (salud.alcanzable && salud.codigoHttp == 200 &&
            (salud.estado == "OK" || salud.estado == "INICIANDO_GRACIA")) {
            int revMeta = 0;
            string ts;
            if (clienteHttp.consultarEstadoSincronizacion(revMeta, ts)) {
                tieneRevisionBaseTemporal = true;
                revisionBaseTemporal = revMeta;
                mensajeOut = "Sesion temporal iniciada | " + detalleBase +
                             " | revision_base=" + enteroATexto(revMeta);
            } else {
                mensajeOut = "Sesion temporal iniciada | " + detalleBase +
                             " | revision_base=null";
            }
        } else {
            mensajeOut = "Sesion temporal iniciada | " + detalleBase +
                         " | revision_base=null";
        }
    }

    bool recargarDesdeApiAhora(string& mensajeOut) {
        bool ok = false;
        if (modoActual == MODO_PERSISTENTE) {
            int nuevaRev = 0;
            if (clienteHttp.descargarTodoConsistente(grafo, nuevaRev, mensajeOut)) {
                ultimaRevisionSincronizada = nuevaRev;
                monitor.actualizarRevisionSincronizada(nuevaRev);
                ok = true;
            }
        } else {
            mensajeOut = "La recarga desde API solo aplica en modo persistente";
        }
        return ok;
    }

    void obtenerEstadoConexionPersistente(bool& hayCambioOut,
                                          int& revRemotaOut,
                                          bool& desconectadoOut) {
        hayCambioOut = false;
        revRemotaOut = 0;
        desconectadoOut = false;
        if (modoActual == MODO_PERSISTENTE) {
            monitor.leerEstado(hayCambioOut, revRemotaOut, desconectadoOut);
        }
    }

    bool consultarEstadoColaApi(int& pendientesOut,
                                int& enProcesoOut,
                                string& estadoTrabajadorOut,
                                bool& admisionAbiertaOut) const {
        bool ok = false;
        pendientesOut = 0;
        enProcesoOut = 0;
        estadoTrabajadorOut = "NO_CONECTADO";
        admisionAbiertaOut = false;
        if (modoActual == MODO_PERSISTENTE) {
            ok = clienteHttp.consultarEstadoCola(
                pendientesOut, enProcesoOut, estadoTrabajadorOut, admisionAbiertaOut
            );
        }
        return ok;
    }

    // Ejecutado exclusivamente desde el hilo principal en modo persistente
    bool sincronizarSiHayCambiosPendientes(bool& huboActualizacionOut,
                                           bool& desconectadoOut,
                                           string& mensajeOut) {
        bool ok = true;
        huboActualizacionOut = false;
        desconectadoOut = false;
        if (modoActual == MODO_PERSISTENTE) {
            bool hayCambio = false;
            int revRemota = 0;
            monitor.leerEstado(hayCambio, revRemota, desconectadoOut);
            if (hayCambio && !desconectadoOut) {
                if (recargarDesdeApiAhora(mensajeOut)) {
                    huboActualizacionOut = true;
                } else {
                    ok = false;
                }
            }
        }
        return ok;
    }

    ResultadoOperacionCrud crearCiudad(const Ciudad& c) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPostDatos(
                "ciudades", serializarCiudadJson(c)
            );
            res = procesarEscrituraPersistente(st, "Registro de ciudad");
        } else {
            string err;
            if (grafo.agregarCiudad(c, err)) {
                res.exito = true;
                res.codigoResultado = "REGISTRO_EXITOSO";
                res.mensaje = "Ciudad agregada en memoria temporal (ID " + enteroATexto(c.idCiudad) + ")";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = res.codigoResultado + ": " + err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud actualizarCiudad(const Ciudad& c) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPutDatos(
                "ciudades", c.idCiudad, serializarCiudadJson(c)
            );
            res = procesarEscrituraPersistente(st, "Actualizacion de ciudad");
        } else {
            string err;
            if (grafo.actualizarCiudad(c, err)) {
                res.exito = true;
                res.codigoResultado = "MODIFICACION_EXITOSA";
                res.mensaje = "Ciudad actualizada en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud cambiarEstadoCiudad(int idCiudad, bool nuevoActivo) {
        ResultadoOperacionCrud res;
        int idx = grafo.buscarIndiceCiudad(idCiudad);
        if (idx == -1) {
            res.codigoResultado = "NO_ENCONTRADO";
            res.mensaje = "No se encontro: Ciudad ID " + enteroATexto(idCiudad) + " inexistente";
        } else {
            Ciudad copia = grafo.obtenerCiudades()[static_cast<size_t>(idx)];
            copia.activo = nuevoActivo;
            res = actualizarCiudad(copia);
        }
        return res;
    }

    ResultadoOperacionCrud eliminarCiudad(int idCiudad) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarDeleteDatos("ciudades", idCiudad);
            res = procesarEscrituraPersistente(st, "Eliminacion fisica de ciudad");
        } else {
            string err;
            if (grafo.eliminarCiudadFisica(idCiudad, err)) {
                res.exito = true;
                res.codigoResultado = "ELIMINACION_EXITOSA";
                res.mensaje = "Ciudad eliminada en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud crearTramo(const AristaVial& t) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPostDatos(
                "tramos_viales", serializarTramoJson(t)
            );
            res = procesarEscrituraPersistente(st, "Registro de tramo vial");
        } else {
            string err;
            if (grafo.agregarTramo(t, err)) {
                res.exito = true;
                res.codigoResultado = "REGISTRO_EXITOSO";
                res.mensaje = "Tramo vial agregado en memoria temporal (ID " + enteroATexto(t.idTramo) + ")";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = res.codigoResultado + ": " + err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud actualizarTramo(const AristaVial& t) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPutDatos(
                "tramos_viales", t.idTramo, serializarTramoJson(t)
            );
            res = procesarEscrituraPersistente(st, "Actualizacion de tramo vial");
        } else {
            string err;
            if (grafo.actualizarTramo(t, err)) {
                res.exito = true;
                res.codigoResultado = "MODIFICACION_EXITOSA";
                res.mensaje = "Tramo actualizado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud cambiarEstadoTramo(int idTramo, bool nuevoActivo) {
        ResultadoOperacionCrud res;
        int idx = grafo.buscarIndiceTramo(idTramo);
        if (idx == -1) {
            res.codigoResultado = "NO_ENCONTRADO";
            res.mensaje = "No se encontro: Tramo ID " + enteroATexto(idTramo) + " inexistente";
        } else {
            AristaVial copia = grafo.obtenerTramos()[static_cast<size_t>(idx)];
            copia.activo = nuevoActivo;
            res = actualizarTramo(copia);
        }
        return res;
    }

    ResultadoOperacionCrud eliminarTramo(int idTramo) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarDeleteDatos("tramos_viales", idTramo);
            res = procesarEscrituraPersistente(st, "Eliminacion fisica de tramo");
        } else {
            string err;
            if (grafo.eliminarTramoFisico(idTramo, err)) {
                res.exito = true;
                res.codigoResultado = "ELIMINACION_EXITOSA";
                res.mensaje = "Tramo eliminado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud crearPeaje(const Peaje& p) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPostDatos(
                "peajes", serializarPeajeJson(p)
            );
            res = procesarEscrituraPersistente(st, "Registro de peaje");
        } else {
            string err;
            if (grafo.agregarPeaje(p, err)) {
                res.exito = true;
                res.codigoResultado = "REGISTRO_EXITOSO";
                res.mensaje = "Peaje agregado en memoria temporal (ID " + enteroATexto(p.idPeaje) + ")";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = res.codigoResultado + ": " + err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud actualizarPeaje(const Peaje& p) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPutDatos(
                "peajes", p.idPeaje, serializarPeajeJson(p)
            );
            res = procesarEscrituraPersistente(st, "Actualizacion de peaje");
        } else {
            string err;
            if (grafo.actualizarPeaje(p, err)) {
                res.exito = true;
                res.codigoResultado = "MODIFICACION_EXITOSA";
                res.mensaje = "Peaje actualizado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud cambiarEstadoPeaje(int idPeaje, bool nuevoActivo) {
        ResultadoOperacionCrud res;
        int idx = grafo.buscarIndicePeaje(idPeaje);
        if (idx == -1) {
            res.codigoResultado = "NO_ENCONTRADO";
            res.mensaje = "No se encontro: Peaje ID " + enteroATexto(idPeaje) + " inexistente";
        } else {
            Peaje copia = grafo.obtenerPeajes()[static_cast<size_t>(idx)];
            copia.activo = nuevoActivo;
            res = actualizarPeaje(copia);
        }
        return res;
    }

    ResultadoOperacionCrud eliminarPeaje(int idPeaje) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarDeleteDatos("peajes", idPeaje);
            res = procesarEscrituraPersistente(st, "Eliminacion fisica de peaje");
        } else {
            string err;
            if (grafo.eliminarPeajeFisico(idPeaje, err)) {
                res.exito = true;
                res.codigoResultado = "ELIMINACION_EXITOSA";
                res.mensaje = "Peaje eliminado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud crearTarifa(const TarifaPeaje& t) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPostDatos(
                "tarifas_peaje", serializarTarifaJson(t)
            );
            res = procesarEscrituraPersistente(st, "Registro de tarifa");
        } else {
            string err;
            if (grafo.agregarTarifa(t, err)) {
                res.exito = true;
                res.codigoResultado = "REGISTRO_EXITOSO";
                res.mensaje = "Tarifa agregada en memoria temporal (ID " + enteroATexto(t.idTarifa) + ")";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = res.codigoResultado + ": " + err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud actualizarTarifa(const TarifaPeaje& t) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPutDatos(
                "tarifas_peaje", t.idTarifa, serializarTarifaJson(t)
            );
            res = procesarEscrituraPersistente(st, "Actualizacion de tarifa");
        } else {
            string err;
            if (grafo.actualizarTarifa(t, err)) {
                res.exito = true;
                res.codigoResultado = "MODIFICACION_EXITOSA";
                res.mensaje = "Tarifa actualizada en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud eliminarTarifa(int idTarifa) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarDeleteDatos("tarifas_peaje", idTarifa);
            res = procesarEscrituraPersistente(st, "Eliminacion de tarifa");
        } else {
            string err;
            if (grafo.eliminarTarifaFisica(idTarifa, err)) {
                res.exito = true;
                res.codigoResultado = "ELIMINACION_EXITOSA";
                res.mensaje = "Tarifa eliminada en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud asociarPeajeTramo(const AsociacionTramoPeaje& tp) {
        ResultadoOperacionCrud res;
        string errLocal;
        if (!grafo.validarUnicidadPeajeEnTramo(tp.idTramo, tp.idPeaje, errLocal)) {
            res.codigoResultado = codigoDesdeErrorLocal(errLocal);
            res.mensaje = errLocal;
        } else if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPostDatos(
                "tramo_peajes", serializarTramoPeajeJson(tp)
            );
            res = procesarEscrituraPersistente(st, "Asociacion tramo-peaje");
        } else {
            if (grafo.asociarPeajeATramo(tp, errLocal)) {
                res.exito = true;
                res.codigoResultado = "REGISTRO_EXITOSO";
                res.mensaje = "Peaje asociado al tramo en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(errLocal);
                res.mensaje = errLocal;
            }
        }
        return res;
    }

    ResultadoOperacionCrud desasociarPeajeDeTramo(int idTramo, int idPeaje) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarDeleteTramoPeaje(idTramo, idPeaje);
            res = procesarEscrituraPersistente(st, "Desasociacion tramo-peaje");
        } else {
            string err;
            if (grafo.desasociarPeajeDeTramo(idTramo, idPeaje, err)) {
                res.exito = true;
                res.codigoResultado = "ELIMINACION_EXITOSA";
                res.mensaje = "Peaje desasociado del tramo en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud crearCombustible(const PrecioCombustible& c) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPostDatos(
                "combustibles", serializarCombustibleJson(c)
            );
            res = procesarEscrituraPersistente(st, "Registro de combustible");
        } else {
            string err;
            if (grafo.agregarCombustible(c, err)) {
                res.exito = true;
                res.codigoResultado = "REGISTRO_EXITOSO";
                res.mensaje = "Combustible agregado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = res.codigoResultado + ": " + err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud actualizarCombustible(const PrecioCombustible& c) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPutDatos(
                "combustibles", c.idCombustible, serializarCombustibleJson(c)
            );
            res = procesarEscrituraPersistente(st, "Actualizacion de combustible");
        } else {
            string err;
            if (grafo.actualizarCombustible(c, err)) {
                res.exito = true;
                res.codigoResultado = "MODIFICACION_EXITOSA";
                res.mensaje = "Combustible actualizado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud eliminarCombustible(int idCombustible) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarDeleteDatos("combustibles", idCombustible);
            res = procesarEscrituraPersistente(st, "Eliminacion de combustible");
        } else {
            string err;
            if (grafo.eliminarCombustibleFisico(idCombustible, err)) {
                res.exito = true;
                res.codigoResultado = "ELIMINACION_EXITOSA";
                res.mensaje = "Combustible eliminado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud crearPerfil(const PerfilVehicular& p) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPostDatos(
                "perfiles_vehiculares", serializarPerfilJson(p)
            );
            res = procesarEscrituraPersistente(st, "Registro de perfil vehicular");
        } else {
            string err;
            if (grafo.agregarPerfil(p, err)) {
                res.exito = true;
                res.codigoResultado = "REGISTRO_EXITOSO";
                res.mensaje = "Perfil vehicular agregado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = res.codigoResultado + ": " + err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud actualizarPerfil(const PerfilVehicular& p) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPutDatos(
                "perfiles_vehiculares", p.idPerfil, serializarPerfilJson(p)
            );
            res = procesarEscrituraPersistente(st, "Actualizacion de perfil vehicular");
        } else {
            string err;
            if (grafo.actualizarPerfil(p, err)) {
                res.exito = true;
                res.codigoResultado = "MODIFICACION_EXITOSA";
                res.mensaje = "Perfil vehicular actualizado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud cambiarEstadoPerfil(int idPerfil, bool nuevoActivo) {
        ResultadoOperacionCrud res;
        int idx = grafo.buscarIndicePerfil(idPerfil);
        if (idx == -1) {
            res.codigoResultado = "NO_ENCONTRADO";
            res.mensaje = "No se encontro: Perfil ID " + enteroATexto(idPerfil) + " inexistente";
        } else {
            PerfilVehicular copia = grafo.obtenerPerfiles()[static_cast<size_t>(idx)];
            copia.activo = nuevoActivo;
            res = actualizarPerfil(copia);
        }
        return res;
    }

    ResultadoOperacionCrud eliminarPerfil(int idPerfil) {
        ResultadoOperacionCrud res;
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarDeleteDatos("perfiles_vehiculares", idPerfil);
            res = procesarEscrituraPersistente(st, "Eliminacion de perfil vehicular");
        } else {
            string err;
            if (grafo.eliminarPerfilFisico(idPerfil, err)) {
                res.exito = true;
                res.codigoResultado = "ELIMINACION_EXITOSA";
                res.mensaje = "Perfil vehicular eliminado en memoria temporal";
            } else {
                res.codigoResultado = codigoDesdeErrorLocal(err);
                res.mensaje = err;
            }
        }
        return res;
    }

    ResultadoOperacionCrud registrarConsultaHistorial(const RegistroConsulta& consulta) {
        ResultadoOperacionCrud res;
        RegistroConsulta reg = consulta;
        if (reg.fechaHora.empty()) {
            reg.fechaHora = obtenerFechaHoraActualIso();
        }
        if (reg.idConsulta <= 0) {
            reg.idConsulta = grafo.obtenerSiguienteIdConsulta();
        }
        if (modoActual == MODO_PERSISTENTE) {
            EstadoSolicitudApi st = clienteHttp.enviarPostDatos(
                "historial_consultas", serializarConsultaJson(reg)
            );
            res = procesarEscrituraPersistente(st, "Registro de historial");
            if (!res.exito && res.codigoResultado == "DUPLICADO") {
                string dummy;
                recargarDesdeApiAhora(dummy);
                reg.idConsulta = grafo.obtenerSiguienteIdConsulta();
                st = clienteHttp.enviarPostDatos(
                    "historial_consultas", serializarConsultaJson(reg)
                );
                res = procesarEscrituraPersistente(st, "Registro de historial");
            }
        } else {
            grafo.agregarConsultaHistorial(reg);
            res.exito = true;
            res.codigoResultado = "REGISTRO_EXITOSO";
            res.mensaje = "Consulta almacenada en historial temporal";
        }
        return res;
    }

    // Opcion exclusiva de modo temporal: guarda paquete completo y permanece en modo temporal
    ResumenLoteGuardado guardarDatosDesdeTemporal() {
        ResumenLoteGuardado resumen;
        if (modoActual != MODO_TEMPORAL) {
            resumen.mensaje = "Guardar datos solo esta disponible en modo temporal";
        } else {
            bool fueLanzado = false;
            string msgBackend;
            if (clienteHttp.asegurarBackendDisponible(fueLanzado, msgBackend)) {
                resumen = clienteHttp.enviarLoteDatos(
                    grafo, tieneRevisionBaseTemporal, revisionBaseTemporal
                );
                if (resumen.exito && resumen.revisionDatos >= 0) {
                    tieneRevisionBaseTemporal = true;
                    revisionBaseTemporal = resumen.revisionDatos;
                }
                if (fueLanzado) {
                    clienteHttp.notificarEstadoInactivo();
                }
            } else {
                resumen.mensaje = msgBackend;
            }
        }
        return resumen;
    }

    void cerrarSesion() {
        monitor.detener();
        if (conectadoPersistente) {
            clienteHttp.notificarEstadoInactivo();
            conectadoPersistente = false;
        }
        modoActual = MODO_SIN_SELECCION;
    }
};

// ============================================================================
// SECCION 7: MOTOR ESTADISTICO DESCRIPTIVO (MERGESORT MANUAL C++98)
// ============================================================================

struct EstadisticasDescriptivas {
    size_t cantidad;
    double minimo;
    double maximo;
    double media;
    double mediana;
    double desviacionEstandar;

    EstadisticasDescriptivas()
        : cantidad(0), minimo(0.0), maximo(0.0), media(0.0),
          mediana(0.0), desviacionEstandar(0.0) {}
};

struct ItemRankingPeaje {
    int idPeaje;
    string nombre;
    string concesion;
    string categoria;
    double valorCop;

    ItemRankingPeaje() : idPeaje(0), valorCop(0.0) {}
};

struct ItemRankingRuta {
    int idOrigen;
    int idDestino;
    string nombreOrigen;
    string nombreDestino;
    int conteo;

    ItemRankingRuta() : idOrigen(0), idDestino(0), conteo(0) {}
};

struct ConteoAgrupado {
    string etiqueta;
    int conteo;

    ConteoAgrupado() : conteo(0) {}
};

struct ResumenEstadisticoRed {
    int totalCiudades;
    int ciudadesActivas;
    int totalCapitales;
    int totalIntersecciones;
    int conectadasTroncal;
    int conexionSecundaria;
    int sinConexionTerrestre;
    int totalTramos;
    int tramosActivos;
    int totalPeajes;
    int peajesActivos;
    int peajesConCoordenadas;
    int totalTarifas;
    int totalCombustibles;
    int perfilesActivos;
    int totalConsultas;

    int idVerticeReferenciaBfs;
    string nombreVerticeReferenciaBfs;
    ResultadoBFS conectividadBfs;

    string claseFisicaTarifas;
    int peajesConTarifaValida;
    int peajesPendientesOIncompletos;

    EstadisticasDescriptivas statsDistanciaTramos;
    EstadisticasDescriptivas statsTiempoTramos;
    EstadisticasDescriptivas statsTarifasCategoria;
    EstadisticasDescriptivas statsCostoTotalConsultas;
    EstadisticasDescriptivas statsDistanciaConsultas;

    double sumaCombustibleHistorialCop;
    double sumaPeajesHistorialCop;
    double sumaTotalHistorialCop;
    double porcentajeCombustible;
    double porcentajePeajes;

    vector<ItemRankingPeaje> topPeajesCostosos;
    vector<ConteoAgrupado> peajesPorDepartamento;
    vector<ConteoAgrupado> peajesPorConcesion;
    vector<ItemRankingRuta> topRutasConsultadas;

    ResumenEstadisticoRed()
        : totalCiudades(0), ciudadesActivas(0), totalCapitales(0),
          totalIntersecciones(0), conectadasTroncal(0), conexionSecundaria(0),
          sinConexionTerrestre(0), totalTramos(0), tramosActivos(0),
          totalPeajes(0), peajesActivos(0), peajesConCoordenadas(0),
          totalTarifas(0), totalCombustibles(0), perfilesActivos(0),
          totalConsultas(0), idVerticeReferenciaBfs(0),
          peajesConTarifaValida(0), peajesPendientesOIncompletos(0),
          sumaCombustibleHistorialCop(0.0), sumaPeajesHistorialCop(0.0),
          sumaTotalHistorialCop(0.0), porcentajeCombustible(0.0),
          porcentajePeajes(0.0) {}
};

// MergeSort manual O(n log n) en C++98 (sin std::sort)
void mergeSortDoblesRango(vector<double>& datos,
                          vector<double>& aux,
                          size_t izq,
                          size_t der) {
    if (izq < der) {
        size_t medio = izq + (der - izq) / 2;
        mergeSortDoblesRango(datos, aux, izq, medio);
        mergeSortDoblesRango(datos, aux, medio + 1, der);

        size_t i = izq;
        size_t j = medio + 1;
        size_t k = izq;
        while (i <= medio && j <= der) {
            if (datos[i] <= datos[j]) {
                aux[k] = datos[i];
                i = i + 1;
            } else {
                aux[k] = datos[j];
                j = j + 1;
            }
            k = k + 1;
        }
        while (i <= medio) {
            aux[k] = datos[i];
            i = i + 1;
            k = k + 1;
        }
        while (j <= der) {
            aux[k] = datos[j];
            j = j + 1;
            k = k + 1;
        }
        size_t p = izq;
        while (p <= der) {
            datos[p] = aux[p];
            p = p + 1;
        }
    }
}

void mergeSortDobles(vector<double>& datos) {
    if (datos.size() > 1) {
        vector<double> aux(datos.size(), 0.0);
        mergeSortDoblesRango(datos, aux, 0, datos.size() - 1);
    }
}

void mergeSortPeajesDescRango(vector<ItemRankingPeaje>& datos,
                              vector<ItemRankingPeaje>& aux,
                              size_t izq,
                              size_t der) {
    if (izq < der) {
        size_t medio = izq + (der - izq) / 2;
        mergeSortPeajesDescRango(datos, aux, izq, medio);
        mergeSortPeajesDescRango(datos, aux, medio + 1, der);

        size_t i = izq;
        size_t j = medio + 1;
        size_t k = izq;
        while (i <= medio && j <= der) {
            bool tomarIzq = (datos[i].valorCop > datos[j].valorCop) ||
                            (fabs(datos[i].valorCop - datos[j].valorCop) <= 1e-9 &&
                             datos[i].idPeaje <= datos[j].idPeaje);
            if (tomarIzq) {
                aux[k] = datos[i];
                i = i + 1;
            } else {
                aux[k] = datos[j];
                j = j + 1;
            }
            k = k + 1;
        }
        while (i <= medio) {
            aux[k] = datos[i];
            i = i + 1;
            k = k + 1;
        }
        while (j <= der) {
            aux[k] = datos[j];
            j = j + 1;
            k = k + 1;
        }
        size_t p = izq;
        while (p <= der) {
            datos[p] = aux[p];
            p = p + 1;
        }
    }
}

void mergeSortPeajesDesc(vector<ItemRankingPeaje>& datos) {
    if (datos.size() > 1) {
        vector<ItemRankingPeaje> aux(datos.size());
        mergeSortPeajesDescRango(datos, aux, 0, datos.size() - 1);
    }
}

void mergeSortRutasDescRango(vector<ItemRankingRuta>& datos,
                             vector<ItemRankingRuta>& aux,
                             size_t izq,
                             size_t der) {
    if (izq < der) {
        size_t medio = izq + (der - izq) / 2;
        mergeSortRutasDescRango(datos, aux, izq, medio);
        mergeSortRutasDescRango(datos, aux, medio + 1, der);

        size_t i = izq;
        size_t j = medio + 1;
        size_t k = izq;
        while (i <= medio && j <= der) {
            bool tomarIzq = (datos[i].conteo > datos[j].conteo) ||
                            (datos[i].conteo == datos[j].conteo &&
                             (datos[i].idOrigen < datos[j].idOrigen ||
                              (datos[i].idOrigen == datos[j].idOrigen &&
                               datos[i].idDestino <= datos[j].idDestino)));
            if (tomarIzq) {
                aux[k] = datos[i];
                i = i + 1;
            } else {
                aux[k] = datos[j];
                j = j + 1;
            }
            k = k + 1;
        }
        while (i <= medio) {
            aux[k] = datos[i];
            i = i + 1;
            k = k + 1;
        }
        while (j <= der) {
            aux[k] = datos[j];
            j = j + 1;
            k = k + 1;
        }
        size_t p = izq;
        while (p <= der) {
            datos[p] = aux[p];
            p = p + 1;
        }
    }
}

void mergeSortRutasDesc(vector<ItemRankingRuta>& datos) {
    if (datos.size() > 1) {
        vector<ItemRankingRuta> aux(datos.size());
        mergeSortRutasDescRango(datos, aux, 0, datos.size() - 1);
    }
}

void mergeSortConteosDescRango(vector<ConteoAgrupado>& datos,
                               vector<ConteoAgrupado>& aux,
                               size_t izq,
                               size_t der) {
    if (izq < der) {
        size_t medio = izq + (der - izq) / 2;
        mergeSortConteosDescRango(datos, aux, izq, medio);
        mergeSortConteosDescRango(datos, aux, medio + 1, der);

        size_t i = izq;
        size_t j = medio + 1;
        size_t k = izq;
        while (i <= medio && j <= der) {
            bool tomarIzq = (datos[i].conteo > datos[j].conteo) ||
                            (datos[i].conteo == datos[j].conteo &&
                             datos[i].etiqueta <= datos[j].etiqueta);
            if (tomarIzq) {
                aux[k] = datos[i];
                i = i + 1;
            } else {
                aux[k] = datos[j];
                j = j + 1;
            }
            k = k + 1;
        }
        while (i <= medio) {
            aux[k] = datos[i];
            i = i + 1;
            k = k + 1;
        }
        while (j <= der) {
            aux[k] = datos[j];
            j = j + 1;
            k = k + 1;
        }
        size_t p = izq;
        while (p <= der) {
            datos[p] = aux[p];
            p = p + 1;
        }
    }
}

void mergeSortConteosDesc(vector<ConteoAgrupado>& datos) {
    if (datos.size() > 1) {
        vector<ConteoAgrupado> aux(datos.size());
        mergeSortConteosDescRango(datos, aux, 0, datos.size() - 1);
    }
}

void acumularConteoPorEtiqueta(vector<ConteoAgrupado>& lista, const string& etiqueta) {
    string clave = recortarEspacios(etiqueta);
    if (clave.empty()) {
        clave = "SIN_DATO";
    }
    int pos = -1;
    size_t i = 0;
    while (i < lista.size() && pos == -1) {
        if (lista[i].etiqueta == clave) {
            pos = static_cast<int>(i);
        }
        i = i + 1;
    }
    if (pos == -1) {
        ConteoAgrupado nuevo;
        nuevo.etiqueta = clave;
        nuevo.conteo = 1;
        lista.push_back(nuevo);
    } else {
        lista[static_cast<size_t>(pos)].conteo = lista[static_cast<size_t>(pos)].conteo + 1;
    }
}

EstadisticasDescriptivas calcularEstadisticasDescriptivas(const vector<double>& muestra) {
    EstadisticasDescriptivas est;
    est.cantidad = muestra.size();
    if (!muestra.empty()) {
        vector<double> ordenada = muestra;
        mergeSortDobles(ordenada);
        est.minimo = ordenada[0];
        est.maximo = ordenada[ordenada.size() - 1];

        double suma = 0.0;
        size_t i = 0;
        while (i < ordenada.size()) {
            suma = suma + ordenada[i];
            i = i + 1;
        }
        est.media = suma / static_cast<double>(ordenada.size());

        size_t n = ordenada.size();
        if ((n % 2) == 1) {
            est.mediana = ordenada[n / 2];
        } else {
            est.mediana = (ordenada[(n / 2) - 1] + ordenada[n / 2]) / 2.0;
        }

        double sumaVar = 0.0;
        size_t j = 0;
        while (j < ordenada.size()) {
            double diff = ordenada[j] - est.media;
            sumaVar = sumaVar + (diff * diff);
            j = j + 1;
        }
        est.desviacionEstandar = sqrt(sumaVar / static_cast<double>(n));
    }
    return est;
}

ResumenEstadisticoRed calcularResumenEstadistico(const GrafoVial& grafo,
                                                 const string& claseFisicaReferencia) {
    ResumenEstadisticoRed res;
    if (esClaseFisicaValida(claseFisicaReferencia)) {
        res.claseFisicaTarifas = claseFisicaReferencia;
    } else {
        res.claseFisicaTarifas = "LIVIANO_2E";
    }

    const vector<Ciudad>& ciudades = grafo.obtenerCiudades();
    res.totalCiudades = static_cast<int>(ciudades.size());
    int idCapitalRef = 0;
    size_t i = 0;
    while (i < ciudades.size()) {
        const Ciudad& c = ciudades[i];
        if (c.activo) {
            res.ciudadesActivas = res.ciudadesActivas + 1;
            if (idCapitalRef == 0 && c.tipoVertice == "CAPITAL") {
                idCapitalRef = c.idCiudad;
            }
        }
        if (c.tipoVertice == "CAPITAL") {
            res.totalCapitales = res.totalCapitales + 1;
        } else {
            res.totalIntersecciones = res.totalIntersecciones + 1;
        }
        if (c.estadoConectividad == "CONECTADA_TRONCAL") {
            res.conectadasTroncal = res.conectadasTroncal + 1;
        } else if (c.estadoConectividad == "CONEXION_SECUNDARIA") {
            res.conexionSecundaria = res.conexionSecundaria + 1;
        } else if (c.estadoConectividad == "SIN_CONEXION_TERRESTRE") {
            res.sinConexionTerrestre = res.sinConexionTerrestre + 1;
        }
        i = i + 1;
    }

    int idxBog = grafo.buscarIndiceCiudad(11001);
    if (idxBog != -1 && ciudades[static_cast<size_t>(idxBog)].activo) {
        res.idVerticeReferenciaBfs = 11001;
    } else if (idCapitalRef != 0) {
        res.idVerticeReferenciaBfs = idCapitalRef;
    } else {
        size_t cIdx = 0;
        while (cIdx < ciudades.size() && res.idVerticeReferenciaBfs == 0) {
            if (ciudades[cIdx].activo) {
                res.idVerticeReferenciaBfs = ciudades[cIdx].idCiudad;
            }
            cIdx = cIdx + 1;
        }
    }
    if (res.idVerticeReferenciaBfs != 0) {
        res.nombreVerticeReferenciaBfs = grafo.obtenerNombreCiudadPorId(res.idVerticeReferenciaBfs);
        res.conectividadBfs = ejecutarBFSConectividad(grafo, res.idVerticeReferenciaBfs);
    }

    const vector<AristaVial>& tramos = grafo.obtenerTramos();
    res.totalTramos = static_cast<int>(tramos.size());
    vector<double> distanciasTramos;
    vector<double> tiemposTramos;
    i = 0;
    while (i < tramos.size()) {
        if (tramos[i].activo) {
            res.tramosActivos = res.tramosActivos + 1;
            distanciasTramos.push_back(tramos[i].distanciaKm);
            tiemposTramos.push_back(tramos[i].tiempoEstimadoMin);
        }
        i = i + 1;
    }
    res.statsDistanciaTramos = calcularEstadisticasDescriptivas(distanciasTramos);
    res.statsTiempoTramos = calcularEstadisticasDescriptivas(tiemposTramos);

    const vector<Peaje>& peajes = grafo.obtenerPeajes();
    res.totalPeajes = static_cast<int>(peajes.size());
    res.totalTarifas = static_cast<int>(grafo.obtenerTarifas().size());
    vector<double> valoresTarifas;
    vector<ItemRankingPeaje> rankingPeajes;
    i = 0;
    while (i < peajes.size()) {
        const Peaje& pj = peajes[i];
        if (pj.tieneCoordenadas) {
            res.peajesConCoordenadas = res.peajesConCoordenadas + 1;
        }
        if (pj.activo) {
            res.peajesActivos = res.peajesActivos + 1;
            acumularConteoPorEtiqueta(res.peajesPorDepartamento, pj.departamento);
            acumularConteoPorEtiqueta(res.peajesPorConcesion, pj.concesion);

            ResolucionTarifaPeaje resol = resolverTarifaPeajeEnGrafo(
                grafo, pj.idPeaje, res.claseFisicaTarifas
            );
            if (resol.tarifaDisponible &&
                resol.estadoEvidencia != EVIDENCIA_NO_VERIFICADA) {
                res.peajesConTarifaValida = res.peajesConTarifaValida + 1;
                valoresTarifas.push_back(resol.valorCop);
                ItemRankingPeaje item;
                item.idPeaje = pj.idPeaje;
                item.nombre = pj.nombre;
                item.concesion = pj.concesion;
                item.categoria = resol.categoriaResuelta;
                item.valorCop = resol.valorCop;
                rankingPeajes.push_back(item);
            } else {
                res.peajesPendientesOIncompletos = res.peajesPendientesOIncompletos + 1;
            }
        }
        i = i + 1;
    }
    res.statsTarifasCategoria = calcularEstadisticasDescriptivas(valoresTarifas);
    mergeSortPeajesDesc(rankingPeajes);
    mergeSortConteosDesc(res.peajesPorDepartamento);
    mergeSortConteosDesc(res.peajesPorConcesion);
    size_t maxTopPeajes = rankingPeajes.size();
    if (maxTopPeajes > 5) {
        maxTopPeajes = 5;
    }
    i = 0;
    while (i < maxTopPeajes) {
        res.topPeajesCostosos.push_back(rankingPeajes[i]);
        i = i + 1;
    }

    res.totalCombustibles = static_cast<int>(grafo.obtenerCombustibles().size());
    const vector<PerfilVehicular>& perfiles = grafo.obtenerPerfiles();
    i = 0;
    while (i < perfiles.size()) {
        if (perfiles[i].activo) {
            res.perfilesActivos = res.perfilesActivos + 1;
        }
        i = i + 1;
    }

    const vector<RegistroConsulta>& hist = grafo.obtenerHistorial();
    res.totalConsultas = static_cast<int>(hist.size());
    vector<double> costosHist;
    vector<double> distanciasHist;
    vector<ItemRankingRuta> conteoRutas;
    i = 0;
    while (i < hist.size()) {
        const RegistroConsulta& h = hist[i];
        costosHist.push_back(h.costoTotalCop);
        distanciasHist.push_back(h.distanciaKm);
        res.sumaCombustibleHistorialCop = res.sumaCombustibleHistorialCop + h.costoCombCop;
        res.sumaPeajesHistorialCop = res.sumaPeajesHistorialCop + h.costoPeajesCop;
        res.sumaTotalHistorialCop = res.sumaTotalHistorialCop + h.costoTotalCop;

        int posRuta = -1;
        size_t rIdx = 0;
        while (rIdx < conteoRutas.size() && posRuta == -1) {
            if (conteoRutas[rIdx].idOrigen == h.idOrigen &&
                conteoRutas[rIdx].idDestino == h.idDestino) {
                posRuta = static_cast<int>(rIdx);
            }
            rIdx = rIdx + 1;
        }
        if (posRuta == -1) {
            ItemRankingRuta itemR;
            itemR.idOrigen = h.idOrigen;
            itemR.idDestino = h.idDestino;
            itemR.nombreOrigen = grafo.obtenerNombreCiudadPorId(h.idOrigen);
            itemR.nombreDestino = grafo.obtenerNombreCiudadPorId(h.idDestino);
            itemR.conteo = 1;
            conteoRutas.push_back(itemR);
        } else {
            conteoRutas[static_cast<size_t>(posRuta)].conteo =
                conteoRutas[static_cast<size_t>(posRuta)].conteo + 1;
        }
        i = i + 1;
    }
    res.statsCostoTotalConsultas = calcularEstadisticasDescriptivas(costosHist);
    res.statsDistanciaConsultas = calcularEstadisticasDescriptivas(distanciasHist);

    double baseDistrib = res.sumaCombustibleHistorialCop + res.sumaPeajesHistorialCop;
    if (baseDistrib > 0.0) {
        res.porcentajeCombustible = (res.sumaCombustibleHistorialCop / baseDistrib) * 100.0;
        res.porcentajePeajes = (res.sumaPeajesHistorialCop / baseDistrib) * 100.0;
    }

    mergeSortRutasDesc(conteoRutas);
    size_t maxTopRutas = conteoRutas.size();
    if (maxTopRutas > 5) {
        maxTopRutas = 5;
    }
    i = 0;
    while (i < maxTopRutas) {
        res.topRutasConsultadas.push_back(conteoRutas[i]);
        i = i + 1;
    }

    return res;
}

// ============================================================================
// SECCION 8: IDENTIDAD VISUAL, PALETA, CONSOLERENDERER Y MENUS CRUD
// (Estrictamente desacoplada de SQLite, WinHTTP y nucleo algoritmico)
// ============================================================================

namespace PaletaColores {
    static const WORD COLOR_BASE = 0xF0;               // Fondo blanco brillante, texto negro
    static const WORD COLOR_ENCABEZADO = 0x1F;         // Fondo azul oscuro, texto blanco brillante
    static const WORD COLOR_MARCO_TITULO = 0xF1;       // Fondo blanco brillante, texto azul oscuro
    static const WORD COLOR_MENU_CLAVE = 0xF3;         // Fondo blanco brillante, texto cian oscuro
    static const WORD COLOR_DESTACADO_ETIQUETA = 0x3F; // Fondo cian oscuro, texto blanco brillante
    static const WORD COLOR_DESTACADO_CIFRA = 0xF1;    // Fondo blanco brillante, texto azul oscuro
    static const WORD COLOR_EXITO = 0xF2;              // Fondo blanco brillante, texto verde oscuro
    static const WORD COLOR_ADVERTENCIA = 0xE0;        // Fondo amarillo claro, texto negro
    static const WORD COLOR_ERROR_TEXTO = 0xF4;        // Fondo blanco brillante, texto rojo oscuro
    static const WORD COLOR_ERROR_BANNER = 0x4F;       // Fondo rojo oscuro, texto blanco brillante
    static const WORD COLOR_PIE = 0xF8;                // Fondo blanco brillante, texto gris oscuro
}

class ConsoleRenderer {
private:
    HANDLE hConsola;
    WORD atributosOriginales;
    UINT cpSalidaOriginal;
    UINT cpEntradaOriginal;
    bool estadoOriginalCapturado;
    bool tieneConsolaReal;
    bool modoUnicode;
    bool pausaInteractivaActiva;

    ConsoleRenderer(const ConsoleRenderer&);
    ConsoleRenderer& operator=(const ConsoleRenderer&);

    void aplicarAtributo(WORD atributo) const {
        if (hConsola != INVALID_HANDLE_VALUE && hConsola != NULL) {
            SetConsoleTextAttribute(hConsola, atributo);
        }
    }

    string repetirCaracter(char ch, size_t cantidad) const {
        string s;
        size_t i = 0;
        while (i < cantidad) {
            s.push_back(ch);
            i = i + 1;
        }
        return s;
    }

    string repetirSegmento(const string& seg, size_t veces) const {
        string s;
        size_t i = 0;
        while (i < veces) {
            s += seg;
            i = i + 1;
        }
        return s;
    }

    string ajustarColumnaUtf8(const string& texto, size_t ancho) const {
        string recortado = truncarUtf8(texto, ancho);
        size_t vis = longitudVisualUtf8(recortado);
        if (vis < ancho) {
            recortado += repetirCaracter(' ', ancho - vis);
        }
        return recortado;
    }

public:
    ConsoleRenderer()
        : hConsola(INVALID_HANDLE_VALUE),
          atributosOriginales(PaletaColores::COLOR_BASE),
          cpSalidaOriginal(65001),
          cpEntradaOriginal(850),
          estadoOriginalCapturado(false),
          tieneConsolaReal(false),
          modoUnicode(true),
          pausaInteractivaActiva(true) {}

    ~ConsoleRenderer() {
        restaurarConsolaOriginal();
    }

    void inicializar(bool limpiarYColorF0, bool habilitarPausaInteractiva) {
        pausaInteractivaActiva = habilitarPausaInteractiva;
        if (!estadoOriginalCapturado) {
            hConsola = GetStdHandle(STD_OUTPUT_HANDLE);
            cpSalidaOriginal = GetConsoleOutputCP();
            cpEntradaOriginal = GetConsoleCP();
            CONSOLE_SCREEN_BUFFER_INFO csbi;
            if (hConsola != INVALID_HANDLE_VALUE && hConsola != NULL &&
                GetConsoleScreenBufferInfo(hConsola, &csbi) == TRUE) {
                atributosOriginales = csbi.wAttributes;
                tieneConsolaReal = true;
            }
            estadoOriginalCapturado = true;
        }
        SetConsoleOutputCP(65001);
        SetConsoleCP(65001);
        if (limpiarYColorF0) {
            system("color F0");
            system("cls");
        }
        restaurarColorBase();
    }

    // Mecanismo 1 de doble restauracion: regresa al color base 0xF0 tras cada bloque
    void restaurarColorBase() const {
        aplicarAtributo(PaletaColores::COLOR_BASE);
    }

    // Mecanismo 2 de doble restauracion: devuelve consola y codepages previos al salir
    void restaurarConsolaOriginal() {
        if (estadoOriginalCapturado) {
            if (tieneConsolaReal && hConsola != INVALID_HANDLE_VALUE && hConsola != NULL) {
                SetConsoleTextAttribute(hConsola, atributosOriginales);
            }
            SetConsoleOutputCP(cpSalidaOriginal);
            SetConsoleCP(cpEntradaOriginal);
        }
    }

    bool obtenerModoUnicode() const { return modoUnicode; }
    bool obtenerTieneConsolaReal() const { return tieneConsolaReal; }

    void alternarModoUnicode() {
        modoUnicode = !modoUnicode;
    }

    void consultarDimensionesConsola(int& columnasOut, int& filasOut) const {
        columnasOut = CONSOLA_ANCHO_MIN;
        filasOut = CONSOLA_ALTO_MIN;
        CONSOLE_SCREEN_BUFFER_INFO csbi;
        if (hConsola != INVALID_HANDLE_VALUE && hConsola != NULL &&
            GetConsoleScreenBufferInfo(hConsola, &csbi) == TRUE) {
            columnasOut = static_cast<int>(csbi.srWindow.Right - csbi.srWindow.Left + 1);
            filasOut = static_cast<int>(csbi.srWindow.Bottom - csbi.srWindow.Top + 1);
        }
    }

    bool ventanaBajoMinimoRecomendado(int& colsOut, int& filasOut) const {
        consultarDimensionesConsola(colsOut, filasOut);
        return (colsOut < CONSOLA_ANCHO_MIN || filasOut < CONSOLA_ALTO_MIN);
    }

    void limpiarPantalla() const {
        if (pausaInteractivaActiva) {
            system("color F0");
            system("cls");
        }
        restaurarColorBase();
    }

    void escribirConColor(const string& texto, WORD color) const {
        aplicarAtributo(color);
        cout << texto;
        restaurarColorBase();
    }

    void escribirEn(SHORT x, SHORT y, const string& texto, WORD color) const {
        if (tieneConsolaReal) {
            gotoxy(x, y);
        }
        escribirConColor(texto, color);
        if (!tieneConsolaReal) {
            cout << endl;
        }
    }

    void dibujarSeparador(int ancho) const {
        string ch = "-";
        if (modoUnicode) {
            ch = "\xE2\x94\x80"; // UTF-8 U+2500
        }
        escribirConColor(repetirSegmento(ch, static_cast<size_t>(ancho)) + "\n",
                         PaletaColores::COLOR_MARCO_TITULO);
    }

    void dibujarSeparadorEn(SHORT x, SHORT y, int ancho) const {
        string ch = "-";
        if (modoUnicode) {
            ch = "\xE2\x94\x80";
        }
        escribirEn(x, y, repetirSegmento(ch, static_cast<size_t>(ancho)),
                   PaletaColores::COLOR_MARCO_TITULO);
    }

    void dibujarEncabezadoPantalla(const string& tituloModulo,
                                   const string& subtitulo,
                                   const string& modoSesion,
                                   const string& resumenRegistros,
                                   const string& avisoEstado) const {
        int anchoMarco = 96;
        string tituloBar = "  PERA | " + tituloModulo + "   [" + modoSesion + "]";
        string barraSuperior = ajustarColumnaUtf8(tituloBar, static_cast<size_t>(anchoMarco));
        string barraCtx = ajustarColumnaUtf8("  " + subtitulo + " | " + resumenRegistros,
                                             static_cast<size_t>(anchoMarco));

        escribirEn(0, 0, barraSuperior, PaletaColores::COLOR_ENCABEZADO);
        escribirEn(0, 1, barraCtx, PaletaColores::COLOR_MARCO_TITULO);
        dibujarSeparadorEn(0, 2, anchoMarco);

        int cols = 0;
        int filas = 0;
        bool ventanaPequena = ventanaBajoMinimoRecomendado(cols, filas);
        if (ventanaPequena) {
            string advVentana = "  AVISO: Consola " + enteroATexto(cols) + "x" +
                                enteroATexto(filas) + " (recomendado >= " +
                                enteroATexto(CONSOLA_ANCHO_MIN) + "x" +
                                enteroATexto(CONSOLA_ALTO_MIN) + ")";
            escribirEn(0, 3,
                       ajustarColumnaUtf8(advVentana, static_cast<size_t>(anchoMarco)),
                       PaletaColores::COLOR_ADVERTENCIA);
        } else if (!avisoEstado.empty()) {
            escribirEn(0, 3,
                       ajustarColumnaUtf8("  " + avisoEstado, static_cast<size_t>(anchoMarco)),
                       PaletaColores::COLOR_ADVERTENCIA);
        } else {
            string modoTxt = "ASCII respaldo";
            if (modoUnicode) {
                modoTxt = "Unicode";
            }
            escribirEn(0, 3,
                       ajustarColumnaUtf8("  Modo visual: " + modoTxt,
                           static_cast<size_t>(anchoMarco)),
                       PaletaColores::COLOR_PIE);
        }
        if (tieneConsolaReal) {
            gotoxy(0, 4);
        }
    }

    void dibujarMarcoPanel(SHORT x, SHORT y, int ancho, int alto, const string& titulo) const {
        string esqSI = "+";
        string esqSD = "+";
        string esqII = "+";
        string esqID = "+";
        string hor = "-";
        string ver = "|";
        if (modoUnicode) {
            esqSI = "\xE2\x94\x8C"; // ┌
            esqSD = "\xE2\x94\x90"; // ┐
            esqII = "\xE2\x94\x94"; // └
            esqID = "\xE2\x94\x98"; // ┘
            hor = "\xE2\x94\x80";   // ─
            ver = "\xE2\x94\x82";   // │
        }
        int interior = ancho - 2;
        if (interior < 4) {
            interior = 4;
        }
        string cabeceraTitulo = " " + titulo + " ";
        cabeceraTitulo = truncarUtf8(cabeceraTitulo, static_cast<size_t>(interior));
        size_t lenTitulo = longitudVisualUtf8(cabeceraTitulo);
        size_t restoHor = static_cast<size_t>(interior) - lenTitulo;
        string bordeSup = esqSI + cabeceraTitulo +
                          repetirSegmento(hor, restoHor) + esqSD;
        escribirEn(x, y, bordeSup, PaletaColores::COLOR_MARCO_TITULO);

        int r = 1;
        while (r < alto - 1) {
            escribirEn(x, static_cast<SHORT>(y + r), ver, PaletaColores::COLOR_MARCO_TITULO);
            escribirEn(static_cast<SHORT>(x + ancho - 1),
                       static_cast<SHORT>(y + r), ver, PaletaColores::COLOR_MARCO_TITULO);
            r = r + 1;
        }
        string bordeInf = esqII + repetirSegmento(hor, static_cast<size_t>(interior)) + esqID;
        escribirEn(x, static_cast<SHORT>(y + alto - 1), bordeInf, PaletaColores::COLOR_MARCO_TITULO);
    }

    void dibujarFilaTabla(SHORT xInicial,
                          SHORT y,
                          const vector<int>& anchos,
                          const vector<string>& celdas,
                          WORD colorTexto) const {
        SHORT xCursor = xInicial;
        size_t c = 0;
        while (c < anchos.size()) {
            string txt = "";
            if (c < celdas.size()) {
                txt = celdas[c];
            }
            int anchoCol = anchos[c];
            if (anchoCol < 2) {
                anchoCol = 2;
            }
            string celdaFmt = ajustarColumnaUtf8(txt, static_cast<size_t>(anchoCol));
            if (tieneConsolaReal) {
                gotoxy(xCursor, y);
            }
            escribirConColor(celdaFmt, colorTexto);
            if (!tieneConsolaReal && (c + 1) < anchos.size()) {
                cout << " | ";
            }
            xCursor = static_cast<SHORT>(xCursor + anchoCol + 1);
            c = c + 1;
        }
        if (!tieneConsolaReal) {
            cout << endl;
        }
    }

    void mostrarOpcionMenu(SHORT x, SHORT y, const string& tecla, const string& descripcion) const {
        if (tieneConsolaReal) {
            gotoxy(x, y);
        }
        escribirConColor("[" + tecla + "] ", PaletaColores::COLOR_MENU_CLAVE);
        escribirConColor(descripcion, PaletaColores::COLOR_BASE);
        if (!tieneConsolaReal) {
            cout << endl;
        }
    }

    void mostrarBadge(const string& etiqueta, WORD color) const {
        escribirConColor(" " + etiqueta + " ", color);
    }

    void mostrarKpi(SHORT x, SHORT y, const string& etiqueta, const string& valor) const {
        if (tieneConsolaReal) {
            gotoxy(x, y);
        }
        escribirConColor(etiqueta + ": ", PaletaColores::COLOR_MARCO_TITULO);
        escribirConColor(valor, PaletaColores::COLOR_DESTACADO_CIFRA);
        if (!tieneConsolaReal) {
            cout << endl;
        }
    }

    void mostrarExito(const string& msg) const {
        escribirConColor("[OK] " + msg + "\n", PaletaColores::COLOR_EXITO);
    }

    void mostrarAdvertencia(const string& msg) const {
        escribirConColor(" [AVISO] " + msg + " ", PaletaColores::COLOR_ADVERTENCIA);
        cout << endl;
    }

    void mostrarError(const string& msg) const {
        escribirConColor("[ERROR] " + msg + "\n", PaletaColores::COLOR_ERROR_TEXTO);
    }

    void mostrarErrorCritico(const string& msg) const {
        escribirConColor(" [CRITICO] " + msg + " ", PaletaColores::COLOR_ERROR_BANNER);
        cout << endl;
    }

    void dibujarPie(const string& texto) const {
        dibujarSeparador(96);
        escribirConColor("  " + texto + "\n", PaletaColores::COLOR_PIE);
    }

    void pausar(const string& mensaje) const {
        cout << endl;
        dibujarPie(mensaje);
        if (pausaInteractivaActiva) {
            getch();
        }
    }

    void dibujarMuestraPaleta(SHORT yInicio) const {
        escribirEn(2, yInicio, "Verificacion de PaletaColores (sobre fondo 0xF0):",
                   PaletaColores::COLOR_MARCO_TITULO);
        escribirEn(2, static_cast<SHORT>(yInicio + 1),
                   " COLOR_BASE (0xF0): texto principal y tablas ", PaletaColores::COLOR_BASE);
        escribirEn(2, static_cast<SHORT>(yInicio + 2),
                   " COLOR_ENCABEZADO (0x1F): barra superior PERA ", PaletaColores::COLOR_ENCABEZADO);
        escribirEn(2, static_cast<SHORT>(yInicio + 3),
                   " COLOR_MENU_CLAVE (0xF3): claves de navegacion ", PaletaColores::COLOR_MENU_CLAVE);
        escribirEn(2, static_cast<SHORT>(yInicio + 4),
                   " COLOR_DESTACADO_ETIQUETA (0x3F): badge optimo ", PaletaColores::COLOR_DESTACADO_ETIQUETA);
        escribirEn(2, static_cast<SHORT>(yInicio + 5),
                   " COLOR_EXITO (0xF2): operaciones exitosas ", PaletaColores::COLOR_EXITO);
        escribirEn(2, static_cast<SHORT>(yInicio + 6),
                   " COLOR_ADVERTENCIA (0xE0): COSTO_INCOMPLETO / pendientes ", PaletaColores::COLOR_ADVERTENCIA);
        escribirEn(2, static_cast<SHORT>(yInicio + 7),
                   " COLOR_ERROR_TEXTO (0xF4): validacion / restriccion ", PaletaColores::COLOR_ERROR_TEXTO);
        escribirEn(2, static_cast<SHORT>(yInicio + 8),
                   " COLOR_ERROR_BANNER (0x4F): fallo critico ", PaletaColores::COLOR_ERROR_BANNER);
        escribirEn(2, static_cast<SHORT>(yInicio + 9),
                   " COLOR_PIE (0xF8): pie e indicaciones ", PaletaColores::COLOR_PIE);
        restaurarColorBase();
    }

    // Lectores seguros basados en getline(cin, ...) sin ciclos infinitos
    string leerLinea(const string& prompt, bool permitirVacio) const {
        string resultado;
        bool valido = false;
        while (!valido) {
            cout << prompt;
            string entrada;
            if (!getline(cin, entrada)) {
                cin.clear();
                valido = true;
            } else {
                string limpia = recortarEspacios(entrada);
                if (!limpia.empty() || permitirVacio) {
                    resultado = limpia;
                    valido = true;
                } else {
                    mostrarError("Este campo no puede quedar vacio.");
                }
            }
        }
        return resultado;
    }

    string leerLineaConDefecto(const string& prompt, const string& valorActual) const {
        cout << prompt << " [Actual: " << valorActual << " | Enter conserva]: ";
        string entrada;
        string salida = valorActual;
        if (!getline(cin, entrada)) {
            cin.clear();
        } else {
            string limpia = recortarEspacios(entrada);
            if (!limpia.empty()) {
                salida = limpia;
            }
        }
        return salida;
    }

    bool leerEntero(const string& prompt, int& salida) const {
        bool ok = false;
        bool continuar = true;
        while (continuar) {
            cout << prompt;
            string entrada;
            if (!getline(cin, entrada)) {
                cin.clear();
                continuar = false;
            } else {
                string limpia = recortarEspacios(entrada);
                int temp = 0;
                if (limpia.empty()) {
                    mostrarError("La entrada no puede quedar vacia. Ingrese un numero entero valido.");
                } else if (textoAEntero(limpia, temp)) {
                    salida = temp;
                    ok = true;
                    continuar = false;
                } else {
                    mostrarError("Ingrese un numero entero valido.");
                }
            }
        }
        return ok;
    }

    bool leerEnteroEnRango(const string& prompt, int minimo, int maximo, int& salida) const {
        bool ok = false;
        bool continuar = true;
        while (continuar) {
            int temp = 0;
            if (!leerEntero(prompt, temp)) {
                continuar = false;
            } else if (temp >= minimo && temp <= maximo) {
                salida = temp;
                ok = true;
                continuar = false;
            } else {
                mostrarError("El valor debe estar entre " + enteroATexto(minimo) +
                             " y " + enteroATexto(maximo) + ".");
            }
        }
        return ok;
    }

    int leerEnteroConDefecto(const string& prompt, int valorActual) const {
        int salida = valorActual;
        bool continuar = true;
        while (continuar) {
            cout << prompt << " [Actual: " << valorActual << " | Enter conserva]: ";
            string entrada;
            if (!getline(cin, entrada)) {
                cin.clear();
                continuar = false;
            } else {
                string limpia = recortarEspacios(entrada);
                if (limpia.empty()) {
                    continuar = false;
                } else {
                    int temp = 0;
                    if (textoAEntero(limpia, temp)) {
                        salida = temp;
                        continuar = false;
                    } else {
                        mostrarError("Ingrese un entero valido o presione Enter.");
                    }
                }
            }
        }
        return salida;
    }

    bool leerDoble(const string& prompt, double& salida) const {
        bool ok = false;
        bool continuar = true;
        while (continuar) {
            cout << prompt;
            string entrada;
            if (!getline(cin, entrada)) {
                cin.clear();
                continuar = false;
            } else {
                string limpia = recortarEspacios(entrada);
                double temp = 0.0;
                if (limpia.empty()) {
                    mostrarError("La entrada no puede quedar vacia. Ingrese un numero decimal valido.");
                } else if (textoADoble(limpia, temp)) {
                    salida = temp;
                    ok = true;
                    continuar = false;
                } else {
                    mostrarError("Ingrese un numero decimal valido (use punto '.' como separador).");
                }
            }
        }
        return ok;
    }

    double leerDobleConDefecto(const string& prompt, double valorActual, int decimales) const {
        double salida = valorActual;
        bool continuar = true;
        while (continuar) {
            cout << prompt << " [Actual: " << dobleATexto(valorActual, decimales)
                 << " | Enter conserva]: ";
            string entrada;
            if (!getline(cin, entrada)) {
                cin.clear();
                continuar = false;
            } else {
                string limpia = recortarEspacios(entrada);
                if (limpia.empty()) {
                    continuar = false;
                } else {
                    double temp = 0.0;
                    if (textoADoble(limpia, temp)) {
                        salida = temp;
                        continuar = false;
                    } else {
                        mostrarError("Ingrese un decimal valido (use '.') o Enter.");
                    }
                }
            }
        }
        return salida;
    }

    bool leerSiNo(const string& prompt, bool defecto) const {
        bool resultado = defecto;
        bool continuar = true;
        while (continuar) {
            cout << prompt << " (S/N): ";
            string entrada;
            if (!getline(cin, entrada)) {
                cin.clear();
                continuar = false;
            } else {
                string up = aMayusculasAscii(recortarEspacios(entrada));
                if (up.empty()) {
                    mostrarError("La entrada no puede quedar vacia. Responda S (si) o N (no).");
                } else if (up == "S" || up == "SI" || up == "Y") {
                    resultado = true;
                    continuar = false;
                } else if (up == "N" || up == "NO") {
                    resultado = false;
                    continuar = false;
                } else {
                    mostrarError("Opcion invalida. Responda S (si) o N (no).");
                }
            }
        }
        return resultado;
    }
};

// Capa de menus interactivos y presentacion de casos de uso
class InterfazConsolaPERA {
private:
    GestorSesionPERA& sesion;
    ConsoleRenderer& renderer;

    InterfazConsolaPERA(const InterfazConsolaPERA&);
    InterfazConsolaPERA& operator=(const InterfazConsolaPERA&);

    string textoModoSesion() const {
        string m = "SIN SELECCION";
        if (sesion.obtenerModo() == MODO_PERSISTENTE) {
            m = "Cargar con datos";
        } else if (sesion.obtenerModo() == MODO_TEMPORAL) {
            m = "Cargar sin datos";
        }
        return m;
    }

    string textoResumenRegistros() const {
        const GrafoVial& g = sesion.obtenerGrafo();
        return "Ciudades: " + enteroATexto(static_cast<int>(g.obtenerCiudades().size())) +
               " | Tramos: " + enteroATexto(static_cast<int>(g.obtenerTramos().size())) +
               " | Peajes: " + enteroATexto(static_cast<int>(g.obtenerPeajes().size())) +
               " | Tarifas: " + enteroATexto(static_cast<int>(g.obtenerTarifas().size()));
    }

    void dibujarCabeceraModulo(const string& titulo, const string& subtitulo, const string& aviso) const {
        renderer.limpiarPantalla();
        renderer.dibujarEncabezadoPantalla(
            titulo, subtitulo, textoModoSesion(), textoResumenRegistros(), aviso
        );
    }

    string etiquetaAmigableResultado(const string& codigo) const {
        string etq = "LISTO";
        if (codigo == "REGISTRO_EXITOSO") {
            etq = "GUARDADO";
        } else if (codigo == "MODIFICACION_EXITOSA") {
            etq = "ACTUALIZADO";
        } else if (codigo == "ELIMINACION_EXITOSA") {
            etq = "ELIMINADO";
        } else if (codigo == "DUPLICADO") {
            etq = "YA EXISTE";
        } else if (codigo == "ELIMINACION_RESTRINGIDA") {
            etq = "EN USO";
        } else if (codigo == "NO_ENCONTRADO") {
            etq = "NO ENCONTRADO";
        }
        return etq;
    }

    void mostrarResultadoCrud(const ResultadoOperacionCrud& res) const {
        cout << endl;
        if (res.exito) {
            renderer.mostrarBadge(etiquetaAmigableResultado(res.codigoResultado), PaletaColores::COLOR_EXITO);
            cout << " ";
            renderer.mostrarExito(res.mensaje);
        } else if (res.codigoResultado == "DUPLICADO" ||
                   res.codigoResultado == "ELIMINACION_RESTRINGIDA" ||
                   res.codigoResultado == "NO_ENCONTRADO") {
            renderer.mostrarBadge(etiquetaAmigableResultado(res.codigoResultado), PaletaColores::COLOR_ADVERTENCIA);
            cout << " ";
            renderer.mostrarError(res.mensaje);
        } else {
            renderer.mostrarError(res.mensaje);
        }
    }

    string textoCriterio(int criterio) const {
        string s = "Distancia";
        if (criterio == CRITERIO_TIEMPO) {
            s = "Tiempo estimado";
        } else if (criterio == CRITERIO_COSTO) {
            s = "Costo economico";
        }
        return s;
    }

    string claveCriterio(int criterio) const {
        string s = "DISTANCIA";
        if (criterio == CRITERIO_TIEMPO) {
            s = "TIEMPO";
        } else if (criterio == CRITERIO_COSTO) {
            s = "COSTO";
        }
        return s;
    }

    string leerTipoVertice() const {
        cout << "  Tipo de vertice: [1] CAPITAL   [2] INTERSECCION" << endl;
        int op = 1;
        renderer.leerEnteroEnRango("  Seleccione (1-2): ", 1, 2, op);
        string tipo = "CAPITAL";
        if (op == 2) {
            tipo = "INTERSECCION";
        }
        return tipo;
    }

    string leerEstadoConectividad() const {
        cout << "  Estado conectividad: [1] CONECTADA_TRONCAL  [2] CONEXION_SECUNDARIA  "
             << "[3] CONEXION_PARCIAL  [4] SIN_CONEXION_TERRESTRE  [5] PENDIENTE_VERIFICACION" << endl;
        int op = 1;
        renderer.leerEnteroEnRango("  Seleccione (1-5): ", 1, 5, op);
        string est = "CONECTADA_TRONCAL";
        if (op == 2) {
            est = "CONEXION_SECUNDARIA";
        } else if (op == 3) {
            est = "CONEXION_PARCIAL";
        } else if (op == 4) {
            est = "SIN_CONEXION_TERRESTRE";
        } else if (op == 5) {
            est = "PENDIENTE_VERIFICACION";
        }
        return est;
    }

    string leerTipoVia() const {
        cout << "  Tipo de via: [1] TRONCAL (70 km/h)  [2] SECUNDARIA (50 km/h)  [3] TERCIARIA (30 km/h)" << endl;
        int op = 1;
        renderer.leerEnteroEnRango("  Seleccione (1-3): ", 1, 3, op);
        string t = "TRONCAL";
        if (op == 2) {
            t = "SECUNDARIA";
        } else if (op == 3) {
            t = "TERCIARIA";
        }
        return t;
    }

    string leerClaseFisicaMenu(bool soloCarga) const {
        string clase = "LIVIANO_2E";
        if (soloCarga) {
            cout << "  Seleccione clase fisica obligatoria para vehiculo de carga:" << endl;
            cout << "    [1] CAMION_2E_PEQUENO (2 ejes, PBV < 10,1 t)" << endl;
            cout << "    [2] CAMION_2E_GRANDE  (2 ejes, PBV >= 10,1 t)" << endl;
            cout << "    [3] CARGA_3_4E        (Camion de 3 o 4 ejes)" << endl;
            cout << "    [4] CARGA_5E          (Camion de 5 ejes)" << endl;
            cout << "    [5] CARGA_6E          (Camion de 6 ejes)" << endl;
            int op = 1;
            renderer.leerEnteroEnRango("  Clase fisica (1-5): ", 1, 5, op);
            if (op == 1) {
                clase = "CAMION_2E_PEQUENO";
            } else if (op == 2) {
                clase = "CAMION_2E_GRANDE";
            } else if (op == 3) {
                clase = "CARGA_3_4E";
            } else if (op == 4) {
                clase = "CARGA_5E";
            } else {
                clase = "CARGA_6E";
            }
        } else {
            cout << "  Seleccione clase fisica:" << endl;
            cout << "    [1] LIVIANO_2E          (Automovil/campero/SUV)" << endl;
            cout << "    [2] BUS_2E              (Bus intermunicipal 2 ejes)" << endl;
            cout << "    [3] CAMION_2E_PEQUENO   (2 ejes < 10,1 t)" << endl;
            cout << "    [4] CAMION_2E_GRANDE    (2 ejes >= 10,1 t)" << endl;
            cout << "    [5] CARGA_3_4E          (3-4 ejes)" << endl;
            cout << "    [6] CARGA_5E            (5 ejes)" << endl;
            cout << "    [7] CARGA_6E            (6 ejes)" << endl;
            cout << "    [8] SELECCION_OBLIGATORIA (solo perfil generico carga)" << endl;
            int op = 1;
            renderer.leerEnteroEnRango("  Opcion (1-8): ", 1, 8, op);
            if (op == 2) {
                clase = "BUS_2E";
            } else if (op == 3) {
                clase = "CAMION_2E_PEQUENO";
            } else if (op == 4) {
                clase = "CAMION_2E_GRANDE";
            } else if (op == 5) {
                clase = "CARGA_3_4E";
            } else if (op == 6) {
                clase = "CARGA_5E";
            } else if (op == 7) {
                clase = "CARGA_6E";
            } else if (op == 8) {
                clase = "SELECCION_OBLIGATORIA";
            }
        }
        return clase;
    }

    void listarCiudadesPaginado(bool soloActivas) const {
        const vector<Ciudad>& todas = sesion.obtenerGrafo().obtenerCiudades();
        vector<Ciudad> filtradas;
        size_t i = 0;
        while (i < todas.size()) {
            if (!soloActivas || todas[i].activo) {
                filtradas.push_back(todas[i]);
            }
            i = i + 1;
        }

        if (filtradas.empty()) {
            dibujarCabeceraModulo("CIUDADES E INTERSECCIONES", "Listado vacio", "");
            renderer.escribirEn(2, 6, "No hay ciudades o intersecciones registradas en esta sesion.",
                                PaletaColores::COLOR_ADVERTENCIA);
            renderer.pausar("Presione cualquier tecla para volver...");
        } else {
            vector<int> anchos;
            anchos.push_back(7);
            anchos.push_back(24);
            anchos.push_back(19);
            anchos.push_back(12);
            anchos.push_back(22);
            anchos.push_back(7);

            vector<string> cab;
            cab.push_back("ID");
            cab.push_back("Nombre");
            cab.push_back("Departamento");
            cab.push_back("Tipo");
            cab.push_back("Conectividad");
            cab.push_back("Estado");

            size_t porPagina = 14;
            size_t totalPag = (filtradas.size() + porPagina - 1) / porPagina;
            size_t pagina = 0;
            while (pagina < totalPag) {
                dibujarCabeceraModulo(
                    "CIUDADES E INTERSECCIONES",
                    "Pagina " + enteroATexto(static_cast<int>(pagina + 1)) +
                        " de " + enteroATexto(static_cast<int>(totalPag)),
                    "Registros mostrados: " + enteroATexto(static_cast<int>(filtradas.size()))
                );
                renderer.dibujarFilaTabla(1, 5, anchos, cab, PaletaColores::COLOR_MARCO_TITULO);
                renderer.dibujarSeparadorEn(1, 6, 95);

                size_t inicio = pagina * porPagina;
                size_t fin = inicio + porPagina;
                if (fin > filtradas.size()) {
                    fin = filtradas.size();
                }
                SHORT fila = 7;
                size_t idx = inicio;
                while (idx < fin) {
                    const Ciudad& c = filtradas[idx];
                    vector<string> row;
                    row.push_back(enteroATexto(c.idCiudad));
                    row.push_back(c.nombre);
                    row.push_back(c.departamento);
                    row.push_back(c.tipoVertice);
                    row.push_back(c.estadoConectividad);
                    string est = "INACT";
                    WORD col = PaletaColores::COLOR_ADVERTENCIA;
                    if (c.activo) {
                        est = "ACTIVO";
                        col = PaletaColores::COLOR_BASE;
                    }
                    row.push_back(est);
                    renderer.dibujarFilaTabla(1, fila, anchos, row, col);
                    fila = static_cast<SHORT>(fila + 1);
                    idx = idx + 1;
                }
                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 22);
                }
                if ((pagina + 1) < totalPag) {
                    renderer.pausar("Presione una tecla para ver la siguiente pagina...");
                } else {
                    renderer.pausar("Fin del listado. Presione una tecla para continuar...");
                }
                pagina = pagina + 1;
            }
        }
    }

    bool seleccionarCiudadInteractiva(const string& etiqueta, bool soloActivas, int& idOut) const {
        bool seleccionada = false;
        const GrafoVial& g = sesion.obtenerGrafo();
        if (g.cantidadCiudades() == 0) {
            renderer.mostrarAdvertencia("No existen ciudades cargadas en el grafo.");
        } else {
            bool buscando = true;
            while (buscando) {
                string q = renderer.leerLinea(
                    "  " + etiqueta + " (ID numerico, parte del nombre, '?' listar o '0' cancelar): ",
                    false
                );
                if (q == "0") {
                    buscando = false;
                } else if (q == "?") {
                    listarCiudadesPaginado(soloActivas);
                    dibujarCabeceraModulo("SELECCION DE VERTICE", etiqueta, "");
                } else {
                    vector<Ciudad> matches = g.buscarCiudadesPorTexto(q, soloActivas);
                    if (matches.empty()) {
                        renderer.mostrarError("Sin coincidencias para '" + q + "'.");
                    } else if (matches.size() == 1) {
                        idOut = matches[0].idCiudad;
                        renderer.mostrarExito("Seleccionado: " + matches[0].nombre +
                                              " (ID " + enteroATexto(idOut) + ")");
                        seleccionada = true;
                        buscando = false;
                    } else {
                        cout << "  Coincidencias encontradas:" << endl;
                        size_t i = 0;
                        while (i < matches.size() && i < 12) {
                            cout << "    ID " << matches[i].idCiudad << " -> "
                                 << matches[i].nombre << " (" << matches[i].departamento
                                 << ", " << matches[i].estadoConectividad << ")" << endl;
                            i = i + 1;
                        }
                        int idExacto = 0;
                        if (renderer.leerEntero("  Confirme ID exacto (0 para reintentar): ", idExacto)) {
                            if (idExacto != 0) {
                                int idx = g.buscarIndiceCiudad(idExacto);
                                if (idx != -1 && (!soloActivas || g.obtenerCiudades()[static_cast<size_t>(idx)].activo)) {
                                    idOut = idExacto;
                                    seleccionada = true;
                                    buscando = false;
                                } else {
                                    renderer.mostrarError("ID no valido o inactivo.");
                                }
                            }
                        }
                    }
                }
            }
        }
        return seleccionada;
    }

    void mostrarResultadoRutaConEtiqueta(const ResultadoRuta& r,
                                         const string& tituloPantalla,
                                         bool pausarAlFinal) const {
        const GrafoVial& g = sesion.obtenerGrafo();
        string nomOrigen = g.obtenerNombreCiudadPorId(r.idOrigen);
        string nomDestino = g.obtenerNombreCiudadPorId(r.idDestino);

        dibujarCabeceraModulo(
            tituloPantalla,
            nomOrigen + " -> " + nomDestino + " | " + textoCriterio(r.criterio),
            ""
        );

        if (!r.valido) {
            renderer.dibujarMarcoPanel(2, 5, 92, 6, "RUTA NO DISPONIBLE");
            renderer.escribirEn(4, 7, "Motivo: " + truncarUtf8(r.mensaje, 84),
                                PaletaColores::COLOR_ERROR_TEXTO);
            renderer.escribirEn(4, 8, "Origen: " + nomOrigen + " | Destino: " + nomDestino,
                                PaletaColores::COLOR_BASE);
            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(0, 12);
            }
            renderer.pausar("Presione una tecla para continuar...");
        } else {
            renderer.dibujarMarcoPanel(2, 5, 92, 6, "RESUMEN DEL RECORRIDO");
            renderer.mostrarKpi(4, 6, "Distancia", dobleATexto(r.distanciaTotalKm, 2) + " km");
            renderer.mostrarKpi(32, 6, "Tiempo", formatearTiempoHorasMin(r.tiempoTotalMin));
            renderer.mostrarKpi(60, 6, "Clase fisica", r.claseFisica);

            renderer.mostrarKpi(4, 7, "Combustible",
                                dobleATexto(r.combustibleLitros, 2) + " L (" +
                                    formatearMonedaCop(r.costoCombustibleCop) + ")");
            renderer.mostrarKpi(52, 7, "Peajes (" +
                                    enteroATexto(static_cast<int>(r.detallePeajes.size())) + ")",
                                formatearMonedaCop(r.costoPeajesCop));
            renderer.mostrarKpi(4, 8, "Costo TOTAL", formatearMonedaCop(r.costoTotalCop));

            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(45, 8);
            }
            if (r.costoIncompleto) {
                renderer.mostrarBadge("COSTO ESTIMADO (faltan tarifas)", PaletaColores::COLOR_ADVERTENCIA);
            } else {
                renderer.mostrarBadge("COSTO COMPLETO VERIFICADO", PaletaColores::COLOR_DESTACADO_ETIQUETA);
            }

            string seqStr;
            size_t iv = 0;
            while (iv < r.secuenciaVertices.size()) {
                if (iv > 0) {
                    seqStr += " -> ";
                }
                seqStr += g.obtenerNombreCiudadPorId(r.secuenciaVertices[iv]);
                iv = iv + 1;
            }
            renderer.escribirEn(4, 9, "Itinerario: " + truncarUtf8(seqStr, 76),
                                PaletaColores::COLOR_BASE);

            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(0, 12);
            }
            cout << endl;
            renderer.escribirConColor("  TRAMOS VIALES DEL RECORRIDO:\n", PaletaColores::COLOR_MARCO_TITULO);
            size_t it = 0;
            while (it < r.secuenciaTramos.size()) {
                const AristaVial& tr = r.secuenciaTramos[it];
                cout << "    " << (it + 1) << ". [T" << tr.idTramo << "] "
                     << g.obtenerNombreCiudadPorId(tr.idOrigen) << " -> "
                     << g.obtenerNombreCiudadPorId(tr.idDestino) << " | "
                     << truncarUtf8(tr.nombreCorredor, 38) << " | "
                     << dobleATexto(tr.distanciaKm, 2) << " km | "
                     << formatearTiempoHorasMin(tr.tiempoEstimadoMin) << endl;
                it = it + 1;
            }

            cout << endl;
            renderer.escribirConColor("  PEAJES CONTABILIZADOS EN LA RUTA (SIN DOBLE CONTEO):\n",
                                      PaletaColores::COLOR_MARCO_TITULO);
            if (r.detallePeajes.empty()) {
                renderer.mostrarExito("0 estaciones de peaje en este recorrido.");
            } else {
                size_t ip = 0;
                while (ip < r.detallePeajes.size()) {
                    const DetallePeajeRuta& dp = r.detallePeajes[ip];
                    cout << "    - " << dp.nombrePeaje << " (ID " << dp.idPeaje << ", "
                         << dp.concesion << ", " << dp.sentidoCobro << ") | Cat. "
                         << dp.categoriaResuelta << " ["
                         << nombreEstadoEvidencia(dp.estadoEvidencia) << "] : ";
                    if (dp.tarifaDisponible && dp.estadoEvidencia != EVIDENCIA_NO_VERIFICADA) {
                        renderer.escribirConColor(formatearMonedaCop(dp.valorCop) + "\n",
                                                  PaletaColores::COLOR_DESTACADO_CIFRA);
                    } else {
                        renderer.escribirConColor("PENDIENTE (" + dp.motivoPendiente + ")\n",
                                                  PaletaColores::COLOR_ADVERTENCIA);
                    }
                    ip = ip + 1;
                }
            }

            if (!r.pendientesCosto.empty()) {
                cout << endl;
                renderer.mostrarAdvertencia("Detalle de tarifas o correspondencias pendientes:");
                size_t k = 0;
                while (k < r.pendientesCosto.size()) {
                    cout << "    * " << r.pendientesCosto[k] << endl;
                    k = k + 1;
                }
            }
            if (pausarAlFinal) {
                renderer.pausar("Presione una tecla para continuar...");
            }
        }
    }

    void mostrarResultadoRuta(const ResultadoRuta& r) const {
        mostrarResultadoRutaConEtiqueta(r, "RESULTADO DE CALCULO DE RUTA", true);
    }

    int criterioDesdeClave(const string& clave) const {
        int crit = CRITERIO_COSTO;
        string up = aMayusculasAscii(clave);
        if (up == "DISTANCIA") {
            crit = CRITERIO_DISTANCIA;
        } else if (up == "TIEMPO") {
            crit = CRITERIO_TIEMPO;
        }
        return crit;
    }

    RegistroConsulta construirConsultaDesdeRuta(const ResultadoRuta& r, int idConsulta) const {
        RegistroConsulta h;
        h.idConsulta = idConsulta;
        h.fechaHora = obtenerFechaHoraActualIso();
        h.idOrigen = r.idOrigen;
        h.idDestino = r.idDestino;
        h.criterio = claveCriterio(r.criterio);
        h.idPerfil = r.idPerfil;
        h.categoriaPeaje = r.claseFisica;
        h.distanciaKm = r.distanciaTotalKm;
        h.tiempoMin = r.tiempoTotalMin;
        h.costoCombCop = r.costoCombustibleCop;
        h.costoPeajesCop = r.costoPeajesCop;
        h.costoTotalCop = r.costoTotalCop;
        return h;
    }

    void mostrarProcesandoBd(const string& accion, bool forzarEnTemporal) const {
        if (forzarEnTemporal || sesion.obtenerModo() == MODO_PERSISTENTE) {
            cout << endl;
            renderer.escribirConColor(
                "  [BD] " + accion + "... Por favor espere.\n",
                PaletaColores::COLOR_MARCO_TITULO
            );
            cout.flush();
        }
    }

    int registrarRutaEnHistorial(const ResultadoRuta& r) {
        int idGuardado = -1;
        if (r.valido) {
            RegistroConsulta h = construirConsultaDesdeRuta(r, 0);
            mostrarProcesandoBd("Guardando consulta de viaje", false);
            ResultadoOperacionCrud rh = sesion.registrarConsultaHistorial(h);
            if (!rh.exito) {
                renderer.mostrarAdvertencia("No se pudo guardar en historial: " + rh.mensaje);
            } else {
                const vector<RegistroConsulta>& hist = sesion.obtenerGrafo().obtenerHistorial();
                if (!hist.empty()) {
                    idGuardado = hist[hist.size() - 1].idConsulta;
                }
            }
        }
        return idGuardado;
    }

    void mostrarDetalleConsultaHistorial(const RegistroConsulta& h) const {
        const GrafoVial& g = sesion.obtenerGrafo();
        int crit = criterioDesdeClave(h.criterio);
        ResultadoRuta r = ejecutarDijkstra(
            g, h.idOrigen, h.idDestino, crit, h.idPerfil, h.categoriaPeaje, true
        );
        if (!r.valido) {
            r = ejecutarDijkstra(
                g, h.idOrigen, h.idDestino, crit, h.idPerfil, h.categoriaPeaje, false
            );
        }
        if (r.valido) {
            mostrarResultadoRutaConEtiqueta(
                r,
                "RESULTADO DE CALCULO DE RUTA (CONSULTA #" + enteroATexto(h.idConsulta) + ")",
                true
            );
        } else {
            string nomO = g.obtenerNombreCiudadPorId(h.idOrigen);
            string nomD = g.obtenerNombreCiudadPorId(h.idDestino);
            dibujarCabeceraModulo(
                "DETALLE DE CONSULTA #" + enteroATexto(h.idConsulta),
                nomO + " -> " + nomD,
                "Criterio: " + h.criterio + " | Clase: " + h.categoriaPeaje
            );
            renderer.mostrarAdvertencia(
                "No fue posible reconstruir los tramos actuales (la red o el perfil cambiaron). Se muestran los valores guardados:"
            );
            cout << endl;
            cout << "  Fecha/Hora        : " << h.fechaHora << endl;
            cout << "  Trayecto          : " << nomO << " -> " << nomD << endl;
            cout << "  Criterio / Clase  : " << h.criterio << " | " << h.categoriaPeaje << endl;
            cout << "  Distancia         : " << dobleATexto(h.distanciaKm, 2) << " km" << endl;
            cout << "  Tiempo estimado   : " << formatearTiempoHorasMin(h.tiempoMin) << endl;
            cout << "  Costo combustible : " << formatearMonedaCop(h.costoCombCop) << endl;
            cout << "  Costo peajes      : " << formatearMonedaCop(h.costoPeajesCop) << endl;
            cout << "  Costo TOTAL       : " << formatearMonedaCop(h.costoTotalCop) << endl;
            renderer.pausar("Presione una tecla para volver...");
        }
    }

    string formatearDiferenciaDoble(double dif, int decimales, const string& unidad) const {
        string pref = "+";
        if (dif < 0.0) {
            pref = "";
        }
        return pref + dobleATexto(dif, decimales) + " " + unidad;
    }

    string formatearDiferenciaTiempoHorasMin(double difMin) const {
        string salida;
        if (fabs(difMin) < 0.5) {
            salida = "0 min";
        } else {
            string pref = "+";
            double mag = difMin;
            if (difMin < 0.0) {
                pref = "-";
                mag = -difMin;
            }
            salida = pref + formatearTiempoHorasMin(mag);
        }
        return salida;
    }

    string formatearDiferenciaCop(double dif) const {
        string pref = "+";
        double mag = dif;
        if (dif < 0.0) {
            pref = "-";
            mag = -dif;
        }
        return pref + formatearMonedaCop(mag);
    }

    void mostrarComparacionConsultas(const RegistroConsulta& a,
                                     const string& tituloA,
                                     const RegistroConsulta& b,
                                     const string& tituloB) const {
        const GrafoVial& g = sesion.obtenerGrafo();
        string trayA = g.obtenerNombreCiudadPorId(a.idOrigen) + " -> " +
                       g.obtenerNombreCiudadPorId(a.idDestino);
        string trayB = g.obtenerNombreCiudadPorId(b.idOrigen) + " -> " +
                       g.obtenerNombreCiudadPorId(b.idDestino);

        dibujarCabeceraModulo(
            "COMPARACION ENTRE VIAJES",
            tituloA + " vs " + tituloB,
            ""
        );

        vector<int> anchos;
        anchos.push_back(20);
        anchos.push_back(24);
        anchos.push_back(24);
        anchos.push_back(23);

        vector<string> cab;
        cab.push_back("Concepto");
        cab.push_back(tituloA);
        cab.push_back(tituloB);
        cab.push_back("Diferencia (B - A)");
        renderer.dibujarFilaTabla(2, 5, anchos, cab, PaletaColores::COLOR_MARCO_TITULO);
        renderer.dibujarSeparadorEn(2, 6, 93);

        vector<string> rTray;
        rTray.push_back("Trayecto");
        rTray.push_back(trayA);
        rTray.push_back(trayB);
        rTray.push_back("--");
        renderer.dibujarFilaTabla(2, 7, anchos, rTray, PaletaColores::COLOR_BASE);

        vector<string> rCrit;
        rCrit.push_back("Criterio / Clase");
        rCrit.push_back(a.criterio + " | " + a.categoriaPeaje);
        rCrit.push_back(b.criterio + " | " + b.categoriaPeaje);
        rCrit.push_back("--");
        renderer.dibujarFilaTabla(2, 8, anchos, rCrit, PaletaColores::COLOR_BASE);

        vector<string> rDist;
        rDist.push_back("Distancia");
        rDist.push_back(dobleATexto(a.distanciaKm, 2) + " km");
        rDist.push_back(dobleATexto(b.distanciaKm, 2) + " km");
        rDist.push_back(formatearDiferenciaDoble(b.distanciaKm - a.distanciaKm, 2, "km"));
        renderer.dibujarFilaTabla(2, 9, anchos, rDist, PaletaColores::COLOR_BASE);

        vector<string> rTime;
        rTime.push_back("Tiempo estimado");
        rTime.push_back(formatearTiempoHorasMin(a.tiempoMin));
        rTime.push_back(formatearTiempoHorasMin(b.tiempoMin));
        rTime.push_back(formatearDiferenciaTiempoHorasMin(b.tiempoMin - a.tiempoMin));
        renderer.dibujarFilaTabla(2, 10, anchos, rTime, PaletaColores::COLOR_BASE);

        vector<string> rComb;
        rComb.push_back("Costo combustible");
        rComb.push_back(formatearMonedaCop(a.costoCombCop));
        rComb.push_back(formatearMonedaCop(b.costoCombCop));
        rComb.push_back(formatearDiferenciaCop(b.costoCombCop - a.costoCombCop));
        renderer.dibujarFilaTabla(2, 11, anchos, rComb, PaletaColores::COLOR_BASE);

        vector<string> rPeaj;
        rPeaj.push_back("Costo peajes");
        rPeaj.push_back(formatearMonedaCop(a.costoPeajesCop));
        rPeaj.push_back(formatearMonedaCop(b.costoPeajesCop));
        rPeaj.push_back(formatearDiferenciaCop(b.costoPeajesCop - a.costoPeajesCop));
        renderer.dibujarFilaTabla(2, 12, anchos, rPeaj, PaletaColores::COLOR_BASE);

        renderer.dibujarSeparadorEn(2, 13, 93);

        vector<string> rTot;
        rTot.push_back("COSTO TOTAL");
        rTot.push_back(formatearMonedaCop(a.costoTotalCop));
        rTot.push_back(formatearMonedaCop(b.costoTotalCop));
        rTot.push_back(formatearDiferenciaCop(b.costoTotalCop - a.costoTotalCop));
        renderer.dibujarFilaTabla(2, 14, anchos, rTot, PaletaColores::COLOR_EXITO);

        if (renderer.obtenerTieneConsolaReal()) {
            gotoxy(0, 16);
        }
        cout << endl;
        renderer.escribirConColor("  VEREDICTO COMPARATIVO:\n", PaletaColores::COLOR_MARCO_TITULO);
        if (fabs(a.distanciaKm - b.distanciaKm) < 0.05) {
            cout << "    - Distancia : Empate (" << dobleATexto(a.distanciaKm, 2) << " km)" << endl;
        } else if (a.distanciaKm < b.distanciaKm) {
            cout << "    - Mas corta : " << tituloA << " (ahorra "
                 << dobleATexto(b.distanciaKm - a.distanciaKm, 2) << " km)" << endl;
        } else {
            cout << "    - Mas corta : " << tituloB << " (ahorra "
                 << dobleATexto(a.distanciaKm - b.distanciaKm, 2) << " km)" << endl;
        }

        if (fabs(a.tiempoMin - b.tiempoMin) < 0.5) {
            cout << "    - Tiempo    : Empate (" << formatearTiempoHorasMin(a.tiempoMin) << ")" << endl;
        } else if (a.tiempoMin < b.tiempoMin) {
            cout << "    - Mas rapida: " << tituloA << " (ahorra "
                 << formatearTiempoHorasMin(b.tiempoMin - a.tiempoMin) << ")" << endl;
        } else {
            cout << "    - Mas rapida: " << tituloB << " (ahorra "
                 << formatearTiempoHorasMin(a.tiempoMin - b.tiempoMin) << ")" << endl;
        }

        if (fabs(a.costoTotalCop - b.costoTotalCop) < 1.0) {
            cout << "    - Costo     : Empate (" << formatearMonedaCop(a.costoTotalCop) << ")" << endl;
        } else if (a.costoTotalCop < b.costoTotalCop) {
            cout << "    - Mas barata: " << tituloA << " (ahorra "
                 << formatearMonedaCop(b.costoTotalCop - a.costoTotalCop) << ")" << endl;
        } else {
            cout << "    - Mas barata: " << tituloB << " (ahorra "
                 << formatearMonedaCop(a.costoTotalCop - b.costoTotalCop) << ")" << endl;
        }
        renderer.pausar("Fin de la comparacion. Presione una tecla para continuar...");
    }

    void ofrecerCompararConHistorial(const RegistroConsulta& viajeActual,
                                     const string& etiquetaActual,
                                     int idExcluir1,
                                     int idExcluir2) const {
        const vector<RegistroConsulta>& hist = sesion.obtenerGrafo().obtenerHistorial();
        vector<RegistroConsulta> disponibles;
        size_t i = 0;
        while (i < hist.size()) {
            if (hist[i].idConsulta != idExcluir1 && hist[i].idConsulta != idExcluir2) {
                disponibles.push_back(hist[i]);
            }
            i = i + 1;
        }

        if (!disponibles.empty()) {
            cout << endl;
            renderer.dibujarSeparador(96);
            if (renderer.leerSiNo("  Desea comparar este viaje con otro viaje calculado anteriormente?", false)) {
                cout << endl << "  Viajes anteriores disponibles en el historial:" << endl;
                size_t j = 0;
                while (j < disponibles.size()) {
                    const RegistroConsulta& h = disponibles[j];
                    cout << "    [" << (j + 1) << "] #" << h.idConsulta << " "
                         << sesion.obtenerGrafo().obtenerNombreCiudadPorId(h.idOrigen) << " -> "
                         << sesion.obtenerGrafo().obtenerNombreCiudadPorId(h.idDestino)
                         << " [" << h.criterio << " | " << h.categoriaPeaje << "] "
                         << dobleATexto(h.distanciaKm, 1) << " km | "
                         << formatearMonedaCop(h.costoTotalCop) << endl;
                    j = j + 1;
                }
                int sel = 0;
                if (renderer.leerEnteroEnRango(
                        "  Seleccione el numero del viaje a comparar (0 para cancelar): ",
                        0,
                        static_cast<int>(disponibles.size()),
                        sel) && sel >= 1) {
                    const RegistroConsulta& otro = disponibles[static_cast<size_t>(sel - 1)];
                    mostrarComparacionConsultas(
                        viajeActual,
                        etiquetaActual,
                        otro,
                        "Viaje #" + enteroATexto(otro.idConsulta)
                    );
                }
            }
        }
    }

    void mostrarResumenSoloIda(const ResultadoRuta& rutaIda,
                               const string& notaRegreso) const {
        const GrafoVial& g = sesion.obtenerGrafo();
        string nomA = g.obtenerNombreCiudadPorId(rutaIda.idOrigen);
        string nomB = g.obtenerNombreCiudadPorId(rutaIda.idDestino);

        dibujarCabeceraModulo(
            "RESUMEN GENERAL DEL VIAJE (SOLO IDA)",
            nomA + " -> " + nomB + " | Clase: " + rutaIda.claseFisica,
            ""
        );

        vector<int> anchos;
        anchos.push_back(22);
        anchos.push_back(22);
        anchos.push_back(22);
        anchos.push_back(24);

        vector<string> cab;
        cab.push_back("Concepto");
        cab.push_back("Viaje IDA");
        cab.push_back("Viaje REGRESO");
        cab.push_back("TOTAL GENERAL");
        renderer.dibujarFilaTabla(2, 5, anchos, cab, PaletaColores::COLOR_MARCO_TITULO);
        renderer.dibujarSeparadorEn(2, 6, 92);

        vector<string> rTray;
        rTray.push_back("Trayecto");
        rTray.push_back(nomA + " -> " + nomB);
        rTray.push_back(notaRegreso);
        rTray.push_back("Solo ida");
        renderer.dibujarFilaTabla(2, 7, anchos, rTray, PaletaColores::COLOR_BASE);

        vector<string> rCrit;
        rCrit.push_back("Criterio");
        rCrit.push_back(textoCriterio(rutaIda.criterio));
        rCrit.push_back("--");
        rCrit.push_back(textoCriterio(rutaIda.criterio));
        renderer.dibujarFilaTabla(2, 8, anchos, rCrit, PaletaColores::COLOR_BASE);

        vector<string> rTramos;
        rTramos.push_back("Tramos viales");
        rTramos.push_back(enteroATexto(static_cast<int>(rutaIda.secuenciaTramos.size())));
        rTramos.push_back("0");
        rTramos.push_back(enteroATexto(static_cast<int>(rutaIda.secuenciaTramos.size())));
        renderer.dibujarFilaTabla(2, 9, anchos, rTramos, PaletaColores::COLOR_BASE);

        vector<string> rDist;
        rDist.push_back("Distancia");
        rDist.push_back(dobleATexto(rutaIda.distanciaTotalKm, 2) + " km");
        rDist.push_back("0.00 km");
        rDist.push_back(dobleATexto(rutaIda.distanciaTotalKm, 2) + " km");
        renderer.dibujarFilaTabla(2, 10, anchos, rDist, PaletaColores::COLOR_BASE);

        vector<string> rTime;
        rTime.push_back("Tiempo estimado");
        rTime.push_back(formatearTiempoHorasMin(rutaIda.tiempoTotalMin));
        rTime.push_back("0 min");
        rTime.push_back(formatearTiempoHorasMin(rutaIda.tiempoTotalMin));
        renderer.dibujarFilaTabla(2, 11, anchos, rTime, PaletaColores::COLOR_BASE);

        vector<string> rLit;
        rLit.push_back("Combustible (L)");
        rLit.push_back(dobleATexto(rutaIda.combustibleLitros, 2) + " L");
        rLit.push_back("0.00 L");
        rLit.push_back(dobleATexto(rutaIda.combustibleLitros, 2) + " L");
        renderer.dibujarFilaTabla(2, 12, anchos, rLit, PaletaColores::COLOR_BASE);

        vector<string> rComb;
        rComb.push_back("Costo combustible");
        rComb.push_back(formatearMonedaCop(rutaIda.costoCombustibleCop));
        rComb.push_back("0 COP");
        rComb.push_back(formatearMonedaCop(rutaIda.costoCombustibleCop));
        renderer.dibujarFilaTabla(2, 13, anchos, rComb, PaletaColores::COLOR_BASE);

        vector<string> rCantP;
        rCantP.push_back("Peajes (cantidad)");
        rCantP.push_back(enteroATexto(static_cast<int>(rutaIda.detallePeajes.size())));
        rCantP.push_back("0");
        rCantP.push_back(enteroATexto(static_cast<int>(rutaIda.detallePeajes.size())));
        renderer.dibujarFilaTabla(2, 14, anchos, rCantP, PaletaColores::COLOR_BASE);

        vector<string> rPeaj;
        rPeaj.push_back("Costo peajes");
        rPeaj.push_back(formatearMonedaCop(rutaIda.costoPeajesCop));
        rPeaj.push_back("0 COP");
        rPeaj.push_back(formatearMonedaCop(rutaIda.costoPeajesCop));
        renderer.dibujarFilaTabla(2, 15, anchos, rPeaj, PaletaColores::COLOR_BASE);

        renderer.dibujarSeparadorEn(2, 16, 92);

        vector<string> rTot;
        rTot.push_back("COSTO TOTAL");
        rTot.push_back(formatearMonedaCop(rutaIda.costoTotalCop));
        rTot.push_back("0 COP");
        rTot.push_back(formatearMonedaCop(rutaIda.costoTotalCop));
        WORD colTot = PaletaColores::COLOR_EXITO;
        if (rutaIda.costoIncompleto) {
            colTot = PaletaColores::COLOR_ADVERTENCIA;
        }
        renderer.dibujarFilaTabla(2, 17, anchos, rTot, colTot);

        if (renderer.obtenerTieneConsolaReal()) {
            gotoxy(2, 19);
        }
        cout << endl << "  Estado consolidado: ";
        if (rutaIda.costoIncompleto) {
            renderer.mostrarBadge("COSTO ESTIMADO (hay tarifas pendientes por confirmar)", PaletaColores::COLOR_ADVERTENCIA);
        } else {
            renderer.mostrarBadge("COSTO COMPLETO VERIFICADO (SOLO IDA)", PaletaColores::COLOR_DESTACADO_ETIQUETA);
        }
        cout << endl;
        renderer.pausar("Fin del resumen del viaje. Presione una tecla para continuar...");
    }

    void mostrarResumenIdaVuelta(const ResumenViajeIdaVuelta& rv) const {
        const GrafoVial& g = sesion.obtenerGrafo();
        string nomA = g.obtenerNombreCiudadPorId(rv.ida.idOrigen);
        string nomB = g.obtenerNombreCiudadPorId(rv.ida.idDestino);

        dibujarCabeceraModulo(
            "RESUMEN GENERAL - VIAJE IDA Y REGRESO",
            nomA + " <-> " + nomB + " | Clase: " + rv.ida.claseFisica,
            ""
        );

        vector<int> anchos;
        anchos.push_back(22);
        anchos.push_back(22);
        anchos.push_back(22);
        anchos.push_back(24);

        vector<string> cab;
        cab.push_back("Concepto");
        cab.push_back("Viaje IDA");
        cab.push_back("Viaje REGRESO");
        cab.push_back("TOTAL GENERAL");
        renderer.dibujarFilaTabla(2, 5, anchos, cab, PaletaColores::COLOR_MARCO_TITULO);
        renderer.dibujarSeparadorEn(2, 6, 92);

        vector<string> rTray;
        rTray.push_back("Trayecto");
        rTray.push_back(nomA + " -> " + nomB);
        rTray.push_back(nomB + " -> " + nomA);
        rTray.push_back("Ida + Regreso");
        renderer.dibujarFilaTabla(2, 7, anchos, rTray, PaletaColores::COLOR_BASE);

        vector<string> rCrit;
        rCrit.push_back("Criterio");
        rCrit.push_back(textoCriterio(rv.ida.criterio));
        rCrit.push_back(textoCriterio(rv.vuelta.criterio));
        rCrit.push_back("Combinado");
        renderer.dibujarFilaTabla(2, 8, anchos, rCrit, PaletaColores::COLOR_BASE);

        vector<string> rTramos;
        rTramos.push_back("Tramos viales");
        rTramos.push_back(enteroATexto(static_cast<int>(rv.ida.secuenciaTramos.size())));
        rTramos.push_back(enteroATexto(static_cast<int>(rv.vuelta.secuenciaTramos.size())));
        rTramos.push_back(enteroATexto(rv.cantidadTramosTotal));
        renderer.dibujarFilaTabla(2, 9, anchos, rTramos, PaletaColores::COLOR_BASE);

        vector<string> rDist;
        rDist.push_back("Distancia");
        rDist.push_back(dobleATexto(rv.ida.distanciaTotalKm, 2) + " km");
        rDist.push_back(dobleATexto(rv.vuelta.distanciaTotalKm, 2) + " km");
        rDist.push_back(dobleATexto(rv.distanciaTotalKm, 2) + " km");
        renderer.dibujarFilaTabla(2, 10, anchos, rDist, PaletaColores::COLOR_BASE);

        vector<string> rTime;
        rTime.push_back("Tiempo estimado");
        rTime.push_back(formatearTiempoHorasMin(rv.ida.tiempoTotalMin));
        rTime.push_back(formatearTiempoHorasMin(rv.vuelta.tiempoTotalMin));
        rTime.push_back(formatearTiempoHorasMin(rv.tiempoTotalMin));
        renderer.dibujarFilaTabla(2, 11, anchos, rTime, PaletaColores::COLOR_BASE);

        vector<string> rLit;
        rLit.push_back("Combustible (L)");
        rLit.push_back(dobleATexto(rv.ida.combustibleLitros, 2) + " L");
        rLit.push_back(dobleATexto(rv.vuelta.combustibleLitros, 2) + " L");
        rLit.push_back(dobleATexto(rv.combustibleTotalLitros, 2) + " L");
        renderer.dibujarFilaTabla(2, 12, anchos, rLit, PaletaColores::COLOR_BASE);

        vector<string> rComb;
        rComb.push_back("Costo combustible");
        rComb.push_back(formatearMonedaCop(rv.ida.costoCombustibleCop));
        rComb.push_back(formatearMonedaCop(rv.vuelta.costoCombustibleCop));
        rComb.push_back(formatearMonedaCop(rv.costoCombustibleTotalCop));
        renderer.dibujarFilaTabla(2, 13, anchos, rComb, PaletaColores::COLOR_BASE);

        vector<string> rCantP;
        rCantP.push_back("Peajes (cantidad)");
        rCantP.push_back(enteroATexto(static_cast<int>(rv.ida.detallePeajes.size())));
        rCantP.push_back(enteroATexto(static_cast<int>(rv.vuelta.detallePeajes.size())));
        rCantP.push_back(enteroATexto(rv.cantidadPeajesTotal));
        renderer.dibujarFilaTabla(2, 14, anchos, rCantP, PaletaColores::COLOR_BASE);

        vector<string> rPeaj;
        rPeaj.push_back("Costo peajes");
        rPeaj.push_back(formatearMonedaCop(rv.ida.costoPeajesCop));
        rPeaj.push_back(formatearMonedaCop(rv.vuelta.costoPeajesCop));
        rPeaj.push_back(formatearMonedaCop(rv.costoPeajesTotalCop));
        renderer.dibujarFilaTabla(2, 15, anchos, rPeaj, PaletaColores::COLOR_BASE);

        renderer.dibujarSeparadorEn(2, 16, 92);

        vector<string> rTot;
        rTot.push_back("COSTO TOTAL");
        rTot.push_back(formatearMonedaCop(rv.ida.costoTotalCop));
        rTot.push_back(formatearMonedaCop(rv.vuelta.costoTotalCop));
        rTot.push_back(formatearMonedaCop(rv.costoTotalGeneralCop));
        WORD colTot = PaletaColores::COLOR_EXITO;
        if (rv.costoIncompletoTotal) {
            colTot = PaletaColores::COLOR_ADVERTENCIA;
        }
        renderer.dibujarFilaTabla(2, 17, anchos, rTot, colTot);

        if (renderer.obtenerTieneConsolaReal()) {
            gotoxy(2, 19);
        }
        cout << endl << "  Estado consolidado: ";
        if (rv.costoIncompletoTotal) {
            renderer.mostrarBadge("COSTO ESTIMADO (hay tarifas pendientes por confirmar)", PaletaColores::COLOR_ADVERTENCIA);
        } else {
            renderer.mostrarBadge("COSTO COMPLETO VERIFICADO (IDA + REGRESO)", PaletaColores::COLOR_DESTACADO_ETIQUETA);
        }
        cout << endl;

        if (fabs(rv.ida.distanciaTotalKm - rv.vuelta.distanciaTotalKm) > 0.05 ||
            rv.ida.detallePeajes.size() != rv.vuelta.detallePeajes.size()) {
            cout << "  Nota: La ida y el regreso difieren por asimetria vial dirigida o peajes unidireccionales." << endl;
        }
        renderer.pausar("Fin del resumen ida y regreso. Presione una tecla para continuar...");
    }

    void ofrecerYCalcularRegreso(const ResultadoRuta& rutaIda,
                                 bool modoEstricto,
                                 int idConsultaIda) {
        if (rutaIda.valido) {
            const GrafoVial& g = sesion.obtenerGrafo();
            string nomOrigen = g.obtenerNombreCiudadPorId(rutaIda.idOrigen);
            string nomDestino = g.obtenerNombreCiudadPorId(rutaIda.idDestino);
            int idConsultaVuelta = -1;
            cout << endl;
            renderer.dibujarSeparador(96);
            if (renderer.leerSiNo("  Desea calcular tambien la ruta de regreso (" +
                                  nomDestino + " -> " + nomOrigen + ")?", false)) {
                cout << "  Criterio para el regreso: [1] Mismo criterio ("
                     << textoCriterio(rutaIda.criterio)
                     << ")  [2] Distancia  [3] Tiempo  [4] Costo" << endl;
                int opC = 1;
                renderer.leerEnteroEnRango("  Seleccione (1-4): ", 1, 4, opC);
                int critVuelta = rutaIda.criterio;
                if (opC == 2) {
                    critVuelta = CRITERIO_DISTANCIA;
                } else if (opC == 3) {
                    critVuelta = CRITERIO_TIEMPO;
                } else if (opC == 4) {
                    critVuelta = CRITERIO_COSTO;
                }

                ResultadoRuta rutaVuelta = ejecutarDijkstra(
                    g, rutaIda.idDestino, rutaIda.idOrigen,
                    critVuelta, rutaIda.idPerfil, rutaIda.claseFisica, modoEstricto
                );
                mostrarResultadoRutaConEtiqueta(
                    rutaVuelta, "RESULTADO DE VIAJE DE REGRESO (RETORNO)", true
                );
                if (rutaVuelta.valido) {
                    idConsultaVuelta = registrarRutaEnHistorial(rutaVuelta);
                    ResumenViajeIdaVuelta rv = calcularResumenIdaVuelta(rutaIda, rutaVuelta);
                    mostrarResumenIdaVuelta(rv);
                } else {
                    mostrarResumenSoloIda(rutaIda, "Sin ruta de regreso");
                }
            } else {
                mostrarResumenSoloIda(rutaIda, "No calculado");
            }

            RegistroConsulta actual = construirConsultaDesdeRuta(rutaIda, idConsultaIda);
            string etiqActual = "Viaje actual";
            if (idConsultaIda > 0) {
                etiqActual = "Viaje actual (#" + enteroATexto(idConsultaIda) + ")";
            }
            ofrecerCompararConHistorial(actual, etiqActual, idConsultaIda, idConsultaVuelta);
        }
    }

    void menuCalculoViajes() {
        bool continuar = true;
        while (continuar) {
            dibujarCabeceraModulo("CONSULTA Y CALCULO DE VIAJES",
                                  "Calculo de distancia, tiempo y costo estimado", "");
            renderer.mostrarOpcionMenu(3, 6, "1", "Calcular ruta por un criterio o comparar los 3 criterios");
            renderer.mostrarOpcionMenu(3, 7, "2", "Ver historial de consultas de esta sesion");
            renderer.mostrarOpcionMenu(3, 8, "0", "Volver al menu principal");
            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(0, 10);
            }
            renderer.dibujarPie("Seleccione una opcion...");
            int opcion = 0;
            if (!renderer.leerEnteroEnRango("  Opcion: ", 0, 2, opcion)) {
                continuar = false;
            } else if (opcion == 0) {
                continuar = false;
            } else if (opcion == 1) {
                const GrafoVial& g = sesion.obtenerGrafo();
                if (g.cantidadCiudades() < 2 || g.obtenerPerfiles().empty()) {
                    renderer.mostrarAdvertencia(
                        "Se requieren al menos 2 ciudades y 1 perfil vehicular activo."
                    );
                    renderer.pausar("Presione una tecla...");
                } else {
                    cout << endl;
                    int idOrigen = 0;
                    int idDestino = 0;
                    if (seleccionarCiudadInteractiva("Ciudad Origen", true, idOrigen) &&
                        seleccionarCiudadInteractiva("Ciudad Destino", true, idDestino)) {
                        cout << endl << "  Criterio de optimizacion:" << endl;
                        cout << "    [1] Ruta mas corta (distancia)" << endl;
                        cout << "    [2] Ruta mas rapida (tiempo)" << endl;
                        cout << "    [3] Ruta mas economica (costo)" << endl;
                        cout << "    [4] Comparar las 3 opciones" << endl;
                        int opCrit = 1;
                        renderer.leerEnteroEnRango("  Criterio (1-4): ", 1, 4, opCrit);

                        cout << endl << "  Perfiles vehiculares activos:" << endl;
                        const vector<PerfilVehicular>& perfs = g.obtenerPerfiles();
                        size_t i = 0;
                        while (i < perfs.size()) {
                            if (perfs[i].activo) {
                                cout << "    ID " << perfs[i].idPerfil << " -> "
                                     << perfs[i].nombre << " ("
                                     << g.obtenerNombreCombustiblePorId(perfs[i].idCombustible)
                                     << ", " << dobleATexto(perfs[i].rendimientoKmL, 1)
                                     << " km/L, categoria: "
                                     << perfs[i].categoriaPeajeSugerida << ")" << endl;
                            }
                            i = i + 1;
                        }
                        int idPerfil = 0;
                        renderer.leerEntero("  ID del perfil vehicular: ", idPerfil);
                        int idxP = g.buscarIndicePerfil(idPerfil);
                        if (idxP == -1 || !perfs[static_cast<size_t>(idxP)].activo) {
                            renderer.mostrarError("Perfil vehicular inexistente o inactivo.");
                            renderer.pausar("Presione una tecla...");
                        } else {
                            const PerfilVehicular& pf = perfs[static_cast<size_t>(idxP)];
                            string claseFisica = pf.categoriaPeajeSugerida;
                            if (requiereSeleccionObligatoria(pf)) {
                                claseFisica = leerClaseFisicaMenu(true);
                            } else {
                                renderer.mostrarExito("Clase fisica asignada por perfil: " + claseFisica);
                            }

                            bool modoEstricto = true;
                            if (opCrit == 3 || opCrit == 4) {
                                cout << endl << "  Como proceder si algun peaje tiene tarifa pendiente por confirmar?" << endl;
                                cout << "    [1] Estricto (recomendado: evita tramos con tarifas sin confirmar)" << endl;
                                cout << "    [2] Flexible (incluye la ruta avisando que el costo es estimado)" << endl;
                                int opPol = 1;
                                renderer.leerEnteroEnRango("  Politica (1-2): ", 1, 2, opPol);
                                modoEstricto = (opPol == 1);
                            }

                            if (opCrit == 4) {
                                ResultadoRuta rD = ejecutarDijkstra(g, idOrigen, idDestino, CRITERIO_DISTANCIA, idPerfil, claseFisica, modoEstricto);
                                ResultadoRuta rT = ejecutarDijkstra(g, idOrigen, idDestino, CRITERIO_TIEMPO, idPerfil, claseFisica, modoEstricto);
                                ResultadoRuta rC = ejecutarDijkstra(g, idOrigen, idDestino, CRITERIO_COSTO, idPerfil, claseFisica, modoEstricto);

                                dibujarCabeceraModulo("COMPARATIVA DE LAS 3 OPCIONES DE RUTA",
                                                      g.obtenerNombreCiudadPorId(idOrigen) + " -> " +
                                                          g.obtenerNombreCiudadPorId(idDestino),
                                                      "Clase: " + claseFisica);
                                vector<int> anchos;
                                anchos.push_back(14);
                                anchos.push_back(12);
                                anchos.push_back(14);
                                anchos.push_back(15);
                                anchos.push_back(18);
                                anchos.push_back(16);
                                vector<string> cab;
                                cab.push_back("Criterio");
                                cab.push_back("Distancia");
                                cab.push_back("Tiempo");
                                cab.push_back("Peajes");
                                cab.push_back("Costo Total");
                                cab.push_back("Estado");
                                renderer.dibujarFilaTabla(1, 5, anchos, cab, PaletaColores::COLOR_MARCO_TITULO);
                                renderer.dibujarSeparadorEn(1, 6, 95);

                                ResultadoRuta listaCmp[3];
                                listaCmp[0] = rD;
                                listaCmp[1] = rT;
                                listaCmp[2] = rC;
                                int ci = 0;
                                while (ci < 3) {
                                    const ResultadoRuta& rc = listaCmp[ci];
                                    vector<string> row;
                                    row.push_back(textoCriterio(rc.criterio));
                                    if (rc.valido) {
                                        row.push_back(dobleATexto(rc.distanciaTotalKm, 2) + " km");
                                        row.push_back(formatearTiempoHorasMin(rc.tiempoTotalMin));
                                        row.push_back(enteroATexto(static_cast<int>(rc.detallePeajes.size())) +
                                                      " (" + formatearMonedaCop(rc.costoPeajesCop) + ")");
                                        row.push_back(formatearMonedaCop(rc.costoTotalCop));
                                        string estC = "COMPLETO";
                                        WORD colC = PaletaColores::COLOR_EXITO;
                                        if (rc.costoIncompleto) {
                                            estC = "INCOMPLETO";
                                            colC = PaletaColores::COLOR_ADVERTENCIA;
                                        }
                                        row.push_back(estC);
                                        renderer.dibujarFilaTabla(1, static_cast<SHORT>(7 + ci), anchos, row, colC);
                                    } else {
                                        row.push_back("--");
                                        row.push_back("--");
                                        row.push_back("--");
                                        row.push_back("--");
                                        row.push_back("SIN_RUTA");
                                        renderer.dibujarFilaTabla(1, static_cast<SHORT>(7 + ci), anchos, row, PaletaColores::COLOR_ERROR_TEXTO);
                                    }
                                    ci = ci + 1;
                                }
                                if (renderer.obtenerTieneConsolaReal()) {
                                    gotoxy(0, 11);
                                }
                                cout << endl << "  Desea ver el detalle de alguna ruta? [1] Distancia  [2] Tiempo  [3] Costo  [0] Ninguna" << endl;
                                int opDet = 0;
                                renderer.leerEnteroEnRango("  Detalle (0-3): ", 0, 3, opDet);
                                if (opDet >= 1 && opDet <= 3) {
                                    const ResultadoRuta& elegida = listaCmp[opDet - 1];
                                    if (elegida.valido) {
                                        mostrarResultadoRutaConEtiqueta(
                                            elegida, "RESULTADO DE CALCULO DE RUTA (IDA)", false
                                        );
                                        int idGuard = registrarRutaEnHistorial(elegida);
                                        ofrecerYCalcularRegreso(elegida, modoEstricto, idGuard);
                                    } else {
                                        mostrarResultadoRuta(elegida);
                                    }
                                } else if (rC.valido) {
                                    int idGuard = -1;
                                    if (renderer.leerSiNo("  Guardar esta consulta economica en el historial?", true)) {
                                        idGuard = registrarRutaEnHistorial(rC);
                                    }
                                    ofrecerYCalcularRegreso(rC, modoEstricto, idGuard);
                                }
                            } else {
                                int crit = CRITERIO_DISTANCIA;
                                if (opCrit == 2) {
                                    crit = CRITERIO_TIEMPO;
                                } else if (opCrit == 3) {
                                    crit = CRITERIO_COSTO;
                                }
                                ResultadoRuta resRuta = ejecutarDijkstra(
                                    g, idOrigen, idDestino, crit, idPerfil, claseFisica, modoEstricto
                                );
                                if (resRuta.valido) {
                                    mostrarResultadoRutaConEtiqueta(
                                        resRuta, "RESULTADO DE CALCULO DE RUTA (IDA)", false
                                    );
                                    int idGuard = registrarRutaEnHistorial(resRuta);
                                    ofrecerYCalcularRegreso(resRuta, modoEstricto, idGuard);
                                } else {
                                    mostrarResultadoRuta(resRuta);
                                }
                            }
                        }
                    }
                }
            } else if (opcion == 2) {
                bool enHistorial = true;
                while (enHistorial) {
                    dibujarCabeceraModulo("HISTORIAL DE CONSULTAS",
                                          "Seleccione un viaje para ver detalles o comparar", "");
                    const vector<RegistroConsulta>& hist = sesion.obtenerGrafo().obtenerHistorial();
                    if (hist.empty()) {
                        renderer.escribirEn(2, 6, "No hay consultas registradas aun en la sesion activa.",
                                            PaletaColores::COLOR_ADVERTENCIA);
                        if (renderer.obtenerTieneConsolaReal()) {
                            gotoxy(0, 10);
                        }
                        renderer.pausar("Presione una tecla para volver...");
                        enHistorial = false;
                    } else {
                        size_t inicio = 0;
                        if (hist.size() > 14) {
                            inicio = hist.size() - 14;
                        }
                        vector<RegistroConsulta> visibles;
                        size_t i = inicio;
                        SHORT fila = 6;
                        while (i < hist.size()) {
                            const RegistroConsulta& h = hist[i];
                            visibles.push_back(h);
                            string linea = "[" + enteroATexto(static_cast<int>(visibles.size())) + "] #" +
                                           enteroATexto(h.idConsulta) + " " +
                                           sesion.obtenerGrafo().obtenerNombreCiudadPorId(h.idOrigen) + " -> " +
                                           sesion.obtenerGrafo().obtenerNombreCiudadPorId(h.idDestino) +
                                           " [" + h.criterio + " | " + h.categoriaPeaje + "] " +
                                           dobleATexto(h.distanciaKm, 1) + " km | " +
                                           formatearMonedaCop(h.costoTotalCop);
                            renderer.escribirEn(2, fila, truncarUtf8(linea, 92), PaletaColores::COLOR_BASE);
                            fila = static_cast<SHORT>(fila + 1);
                            i = i + 1;
                        }
                        if (renderer.obtenerTieneConsolaReal()) {
                            gotoxy(0, static_cast<SHORT>(fila + 1));
                        }
                        cout << endl;
                        renderer.dibujarSeparador(96);
                        cout << "  [1] Ver detalles completos de un viaje   [2] Comparar dos viajes del historial   [0] Volver" << endl;
                        int opHist = 0;
                        if (!renderer.leerEnteroEnRango("  Accion (0-2): ", 0, 2, opHist) || opHist == 0) {
                            enHistorial = false;
                        } else if (opHist == 1) {
                            int sel = 0;
                            if (renderer.leerEnteroEnRango(
                                    "  Numero del viaje a detallar (1-" +
                                        enteroATexto(static_cast<int>(visibles.size())) + "): ",
                                    1,
                                    static_cast<int>(visibles.size()),
                                    sel)) {
                                const RegistroConsulta& elegido = visibles[static_cast<size_t>(sel - 1)];
                                mostrarDetalleConsultaHistorial(elegido);
                            }
                        } else if (opHist == 2) {
                            if (visibles.size() < 2) {
                                renderer.mostrarAdvertencia(
                                    "Se requieren al menos 2 viajes registrados en el historial para comparar."
                                );
                                renderer.pausar("Presione una tecla para continuar...");
                            } else {
                                int selA = 0;
                                int selB = 0;
                                if (renderer.leerEnteroEnRango(
                                        "  Numero del primer viaje (1-" +
                                            enteroATexto(static_cast<int>(visibles.size())) + "): ",
                                        1,
                                        static_cast<int>(visibles.size()),
                                        selA) &&
                                    renderer.leerEnteroEnRango(
                                        "  Numero del segundo viaje (1-" +
                                            enteroATexto(static_cast<int>(visibles.size())) + "): ",
                                        1,
                                        static_cast<int>(visibles.size()),
                                        selB)) {
                                    if (selA == selB) {
                                        renderer.mostrarError("Debe seleccionar dos viajes distintos para comparar.");
                                        renderer.pausar("Presione una tecla para continuar...");
                                    } else {
                                        const RegistroConsulta& va = visibles[static_cast<size_t>(selA - 1)];
                                        const RegistroConsulta& vb = visibles[static_cast<size_t>(selB - 1)];
                                        mostrarComparacionConsultas(
                                            va,
                                            "Viaje #" + enteroATexto(va.idConsulta),
                                            vb,
                                            "Viaje #" + enteroATexto(vb.idConsulta)
                                        );
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    void menuCiudades() {
        bool continuar = true;
        while (continuar) {
            dibujarCabeceraModulo("ADMINISTRACION - CIUDADES E INTERSECCIONES",
                                  "Vertices del grafo dirigido", "");
            renderer.mostrarOpcionMenu(3, 6, "1", "Listar todas las ciudades / intersecciones");
            renderer.mostrarOpcionMenu(3, 7, "2", "Listar solo vertices activos");
            renderer.mostrarOpcionMenu(3, 8, "3", "Buscar por ID o nombre / departamento");
            renderer.mostrarOpcionMenu(3, 9, "4", "Registrar nueva ciudad o interseccion");
            renderer.mostrarOpcionMenu(3, 10, "5", "Editar ciudad o interseccion existente");
            renderer.mostrarOpcionMenu(3, 11, "6", "Desactivar o reactivar ciudad (borrado logico)");
            renderer.mostrarOpcionMenu(3, 12, "7", "Eliminar ciudad fisicamente (con proteccion FK)");
            renderer.mostrarOpcionMenu(3, 13, "0", "Volver al menu principal");
            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(0, 15);
            }
            renderer.dibujarPie("Seleccione una opcion...");

            int opcion = 0;
            if (!renderer.leerEnteroEnRango("  Opcion: ", 0, 7, opcion)) {
                continuar = false;
            } else if (opcion == 0) {
                continuar = false;
            } else if (opcion == 1) {
                listarCiudadesPaginado(false);
            } else if (opcion == 2) {
                listarCiudadesPaginado(true);
            } else if (opcion == 3) {
                string q = renderer.leerLinea("  Ingrese ID, nombre o departamento: ", false);
                vector<Ciudad> res = sesion.obtenerGrafo().buscarCiudadesPorTexto(q, false);
                dibujarCabeceraModulo("BUSQUEDA DE CIUDADES", "Consulta: " + q, "");
                if (res.empty()) {
                    renderer.escribirEn(2, 6, "Sin coincidencias.", PaletaColores::COLOR_ADVERTENCIA);
                } else {
                    SHORT f = 6;
                    size_t i = 0;
                    while (i < res.size() && i < 16) {
                        const Ciudad& c = res[i];
                        string txt = enteroATexto(c.idCiudad) + " | " + c.nombre + " (" +
                                     c.departamento + ") | " + c.tipoVertice + " | " +
                                     c.estadoConectividad + " | Lat " + dobleATexto(c.latitud, 4) +
                                     " Lon " + dobleATexto(c.longitud, 4);
                        renderer.escribirEn(2, f, truncarUtf8(txt, 92), PaletaColores::COLOR_BASE);
                        f = static_cast<SHORT>(f + 1);
                        i = i + 1;
                    }
                }
                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 23);
                }
                renderer.pausar("Presione una tecla...");
            } else if (opcion == 4) {
                Ciudad c;
                int sugId = sesion.obtenerGrafo().obtenerSiguienteIdCiudad();
                c.idCiudad = renderer.leerEnteroConDefecto("  ID ciudad / interseccion", sugId);
                c.nombre = renderer.leerLinea("  Nombre: ", false);
                c.departamento = renderer.leerLinea("  Departamento: ", false);
                c.tipoVertice = leerTipoVertice();
                renderer.leerDoble("  Latitud WGS84 [-4.5 a 13.8]: ", c.latitud);
                renderer.leerDoble("  Longitud WGS84 [-82.0 a -66.5]: ", c.longitud);
                c.estadoConectividad = leerEstadoConectividad();
                c.fuenteCoordenadas = renderer.leerLineaConDefecto("  Fuente coordenadas", "REGISTRO_USUARIO");
                c.activo = true;

                if (!esCoordenadaColombia(c.latitud, c.longitud)) {
                    renderer.mostrarError("Coordenadas fuera del rango geografico de Colombia.");
                } else {
                    mostrarProcesandoBd("Registrando ciudad", false);
                    ResultadoOperacionCrud res = sesion.crearCiudad(c);
                    mostrarResultadoCrud(res);
                }
                renderer.pausar("Presione una tecla...");
            } else if (opcion == 5) {
                int idEditar = 0;
                renderer.leerEntero("  ID de la ciudad a editar: ", idEditar);
                int idx = sesion.obtenerGrafo().buscarIndiceCiudad(idEditar);
                if (idx == -1) {
                    renderer.mostrarError("No se encontro: No existe ciudad con ID " + enteroATexto(idEditar));
                } else {
                    Ciudad c = sesion.obtenerGrafo().obtenerCiudades()[static_cast<size_t>(idx)];
                    c.nombre = renderer.leerLineaConDefecto("  Nombre", c.nombre);
                    c.departamento = renderer.leerLineaConDefecto("  Departamento", c.departamento);
                    if (renderer.leerSiNo("  Cambiar tipo de vertice?", false)) {
                        c.tipoVertice = leerTipoVertice();
                    }
                    c.latitud = renderer.leerDobleConDefecto("  Latitud", c.latitud, 6);
                    c.longitud = renderer.leerDobleConDefecto("  Longitud", c.longitud, 6);
                    if (renderer.leerSiNo("  Cambiar estado de conectividad?", false)) {
                        c.estadoConectividad = leerEstadoConectividad();
                    }
                    c.fuenteCoordenadas = renderer.leerLineaConDefecto("  Fuente coordenadas", c.fuenteCoordenadas);
                    if (!esCoordenadaColombia(c.latitud, c.longitud)) {
                        renderer.mostrarError("Coordenadas fuera del rango geografico de Colombia.");
                    } else {
                        mostrarProcesandoBd("Actualizando ciudad", false);
                        ResultadoOperacionCrud res = sesion.actualizarCiudad(c);
                        mostrarResultadoCrud(res);
                    }
                }
                renderer.pausar("Presione una tecla...");
            } else if (opcion == 6) {
                int idC = 0;
                renderer.leerEntero("  ID de la ciudad a desactivar/reactivar: ", idC);
                int idx = sesion.obtenerGrafo().buscarIndiceCiudad(idC);
                if (idx == -1) {
                    renderer.mostrarError("No se encontro: Ciudad inexistente.");
                } else {
                    bool estadoActual = sesion.obtenerGrafo().obtenerCiudades()[static_cast<size_t>(idx)].activo;
                    string txtEstado = "INACTIVO";
                    if (estadoActual) {
                        txtEstado = "ACTIVO";
                    }
                    cout << "  Estado actual: " << txtEstado << endl;
                    bool nuevoEst = !estadoActual;
                    if (renderer.leerSiNo("  Confirmar cambio de estado?", true)) {
                        mostrarProcesandoBd("Actualizando estado de ciudad", false);
                        ResultadoOperacionCrud res = sesion.cambiarEstadoCiudad(idC, nuevoEst);
                        mostrarResultadoCrud(res);
                    }
                }
                renderer.pausar("Presione una tecla...");
            } else if (opcion == 7) {
                int idDel = 0;
                renderer.leerEntero("  ID de ciudad a eliminar fisicamente: ", idDel);
                if (renderer.leerSiNo("  Confirmar eliminacion fisica irreversible?", false)) {
                    mostrarProcesandoBd("Eliminando ciudad", false);
                    ResultadoOperacionCrud res = sesion.eliminarCiudad(idDel);
                    mostrarResultadoCrud(res);
                }
                renderer.pausar("Presione una tecla...");
            }
        }
    }

    void listarTramosPaginado() const {
        const GrafoVial& g = sesion.obtenerGrafo();
        const vector<AristaVial>& tramos = g.obtenerTramos();
        if (tramos.empty()) {
            dibujarCabeceraModulo("TRAMOS VIALES", "Listado vacio", "");
            renderer.escribirEn(2, 6, "No hay tramos viales registrados en esta sesion.",
                                PaletaColores::COLOR_ADVERTENCIA);
            renderer.pausar("Presione una tecla...");
        } else {
            vector<int> anchos;
            anchos.push_back(4);
            anchos.push_back(18);
            anchos.push_back(18);
            anchos.push_back(24);
            anchos.push_back(9);
            anchos.push_back(8);
            anchos.push_back(6);

            vector<string> cab;
            cab.push_back("ID");
            cab.push_back("Origen");
            cab.push_back("Destino");
            cab.push_back("Corredor");
            cab.push_back("Dist km");
            cab.push_back("Tiempo");
            cab.push_back("Est");

            size_t porPagina = 14;
            size_t totalPag = (tramos.size() + porPagina - 1) / porPagina;
            size_t pagina = 0;
            while (pagina < totalPag) {
                dibujarCabeceraModulo(
                    "TRAMOS VIALES",
                    "Pagina " + enteroATexto(static_cast<int>(pagina + 1)) +
                        "/" + enteroATexto(static_cast<int>(totalPag)),
                    ""
                );
                renderer.dibujarFilaTabla(1, 5, anchos, cab, PaletaColores::COLOR_MARCO_TITULO);
                renderer.dibujarSeparadorEn(1, 6, 95);

                size_t inicio = pagina * porPagina;
                size_t fin = inicio + porPagina;
                if (fin > tramos.size()) {
                    fin = tramos.size();
                }
                SHORT fila = 7;
                size_t idx = inicio;
                while (idx < fin) {
                    const AristaVial& t = tramos[idx];
                    vector<string> row;
                    row.push_back(enteroATexto(t.idTramo));
                    row.push_back(g.obtenerNombreCiudadPorId(t.idOrigen));
                    row.push_back(g.obtenerNombreCiudadPorId(t.idDestino));
                    row.push_back(t.nombreCorredor);
                    row.push_back(dobleATexto(t.distanciaKm, 2));
                    row.push_back(dobleATexto(t.tiempoEstimadoMin, 0) + "m");
                    string est = "OFF";
                    WORD col = PaletaColores::COLOR_ADVERTENCIA;
                    if (t.activo) {
                        est = "ON";
                        col = PaletaColores::COLOR_BASE;
                    }
                    row.push_back(est);
                    renderer.dibujarFilaTabla(1, fila, anchos, row, col);
                    fila = static_cast<SHORT>(fila + 1);
                    idx = idx + 1;
                }
                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 22);
                }
                renderer.pausar("Presione una tecla para continuar...");
                pagina = pagina + 1;
            }
        }
    }

    void menuRutas() {
        bool continuar = true;
        while (continuar) {
            dibujarCabeceraModulo("ADMINISTRACION - RUTAS Y TRAMOS VIALES",
                                  "Aristas dirigidas con soporte bidireccional", "");
            renderer.mostrarOpcionMenu(3, 6, "1", "Listar todos los tramos viales");
            renderer.mostrarOpcionMenu(3, 7, "2", "Consultar aristas salientes (adyacencia) de un vertice");
            renderer.mostrarOpcionMenu(3, 8, "3", "Agregar nuevo tramo vial (+ sentido de regreso opcional)");
            renderer.mostrarOpcionMenu(3, 9, "4", "Editar tramo vial existente");
            renderer.mostrarOpcionMenu(3, 10, "5", "Desactivar o reactivar tramo");
            renderer.mostrarOpcionMenu(3, 11, "6", "Eliminar tramo fisicamente");
            renderer.mostrarOpcionMenu(3, 12, "0", "Volver al menu principal");
            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(0, 14);
            }
            renderer.dibujarPie("Seleccione una opcion...");

            int opcion = 0;
            if (!renderer.leerEnteroEnRango("  Opcion: ", 0, 6, opcion)) {
                continuar = false;
            } else if (opcion == 0) {
                continuar = false;
            } else if (opcion == 1) {
                listarTramosPaginado();
            } else if (opcion == 2) {
                int idV = 0;
                if (seleccionarCiudadInteractiva("Vertice a consultar", false, idV)) {
                    const GrafoVial& g = sesion.obtenerGrafo();
                    const vector<AristaVial>& trs = g.obtenerTramos();
                    dibujarCabeceraModulo("CONEXIONES DESDE ESTA CIUDAD",
                                          g.obtenerNombreCiudadPorId(idV) + " (ID " + enteroATexto(idV) + ")", "");
                    SHORT fila = 6;
                    int conteo = 0;
                    size_t i = 0;
                    while (i < trs.size()) {
                        if (trs[i].idOrigen == idV) {
                            string txt = "T" + enteroATexto(trs[i].idTramo) + " -> " +
                                         g.obtenerNombreCiudadPorId(trs[i].idDestino) + " | " +
                                         dobleATexto(trs[i].distanciaKm, 2) + " km | " +
                                         dobleATexto(trs[i].tiempoEstimadoMin, 1) + " min | " +
                                         enteroATexto(static_cast<int>(trs[i].idsPeajes.size())) + " peajes";
                            renderer.escribirEn(2, fila, truncarUtf8(txt, 92), PaletaColores::COLOR_BASE);
                            fila = static_cast<SHORT>(fila + 1);
                            conteo = conteo + 1;
                        }
                        i = i + 1;
                    }
                    if (conteo == 0) {
                        renderer.escribirEn(2, 6, "Vertice de grado saliente 0 (sin aristas salientes).",
                                            PaletaColores::COLOR_ADVERTENCIA);
                    }
                    if (renderer.obtenerTieneConsolaReal()) {
                        gotoxy(0, 22);
                    }
                    renderer.pausar("Presione una tecla...");
                }
            } else if (opcion == 3) {
                int idO = 0;
                int idD = 0;
                if (seleccionarCiudadInteractiva("Ciudad Origen", true, idO) &&
                    seleccionarCiudadInteractiva("Ciudad Destino", true, idD)) {
                    if (idO == idD) {
                        renderer.mostrarError("El origen y destino del tramo no pueden ser iguales.");
                    } else {
                        AristaVial t;
                        t.idTramo = renderer.leerEnteroConDefecto(
                            "  ID tramo", sesion.obtenerGrafo().obtenerSiguienteIdTramo()
                        );
                        t.idOrigen = idO;
                        t.idDestino = idD;
                        t.nombreCorredor = renderer.leerLinea("  Nombre del corredor vial: ", false);
                        t.tipoVia = leerTipoVia();
                        renderer.leerDoble("  Distancia en km (> 0): ", t.distanciaKm);

                        if (renderer.leerSiNo("  Calcular tiempo con velocidad referencial INVIAS segun tipo_via?", true)) {
                            t.tiempoEstimadoMin = calcularTiempoRespaldoMin(t.distanciaKm, t.tipoVia);
                            t.fuenteDatos = "Calculo manual CRUD (velocidad referencial tipo_via)";
                            t.estadoDato = "ESTIMACION_TECNICA";
                            renderer.mostrarExito("Tiempo estimado calculado: " +
                                                  dobleATexto(t.tiempoEstimadoMin, 1) + " min (" +
                                                  t.estadoDato + ")");
                        } else {
                            renderer.leerDoble("  Tiempo estimado en minutos (> 0): ", t.tiempoEstimadoMin);
                            t.fuenteDatos = renderer.leerLineaConDefecto("  Fuente de datos", "MANUAL_USUARIO");
                            t.estadoDato = renderer.leerLineaConDefecto("  Estado dato", "ESTIMACION_TECNICA");
                        }
                        t.activo = true;

                        if (t.distanciaKm <= 0.0 || t.tiempoEstimadoMin <= 0.0) {
                            renderer.mostrarError("Distancia y tiempo deben ser mayores que cero.");
                        } else {
                            mostrarProcesandoBd("Registrando tramo vial", false);
                            ResultadoOperacionCrud res = sesion.crearTramo(t);
                            mostrarResultadoCrud(res);
                            if (res.exito && renderer.leerSiNo("  Crear tambien el tramo inverso (" +
                                                               sesion.obtenerGrafo().obtenerNombreCiudadPorId(idD) +
                                                               " -> " +
                                                               sesion.obtenerGrafo().obtenerNombreCiudadPorId(idO) +
                                                               ")?", false)) {
                                AristaVial inv = t;
                                inv.idTramo = sesion.obtenerGrafo().obtenerSiguienteIdTramo();
                                inv.idOrigen = idD;
                                inv.idDestino = idO;
                                mostrarProcesandoBd("Registrando tramo inverso", false);
                                ResultadoOperacionCrud resInv = sesion.crearTramo(inv);
                                mostrarResultadoCrud(resInv);
                            }
                        }
                    }
                    renderer.pausar("Presione una tecla...");
                }
            } else if (opcion == 4) {
                int idT = 0;
                renderer.leerEntero("  ID del tramo a editar: ", idT);
                int idx = sesion.obtenerGrafo().buscarIndiceTramo(idT);
                if (idx == -1) {
                    renderer.mostrarError("No se encontro: Tramo inexistente.");
                } else {
                    AristaVial t = sesion.obtenerGrafo().obtenerTramos()[static_cast<size_t>(idx)];
                    t.nombreCorredor = renderer.leerLineaConDefecto("  Nombre corredor", t.nombreCorredor);
                    if (renderer.leerSiNo("  Cambiar tipo de via?", false)) {
                        t.tipoVia = leerTipoVia();
                    }
                    t.distanciaKm = renderer.leerDobleConDefecto("  Distancia km", t.distanciaKm, 2);
                    t.tiempoEstimadoMin = renderer.leerDobleConDefecto("  Tiempo min", t.tiempoEstimadoMin, 1);
                    t.fuenteDatos = renderer.leerLineaConDefecto("  Fuente", t.fuenteDatos);
                    t.estadoDato = renderer.leerLineaConDefecto("  Estado dato", t.estadoDato);
                    mostrarProcesandoBd("Actualizando tramo vial", false);
                    ResultadoOperacionCrud res = sesion.actualizarTramo(t);
                    mostrarResultadoCrud(res);
                }
                renderer.pausar("Presione una tecla...");
            } else if (opcion == 5) {
                int idT = 0;
                renderer.leerEntero("  ID del tramo a desactivar/reactivar: ", idT);
                int idx = sesion.obtenerGrafo().buscarIndiceTramo(idT);
                if (idx == -1) {
                    renderer.mostrarError("No se encontro: Tramo inexistente.");
                } else {
                    bool estAct = sesion.obtenerGrafo().obtenerTramos()[static_cast<size_t>(idx)].activo;
                    string txtEstTr = "INACTIVO";
                    if (estAct) {
                        txtEstTr = "ACTIVO";
                    }
                    cout << "  Estado actual: " << txtEstTr << endl;
                    if (renderer.leerSiNo("  Confirmar cambio de estado?", true)) {
                        mostrarProcesandoBd("Actualizando estado del tramo", false);
                        ResultadoOperacionCrud res = sesion.cambiarEstadoTramo(idT, !estAct);
                        mostrarResultadoCrud(res);
                    }
                }
                renderer.pausar("Presione una tecla...");
            } else if (opcion == 6) {
                int idT = 0;
                renderer.leerEntero("  ID del tramo a eliminar fisicamente: ", idT);
                if (renderer.leerSiNo("  Confirmar eliminacion fisica?", false)) {
                    mostrarProcesandoBd("Eliminando tramo vial", false);
                    ResultadoOperacionCrud res = sesion.eliminarTramo(idT);
                    mostrarResultadoCrud(res);
                }
                renderer.pausar("Presione una tecla...");
            }
        }
    }

    void listarPeajesPaginado() const {
        const vector<Peaje>& peajes = sesion.obtenerGrafo().obtenerPeajes();
        if (peajes.empty()) {
            dibujarCabeceraModulo("ESTACIONES DE PEAJE", "Listado vacio", "");
            renderer.escribirEn(2, 6, "No hay peajes registrados en esta sesion.",
                                PaletaColores::COLOR_ADVERTENCIA);
            renderer.pausar("Presione una tecla...");
        } else {
            vector<int> anchos;
            anchos.push_back(4);
            anchos.push_back(22);
            anchos.push_back(15);
            anchos.push_back(22);
            anchos.push_back(14);
            anchos.push_back(12);

            vector<string> cab;
            cab.push_back("ID");
            cab.push_back("Nombre Peaje");
            cab.push_back("Departamento");
            cab.push_back("Concesion");
            cab.push_back("Sentido");
            cab.push_back("Coords");

            size_t porPagina = 14;
            size_t totalPag = (peajes.size() + porPagina - 1) / porPagina;
            size_t pagina = 0;
            while (pagina < totalPag) {
                dibujarCabeceraModulo(
                    "ESTACIONES DE PEAJE",
                    "Pagina " + enteroATexto(static_cast<int>(pagina + 1)) +
                        "/" + enteroATexto(static_cast<int>(totalPag)),
                    ""
                );
                renderer.dibujarFilaTabla(1, 5, anchos, cab, PaletaColores::COLOR_MARCO_TITULO);
                renderer.dibujarSeparadorEn(1, 6, 95);

                size_t inicio = pagina * porPagina;
                size_t fin = inicio + porPagina;
                if (fin > peajes.size()) {
                    fin = peajes.size();
                }
                SHORT fila = 7;
                size_t idx = inicio;
                while (idx < fin) {
                    const Peaje& p = peajes[idx];
                    vector<string> row;
                    row.push_back(enteroATexto(p.idPeaje));
                    row.push_back(p.nombre);
                    row.push_back(p.departamento);
                    row.push_back(p.concesion);
                    row.push_back(p.sentidoCobro);
                    string coords = "PENDIENTE";
                    WORD col = PaletaColores::COLOR_ADVERTENCIA;
                    if (p.tieneCoordenadas && p.activo) {
                        coords = "OSM/OK";
                        col = PaletaColores::COLOR_BASE;
                    } else if (!p.activo) {
                        coords = "INACTIVO";
                    }
                    row.push_back(coords);
                    renderer.dibujarFilaTabla(1, fila, anchos, row, col);
                    fila = static_cast<SHORT>(fila + 1);
                    idx = idx + 1;
                }
                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 22);
                }
                renderer.pausar("Presione una tecla para continuar...");
                pagina = pagina + 1;
            }
        }
    }

    void menuTarifasPeaje() {
        bool continuar = true;
        while (continuar) {
            dibujarCabeceraModulo("TARIFAS POR CATEGORIA DE PEAJE",
                                  "Esquemas 5_CAT, 7_CAT y 7_SUB_II (IIA/IIB/IIC)", "");
            renderer.mostrarOpcionMenu(3, 6, "1", "Ver tarifas y esquema tarifario de un peaje");
            renderer.mostrarOpcionMenu(3, 7, "2", "Registrar tarifa para una categoria");
            renderer.mostrarOpcionMenu(3, 8, "3", "Editar valor o vigencia de una tarifa");
            renderer.mostrarOpcionMenu(3, 9, "4", "Eliminar tarifa");
            renderer.mostrarOpcionMenu(3, 10, "0", "Volver a gestion de peajes");
            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(0, 12);
            }
            renderer.dibujarPie("Seleccione una opcion...");
            int op = 0;
            if (!renderer.leerEnteroEnRango("  Opcion: ", 0, 4, op)) {
                continuar = false;
            } else if (op == 0) {
                continuar = false;
            } else if (op == 1) {
                int idP = 0;
                renderer.leerEntero("  ID del peaje: ", idP);
                const GrafoVial& g = sesion.obtenerGrafo();
                int idxP = g.buscarIndicePeaje(idP);
                if (idxP == -1) {
                    renderer.mostrarError("Peaje no encontrado.");
                } else {
                    const Peaje& pj = g.obtenerPeajes()[static_cast<size_t>(idxP)];
                    vector<string> cats = g.obtenerCategoriasDePeaje(idP);
                    int esq = detectarEsquemaDesdeCategorias(cats);
                    cout << endl << "  Peaje: " << pj.nombre << " (" << pj.concesion
                         << ") | Esquema detectado: ";
                    if (esq == ESQUEMA_5_CAT) {
                        cout << "5_CAT (I..V)";
                    } else if (esq == ESQUEMA_7_CAT) {
                        cout << "7_CAT (I..VII)";
                    } else if (esq == ESQUEMA_7_SUB_II) {
                        cout << "7_SUB_II (I, IIA, IIB, IIC, III..V)";
                    } else {
                        cout << "NO_RECONOCIDO / INCOMPLETO";
                    }
                    cout << endl;
                    const vector<TarifaPeaje>& tars = g.obtenerTarifas();
                    size_t i = 0;
                    while (i < tars.size()) {
                        if (tars[i].idPeaje == idP) {
                            cout << "    Tarifa #" << tars[i].idTarifa << " | Cat. "
                                 << tars[i].categoria << " : "
                                 << formatearMonedaCop(tars[i].valorCop) << " | Vig. "
                                 << tars[i].fechaVigencia << " | " << tars[i].fuente << endl;
                        }
                        i = i + 1;
                    }
                }
                renderer.pausar("Presione una tecla...");
            } else if (op == 2) {
                TarifaPeaje t;
                t.idTarifa = renderer.leerEnteroConDefecto(
                    "  ID tarifa", sesion.obtenerGrafo().obtenerSiguienteIdTarifa()
                );
                renderer.leerEntero("  ID peaje: ", t.idPeaje);
                t.categoria = aMayusculasAscii(
                    renderer.leerLinea("  Categoria exacta (ej. I, II, IIA, III..VII): ", false)
                );
                renderer.leerDoble("  Valor COP (>= 0, o -1 si pendiente): ", t.valorCop);
                t.fechaVigencia = renderer.leerLineaConDefecto("  Fecha vigencia (YYYY-MM-DD)", obtenerFechaActualIso());
                t.fuente = renderer.leerLineaConDefecto("  Fuente", "Resolucion vigente");
                mostrarProcesandoBd("Registrando tarifa de peaje", false);
                ResultadoOperacionCrud res = sesion.crearTarifa(t);
                mostrarResultadoCrud(res);
                renderer.pausar("Presione una tecla...");
            } else if (op == 3) {
                int idT = 0;
                renderer.leerEntero("  ID de la tarifa a editar: ", idT);
                int idx = sesion.obtenerGrafo().buscarIndiceTarifa(idT);
                if (idx == -1) {
                    renderer.mostrarError("No se encontro: Tarifa inexistente.");
                } else {
                    TarifaPeaje t = sesion.obtenerGrafo().obtenerTarifas()[static_cast<size_t>(idx)];
                    t.valorCop = renderer.leerDobleConDefecto("  Valor COP", t.valorCop, 0);
                    t.fechaVigencia = renderer.leerLineaConDefecto("  Fecha vigencia", t.fechaVigencia);
                    t.fuente = renderer.leerLineaConDefecto("  Fuente", t.fuente);
                    mostrarProcesandoBd("Actualizando tarifa de peaje", false);
                    ResultadoOperacionCrud res = sesion.actualizarTarifa(t);
                    mostrarResultadoCrud(res);
                }
                renderer.pausar("Presione una tecla...");
            } else if (op == 4) {
                int idT = 0;
                renderer.leerEntero("  ID tarifa a eliminar: ", idT);
                if (renderer.leerSiNo("  Confirmar eliminacion?", false)) {
                    mostrarProcesandoBd("Eliminando tarifa", false);
                    ResultadoOperacionCrud res = sesion.eliminarTarifa(idT);
                    mostrarResultadoCrud(res);
                }
                renderer.pausar("Presione una tecla...");
            }
        }
    }

    void menuPeajes() {
        bool continuar = true;
        while (continuar) {
            dibujarCabeceraModulo("ADMINISTRACION - PEAJES Y TARIFAS",
                                  "Control de unicidad por sentido y esquemas reales", "");
            renderer.mostrarOpcionMenu(3, 6, "1", "Listar estaciones de peaje");
            renderer.mostrarOpcionMenu(3, 7, "2", "Crear nueva estacion de peaje");
            renderer.mostrarOpcionMenu(3, 8, "3", "Editar / desactivar / eliminar estacion de peaje");
            renderer.mostrarOpcionMenu(3, 9, "4", "Gestionar tarifas por categoria (I..VII / IIA..IIC)");
            renderer.mostrarOpcionMenu(3, 10, "5", "Asignar un peaje a un tramo vial");
            renderer.mostrarOpcionMenu(3, 11, "6", "Desasociar peaje de tramo");
            renderer.mostrarOpcionMenu(3, 12, "0", "Volver al menu principal");
            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(0, 14);
            }
            renderer.dibujarPie("Seleccione una opcion...");
            int opcion = 0;
            if (!renderer.leerEnteroEnRango("  Opcion: ", 0, 6, opcion)) {
                continuar = false;
            } else if (opcion == 0) {
                continuar = false;
            } else if (opcion == 1) {
                listarPeajesPaginado();
            } else if (opcion == 2) {
                Peaje p;
                p.idPeaje = renderer.leerEnteroConDefecto(
                    "  ID peaje", sesion.obtenerGrafo().obtenerSiguienteIdPeaje()
                );
                p.nombre = renderer.leerLinea("  Nombre del peaje: ", false);
                p.departamento = renderer.leerLinea("  Departamento: ", false);
                p.corredorVial = renderer.leerLinea("  Corredor vial: ", true);
                p.concesion = renderer.leerLinea("  Concesion / Administrador: ", true);
                p.tieneCoordenadas = renderer.leerSiNo("  Ingresar coordenadas ahora?", false);
                if (p.tieneCoordenadas) {
                    renderer.leerDoble("  Latitud: ", p.latitud);
                    renderer.leerDoble("  Longitud: ", p.longitud);
                }
                cout << "  Sentido de cobro: [1] BIDIRECCIONAL  [2] UNIDIRECCIONAL" << endl;
                int opS = 1;
                renderer.leerEnteroEnRango("  Sentido (1-2): ", 1, 2, opS);
                if (opS == 2) {
                    p.sentidoCobro = "UNIDIRECCIONAL";
                } else {
                    p.sentidoCobro = "BIDIRECCIONAL";
                }
                p.fuente = renderer.leerLineaConDefecto("  Fuente", "ANI / Concesionario");
                p.estadoDato = renderer.leerLineaConDefecto("  Estado dato", "PENDIENTE_VALIDACION");
                p.activo = true;

                if (p.tieneCoordenadas && !esCoordenadaColombia(p.latitud, p.longitud)) {
                    renderer.mostrarError("Coordenadas de peaje fuera del rango de Colombia.");
                } else {
                    mostrarProcesandoBd("Registrando peaje", false);
                    ResultadoOperacionCrud res = sesion.crearPeaje(p);
                    mostrarResultadoCrud(res);
                }
                renderer.pausar("Presione una tecla...");
            } else if (opcion == 3) {
                int idP = 0;
                renderer.leerEntero("  ID del peaje: ", idP);
                int idx = sesion.obtenerGrafo().buscarIndicePeaje(idP);
                if (idx == -1) {
                    renderer.mostrarError("No se encontro: Peaje inexistente.");
                } else {
                    cout << "  Accion: [1] Editar  [2] Desactivar/Reactivar  [3] Eliminar fisicamente" << endl;
                    int acc = 1;
                    renderer.leerEnteroEnRango("  Accion (1-3): ", 1, 3, acc);
                    if (acc == 1) {
                        Peaje p = sesion.obtenerGrafo().obtenerPeajes()[static_cast<size_t>(idx)];
                        p.nombre = renderer.leerLineaConDefecto("  Nombre", p.nombre);
                        p.departamento = renderer.leerLineaConDefecto("  Departamento", p.departamento);
                        p.corredorVial = renderer.leerLineaConDefecto("  Corredor", p.corredorVial);
                        p.concesion = renderer.leerLineaConDefecto("  Concesion", p.concesion);
                        if (renderer.leerSiNo("  Actualizar coordenadas?", false)) {
                            p.tieneCoordenadas = true;
                            renderer.leerDoble("  Latitud: ", p.latitud);
                            renderer.leerDoble("  Longitud: ", p.longitud);
                        }
                        if (p.tieneCoordenadas && !esCoordenadaColombia(p.latitud, p.longitud)) {
                            renderer.mostrarError("Coordenadas fuera de rango Colombia.");
                        } else {
                            mostrarProcesandoBd("Actualizando peaje", false);
                            ResultadoOperacionCrud res = sesion.actualizarPeaje(p);
                            mostrarResultadoCrud(res);
                        }
                    } else if (acc == 2) {
                        bool est = sesion.obtenerGrafo().obtenerPeajes()[static_cast<size_t>(idx)].activo;
                        mostrarProcesandoBd("Actualizando estado del peaje", false);
                        ResultadoOperacionCrud res = sesion.cambiarEstadoPeaje(idP, !est);
                        mostrarResultadoCrud(res);
                    } else {
                        if (renderer.leerSiNo("  Confirmar eliminacion fisica?", false)) {
                            mostrarProcesandoBd("Eliminando peaje", false);
                            ResultadoOperacionCrud res = sesion.eliminarPeaje(idP);
                            mostrarResultadoCrud(res);
                        }
                    }
                }
                renderer.pausar("Presione una tecla...");
            } else if (opcion == 4) {
                menuTarifasPeaje();
            } else if (opcion == 5) {
                AsociacionTramoPeaje tp;
                renderer.leerEntero("  Codigo del tramo vial: ", tp.idTramo);
                renderer.leerEntero("  ID del peaje: ", tp.idPeaje);
                renderer.leerEnteroEnRango("  Orden en el tramo (>= 1): ", 1, 50, tp.ordenEnTramo);
                mostrarProcesandoBd("Asociando peaje al tramo", false);
                ResultadoOperacionCrud res = sesion.asociarPeajeTramo(tp);
                mostrarResultadoCrud(res);
                renderer.pausar("Presione una tecla...");
            } else if (opcion == 6) {
                int idT = 0;
                int idP = 0;
                renderer.leerEntero("  ID del tramo: ", idT);
                renderer.leerEntero("  ID del peaje a desasociar: ", idP);
                mostrarProcesandoBd("Desasociando peaje del tramo", false);
                ResultadoOperacionCrud res = sesion.desasociarPeajeDeTramo(idT, idP);
                mostrarResultadoCrud(res);
                renderer.pausar("Presione una tecla...");
            }
        }
    }

    void menuVehiculosCombustible() {
        bool continuar = true;
        while (continuar) {
            dibujarCabeceraModulo("COMBUSTIBLES Y PERFILES VEHICULARES",
                                  "Conversor oficial galon US -> litro y clases fisicas", "");
            renderer.mostrarOpcionMenu(3, 6, "1", "Listar combustibles vigentes (COP/L)");
            renderer.mostrarOpcionMenu(3, 7, "2", "Registrar combustible (COP/L o galon US -> L)");
            renderer.mostrarOpcionMenu(3, 8, "3", "Actualizar / eliminar combustible");
            renderer.mostrarOpcionMenu(3, 9, "4", "Listar perfiles vehiculares (km/L)");
            renderer.mostrarOpcionMenu(3, 10, "5", "Crear perfil vehicular");
            renderer.mostrarOpcionMenu(3, 11, "6", "Editar / desactivar / eliminar perfil vehicular");
            renderer.mostrarOpcionMenu(3, 12, "0", "Volver al menu principal");
            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(0, 14);
            }
            renderer.dibujarPie("1 galon US = 3.785411784 litros | Seccion 16");
            int op = 0;
            if (!renderer.leerEnteroEnRango("  Opcion: ", 0, 6, op)) {
                continuar = false;
            } else if (op == 0) {
                continuar = false;
            } else if (op == 1) {
                dibujarCabeceraModulo("COMBUSTIBLES REGISTRADOS", "Precios por litro (COP)", "");
                const vector<PrecioCombustible>& combs = sesion.obtenerGrafo().obtenerCombustibles();
                if (combs.empty()) {
                    renderer.escribirEn(2, 6, "Sin combustibles registrados.", PaletaColores::COLOR_ADVERTENCIA);
                } else {
                    SHORT f = 6;
                    size_t i = 0;
                    while (i < combs.size()) {
                        const PrecioCombustible& c = combs[i];
                        string txt = "ID " + enteroATexto(c.idCombustible) + " | " + c.nombre +
                                     " | " + dobleATexto(c.precioCopLitro, 2) + " COP/L (" +
                                     c.unidadOrigen + ") | " + c.fechaActualizacion + " | " + c.estadoDato;
                        renderer.escribirEn(2, f, truncarUtf8(txt, 92), PaletaColores::COLOR_BASE);
                        f = static_cast<SHORT>(f + 1);
                        i = i + 1;
                    }
                }
                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 20);
                }
                renderer.pausar("Presione una tecla...");
            } else if (op == 2) {
                PrecioCombustible c;
                c.idCombustible = renderer.leerEnteroConDefecto(
                    "  ID combustible", sesion.obtenerGrafo().obtenerSiguienteIdCombustible()
                );
                c.nombre = renderer.leerLinea("  Nombre combustible: ", false);
                cout << "  Unidad de ingreso: [1] COP por galon US (conversion automatica)  [2] COP por litro" << endl;
                int u = 1;
                renderer.leerEnteroEnRango("  Unidad (1-2): ", 1, 2, u);
                if (u == 1) {
                    double pGal = 0.0;
                    renderer.leerDoble("  Precio COP / galon US (> 0): ", pGal);
                    c.precioCopLitro = convertirGalonUsALitro(pGal);
                    c.unidadOrigen = "GALON_US";
                    renderer.mostrarExito("Equivalente canonico: " + dobleATexto(c.precioCopLitro, 2) + " COP/L");
                } else {
                    renderer.leerDoble("  Precio COP / litro (> 0): ", c.precioCopLitro);
                    c.unidadOrigen = "LITRO";
                }
                c.fechaActualizacion = renderer.leerLineaConDefecto("  Fecha actualizacion", obtenerFechaActualIso());
                c.fuente = renderer.leerLineaConDefecto("  Fuente", "CREG / MinMinas");
                c.estadoDato = renderer.leerLineaConDefecto("  Estado dato", "OFICIAL");
                mostrarProcesandoBd("Registrando combustible", false);
                ResultadoOperacionCrud res = sesion.crearCombustible(c);
                mostrarResultadoCrud(res);
                renderer.pausar("Presione una tecla...");
            } else if (op == 3) {
                int idC = 0;
                renderer.leerEntero("  ID combustible: ", idC);
                int idx = sesion.obtenerGrafo().buscarIndiceCombustible(idC);
                if (idx == -1) {
                    renderer.mostrarError("No se encontro: Combustible inexistente.");
                } else {
                    cout << "  [1] Actualizar precio/metadatos  [2] Eliminar fisicamente" << endl;
                    int acc = 1;
                    renderer.leerEnteroEnRango("  Accion (1-2): ", 1, 2, acc);
                    if (acc == 1) {
                        PrecioCombustible c = sesion.obtenerGrafo().obtenerCombustibles()[static_cast<size_t>(idx)];
                        if (renderer.leerSiNo("  Ingresar nuevo precio en COP/galon US?", true)) {
                            double pGal = 0.0;
                            renderer.leerDoble("  Precio COP / galon US (> 0): ", pGal);
                            c.precioCopLitro = convertirGalonUsALitro(pGal);
                            c.unidadOrigen = "GALON_US";
                            renderer.mostrarExito("Nuevo precio COP/L: " + dobleATexto(c.precioCopLitro, 2));
                        } else {
                            c.precioCopLitro = renderer.leerDobleConDefecto("  Precio COP/L", c.precioCopLitro, 2);
                        }
                        c.fechaActualizacion = renderer.leerLineaConDefecto("  Fecha", obtenerFechaActualIso());
                        c.fuente = renderer.leerLineaConDefecto("  Fuente", c.fuente);
                        c.estadoDato = renderer.leerLineaConDefecto("  Estado dato", c.estadoDato);
                        mostrarProcesandoBd("Actualizando combustible", false);
                        ResultadoOperacionCrud res = sesion.actualizarCombustible(c);
                        mostrarResultadoCrud(res);
                    } else if (renderer.leerSiNo("  Confirmar eliminacion?", false)) {
                        mostrarProcesandoBd("Eliminando combustible", false);
                        ResultadoOperacionCrud res = sesion.eliminarCombustible(idC);
                        mostrarResultadoCrud(res);
                    }
                }
                renderer.pausar("Presione una tecla...");
            } else if (op == 4) {
                dibujarCabeceraModulo("PERFILES VEHICULARES", "Combustible + rendimiento + clase fisica", "");
                const GrafoVial& g = sesion.obtenerGrafo();
                const vector<PerfilVehicular>& perfs = g.obtenerPerfiles();
                if (perfs.empty()) {
                    renderer.escribirEn(2, 6, "Sin perfiles vehiculares registrados.", PaletaColores::COLOR_ADVERTENCIA);
                } else {
                    SHORT f = 6;
                    size_t i = 0;
                    while (i < perfs.size()) {
                        const PerfilVehicular& p = perfs[i];
                        string txtEstPf = "INACTIVO";
                        if (p.activo) {
                            txtEstPf = "ACTIVO";
                        }
                        string txt = "ID " + enteroATexto(p.idPerfil) + " | " + p.nombre +
                                     " | " + g.obtenerNombreCombustiblePorId(p.idCombustible) +
                                     " | " + dobleATexto(p.rendimientoKmL, 1) + " km/L | " +
                                     p.categoriaPeajeSugerida + " | " + txtEstPf;
                        renderer.escribirEn(2, f, truncarUtf8(txt, 92), PaletaColores::COLOR_BASE);
                        f = static_cast<SHORT>(f + 1);
                        i = i + 1;
                    }
                }
                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 20);
                }
                renderer.pausar("Presione una tecla...");
            } else if (op == 5) {
                PerfilVehicular p;
                p.idPerfil = renderer.leerEnteroConDefecto(
                    "  ID perfil", sesion.obtenerGrafo().obtenerSiguienteIdPerfil()
                );
                p.nombre = renderer.leerLinea("  Nombre perfil vehicular: ", false);
                renderer.leerEntero("  ID combustible asociado: ", p.idCombustible);
                renderer.leerDoble("  Rendimiento (km/L > 0): ", p.rendimientoKmL);
                p.categoriaPeajeSugerida = leerClaseFisicaMenu(false);
                p.fuenteRendimiento = renderer.leerLineaConDefecto("  Fuente rendimiento", "ESTIMACION_TECNICA");
                p.activo = true;
                mostrarProcesandoBd("Registrando perfil vehicular", false);
                ResultadoOperacionCrud res = sesion.crearPerfil(p);
                mostrarResultadoCrud(res);
                renderer.pausar("Presione una tecla...");
            } else if (op == 6) {
                int idP = 0;
                renderer.leerEntero("  ID perfil vehicular: ", idP);
                int idx = sesion.obtenerGrafo().buscarIndicePerfil(idP);
                if (idx == -1) {
                    renderer.mostrarError("No se encontro: Perfil inexistente.");
                } else {
                    cout << "  [1] Editar  [2] Desactivar/Reactivar  [3] Eliminar fisicamente" << endl;
                    int acc = 1;
                    renderer.leerEnteroEnRango("  Accion (1-3): ", 1, 3, acc);
                    if (acc == 1) {
                        PerfilVehicular p = sesion.obtenerGrafo().obtenerPerfiles()[static_cast<size_t>(idx)];
                        p.nombre = renderer.leerLineaConDefecto("  Nombre", p.nombre);
                        p.idCombustible = renderer.leerEnteroConDefecto("  ID combustible", p.idCombustible);
                        p.rendimientoKmL = renderer.leerDobleConDefecto("  Rendimiento km/L", p.rendimientoKmL, 2);
                        if (renderer.leerSiNo("  Cambiar clase fisica sugerida?", false)) {
                            p.categoriaPeajeSugerida = leerClaseFisicaMenu(false);
                        }
                        p.fuenteRendimiento = renderer.leerLineaConDefecto("  Fuente", p.fuenteRendimiento);
                        mostrarProcesandoBd("Actualizando perfil vehicular", false);
                        ResultadoOperacionCrud res = sesion.actualizarPerfil(p);
                        mostrarResultadoCrud(res);
                    } else if (acc == 2) {
                        bool est = sesion.obtenerGrafo().obtenerPerfiles()[static_cast<size_t>(idx)].activo;
                        mostrarProcesandoBd("Actualizando estado del perfil", false);
                        ResultadoOperacionCrud res = sesion.cambiarEstadoPerfil(idP, !est);
                        mostrarResultadoCrud(res);
                    } else if (renderer.leerSiNo("  Confirmar eliminacion?", false)) {
                        mostrarProcesandoBd("Eliminando perfil vehicular", false);
                        ResultadoOperacionCrud res = sesion.eliminarPerfil(idP);
                        mostrarResultadoCrud(res);
                    }
                }
                renderer.pausar("Presione una tecla...");
            }
        }
    }

    void imprimirLineaDescriptiva(const string& titulo,
                                  const EstadisticasDescriptivas& st,
                                  const string& unidad,
                                  bool comoMoneda) const {
        cout << "  " << titulo << ": ";
        if (st.cantidad == 0) {
            cout << "[Sin datos en la sesion]" << endl;
        } else if (comoMoneda) {
            cout << "n=" << st.cantidad
                 << " | Min=" << formatearMonedaCop(st.minimo)
                 << " | Max=" << formatearMonedaCop(st.maximo)
                 << " | Media=" << formatearMonedaCop(st.media)
                 << " | Mediana=" << formatearMonedaCop(st.mediana)
                 << " | DE=" << formatearMonedaCop(st.desviacionEstandar) << endl;
        } else {
            cout << "n=" << st.cantidad
                 << " | Min=" << dobleATexto(st.minimo, 2) << " " << unidad
                 << " | Max=" << dobleATexto(st.maximo, 2) << " " << unidad
                 << " | Media=" << dobleATexto(st.media, 2) << " " << unidad
                 << " | Mediana=" << dobleATexto(st.mediana, 2) << " " << unidad
                 << " | DE=" << dobleATexto(st.desviacionEstandar, 2) << " " << unidad << endl;
        }
    }

    void menuEstadisticas() const {
        dibujarCabeceraModulo("ESTADISTICAS DE LA RED VIAL",
                              "Resumen general de ciudades, carreteras y peajes", "");
        cout << endl << "  Seleccione clase fisica para analizar tarifas de peaje:" << endl;
        string claseRef = "LIVIANO_2E";
        if (renderer.leerSiNo("  Usar clase por defecto LIVIANO_2E (Cat. I)?", true)) {
            claseRef = "LIVIANO_2E";
        } else {
            claseRef = leerClaseFisicaMenu(false);
            if (!esClaseFisicaValida(claseRef)) {
                claseRef = "LIVIANO_2E";
            }
        }

        ResumenEstadisticoRed est = calcularResumenEstadistico(sesion.obtenerGrafo(), claseRef);

        // Pagina 1: Cobertura, conectividad BFS y metricas descriptivas
        dibujarCabeceraModulo("REPORTE ESTADISTICO (1/2) - RED Y METRICAS",
                              "Clase peajes: " + est.claseFisicaTarifas, "");
        renderer.dibujarMarcoPanel(2, 5, 92, 6, "COBERTURA Y CONECTIVIDAD DE LA RED");
        renderer.mostrarKpi(4, 6, "Ciudades",
                            enteroATexto(est.totalCiudades) + " (" +
                            enteroATexto(est.totalCapitales) + " cap, " +
                            enteroATexto(est.totalIntersecciones) + " inter)");
        renderer.mostrarKpi(44, 6, "Tramos activos",
                            enteroATexto(est.tramosActivos) + "/" + enteroATexto(est.totalTramos));
        renderer.mostrarKpi(72, 6, "Peajes activos",
                            enteroATexto(est.peajesActivos) + "/" + enteroATexto(est.totalPeajes));

        renderer.mostrarKpi(4, 7, "Conectividad capitales",
                            "Troncal=" + enteroATexto(est.conectadasTroncal) +
                            " Sec=" + enteroATexto(est.conexionSecundaria) +
                            " Aisladas=" + enteroATexto(est.sinConexionTerrestre));
        renderer.mostrarKpi(68, 7, "Consultas", enteroATexto(est.totalConsultas));

        if (est.idVerticeReferenciaBfs != 0) {
            renderer.mostrarKpi(4, 8, "Alcance desde " + truncarUtf8(est.nombreVerticeReferenciaBfs, 16),
                                enteroATexto(est.conectividadBfs.cantidadAlcanzables) + "/" +
                                enteroATexto(est.conectividadBfs.cantidadActivos) +
                                " conectadas | Zonas=" +
                                enteroATexto(est.conectividadBfs.componentesConexos));
        } else {
            renderer.mostrarKpi(4, 8, "Alcance", "Sin ciudades activas");
        }
        renderer.mostrarKpi(4, 9, "Tarifas evaluadas (" + est.claseFisicaTarifas + ")",
                            enteroATexto(est.peajesConTarifaValida) + " validas / " +
                            enteroATexto(est.peajesPendientesOIncompletos) + " pendientes por confirmar");

        if (renderer.obtenerTieneConsolaReal()) {
            gotoxy(0, 12);
        }
        cout << endl;
        renderer.escribirConColor("  RESUMEN ESTADISTICO GENERAL:\n",
                                  PaletaColores::COLOR_MARCO_TITULO);
        imprimirLineaDescriptiva("Distancia tramos", est.statsDistanciaTramos, "km", false);
        imprimirLineaDescriptiva("Tiempo tramos   ", est.statsTiempoTramos, "min", false);
        imprimirLineaDescriptiva("Tarifas " + est.claseFisicaTarifas, est.statsTarifasCategoria, "COP", true);
        imprimirLineaDescriptiva("Costo viajes    ", est.statsCostoTotalConsultas, "COP", true);
        imprimirLineaDescriptiva("Dist. viajes    ", est.statsDistanciaConsultas, "km", false);
        renderer.pausar("Presione una tecla para ver rankings y distribucion...");

        // Pagina 2: Top peajes, departamentos, historial combustible vs peajes
        dibujarCabeceraModulo("REPORTE ESTADISTICO (2/2) - RANKINGS Y COSTOS",
                              "Clase peajes: " + est.claseFisicaTarifas, "");
        if (renderer.obtenerTieneConsolaReal()) {
            gotoxy(0, 5);
        }
        renderer.escribirConColor("  TOP 5 PEAJES MAS COSTOSOS (" + est.claseFisicaTarifas + "):\n",
                                  PaletaColores::COLOR_MARCO_TITULO);
        if (est.topPeajesCostosos.empty()) {
            cout << "    [Sin tarifas verificadas disponibles en la sesion]" << endl;
        } else {
            size_t i = 0;
            while (i < est.topPeajesCostosos.size()) {
                const ItemRankingPeaje& tp = est.topPeajesCostosos[i];
                cout << "    " << (i + 1) << ". " << tp.nombre << " (" << tp.concesion
                     << ", Cat. " << tp.categoria << "): " << formatearMonedaCop(tp.valorCop) << endl;
                i = i + 1;
            }
        }

        cout << endl;
        renderer.escribirConColor("  DISTRIBUCION DE COSTOS EN HISTORIAL DE CONSULTAS:\n",
                                  PaletaColores::COLOR_MARCO_TITULO);
        if (est.totalConsultas == 0) {
            cout << "    [Sin consultas registradas en historial]" << endl;
        } else {
            cout << "    Combustible acumulado: " << formatearMonedaCop(est.sumaCombustibleHistorialCop)
                 << " (" << dobleATexto(est.porcentajeCombustible, 1) << " %)" << endl;
            cout << "    Peajes acumulados     : " << formatearMonedaCop(est.sumaPeajesHistorialCop)
                 << " (" << dobleATexto(est.porcentajePeajes, 1) << " %)" << endl;
            cout << "    Top rutas consultadas:" << endl;
            size_t r = 0;
            while (r < est.topRutasConsultadas.size()) {
                cout << "      " << (r + 1) << ". " << est.topRutasConsultadas[r].nombreOrigen
                     << " -> " << est.topRutasConsultadas[r].nombreDestino << " ("
                     << est.topRutasConsultadas[r].conteo << " consultas)" << endl;
                r = r + 1;
            }
        }

        cout << endl;
        renderer.escribirConColor("  PEAJES ACTIVOS POR DEPARTAMENTO (TOP 5):\n",
                                  PaletaColores::COLOR_MARCO_TITULO);
        if (est.peajesPorDepartamento.empty()) {
            cout << "    [Sin peajes activos]" << endl;
        } else {
            size_t d = 0;
            while (d < est.peajesPorDepartamento.size() && d < 5) {
                cout << "    - " << est.peajesPorDepartamento[d].etiqueta << ": "
                     << est.peajesPorDepartamento[d].conteo << endl;
                d = d + 1;
            }
        }
        renderer.pausar("Presione una tecla para volver...");
    }

    void menuServicioYGuardado() {
        if (sesion.obtenerModo() == MODO_PERSISTENTE) {
            bool continuar = true;
            while (continuar) {
                bool hayCambio = false;
                int revRemota = 0;
                bool desconectado = false;
                sesion.obtenerEstadoConexionPersistente(hayCambio, revRemota, desconectado);

                int pend = 0;
                int enProc = 0;
                string estTrab;
                bool admision = false;
                mostrarProcesandoBd("Comprobando estado de conexion", false);
                bool colaOk = sesion.consultarEstadoColaApi(pend, enProc, estTrab, admision);

                string aviso;
                if (desconectado) {
                    aviso = "Conexion pausada temporalmente (tus datos en pantalla siguen seguros)";
                } else if (hayCambio) {
                    aviso = "Hay actualizaciones nuevas disponibles";
                }
                dibujarCabeceraModulo("ESTADO DE CONEXION Y ACTUALIZACION",
                                      "Tus cambios se guardan automaticamente", aviso);

                renderer.dibujarMarcoPanel(2, 5, 92, 6, "ESTADO ACTUAL DE TUS DATOS");
                renderer.mostrarKpi(4, 6, "Estado de los datos", "Al dia");
                string estadoMonTxt = "CONECTADO";
                if (desconectado) {
                    estadoMonTxt = "DESCONECTADO";
                }
                renderer.mostrarKpi(44, 6, "Conexion", estadoMonTxt);
                if (colaOk) {
                    renderer.mostrarKpi(4, 7, "Cambios en espera", enteroATexto(pend + enProc));
                    string admTxt = "PAUSADA";
                    if (admision) {
                        admTxt = "ABIERTA";
                    }
                    renderer.mostrarKpi(4, 8, "Guardado automatico", admTxt);
                } else {
                    renderer.escribirEn(4, 7, "No se pudo verificar el estado de conexion en este momento.",
                                        PaletaColores::COLOR_ADVERTENCIA);
                }

                renderer.mostrarOpcionMenu(3, 12, "1", "Recargar todos los datos ahora");
                renderer.mostrarOpcionMenu(3, 13, "0", "Volver al menu principal");
                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 15);
                }
                renderer.dibujarPie("En este modo todos tus cambios se guardan automaticamente.");

                int op = 0;
                if (!renderer.leerEnteroEnRango("  Opcion: ", 0, 1, op)) {
                    continuar = false;
                } else if (op == 0) {
                    continuar = false;
                } else if (op == 1) {
                    string msg;
                    mostrarProcesandoBd("Actualizando informacion", false);
                    if (sesion.recargarDesdeApiAhora(msg)) {
                        renderer.mostrarExito(msg);
                    } else {
                        renderer.mostrarError(msg);
                    }
                    renderer.pausar("Presione una tecla...");
                }
            }
        } else if (sesion.obtenerModo() == MODO_TEMPORAL) {
            bool continuar = true;
            while (continuar) {
                dibujarCabeceraModulo("GUARDAR CAMBIOS DE ESTA SESION",
                                      "Conserva los cambios realizados en esta sesion", "");
                renderer.dibujarMarcoPanel(2, 5, 92, 5, "RESUMEN DE DATOS DE ESTA SESION");
                string revBaseTxt = "Sin conexion al iniciar";
                if (sesion.obtenerTieneRevisionBaseTemporal()) {
                    revBaseTxt = enteroATexto(sesion.obtenerRevisionBaseTemporal());
                }
                renderer.mostrarKpi(4, 6, "Estado inicial", "Sesion iniciada sin datos guardados");
                renderer.mostrarKpi(4, 7, "Contenido actual", textoResumenRegistros());

                renderer.mostrarOpcionMenu(3, 11, "1", "Guardar mis cambios ahora");
                renderer.mostrarOpcionMenu(3, 12, "0", "Volver al menu principal");
                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 14);
                }
                renderer.dibujarPie("Al guardar conservaras tus cambios y podras seguir trabajando normalmente.");

                int op = 0;
                if (!renderer.leerEnteroEnRango("  Opcion: ", 0, 1, op)) {
                    continuar = false;
                } else if (op == 0) {
                    continuar = false;
                } else if (op == 1) {
                    mostrarProcesandoBd("Guardando tus cambios", true);
                    ResumenLoteGuardado res = sesion.guardarDatosDesdeTemporal();
                    cout << endl;
                    if (res.exito) {
                        renderer.mostrarExito(res.mensaje);
                        cout << "  Insertados : " << res.insertados << endl;
                        cout << "  Actualizados: " << res.actualizados << endl;
                        cout << "  Identicos  : " << res.identicos << endl;
                        cout << "  Tus cambios quedaron guardados correctamente." << endl;
                    } else {
                        renderer.mostrarError(res.mensaje);
                    }
                    if (!res.conflictos.empty()) {
                        renderer.mostrarAdvertencia("Conflictos reportados (" +
                                                    enteroATexto(static_cast<int>(res.conflictos.size())) + "):");
                        size_t i = 0;
                        while (i < res.conflictos.size()) {
                            cout << "    - " << res.conflictos[i] << endl;
                            i = i + 1;
                        }
                    }
                    if (!res.errores.empty()) {
                        renderer.mostrarError("Errores reportados (" +
                                              enteroATexto(static_cast<int>(res.errores.size())) + "):");
                        size_t i = 0;
                        while (i < res.errores.size()) {
                            cout << "    - " << res.errores[i] << endl;
                            i = i + 1;
                        }
                    }
                    renderer.pausar("Presione una tecla para continuar...");
                }
            }
        }
    }

    bool seleccionarModoInicial() {
        bool iniciarMenuPrincipal = false;
        bool continuar = true;
        while (continuar) {
            renderer.limpiarPantalla();
            renderer.dibujarEncabezadoPantalla(
                "SELECCION DE MODO DE SESION",
                "Programa Estadistico de Rutas de Automoviles (Colombia)",
                "INICIO",
                "Red Vial de Colombia",
                ""
            );
            renderer.dibujarMarcoPanel(2, 5, 92, 9, "ELIJA COMO DESEA INICIAR ESTA SESION");
            renderer.mostrarOpcionMenu(4, 6, "1", "Cargar con datos - abre tus cambios e historial guardados");
            renderer.mostrarOpcionMenu(4, 7, "2", "Cargar sin datos - inicia con la red vial base de Colombia");
            renderer.mostrarOpcionMenu(4, 8, "3", "Cambiar estilo de bordes en pantalla");
            renderer.mostrarOpcionMenu(4, 9, "4", "Ver muestra de colores en consola");
            renderer.mostrarOpcionMenu(4, 10, "0", "Salir");
            if (renderer.obtenerTieneConsolaReal()) {
                gotoxy(0, 15);
            }
            renderer.dibujarPie("Seleccione una opcion para comenzar.");

            int op = 0;
            if (!renderer.leerEnteroEnRango("  Seleccione opcion (0-4): ", 0, 4, op)) {
                continuar = false;
            } else if (op == 0) {
                continuar = false;
            } else if (op == 1) {
                string msg;
                cout << endl;
                renderer.escribirConColor(
                    "  Cargando la red vial y tus datos guardados...\n",
                    PaletaColores::COLOR_MARCO_TITULO
                );
                cout.flush();
                if (sesion.iniciarModoPersistente(msg)) {
                    renderer.mostrarExito("Tus datos guardados y la red vial de Colombia se cargaron correctamente.");
                    renderer.pausar("Presione una tecla para ingresar al menu principal...");
                    iniciarMenuPrincipal = true;
                    continuar = false;
                } else {
                    renderer.mostrarErrorCritico("No se pudieron cargar los datos guardados en este momento.");
                    renderer.mostrarAdvertencia("Asegurate de que el programa principal este disponible e intentalo de nuevo.");
                    renderer.pausar("Tambien puedes elegir la opcion [2] Cargar sin datos para explorar la red base...");
                }
            } else if (op == 2) {
                string msg;
                cout << endl;
                renderer.escribirConColor(
                    "  Cargando la red vial base de Colombia...\n",
                    PaletaColores::COLOR_MARCO_TITULO
                );
                cout.flush();
                sesion.iniciarModoTemporal(msg);
                renderer.mostrarExito("Red vial base de Colombia cargada correctamente (sin datos previos).");
                renderer.pausar("Presione una tecla para ingresar al menu principal...");
                iniciarMenuPrincipal = true;
                continuar = false;
            } else if (op == 3) {
                renderer.alternarModoUnicode();
            } else if (op == 4) {
                renderer.limpiarPantalla();
                renderer.dibujarEncabezadoPantalla(
                    "MUESTRA DE COLORES", "Vista previa de colores en pantalla",
                    "APARIENCIA", "Consola PERA", ""
                );
                renderer.dibujarMuestraPaleta(5);
                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 17);
                }
                renderer.pausar("Presione una tecla para regresar...");
            }
        }
        return iniciarMenuPrincipal;
    }

public:
    InterfazConsolaPERA(GestorSesionPERA& gest, ConsoleRenderer& ren)
        : sesion(gest), renderer(ren) {}

    void ejecutar() {
        if (seleccionarModoInicial()) {
            bool continuar = true;
            while (continuar) {
                string avisoSync;
                if (sesion.obtenerModo() == MODO_PERSISTENTE) {
                    bool hayCambioPrevio = false;
                    int revPrev = 0;
                    bool descPrev = false;
                    sesion.obtenerEstadoConexionPersistente(hayCambioPrevio, revPrev, descPrev);
                    if (hayCambioPrevio) {
                        mostrarProcesandoBd("Actualizando informacion reciente", false);
                    }
                    bool huboCambio = false;
                    bool desconectado = false;
                    string msgSync;
                    sesion.sincronizarSiHayCambiosPendientes(huboCambio, desconectado, msgSync);
                    if (desconectado) {
                        avisoSync = "Conexion pausada temporalmente (tus datos siguen disponibles)";
                    } else if (huboCambio) {
                        avisoSync = "Datos actualizados automaticamente";
                    }
                }

                dibujarCabeceraModulo(
                    "MENU PRINCIPAL",
                    "Sistema PERA - Red Vial Nacional y Peajes de Colombia",
                    avisoSync
                );
                renderer.dibujarMarcoPanel(2, 5, 92, 13, "MODULOS DISPONIBLES");
                renderer.mostrarOpcionMenu(4, 6, "1", "Consultar y calcular viajes (distancia, tiempo y costo)");
                renderer.mostrarOpcionMenu(4, 7, "2", "Administrar ciudades e intersecciones");
                renderer.mostrarOpcionMenu(4, 8, "3", "Administrar rutas y tramos viales");
                renderer.mostrarOpcionMenu(4, 9, "4", "Administrar peajes y tarifas");
                renderer.mostrarOpcionMenu(4, 10, "5", "Combustibles y tipos de vehiculos");
                renderer.mostrarOpcionMenu(4, 11, "6", "Estadisticas de la red vial");
                if (sesion.obtenerModo() == MODO_TEMPORAL) {
                    renderer.mostrarOpcionMenu(4, 12, "7", "Guardar cambios de esta sesion");
                } else {
                    renderer.mostrarOpcionMenu(4, 12, "7", "Estado de conexion y actualizacion de datos");
                }
                renderer.mostrarOpcionMenu(4, 13, "8", "Cambiar estilo de bordes en pantalla");
                renderer.mostrarOpcionMenu(4, 14, "9", "Ver muestra de colores");
                renderer.mostrarOpcionMenu(4, 15, "0", "Salir de PERA");

                if (renderer.obtenerTieneConsolaReal()) {
                    gotoxy(0, 19);
                }
                renderer.dibujarPie("Use las teclas numericas para navegar por los modulos.");

                int op = 0;
                if (!renderer.leerEnteroEnRango("  Opcion: ", 0, 9, op)) {
                    continuar = false;
                } else if (op == 0) {
                    continuar = false;
                } else if (op == 1) {
                    menuCalculoViajes();
                } else if (op == 2) {
                    menuCiudades();
                } else if (op == 3) {
                    menuRutas();
                } else if (op == 4) {
                    menuPeajes();
                } else if (op == 5) {
                    menuVehiculosCombustible();
                } else if (op == 6) {
                    menuEstadisticas();
                } else if (op == 7) {
                    menuServicioYGuardado();
                } else if (op == 8) {
                    renderer.alternarModoUnicode();
                } else if (op == 9) {
                    dibujarCabeceraModulo("PALETA DE COLORES PERA", "Verificacion visual", "");
                    renderer.dibujarMuestraPaleta(5);
                    if (renderer.obtenerTieneConsolaReal()) {
                        gotoxy(0, 17);
                    }
                    renderer.pausar("Presione una tecla...");
                }
            }
            mostrarProcesandoBd("Cerrando sesion de forma segura", false);
            sesion.cerrarSesion();
        }
    }
};

// ============================================================================
// SECCION 9: VERIFICACION INTEGRAL (ETAPAS 2 Y 3) Y FUNCION MAIN()
// ============================================================================

bool poblarRedPilotoDePruebaEnMemoria(GrafoVial& g) {
    string err;
    bool ok = true;

    PrecioCombustible gas;
    gas.idCombustible = 1;
    gas.nombre = "Gasolina Corriente";
    gas.precioCopLitro = 4196.64;
    gas.unidadOrigen = "GALON_US";
    gas.fechaActualizacion = "2026-11-01";
    gas.fuente = "CREG / MinMinas";
    gas.estadoDato = "OFICIAL";
    ok = ok && g.agregarCombustible(gas, err);

    PrecioCombustible acpm;
    acpm.idCombustible = 2;
    acpm.nombre = "ACPM / Diesel";
    acpm.precioCopLitro = 2990.43;
    acpm.unidadOrigen = "GALON_US";
    acpm.fechaActualizacion = "2026-11-01";
    acpm.fuente = "CREG / MinMinas";
    acpm.estadoDato = "OFICIAL";
    ok = ok && g.agregarCombustible(acpm, err);

    PerfilVehicular p1;
    p1.idPerfil = 1;
    p1.nombre = "Automovil promedio de gasolina";
    p1.idCombustible = 1;
    p1.rendimientoKmL = 13.5;
    p1.categoriaPeajeSugerida = "LIVIANO_2E";
    p1.fuenteRendimiento = "ESTIMACION_TECNICA";
    ok = ok && g.agregarPerfil(p1, err);

    PerfilVehicular p3;
    p3.idPerfil = 3;
    p3.nombre = "Bus intermunicipal diesel (2 ejes)";
    p3.idCombustible = 2;
    p3.rendimientoKmL = 5.0;
    p3.categoriaPeajeSugerida = "BUS_2E";
    p3.fuenteRendimiento = "ESTIMACION_TECNICA";
    ok = ok && g.agregarPerfil(p3, err);

    PerfilVehicular p4;
    p4.idPerfil = 4;
    p4.nombre = "Camion de carga diesel";
    p4.idCombustible = 2;
    p4.rendimientoKmL = 4.5;
    p4.categoriaPeajeSugerida = "SELECCION_OBLIGATORIA";
    p4.fuenteRendimiento = "ESTIMACION_TECNICA";
    ok = ok && g.agregarPerfil(p4, err);

    // Ciudades piloto (incluyendo 1 desconectada: Leticia 91001)
    Ciudad bog;
    bog.idCiudad = 11001; bog.nombre = "Bogota D.C."; bog.departamento = "Cundinamarca / Bogota D.C.";
    bog.tipoVertice = "CAPITAL"; bog.latitud = 4.60971; bog.longitud = -74.08175;
    bog.estadoConectividad = "CONECTADA_TRONCAL"; bog.fuenteCoordenadas = "DANE";
    ok = ok && g.agregarCiudad(bog, err);

    Ciudad tun;
    tun.idCiudad = 15001; tun.nombre = "Tunja"; tun.departamento = "Boyaca";
    tun.tipoVertice = "CAPITAL"; tun.latitud = 5.54481; tun.longitud = -73.35756;
    tun.estadoConectividad = "CONECTADA_TRONCAL"; tun.fuenteCoordenadas = "DANE";
    ok = ok && g.agregarCiudad(tun, err);

    Ciudad baq;
    baq.idCiudad = 8001; baq.nombre = "Barranquilla"; baq.departamento = "Atlantico";
    baq.tipoVertice = "CAPITAL"; baq.latitud = 10.96854; baq.longitud = -74.78132;
    baq.estadoConectividad = "CONECTADA_TRONCAL"; baq.fuenteCoordenadas = "DANE";
    ok = ok && g.agregarCiudad(baq, err);

    Ciudad ctg;
    ctg.idCiudad = 13001; ctg.nombre = "Cartagena de Indias"; ctg.departamento = "Bolivar";
    ctg.tipoVertice = "CAPITAL"; ctg.latitud = 10.39817; ctg.longitud = -75.49328;
    ctg.estadoConectividad = "CONECTADA_TRONCAL"; ctg.fuenteCoordenadas = "DANE";
    ok = ok && g.agregarCiudad(ctg, err);

    Ciudad leti;
    leti.idCiudad = 91001; leti.nombre = "Leticia"; leti.departamento = "Amazonas";
    leti.tipoVertice = "CAPITAL"; leti.latitud = -4.21079; leti.longitud = -69.93944;
    leti.estadoConectividad = "SIN_CONEXION_TERRESTRE"; leti.fuenteCoordenadas = "DANE";
    ok = ok && g.agregarCiudad(leti, err);

    // Tramo 5: Bogota -> Tunja (con peaje Accenorte Andes para probar NO_VERIFICADA)
    AristaVial t5;
    t5.idTramo = 5; t5.idOrigen = 11001; t5.idDestino = 15001;
    t5.nombreCorredor = "RN 45A/55 - Autopista Norte y BTS"; t5.tipoVia = "TRONCAL";
    t5.distanciaKm = 149.75; t5.tiempoEstimadoMin = 175.5; t5.estadoDato = "CARTOGRAFICO_OSM";
    ok = ok && g.agregarTramo(t5, err);

    // Corredores paralelos Caribe: T17 Via al Mar vs T19 La Cordialidad
    AristaVial t17;
    t17.idTramo = 17; t17.idOrigen = 8001; t17.idDestino = 13001;
    t17.nombreCorredor = "RN 90A - Via al Mar"; t17.tipoVia = "TRONCAL";
    t17.distanciaKm = 133.69; t17.tiempoEstimadoMin = 144.4; t17.estadoDato = "CARTOGRAFICO_OSM";
    ok = ok && g.agregarTramo(t17, err);

    AristaVial t19;
    t19.idTramo = 19; t19.idOrigen = 8001; t19.idDestino = 13001;
    t19.nombreCorredor = "RN 90 - La Cordialidad"; t19.tipoVia = "TRONCAL";
    t19.distanciaKm = 133.79; t19.tiempoEstimadoMin = 112.4; t19.estadoDato = "CARTOGRAFICO_OSM";
    ok = ok && g.agregarTramo(t19, err);

    // Peaje 7: Andes (Accenorte 7-cat)
    Peaje pjAndes;
    pjAndes.idPeaje = 7; pjAndes.nombre = "Andes"; pjAndes.departamento = "Cundinamarca";
    pjAndes.concesion = "Accenorte S.A.S."; pjAndes.sentidoCobro = "UNIDIRECCIONAL";
    pjAndes.estadoDato = "PENDIENTE_VALIDACION";
    ok = ok && g.agregarPeaje(pjAndes, err);

    const char* cats7[7] = {"I", "II", "III", "IV", "V", "VI", "VII"};
    double valsAndes[7] = {16100, 27800, 18700, 38100, 55500, 69900, 76900};
    int idTar = 1;
    int i = 0;
    while (i < 7) {
        TarifaPeaje t;
        t.idTarifa = idTar; t.idPeaje = 7; t.categoria = cats7[i];
        t.valorCop = valsAndes[i]; t.fechaVigencia = "2026-07-01"; t.fuente = "Accenorte";
        ok = ok && g.agregarTarifa(t, err);
        idTar = idTar + 1;
        i = i + 1;
    }

    // Peaje 18: Puerto Colombia (Ruta Costera 7-cat)
    Peaje pjPcol;
    pjPcol.idPeaje = 18; pjPcol.nombre = "Puerto Colombia"; pjPcol.departamento = "Atlantico";
    pjPcol.concesion = "Ruta Costera"; pjPcol.sentidoCobro = "BIDIRECCIONAL";
    pjPcol.tieneCoordenadas = true; pjPcol.latitud = 10.967527; pjPcol.longitud = -74.956064;
    pjPcol.estadoDato = "PENDIENTE_VALIDACION";
    ok = ok && g.agregarPeaje(pjPcol, err);

    double valsPcol[7] = {20700, 31200, 22700, 39600, 123200, 164000, 182200};
    i = 0;
    while (i < 7) {
        TarifaPeaje t;
        t.idTarifa = idTar; t.idPeaje = 18; t.categoria = cats7[i];
        t.valorCop = valsPcol[i]; t.fechaVigencia = "2026-01-16"; t.fuente = "Ruta Costera";
        ok = ok && g.agregarTarifa(t, err);
        idTar = idTar + 1;
        i = i + 1;
    }

    // Peaje 20: Galapa (Autopistas del Caribe 5-cat)
    Peaje pjGal;
    pjGal.idPeaje = 20; pjGal.nombre = "Galapa (La Cordialidad)"; pjGal.departamento = "Atlantico";
    pjGal.concesion = "Autopistas del Caribe S.A.S."; pjGal.sentidoCobro = "BIDIRECCIONAL";
    pjGal.tieneCoordenadas = true; pjGal.latitud = 10.836836; pjGal.longitud = -74.902518;
    pjGal.estadoDato = "PENDIENTE_VALIDACION";
    ok = ok && g.agregarPeaje(pjGal, err);

    const char* cats5[5] = {"I", "II", "III", "IV", "V"};
    double valsGal[5] = {13300, 14400, 30700, 39500, 44500};
    i = 0;
    while (i < 5) {
        TarifaPeaje t;
        t.idTarifa = idTar; t.idPeaje = 20; t.categoria = cats5[i];
        t.valorCop = valsGal[i]; t.fechaVigencia = "2026-01-10"; t.fuente = "ANI";
        ok = ok && g.agregarTarifa(t, err);
        idTar = idTar + 1;
        i = i + 1;
    }

    // Asociaciones tramo-peaje
    AsociacionTramoPeaje a1;
    a1.idTramo = 5; a1.idPeaje = 7; a1.ordenEnTramo = 1;
    ok = ok && g.asociarPeajeATramo(a1, err);

    AsociacionTramoPeaje a2;
    a2.idTramo = 17; a2.idPeaje = 18; a2.ordenEnTramo = 1;
    ok = ok && g.asociarPeajeATramo(a2, err);

    AsociacionTramoPeaje a3;
    a3.idTramo = 19; a3.idPeaje = 20; a3.ordenEnTramo = 1;
    ok = ok && g.asociarPeajeATramo(a3, err);

    return ok;
}

// Verifica las 13 filas con punto y coma dentro de comillas RFC-4180 (4 peajes + 9 tarifas)
bool verificar13FilasCsvEnGrafo(const GrafoVial& g) {
    bool ok = true;
    const vector<Peaje>& pjs = g.obtenerPeajes();
    int idx25 = g.buscarIndicePeaje(25);
    int idx26 = g.buscarIndicePeaje(26);
    int idx50 = g.buscarIndicePeaje(50);
    int idx82 = g.buscarIndicePeaje(82);

    if (idx25 == -1 || idx26 == -1 || idx50 == -1 || idx82 == -1) {
        ok = false;
    } else {
        const Peaje& p25 = pjs[static_cast<size_t>(idx25)];
        const Peaje& p26 = pjs[static_cast<size_t>(idx26)];
        const Peaje& p50 = pjs[static_cast<size_t>(idx50)];
        const Peaje& p82 = pjs[static_cast<size_t>(idx82)];

        ok = ok &&
             (p25.fuente == "Fullcarro (auditoria 2026; discrepancia El Heraldo)") &&
             (p25.estadoDato == "PENDIENTE_VALIDACION") && p25.activo &&
             (p26.fuente == "Fullcarro (auditoria 2026; discrepancia El Heraldo)") &&
             (p26.estadoDato == "PENDIENTE_VALIDACION") && p26.activo &&
             (p50.fuente == "Waze Toll (2026-01-16; discrepancia El Heraldo)") &&
             (p50.estadoDato == "PENDIENTE_VALIDACION") && p50.activo &&
             (p82.fuente == "Rutas del Valle (PDF oficial; cobra sentido Cali->Palmira/Buga)") &&
             (p82.estadoDato == "OFICIAL") &&
             (p82.sentidoCobro == "UNIDIRECCIONAL") && p82.activo;
    }

    const vector<TarifaPeaje>& tars = g.obtenerTarifas();
    int idsTar[9] = {147, 152, 223, 224, 225, 226, 227, 228, 229};
    string fuente147 = "Fullcarro (fuente secundaria; pendiente CSV ANI 7gj8-j6i3)";
    string fuente223 = "INVIAS Res. 0062/2026 (via Infobae / CiudadRegion) (Cat. VI cubre 5 o mas ejes; equiparada en VII)";
    int k = 0;
    while (k < 9 && ok) {
        int idxT = g.buscarIndiceTarifa(idsTar[k]);
        if (idxT == -1) {
            ok = false;
        } else {
            const TarifaPeaje& tr = tars[static_cast<size_t>(idxT)];
            if (k < 2) {
                ok = ok && (tr.fuente == fuente147) && (fabs(tr.valorCop - 14800.0) < 0.01);
            } else {
                ok = ok && (tr.idPeaje == 39) && (tr.fuente == fuente223) && (tr.valorCop > 0.0);
            }
        }
        k = k + 1;
    }
    return ok;
}

bool verificarParserCsvRfc4180() {
    vector<string> c1 = dividirLineaCsv("25;Pailitas;;;\"A; B\";PENDIENTE_VALIDACION;1", ';');
    vector<string> c2 = dividirLineaCsv("1;\"Texto \"\"citado\"\"; fin\";\"ultimo; campo\"\r", ';');
    vector<string> c3 = dividirLineaCsv(";\"\";a;;\"\"", ';');
    vector<string> c4 = dividirLineaCsv("a;;c;", ';');

    bool ok1 = (c1.size() == 7) && (c1[0] == "25") && (c1[2].empty()) && (c1[3].empty()) &&
               (c1[4] == "A; B") && (c1[5] == "PENDIENTE_VALIDACION") && (c1[6] == "1");
    bool ok2 = (c2.size() == 3) && (c2[0] == "1") &&
               (c2[1] == "Texto \"citado\"; fin") && (c2[2] == "ultimo; campo");
    bool ok3 = (c3.size() == 5) && c3[0].empty() && c3[1].empty() && (c3[2] == "a") && c3[3].empty() && c3[4].empty();
    bool ok4 = (c4.size() == 4) && (c4[0] == "a") && c4[1].empty() && (c4[2] == "c") && c4[3].empty();
    return ok1 && ok2 && ok3 && ok4;
}

int ejecutarAutoverificacionEtapa2() {
    int fallos = 0;
    cout << "=== AUTOVERIFICACION ETAPA 2 — NUCLEO C++98 Y WINHTTP ===" << endl;

    GrafoVial g;
    bool cargado = poblarRedPilotoDePruebaEnMemoria(g);
    if (cargado) {
        cout << "[OK] 1. Carga en memoria, listas de adyacencia manuales y esquemas tarifarios" << endl;
    } else {
        cout << "[FAIL] 1. Error poblando red piloto en memoria" << endl;
        fallos = fallos + 1;
    }

    // Prueba 2: Divergencia real Dijkstra Gd vs Gc (Via al Mar vs La Cordialidad)
    ResultadoRuta rDist = ejecutarDijkstra(g, 8001, 13001, CRITERIO_DISTANCIA, 1, "", true);
    ResultadoRuta rCost = ejecutarDijkstra(g, 8001, 13001, CRITERIO_COSTO, 1, "", true);
    if (rDist.valido && rCost.valido &&
        rDist.secuenciaTramos.size() == 1 && rDist.secuenciaTramos[0].idTramo == 17 &&
        rCost.secuenciaTramos.size() == 1 && rCost.secuenciaTramos[0].idTramo == 19) {
        cout << "[OK] 2. Dijkstra multi-criterio: Gd elige Via al Mar ("
                  << dobleATexto(rDist.distanciaTotalKm, 2) << " km) y Gc elige La Cordialidad ("
                  << dobleATexto(rCost.costoTotalCop, 2) << " COP)" << endl;
    } else {
        cout << "[FAIL] 2. Divergencia Gd vs Gc inesperada" << endl;
        fallos = fallos + 1;
    }

    // Prueba 3: Perfil 4 (Camion) exige seleccion obligatoria de clase fisica
    ResultadoRuta rCamSinClase = ejecutarDijkstra(g, 8001, 13001, CRITERIO_COSTO, 4, "", true);
    ResultadoRuta rCam34 = ejecutarDijkstra(g, 8001, 13001, CRITERIO_COSTO, 4, "CARGA_3_4E", true);
    if (!rCamSinClase.valido && rCam34.valido &&
        rCam34.detallePeajes.size() == 1 &&
        rCam34.detallePeajes[0].categoriaResuelta == "III" &&
        fabs(rCam34.costoPeajesCop - 30700.0) < 0.01) {
        cout << "[OK] 3. Opcion 2: Perfil 4 bloquea consulta sin clase fisica y resuelve CARGA_3_4E -> Cat. III (30700 COP en 5-cat)" << endl;
    } else {
        cout << "[FAIL] 3. Resolucion de Perfil 4 / CARGA_3_4E fallo" << endl;
        fallos = fallos + 1;
    }

    // Prueba 4: Proteccion fail-closed de correspondencias NO_VERIFICADA (Accenorte BUS_2E)
    ResultadoRuta rAccEstricto = ejecutarDijkstra(g, 11001, 15001, CRITERIO_COSTO, 3, "", true);
    ResultadoRuta rAccExplor = ejecutarDijkstra(g, 11001, 15001, CRITERIO_COSTO, 3, "", false);
    if (!rAccEstricto.valido && rAccExplor.valido && rAccExplor.costoIncompleto &&
        !rAccExplor.pendientesCosto.empty()) {
        cout << "[OK] 4. Proteccion NO_VERIFICADA (Accenorte BUS_2E): modo estricto bloquea arista y exploratorio marca COSTO_INCOMPLETO" << endl;
    } else {
        cout << "[FAIL] 4. Proteccion fail-closed en Accenorte fallo" << endl;
        fallos = fallos + 1;
    }

    // Prueba 5: Capital sin conexion terrestre (Leticia 91001) + BFS
    ResultadoRuta rLeticia = ejecutarDijkstra(g, 11001, 91001, CRITERIO_DISTANCIA, 1, "", true);
    ResultadoBFS bfs = ejecutarBFSConectividad(g, 11001);
    if (!rLeticia.valido && bfs.cantidadActivos == 5 &&
        bfs.cantidadAlcanzables == 2 && bfs.componentesConexos == 3) {
        cout << "[OK] 5. Capital desconectada (Leticia) y BFS conectividad (componentes="
                  << bfs.componentesConexos << ")" << endl;
    } else {
        cout << "[FAIL] 5. Conectividad BFS o capital desconectada fallo" << endl;
        fallos = fallos + 1;
    }

    // Prueba 6: Unicidad de peajes por sentido (rechaza asociar UNIDIRECCIONAL dos veces)
    AsociacionTramoPeaje dupUni;
    dupUni.idTramo = 17; dupUni.idPeaje = 7; dupUni.ordenEnTramo = 2;
    string errUniq;
    bool aceptoDup = g.asociarPeajeATramo(dupUni, errUniq);
    if (!aceptoDup) {
        cout << "[OK] 6. Invariante de unicidad de peajes por sentido rechaza duplicacion ("
                  << errUniq << ")" << endl;
    } else {
        cout << "[FAIL] 6. Se permitio duplicar un peaje UNIDIRECCIONAL" << endl;
        fallos = fallos + 1;
    }

    // Prueba 7: Serializacion y parseo JSON C++98 (paquete POST /api/datos/lote con revision_base=null)
    string jsonLote = serializarPaqueteLoteJson(g, false, 0);
    ParserJson parser;
    JsonValor parsed;
    if (parser.parsear(jsonLote, parsed) &&
        parsed.obtenerCampo("revision_base").esNulo() &&
        parsed.obtenerCampo("colecciones").obtenerCampo("ciudades").arreglo.size() == 5 &&
        parsed.obtenerCampo("colecciones").obtenerCampo("tramos_viales").arreglo.size() == 3) {
        cout << "[OK] 7. Serializador y parser JSON C++98 validados sobre paquete de lote completo ("
                  << jsonLote.size() << " bytes)" << endl;
    } else {
        cout << "[FAIL] 7. Serializacion o parseo JSON de lote fallo" << endl;
        fallos = fallos + 1;
    }

    // Prueba 8: WinHTTP inicializacion y sesion temporal cargando dataset base nacional (1078 registros, 0 historial)
    GestorSesionPERA sesion;
    bool winHttpOk = sesion.obtenerClienteHttp().verificarDisponibilidadWinHttp();
    string msgTemp;
    sesion.iniciarModoTemporal(msgTemp);
    const GrafoVial& gBase = sesion.obtenerGrafo();
    if (winHttpOk && sesion.obtenerModo() == MODO_TEMPORAL &&
        gBase.cantidadCiudades() == 87 &&
        gBase.obtenerTramos().size() == 148 &&
        gBase.obtenerPeajes().size() == 99 &&
        gBase.obtenerTarifas().size() == 551 &&
        gBase.obtenerAsociacionesTramoPeaje().size() == 187 &&
        gBase.obtenerCombustibles().size() == 2 &&
        gBase.obtenerPerfiles().size() == 4 &&
        gBase.obtenerHistorial().empty()) {
        cout << "[OK] 8. WinHTTP verificado y modo temporal carga dataset base nacional (87/148/99/551/187/2/4, 0 historial)" << endl;
    } else {
        cout << "[FAIL] 8. Verificacion WinHTTP o carga base nacional en modo temporal fallo (" << msgTemp << ")" << endl;
        fallos = fallos + 1;
    }

    // Prueba 9: Parser CSV RFC-4180 (comillas, "" escapadas, ; interno, campos vacios y 13 filas reales afectadas)
    if (verificarParserCsvRfc4180() && verificar13FilasCsvEnGrafo(gBase)) {
        cout << "[OK] 9. Parser CSV RFC-4180 verificado (casos borde + 13 filas reales de peajes/tarifas intactas)" << endl;
    } else {
        cout << "[FAIL] 9. Fallo parser CSV RFC-4180 o integridad de las 13 filas reales" << endl;
        fallos = fallos + 1;
    }

    cout << "=== RESULTADO AUTOVERIFICACION ETAPA 2: "
         << (9 - fallos) << "/9 OK (fallos=" << fallos << ") ===" << endl;
    return fallos;
}

bool rutaContienePeaje(const ResultadoRuta& r, int idPeaje) {
    bool hallado = false;
    size_t i = 0;
    while (i < r.detallePeajes.size() && !hallado) {
        if (r.detallePeajes[i].idPeaje == idPeaje) {
            hallado = true;
        }
        i = i + 1;
    }
    return hallado;
}

bool rutaContieneTramo(const ResultadoRuta& r, int idTramo) {
    bool hallado = false;
    size_t i = 0;
    while (i < r.secuenciaTramos.size() && !hallado) {
        if (r.secuenciaTramos[i].idTramo == idTramo) {
            hallado = true;
        }
        i = i + 1;
    }
    return hallado;
}

int ejecutarAutoverificacionEtapa3() {
    int fallos = 0;
    cout << "=== AUTOVERIFICACION ETAPA 3 — C++98 COMPLETO CONTRA BACKEND DE REFERENCIA ===" << endl;

    GestorSesionPERA sesion;
    string msgIni;
    bool persistenteOk = sesion.iniciarModoPersistente(msgIni);
    EstadoSaludBackend salud1 = sesion.obtenerClienteHttp().consultarHealth();
    int pendCola = 0;
    int enProcCola = 0;
    string estTrab;
    bool admision = false;
    bool colaOk = sesion.consultarEstadoColaApi(pendCola, enProcCola, estTrab, admision);

    // Prueba 1: /health, /api/aplicativos/iniciar (ACTIVO), /api/cola/estado y revision_datos
    if (persistenteOk && salud1.alcanzable && salud1.stateCpp == "ACTIVO" &&
        colaOk && admision && sesion.obtenerUltimaRevision() >= 1) {
        cout << "[OK] 1. Conexion WinHTTP, registro cpp=ACTIVO y /api/cola/estado OK (rev="
             << sesion.obtenerUltimaRevision() << ")" << endl;
    } else {
        cout << "[FAIL] 1. Fallo inicio persistente o estado de servicio (" << msgIni << ")" << endl;
        fallos = fallos + 1;
    }

    // Prueba 2: Descarga consistente del dataset nacional (1078 base + 20 geometrias) + paginacion + filtros 200/400
    const GrafoVial& g = sesion.obtenerGrafo();
    vector<JsonValor> tarPaginadas;
    bool multipagOk = sesion.obtenerClienteHttp().descargarEntidadPaginadaConLimite(
        "tarifas_peaje", 20, tarPaginadas
    );
    vector<JsonValor> geomRegs;
    bool geomOk = sesion.obtenerClienteHttp().descargarEntidadPaginadaConLimite(
        "geometrias_tramos", 20, geomRegs
    );
    vector<JsonValor> capFiltradas;
    int totalCap = 0;
    int codeFiltroOk = 0;
    bool filtroValido = sesion.obtenerClienteHttp().consultarEntidadConFiltro(
        "ciudades", "tipo_vertice", "CAPITAL", capFiltradas, totalCap, codeFiltroOk
    );
    vector<JsonValor> errRegs;
    int totalErr = 0;
    int codeFiltroBad = 0;
    bool filtroInvalidoAceptado = sesion.obtenerClienteHttp().consultarEntidadConFiltro(
        "ciudades", "campo_prohibido", "X", errRegs, totalErr, codeFiltroBad
    );
    size_t totalBaseCargado = g.obtenerCiudades().size() + g.obtenerTramos().size() +
                              g.obtenerPeajes().size() + g.obtenerTarifas().size() +
                              g.obtenerAsociacionesTramoPeaje().size() +
                              g.obtenerCombustibles().size() + g.obtenerPerfiles().size();
    if (g.obtenerCiudades().size() == 87 && g.obtenerTramos().size() == 148 &&
        g.obtenerPeajes().size() == 99 && g.obtenerTarifas().size() == 551 &&
        g.obtenerAsociacionesTramoPeaje().size() == 187 &&
        g.obtenerCombustibles().size() == 2 && g.obtenerPerfiles().size() == 4 &&
        totalBaseCargado == 1078 &&
        geomOk && geomRegs.size() == 20 &&
        multipagOk && tarPaginadas.size() == 551 &&
        filtroValido && codeFiltroOk == 200 && totalCap == 32 &&
        !filtroInvalidoAceptado && codeFiltroBad == 400) {
        cout << "[OK] 2. Descarga nacional completa (87/148/99/551/187/2/4 = 1078 + 20 geom), paginacion 28 pags (limite=20) y filtros 200/400 OK" << endl;
    } else {
        cout << "[FAIL] 2. Discrepancia en descarga nacional, multipaginacion o filtros API (total=" << totalBaseCargado << ")" << endl;
        fallos = fallos + 1;
    }

    // Prueba 3: Dijkstra sobre red nacional (contenedores, Via al Mar vs Cordialidad, T49/T50 inactivos,
    // nodo inactivo, Estambul unidireccional, tarifas -1 estricto/exploratorio, ruta alternativa Medellin->Cali, Accenorte, Leticia)
    ResultadoRuta rValCtgGd = ejecutarDijkstra(g, 20001, 13001, CRITERIO_DISTANCIA, 1, "", true);
    ResultadoRuta rValCtgGt = ejecutarDijkstra(g, 20001, 13001, CRITERIO_TIEMPO, 1, "", true);
    ResultadoRuta rValCtgGc = ejecutarDijkstra(g, 20001, 13001, CRITERIO_COSTO, 1, "", true);
    ResultadoRuta rValCtgVuelta = ejecutarDijkstra(g, 13001, 20001, CRITERIO_COSTO, 1, "", true);
    ResumenViajeIdaVuelta rvValCtg = calcularResumenIdaVuelta(rValCtgGc, rValCtgVuelta);

    ResultadoRuta rBaqCtgGd = ejecutarDijkstra(g, 8001, 13001, CRITERIO_DISTANCIA, 1, "", true);
    ResultadoRuta rBaqCtgGc = ejecutarDijkstra(g, 8001, 13001, CRITERIO_COSTO, 1, "", true);

    ResultadoRuta rValAguIda = ejecutarDijkstra(g, 20001, 20011, CRITERIO_DISTANCIA, 1, "", true);
    ResultadoRuta rValAguVue = ejecutarDijkstra(g, 20011, 20001, CRITERIO_DISTANCIA, 1, "", true);
    ResultadoRuta rNodoInact = ejecutarDijkstra(g, 5001, 5079, CRITERIO_DISTANCIA, 1, "", true);

    ResultadoRuta rCaliBuga = ejecutarDijkstra(g, 76001, 76111, CRITERIO_COSTO, 1, "", true);
    ResultadoRuta rBugaCali = ejecutarDijkstra(g, 76111, 76001, CRITERIO_COSTO, 1, "", true);

    ResultadoRuta rBogCucEst = ejecutarDijkstra(g, 11001, 54001, CRITERIO_COSTO, 1, "", true);
    ResultadoRuta rBogCucExp = ejecutarDijkstra(g, 11001, 54001, CRITERIO_COSTO, 1, "", false);

    ResultadoRuta rMedCaliGd = ejecutarDijkstra(g, 5001, 76001, CRITERIO_DISTANCIA, 1, "", true);
    ResultadoRuta rMedCaliGc = ejecutarDijkstra(g, 5001, 76001, CRITERIO_COSTO, 1, "", true);

    ResultadoRuta rCamSin = ejecutarDijkstra(g, 8001, 13001, CRITERIO_COSTO, 4, "", true);
    ResultadoRuta rCam34 = ejecutarDijkstra(g, 8001, 13001, CRITERIO_COSTO, 4, "CARGA_3_4E", true);
    ResultadoRuta rBogTunEst = ejecutarDijkstra(g, 11001, 15001, CRITERIO_COSTO, 3, "", true);
    ResultadoRuta rBogTunExp = ejecutarDijkstra(g, 11001, 15001, CRITERIO_COSTO, 3, "", false);
    ResultadoRuta rSm = ejecutarDijkstra(g, 100002, 47001, CRITERIO_COSTO, 1, "", true);
    ResultadoRuta rLet = ejecutarDijkstra(g, 11001, 91001, CRITERIO_DISTANCIA, 1, "", true);

    bool p3Ok = rValCtgGd.valido && rValCtgGt.valido && rValCtgGc.valido &&
                fabs(rValCtgGd.distanciaTotalKm - 366.2) < 0.2 &&
                rvValCtg.ambosValidos && !rvValCtg.costoIncompletoTotal &&
                fabs(rvValCtg.distanciaTotalKm - (rValCtgGc.distanciaTotalKm + rValCtgVuelta.distanciaTotalKm)) < 0.01 &&
                fabs(rvValCtg.costoTotalGeneralCop - (rValCtgGc.costoTotalCop + rValCtgVuelta.costoTotalCop)) < 0.01 &&
                rvValCtg.cantidadPeajesTotal == static_cast<int>(rValCtgGc.detallePeajes.size() + rValCtgVuelta.detallePeajes.size()) &&
                rBaqCtgGd.valido && rBaqCtgGc.valido &&
                rBaqCtgGd.secuenciaTramos.size() == 1 && rBaqCtgGd.secuenciaTramos[0].idTramo == 17 &&
                rBaqCtgGc.secuenciaTramos.size() == 1 && rBaqCtgGc.secuenciaTramos[0].idTramo == 19 &&
                rBaqCtgGc.costoTotalCop < rBaqCtgGd.costoTotalCop &&
                rValAguIda.valido && !rutaContieneTramo(rValAguIda, 49) &&
                rutaContieneTramo(rValAguIda, 145) && rutaContieneTramo(rValAguIda, 147) &&
                rValAguVue.valido && !rutaContieneTramo(rValAguVue, 50) &&
                rutaContieneTramo(rValAguVue, 148) && rutaContieneTramo(rValAguVue, 146) &&
                !rNodoInact.valido &&
                rCaliBuga.valido && !rCaliBuga.costoIncompleto &&
                rutaContienePeaje(rCaliBuga, 82) && rutaContienePeaje(rCaliBuga, 81) &&
                rBugaCali.valido && !rBugaCali.costoIncompleto &&
                !rutaContienePeaje(rBugaCali, 82) && rutaContienePeaje(rBugaCali, 81) &&
                !rBogCucEst.valido &&
                rBogCucExp.valido && rBogCucExp.costoIncompleto && !rBogCucExp.pendientesCosto.empty() &&
                rMedCaliGd.valido && rMedCaliGc.valido && !rMedCaliGc.costoIncompleto &&
                rMedCaliGc.distanciaTotalKm > rMedCaliGd.distanciaTotalKm &&
                !rCamSin.valido && rCam34.valido && !rCam34.costoIncompleto &&
                rBogTunEst.valido && !rBogTunEst.costoIncompleto &&
                rBogTunExp.valido && rBogTunExp.costoIncompleto &&
                rBogTunExp.secuenciaTramos.size() == 1 && rBogTunExp.secuenciaTramos[0].idTramo == 5 &&
                rSm.valido && rSm.detallePeajes.empty() && fabs(rSm.costoPeajesCop) < 0.01 &&
                !rLet.valido;
    if (p3Ok) {
        cout << "[OK] 3. Dijkstra nacional (Valledupar<->Cartagena "
             << dobleATexto(rValCtgGd.distanciaTotalKm, 1)
             << " km, T17 vs T19, T49/T50 inactivos, Barbosa inactivo, Estambul unidireccional, -1 Cucuta, alterna Medellin->Cali, Accenorte, Leticia)" << endl;
    } else {
        cout << "[FAIL] 3. Fallo validacion Dijkstra sobre dataset nacional" << endl;
        fallos = fallos + 1;
    }

    // Prueba 4: CRUD FIFO completo sobre ciudades y tramos_viales
    Ciudad cPrueba;
    cPrueba.idCiudad = 999001;
    cPrueba.nombre = "Puerto Prueba";
    cPrueba.departamento = "Cesar";
    cPrueba.tipoVertice = "INTERSECCION";
    cPrueba.latitud = 9.950000;
    cPrueba.longitud = -73.850000;
    cPrueba.estadoConectividad = "CONECTADA_TRONCAL";
    cPrueba.fuenteCoordenadas = "TEST_ETAPA3";
    cPrueba.activo = true;

    ResultadoOperacionCrud rc1 = sesion.crearCiudad(cPrueba);
    ResultadoOperacionCrud rcDup = sesion.crearCiudad(cPrueba);
    cPrueba.nombre = "Puerto Prueba Editado";
    ResultadoOperacionCrud rcPut = sesion.actualizarCiudad(cPrueba);

    AristaVial tPrueba;
    tPrueba.idTramo = 9901;
    tPrueba.idOrigen = 999001;
    tPrueba.idDestino = 11001;
    tPrueba.nombreCorredor = "Corredor Temporal Prueba";
    tPrueba.tipoVia = "SECUNDARIA";
    tPrueba.distanciaKm = 50.0;
    tPrueba.tiempoEstimadoMin = calcularTiempoRespaldoMin(50.0, "SECUNDARIA");
    tPrueba.fuenteDatos = "TEST_ETAPA3";
    tPrueba.estadoDato = "ESTIMACION_TECNICA";
    tPrueba.activo = true;
    ResultadoOperacionCrud rt1 = sesion.crearTramo(tPrueba);
    ResultadoOperacionCrud rcRestr = sesion.eliminarCiudad(999001);
    ResultadoOperacionCrud rtDel = sesion.eliminarTramo(9901);
    ResultadoOperacionCrud rcDel = sesion.eliminarCiudad(999001);
    ResultadoOperacionCrud rcNoEx = sesion.eliminarCiudad(999999);

    if (rc1.exito && rc1.codigoResultado == "REGISTRO_EXITOSO" &&
        !rcDup.exito && rcDup.codigoResultado == "DUPLICADO" &&
        rcPut.exito && rcPut.codigoResultado == "MODIFICACION_EXITOSA" &&
        rt1.exito && rt1.codigoResultado == "REGISTRO_EXITOSO" &&
        !rcRestr.exito && rcRestr.codigoResultado == "ELIMINACION_RESTRINGIDA" &&
        rtDel.exito && rtDel.codigoResultado == "ELIMINACION_EXITOSA" &&
        rcDel.exito && rcDel.codigoResultado == "ELIMINACION_EXITOSA" &&
        !rcNoEx.exito && rcNoEx.codigoResultado == "NO_ENCONTRADO" &&
        g.buscarIndiceCiudad(999001) == -1) {
        cout << "[OK] 4. CRUD FIFO ciudades/tramos (REGISTRO_EXITOSO, DUPLICADO, MODIFICACION_EXITOSA, ELIMINACION_RESTRINGIDA, ELIMINACION_EXITOSA, NO_ENCONTRADO)" << endl;
    } else {
        cout << "[FAIL] 4. Fallo flujo CRUD FIFO ciudades/tramos en modo persistente" << endl;
        fallos = fallos + 1;
    }

    // Prueba 5: CRUD tramo_peajes (DELETE compuesto + unicidad por sentido en Andes y Estambul)
    AsociacionTramoPeaje tpDupUni;
    tpDupUni.idTramo = 6;
    tpDupUni.idPeaje = 7; // Andes UNIDIRECCIONAL ya asociado al tramo 5
    tpDupUni.ordenEnTramo = 3;
    ResultadoOperacionCrud rtpRech = sesion.asociarPeajeTramo(tpDupUni);

    AsociacionTramoPeaje tpDupEstambul;
    tpDupEstambul.idTramo = 123;
    tpDupEstambul.idPeaje = 82; // Estambul UNIDIRECCIONAL ya asociado al tramo 124 (Cali -> Buga)
    tpDupEstambul.ordenEnTramo = 2;
    ResultadoOperacionCrud rtpRechEst = sesion.asociarPeajeTramo(tpDupEstambul);

    AsociacionTramoPeaje tpTemp;
    tpTemp.idTramo = 15;
    tpTemp.idPeaje = 17; // Papiros tiene 0 tramos en tramo_peajes.csv
    tpTemp.ordenEnTramo = 1;
    ResultadoOperacionCrud rtpOk = sesion.asociarPeajeTramo(tpTemp);
    ResultadoOperacionCrud rtpDel = sesion.desasociarPeajeDeTramo(15, 17);

    if (!rtpRech.exito && !rtpRechEst.exito &&
        rtpOk.exito && rtpOk.codigoResultado == "REGISTRO_EXITOSO" &&
        rtpDel.exito && rtpDel.codigoResultado == "ELIMINACION_EXITOSA") {
        cout << "[OK] 5. CRUD tramo_peajes (unicidad Andes y Estambul unidireccionales + DELETE compuesto) OK" << endl;
    } else {
        cout << "[FAIL] 5. Fallo validacion tramo_peajes o DELETE compuesto" << endl;
        fallos = fallos + 1;
    }

    // Prueba 6: Sincronizacion en segundo plano (MonitorSegundoPlano ante escritura externa)
    int revAntesSync = sesion.obtenerUltimaRevision();
    ClienteHttpWinHTTP clienteExterno;
    RegistroConsulta regExt;
    regExt.idConsulta = 9901;
    regExt.fechaHora = obtenerFechaHoraActualIso();
    regExt.idOrigen = 20001;
    regExt.idDestino = 13001;
    regExt.criterio = "COSTO";
    regExt.idPerfil = 1;
    regExt.categoriaPeaje = "LIVIANO_2E";
    regExt.distanciaKm = rValCtgGc.distanciaTotalKm;
    regExt.tiempoMin = rValCtgGc.tiempoTotalMin;
    regExt.costoCombCop = rValCtgGc.costoCombustibleCop;
    regExt.costoPeajesCop = rValCtgGc.costoPeajesCop;
    regExt.costoTotalCop = rValCtgGc.costoTotalCop;
    EstadoSolicitudApi stExt = clienteExterno.enviarPostDatos(
        "historial_consultas", serializarConsultaJson(regExt)
    );

    bool huboSync = false;
    bool desconectadoSync = false;
    string msgSync;
    int intentoSync = 0;
    while (intentoSync < 6 && !huboSync) {
        Sleep(800);
        sesion.sincronizarSiHayCambiosPendientes(huboSync, desconectadoSync, msgSync);
        intentoSync = intentoSync + 1;
    }
    if (stExt.resultado == "REGISTRO_EXITOSO" && huboSync && !desconectadoSync &&
        sesion.obtenerUltimaRevision() > revAntesSync &&
        !g.obtenerHistorial().empty()) {
        cout << "[OK] 6. Polling en CreateThread + CRITICAL_SECTION detecto cambio externo (rev "
             << revAntesSync << " -> " << sesion.obtenerUltimaRevision() << ")" << endl;
    } else {
        cout << "[FAIL] 6. MonitorSegundoPlano no sincronizo cambio externo a tiempo" << endl;
        fallos = fallos + 1;
    }

    // Prueba 7: Heartbeat explicito y consulta /api/solicitudes/{inexistente} -> 404
    bool hbOk = sesion.obtenerClienteHttp().enviarHeartbeat();
    EstadoSolicitudApi st404 = sesion.obtenerClienteHttp().consultarSolicitud("req-inexistente-etapa3");
    if (hbOk && !st404.consultaOk && st404.codigoHttp == 404) {
        cout << "[OK] 7. Heartbeat 200 OK y solicitud inexistente devuelve HTTP 404" << endl;
    } else {
        cout << "[FAIL] 7. Fallo heartbeat o validacion HTTP 404 en /api/solicitudes/{id}" << endl;
        fallos = fallos + 1;
    }

    // Prueba 8: Cambio a MODO_TEMPORAL (cierra persistente INACTIVO, carga dataset base nacional sin historial + 13 filas RFC-4180)
    int revAntesTemporal = sesion.obtenerUltimaRevision();
    string msgTemp;
    sesion.iniciarModoTemporal(msgTemp);
    EstadoSaludBackend saludTemp = sesion.obtenerClienteHttp().consultarHealth();
    bool baseCargadaOk = (g.cantidadCiudades() == 87) &&
                         (g.obtenerTramos().size() == 148) &&
                         (g.obtenerPeajes().size() == 99) &&
                         (g.obtenerTarifas().size() == 551) &&
                         (g.obtenerAsociacionesTramoPeaje().size() == 187) &&
                         (g.obtenerCombustibles().size() == 2) &&
                         (g.obtenerPerfiles().size() == 4) &&
                         (g.obtenerHistorial().empty()) &&
                         verificar13FilasCsvEnGrafo(g);

    PrecioCombustible cTemp;
    cTemp.idCombustible = 91;
    cTemp.nombre = "Gasolina Temporal Prueba";
    cTemp.precioCopLitro = convertirGalonUsALitro(15886.0);
    cTemp.unidadOrigen = "GALON_US";
    cTemp.fechaActualizacion = "2026-11-22";
    cTemp.fuente = "TEST_TEMPORAL";
    cTemp.estadoDato = "ESTIMACION_TECNICA";

    PerfilVehicular pTemp;
    pTemp.idPerfil = 91;
    pTemp.nombre = "Vehiculo Temporal Prueba";
    pTemp.idCombustible = 91;
    pTemp.rendimientoKmL = 12.0;
    pTemp.categoriaPeajeSugerida = "LIVIANO_2E";
    pTemp.fuenteRendimiento = "ESTIMACION_TECNICA";
    pTemp.activo = true;

    Ciudad ciuT1;
    ciuT1.idCiudad = 880001;
    ciuT1.nombre = "Origen Temporal";
    ciuT1.departamento = "Cesar";
    ciuT1.tipoVertice = "INTERSECCION";
    ciuT1.latitud = 10.10;
    ciuT1.longitud = -73.50;
    ciuT1.estadoConectividad = "CONECTADA_TRONCAL";
    ciuT1.fuenteCoordenadas = "TEST_TEMPORAL";
    ciuT1.activo = true;

    Ciudad ciuT2;
    ciuT2.idCiudad = 880002;
    ciuT2.nombre = "Destino Temporal";
    ciuT2.departamento = "Cesar";
    ciuT2.tipoVertice = "INTERSECCION";
    ciuT2.latitud = 10.20;
    ciuT2.longitud = -73.40;
    ciuT2.estadoConectividad = "CONECTADA_TRONCAL";
    ciuT2.fuenteCoordenadas = "TEST_TEMPORAL";
    ciuT2.activo = true;

    AristaVial trT;
    trT.idTramo = 8801;
    trT.idOrigen = 880001;
    trT.idDestino = 880002;
    trT.nombreCorredor = "Corredor Temporal Lote";
    trT.tipoVia = "TERCIARIA";
    trT.distanciaKm = 15.0;
    trT.tiempoEstimadoMin = calcularTiempoRespaldoMin(15.0, "TERCIARIA");
    trT.fuenteDatos = "TEST_TEMPORAL";
    trT.estadoDato = "ESTIMACION_TECNICA";
    trT.activo = true;

    RegistroConsulta hT;
    hT.idConsulta = 8801;
    hT.fechaHora = obtenerFechaHoraActualIso();
    hT.idOrigen = 880001;
    hT.idDestino = 880002;
    hT.criterio = "DISTANCIA";
    hT.idPerfil = 91;
    hT.categoriaPeaje = "LIVIANO_2E";
    hT.distanciaKm = 15.0;
    hT.tiempoMin = trT.tiempoEstimadoMin;
    hT.costoCombCop = 5245.8;
    hT.costoPeajesCop = 0.0;
    hT.costoTotalCop = 5245.8;

    bool crudTempOk = sesion.crearCombustible(cTemp).exito &&
                      sesion.crearPerfil(pTemp).exito &&
                      sesion.crearCiudad(ciuT1).exito &&
                      sesion.crearCiudad(ciuT2).exito &&
                      sesion.crearTramo(trT).exito &&
                      sesion.registrarConsultaHistorial(hT).exito;
    int revRemotaDuranteTemp = -1;
    string tsRemota;
    sesion.obtenerClienteHttp().consultarEstadoSincronizacion(revRemotaDuranteTemp, tsRemota);

    if (saludTemp.stateCpp == "INACTIVO" &&
        sesion.obtenerModo() == MODO_TEMPORAL &&
        baseCargadaOk &&
        sesion.obtenerTieneRevisionBaseTemporal() &&
        sesion.obtenerRevisionBaseTemporal() == revAntesTemporal &&
        crudTempOk && g.cantidadCiudades() == 89 &&
        g.obtenerHistorial().size() == 1 &&
        revRemotaDuranteTemp == revAntesTemporal) {
        cout << "[OK] 8. Modo temporal: INACTIVO previo, carga base nacional (87 vertices, 1078 reg, 13 filas RFC-4180 OK, 0 historial), revision_base="
             << sesion.obtenerRevisionBaseTemporal()
             << ", CRUD local (89 vertices) sin alterar SQLite" << endl;
    } else {
        cout << "[FAIL] 8. Fallo carga base nacional o aislamiento en Modo temporal" << endl;
        fallos = fallos + 1;
    }

    // Prueba 9: Opcion exclusiva Guardar datos (POST /api/datos/lote) -> ins=6, act=0, id=1078 + verificacion SQLite de las 13 filas
    ResumenLoteGuardado resLote = sesion.guardarDatosDesdeTemporal();
    int codeVerif13 = 0;
    string bodyVerif13;
    bool sql13Ok = false;
    if (clienteExterno.ejecutarPeticionHttp("GET", "/__test__/verificar_13_filas", "", codeVerif13, bodyVerif13) &&
        codeVerif13 == 200) {
        ParserJson pVerif;
        JsonValor jVerif;
        if (pVerif.parsear(bodyVerif13, jVerif)) {
            sql13Ok = jVerif.obtenerCampo("ok").comoBool(false) &&
                      (jVerif.obtenerCampo("verificados").comoEntero(0) == 13);
        }
    }
    GrafoVial grafoPostLote;
    int revPostLote = 0;
    string msgPostLote;
    bool recargaPostLoteOk = sesion.obtenerClienteHttp().descargarTodoConsistente(
        grafoPostLote, revPostLote, msgPostLote
    );
    bool api13Ok = recargaPostLoteOk && verificar13FilasCsvEnGrafo(grafoPostLote);

    if (resLote.exito && resLote.insertados == 6 && resLote.actualizados == 0 &&
        resLote.identicos == 1078 &&
        resLote.conflictos.empty() && resLote.errores.empty() &&
        sesion.obtenerModo() == MODO_TEMPORAL &&
        g.cantidadCiudades() == 89 && g.obtenerHistorial().size() == 1 &&
        sql13Ok && api13Ok) {
        cout << "[OK] 9. Guardar datos (POST /api/datos/lote): ins=" << resLote.insertados
             << ", act=" << resLote.actualizados << ", id=" << resLote.identicos
             << ", 13 filas verificadas intactas en SQLite y API, sesion permanece TEMPORAL" << endl;
    } else {
        cout << "[FAIL] 9. Fallo guardado masivo desde modo temporal (" << resLote.mensaje
             << " | ins=" << resLote.insertados << " act=" << resLote.actualizados
             << " id=" << resLote.identicos << " sql13=" << sql13Ok << " api13=" << api13Ok << ")" << endl;
        fallos = fallos + 1;
    }

    // Prueba 10: MotorEstadistico (MergeSort manual) sobre red nacional y sobre grafo vacio
    GrafoVial grafoVacio;
    ResumenEstadisticoRed estReal = calcularResumenEstadistico(grafoPostLote, "LIVIANO_2E");
    ResumenEstadisticoRed estVacio = calcularResumenEstadistico(grafoVacio, "LIVIANO_2E");
    bool ordenTopOk = (estReal.topPeajesCostosos.size() == 5) &&
                      (estReal.topPeajesCostosos[0].valorCop >= estReal.topPeajesCostosos[4].valorCop);
    if (recargaPostLoteOk && estReal.totalCiudades >= 87 && estReal.totalTramos >= 148 &&
        estReal.statsDistanciaTramos.mediana > 0.0 && ordenTopOk &&
        estVacio.totalCiudades == 0 && estVacio.statsDistanciaTramos.cantidad == 0 &&
        fabs(estVacio.porcentajeCombustible) < 0.01) {
        cout << "[OK] 10. MotorEstadistico (MergeSort manual): mediana tramos="
             << dobleATexto(estReal.statsDistanciaTramos.mediana, 2)
             << " km, Top1 peaje=" << estReal.topPeajesCostosos[0].nombre
             << " (" << formatearMonedaCop(estReal.topPeajesCostosos[0].valorCop)
             << "), vacio sin errores" << endl;
    } else {
        cout << "[FAIL] 10. Fallo calculo estadistico descriptivo" << endl;
        fallos = fallos + 1;
    }

    // Prueba 11: PaletaColores, ConsoleRenderer y utilidades UTF-8 / respaldo (sin bloqueo de stdin)
    ConsoleRenderer renTest;
    renTest.inicializar(false, false);
    bool uniIni = renTest.obtenerModoUnicode();
    renTest.alternarModoUnicode();
    bool uniAlt = renTest.obtenerModoUnicode();
    renTest.alternarModoUnicode();
    string truncado = truncarUtf8("Santafe de Bogota Distrito Capital", 14);
    renTest.restaurarColorBase();
    renTest.restaurarConsolaOriginal();

    if (PaletaColores::COLOR_BASE == 0xF0 && PaletaColores::COLOR_ENCABEZADO == 0x1F &&
        uniIni && !uniAlt && renTest.obtenerModoUnicode() &&
        longitudVisualUtf8(truncado) <= 14 &&
        fabs(convertirGalonUsALitro(15886.0) - 4196.64) < 0.02 &&
        fabs(calcularTiempoRespaldoMin(70.0, "TRONCAL") - 60.0) < 0.01) {
        cout << "[OK] 11. ConsoleRenderer (PaletaColores 0xF0, Unicode/ASCII, truncarUtf8, doble restauracion) OK" << endl;
    } else {
        cout << "[FAIL] 11. Fallo verificacion de ConsoleRenderer o utilidades de presentacion" << endl;
        fallos = fallos + 1;
    }

    // Prueba 12 (P1): CRUD FIFO via API sobre peajes, tarifas_peaje, combustibles y perfiles_vehiculares
    string msgPers2;
    bool pers2Ok = sesion.iniciarModoPersistente(msgPers2);

    Peaje pjTest;
    pjTest.idPeaje = 9901;
    pjTest.nombre = "Peaje Prueba API";
    pjTest.departamento = "Cesar";
    pjTest.corredorVial = "RN 80 Prueba";
    pjTest.concesion = "Concesion Prueba";
    pjTest.tieneCoordenadas = true;
    pjTest.latitud = 10.450000;
    pjTest.longitud = -73.250000;
    pjTest.sentidoCobro = "BIDIRECCIONAL";
    pjTest.fuente = "TEST_API_P1";
    pjTest.estadoDato = "PENDIENTE_VALIDACION";
    pjTest.activo = true;

    ResultadoOperacionCrud rpjPost = sesion.crearPeaje(pjTest);
    ResultadoOperacionCrud rpjDup = sesion.crearPeaje(pjTest);
    pjTest.nombre = "Peaje Prueba Editado";
    ResultadoOperacionCrud rpjPut = sesion.actualizarPeaje(pjTest);

    TarifaPeaje tfTest;
    tfTest.idTarifa = 9901;
    tfTest.idPeaje = 9901;
    tfTest.categoria = "I";
    tfTest.valorCop = 15500.0;
    tfTest.fechaVigencia = "2026-11-22";
    tfTest.fuente = "TEST_API_P1";

    ResultadoOperacionCrud rtfPost = sesion.crearTarifa(tfTest);
    ResultadoOperacionCrud rtfDup = sesion.crearTarifa(tfTest);
    tfTest.valorCop = 16200.0;
    ResultadoOperacionCrud rtfPut = sesion.actualizarTarifa(tfTest);
    ResultadoOperacionCrud rpjRestr = sesion.eliminarPeaje(9901);
    ResultadoOperacionCrud rtfDel = sesion.eliminarTarifa(9901);
    ResultadoOperacionCrud rpjDel = sesion.eliminarPeaje(9901);
    ResultadoOperacionCrud rpjNoEx = sesion.eliminarPeaje(99999);

    PrecioCombustible combTest;
    combTest.idCombustible = 92;
    combTest.nombre = "Combustible Prueba API";
    combTest.precioCopLitro = 3800.0;
    combTest.unidadOrigen = "LITRO";
    combTest.fechaActualizacion = "2026-11-22";
    combTest.fuente = "TEST_API_P1";
    combTest.estadoDato = "ESTIMACION_TECNICA";

    ResultadoOperacionCrud rcbPost = sesion.crearCombustible(combTest);
    ResultadoOperacionCrud rcbDup = sesion.crearCombustible(combTest);
    combTest.precioCopLitro = 3950.0;
    ResultadoOperacionCrud rcbPut = sesion.actualizarCombustible(combTest);

    PerfilVehicular pfTest;
    pfTest.idPerfil = 92;
    pfTest.nombre = "Perfil Prueba API";
    pfTest.idCombustible = 92;
    pfTest.rendimientoKmL = 11.5;
    pfTest.categoriaPeajeSugerida = "LIVIANO_2E";
    pfTest.fuenteRendimiento = "TEST_API_P1";
    pfTest.activo = true;

    ResultadoOperacionCrud rpfPost = sesion.crearPerfil(pfTest);
    ResultadoOperacionCrud rpfDup = sesion.crearPerfil(pfTest);
    pfTest.rendimientoKmL = 12.2;
    ResultadoOperacionCrud rpfPut = sesion.actualizarPerfil(pfTest);
    ResultadoOperacionCrud rcbRestr = sesion.eliminarCombustible(92);
    ResultadoOperacionCrud rpfDel = sesion.eliminarPerfil(92);
    ResultadoOperacionCrud rcbDel = sesion.eliminarCombustible(92);

    bool p12Ok = pers2Ok &&
                 rpjPost.exito && rpjPost.codigoResultado == "REGISTRO_EXITOSO" &&
                 !rpjDup.exito && rpjDup.codigoResultado == "DUPLICADO" &&
                 rpjPut.exito && rpjPut.codigoResultado == "MODIFICACION_EXITOSA" &&
                 rtfPost.exito && rtfPost.codigoResultado == "REGISTRO_EXITOSO" &&
                 !rtfDup.exito && rtfDup.codigoResultado == "DUPLICADO" &&
                 rtfPut.exito && rtfPut.codigoResultado == "MODIFICACION_EXITOSA" &&
                 !rpjRestr.exito && rpjRestr.codigoResultado == "ELIMINACION_RESTRINGIDA" &&
                 rtfDel.exito && rtfDel.codigoResultado == "ELIMINACION_EXITOSA" &&
                 rpjDel.exito && rpjDel.codigoResultado == "ELIMINACION_EXITOSA" &&
                 !rpjNoEx.exito && rpjNoEx.codigoResultado == "NO_ENCONTRADO" &&
                 rcbPost.exito && rcbPost.codigoResultado == "REGISTRO_EXITOSO" &&
                 !rcbDup.exito && rcbDup.codigoResultado == "DUPLICADO" &&
                 rcbPut.exito && rcbPut.codigoResultado == "MODIFICACION_EXITOSA" &&
                 rpfPost.exito && rpfPost.codigoResultado == "REGISTRO_EXITOSO" &&
                 !rpfDup.exito && rpfDup.codigoResultado == "DUPLICADO" &&
                 rpfPut.exito && rpfPut.codigoResultado == "MODIFICACION_EXITOSA" &&
                 !rcbRestr.exito && rcbRestr.codigoResultado == "ELIMINACION_RESTRINGIDA" &&
                 rpfDel.exito && rpfDel.codigoResultado == "ELIMINACION_EXITOSA" &&
                 rcbDel.exito && rcbDel.codigoResultado == "ELIMINACION_EXITOSA";
    if (p12Ok) {
        cout << "[OK] 12. CRUD FIFO via API completo para peajes, tarifas_peaje, combustibles y perfiles_vehiculares OK" << endl;
    } else {
        cout << "[FAIL] 12. Fallo CRUD FIFO via API para peajes/tarifas/combustibles/perfiles" << endl;
        fallos = fallos + 1;
    }

    // Prueba 13 (P1): Respuestas controladas HTTP 503 SHUTTING_DOWN y HTTP 413 Payload Too Large
    int cfgCode = 0;
    string cfgBody;
    bool cfg503On = clienteExterno.ejecutarPeticionHttp(
        "POST", "/__test__/config", "{\"shutting_down\":true}", cfgCode, cfgBody
    );
    EstadoSaludBackend salud503 = clienteExterno.consultarHealth();
    EstadoSolicitudApi post503 = clienteExterno.enviarPostDatos(
        "combustibles", serializarCombustibleJson(combTest)
    );
    clienteExterno.ejecutarPeticionHttp(
        "POST", "/__test__/config", "{\"shutting_down\":false,\"max_lote_bytes\":256}", cfgCode, cfgBody
    );
    ResumenLoteGuardado lote413 = clienteExterno.enviarLoteDatos(g, false, 0);
    clienteExterno.ejecutarPeticionHttp(
        "POST", "/__test__/config", "{\"max_lote_bytes\":10485760}", cfgCode, cfgBody
    );
    bool p13Ok = cfg503On && salud503.alcanzable && salud503.codigoHttp == 503 &&
                 salud503.estado == "SHUTTING_DOWN" &&
                 post503.codigoHttp == 503 && post503.estado == "ERROR" &&
                 !lote413.exito && lote413.mensaje.find("413") != string::npos;
    if (p13Ok) {
        cout << "[OK] 13. Manejo controlado HTTP 503 SHUTTING_DOWN y HTTP 413 Payload Too Large OK" << endl;
    } else {
        cout << "[FAIL] 13. Fallo manejo de HTTP 503 SHUTTING_DOWN o HTTP 413 (503="
             << salud503.codigoHttp << "/" << post503.codigoHttp << ", 413msg=" << lote413.mensaje << ")" << endl;
        fallos = fallos + 1;
    }

    // Prueba 14 (P1): Desconexion temporal del backend + conservacion en memoria + recuperacion y sincronizacion posterior
    size_t ciudadesAntesCaida = g.cantidadCiudades();
    int revAntesCaida = sesion.obtenerUltimaRevision();
    clienteExterno.ejecutarPeticionHttp(
        "POST", "/__test__/config", "{\"simular_caida\":true}", cfgCode, cfgBody
    );
    bool detectoCaida = false;
    bool cambioDuranteCaida = false;
    int revDuranteCaida = 0;
    int intCaida = 0;
    while (intCaida < 6 && !detectoCaida) {
        Sleep(800);
        sesion.obtenerEstadoConexionPersistente(cambioDuranteCaida, revDuranteCaida, detectoCaida);
        intCaida = intCaida + 1;
    }
    bool memoriaIntacta = (g.cantidadCiudades() == ciudadesAntesCaida);

    clienteExterno.ejecutarPeticionHttp(
        "POST", "/__test__/config", "{\"simular_caida\":false}", cfgCode, cfgBody
    );
    RegistroConsulta regRecup;
    regRecup.idConsulta = 9902;
    regRecup.fechaHora = obtenerFechaHoraActualIso();
    regRecup.idOrigen = 20001;
    regRecup.idDestino = 13001;
    regRecup.criterio = "DISTANCIA";
    regRecup.idPerfil = 1;
    regRecup.categoriaPeaje = "LIVIANO_2E";
    regRecup.distanciaKm = rValCtgGd.distanciaTotalKm;
    regRecup.tiempoMin = rValCtgGd.tiempoTotalMin;
    regRecup.costoCombCop = rValCtgGd.costoCombustibleCop;
    regRecup.costoPeajesCop = rValCtgGd.costoPeajesCop;
    regRecup.costoTotalCop = rValCtgGd.costoTotalCop;
    EstadoSolicitudApi stRecup = clienteExterno.enviarPostDatos(
        "historial_consultas", serializarConsultaJson(regRecup)
    );
    bool huboSyncRecup = false;
    bool desconectadoRecup = true;
    string msgRecup;
    int intRecup = 0;
    while (intRecup < 8 && (!huboSyncRecup || desconectadoRecup)) {
        Sleep(800);
        sesion.sincronizarSiHayCambiosPendientes(huboSyncRecup, desconectadoRecup, msgRecup);
        intRecup = intRecup + 1;
    }
    bool p14Ok = detectoCaida && memoriaIntacta &&
                 stRecup.resultado == "REGISTRO_EXITOSO" &&
                 huboSyncRecup && !desconectadoRecup &&
                 sesion.obtenerUltimaRevision() > revAntesCaida;
    if (p14Ok) {
        cout << "[OK] 14. Desconexion temporal detectada (memoria intacta=" << ciudadesAntesCaida
             << " ciudades), recuperacion y sincronizacion posterior (rev " << revAntesCaida
             << " -> " << sesion.obtenerUltimaRevision() << ") OK" << endl;
    } else {
        cout << "[FAIL] 14. Fallo desconexion temporal o recuperacion (caida=" << detectoCaida
             << " mem=" << memoriaIntacta << " sync=" << huboSyncRecup << " desc=" << desconectadoRecup << ")" << endl;
        fallos = fallos + 1;
    }

    // Prueba 15: Limpieza ordenada de registros de prueba en backend y cierre final
    bool limOk = (clienteExterno.enviarDeleteDatos("historial_consultas", 8801).resultado == "ELIMINACION_EXITOSA") &&
                 (clienteExterno.enviarDeleteDatos("historial_consultas", 9901).resultado == "ELIMINACION_EXITOSA") &&
                 (clienteExterno.enviarDeleteDatos("historial_consultas", 9902).resultado == "ELIMINACION_EXITOSA") &&
                 (clienteExterno.enviarDeleteDatos("tramos_viales", 8801).resultado == "ELIMINACION_EXITOSA") &&
                 (clienteExterno.enviarDeleteDatos("ciudades", 880001).resultado == "ELIMINACION_EXITOSA") &&
                 (clienteExterno.enviarDeleteDatos("ciudades", 880002).resultado == "ELIMINACION_EXITOSA") &&
                 (clienteExterno.enviarDeleteDatos("perfiles_vehiculares", 91).resultado == "ELIMINACION_EXITOSA") &&
                 (clienteExterno.enviarDeleteDatos("combustibles", 91).resultado == "ELIMINACION_EXITOSA");
    sesion.cerrarSesion();
    EstadoSaludBackend saludFin = sesion.obtenerClienteHttp().consultarHealth();
    if (limOk && saludFin.stateCpp == "INACTIVO") {
        cout << "[OK] 15. Limpieza de registros de prueba y estado final INACTIVO confirmados" << endl;
    } else {
        cout << "[FAIL] 15. Fallo limpieza de registros temporales en backend" << endl;
        fallos = fallos + 1;
    }

    cout << "=== RESULTADO AUTOVERIFICACION ETAPA 3: "
         << (15 - fallos) << "/15 OK (fallos=" << fallos << ") ===" << endl;
    return fallos;
}

int main(int argc, char* argv[]) {
    int codigoSalida = 0;
    string arg1;
    if (argc > 1) {
        arg1 = argv[1];
    }

    if (arg1 == "--test-etapa2") {
        UINT cpOut = GetConsoleOutputCP();
        UINT cpIn = GetConsoleCP();
        SetConsoleOutputCP(65001);
        SetConsoleCP(65001);
        codigoSalida = ejecutarAutoverificacionEtapa2();
        SetConsoleOutputCP(cpOut);
        SetConsoleCP(cpIn);
    } else if (arg1 == "--test-etapa3") {
        UINT cpOut = GetConsoleOutputCP();
        UINT cpIn = GetConsoleCP();
        SetConsoleOutputCP(65001);
        SetConsoleCP(65001);
        codigoSalida = ejecutarAutoverificacionEtapa3();
        SetConsoleOutputCP(cpOut);
        SetConsoleCP(cpIn);
    } else {
        SetConsoleTitleW(L"PERA - Programa Estad\x00EDstico de Rutas de Autom\x00F3viles (Colombia)");
        system("cls");
        system("color F0");
        ConsoleRenderer renderer;
        renderer.inicializar(true, true);
        GestorSesionPERA sesion;
        InterfazConsolaPERA interfaz(sesion, renderer);
        interfaz.ejecutar();
        system("color F0");
        system("cls");
        gotoxy(43, 12);
        cout << "Saliendo del programa..." << flush;
        Sleep(1000);
        renderer.restaurarConsolaOriginal();
    }

    return codigoSalida;
}
