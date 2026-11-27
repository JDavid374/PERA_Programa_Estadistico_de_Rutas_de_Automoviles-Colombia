@echo off
setlocal
chcp 65001 >nul

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

set "SCRIPT=%ROOT%\Aplicativo_de_Python\DLDD-MAFF-JDLA.py"
set "ICON_FILE=%ROOT%\docs\images\pera.ico"
set "APP_DIR=%ROOT%\PERA_App"
set "CFG_BACKUP=%TEMP%\pera_config_backup.json"
set "DIST_TMP=%TEMP%\pera_pyinstaller_dist"
set "WORK_DIR=%TEMP%\pera_pyinstaller_work"
set "SPEC_DIR=%TEMP%\pera_pyinstaller_spec"

echo ============================================================
echo   PERA - Compilador de PERA_App\PERA.exe (onedir, sin consola)
echo ============================================================
echo.

if not exist "%SCRIPT%" (
    echo [ERROR] No se encontro el script:
    echo         "%SCRIPT%"
    echo.
    if /i not "%~1"=="--nopause" pause
    exit /b 1
)

where pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [AVISO] No se encontro el comando 'pyinstaller' en PATH.
    echo         Intentando con 'python -m PyInstaller'...
    set "PYI_CMD=python -m PyInstaller"
) else (
    set "PYI_CMD=pyinstaller"
)

if exist "%DIST_TMP%" rmdir /s /q "%DIST_TMP%" >nul 2>&1

echo [1/3] Compilando "%SCRIPT%" en modo directorio rapido (--onedir --noconsole)...
echo.

if exist "%ICON_FILE%" (
    %PYI_CMD% --onedir --noconsole --clean --noconfirm --name PERA ^
        --icon "%ICON_FILE%" ^
        --add-data "%ICON_FILE%;." ^
        --distpath "%DIST_TMP%" --workpath "%WORK_DIR%" --specpath "%SPEC_DIR%" ^
        --hidden-import PySide6.QtCore ^
        --hidden-import PySide6.QtGui ^
        --hidden-import PySide6.QtWidgets ^
        --hidden-import PySide6.QtNetwork ^
        --hidden-import PySide6.QtPrintSupport ^
        --hidden-import PySide6.QtWebEngineCore ^
        --hidden-import PySide6.QtWebEngineWidgets ^
        --hidden-import shiboken6 ^
        --hidden-import matplotlib.figure ^
        --hidden-import matplotlib.backends.backend_qtagg ^
        --hidden-import matplotlib.backends.backend_agg ^
        --hidden-import PIL ^
        --hidden-import PIL.Image ^
        --collect-data matplotlib ^
        --collect-all folium ^
        --collect-all branca ^
        --collect-all xyzservices ^
        --collect-all jinja2 ^
        --exclude-module tkinter ^
        "%SCRIPT%"
) else (
    %PYI_CMD% --onedir --noconsole --clean --noconfirm --name PERA ^
        --distpath "%DIST_TMP%" --workpath "%WORK_DIR%" --specpath "%SPEC_DIR%" ^
        --hidden-import PySide6.QtCore ^
        --hidden-import PySide6.QtGui ^
        --hidden-import PySide6.QtWidgets ^
        --hidden-import PySide6.QtNetwork ^
        --hidden-import PySide6.QtPrintSupport ^
        --hidden-import PySide6.QtWebEngineCore ^
        --hidden-import PySide6.QtWebEngineWidgets ^
        --hidden-import shiboken6 ^
        --hidden-import matplotlib.figure ^
        --hidden-import matplotlib.backends.backend_qtagg ^
        --hidden-import matplotlib.backends.backend_agg ^
        --hidden-import PIL ^
        --hidden-import PIL.Image ^
        --collect-data matplotlib ^
        --collect-all folium ^
        --collect-all branca ^
        --collect-all xyzservices ^
        --collect-all jinja2 ^
        --exclude-module tkinter ^
        "%SCRIPT%"
)

if errorlevel 1 (
    echo.
    echo [ERROR] Fallo la compilacion de PERA.exe.
    echo         Verifique que PyInstaller este instalado y que PERA.exe no este en ejecucion.
    echo.
    if /i not "%~1"=="--nopause" pause
    exit /b 1
)

echo.
echo [2/3] Instalando paquete en "%APP_DIR%"...

REM Preservar pera_config.json del usuario antes de reemplazar PERA_App
if exist "%CFG_BACKUP%" del /f /q "%CFG_BACKUP%" >nul 2>&1
if exist "%APP_DIR%\pera_config.json" (
    copy /y "%APP_DIR%\pera_config.json" "%CFG_BACKUP%" >nul 2>&1
)

if exist "%APP_DIR%" (
    rmdir /s /q "%APP_DIR%" >nul 2>&1
    if exist "%APP_DIR%" (
        echo [ERROR] No se pudo reemplazar "%APP_DIR%". Cierre PERA.exe si esta abierto y reintente.
        if /i not "%~1"=="--nopause" pause
        exit /b 1
    )
)
move "%DIST_TMP%\PERA" "%APP_DIR%" >nul
if errorlevel 1 (
    robocopy "%DIST_TMP%\PERA" "%APP_DIR%" /E /MOVE >nul
)

REM Restaurar pera_config.json preservado en PERA_App
if exist "%CFG_BACKUP%" (
    move /y "%CFG_BACKUP%" "%APP_DIR%\pera_config.json" >nul 2>&1
)

REM Eliminar antiguo PERA.exe onefile de la raiz si existia para evitar confusiones
if exist "%ROOT%\PERA.exe" del /f /q "%ROOT%\PERA.exe" >nul 2>&1

echo.
echo [3/3] Limpiando temporales y refrescando cache de iconos de Windows...
if exist "%DIST_TMP%" rmdir /s /q "%DIST_TMP%" >nul 2>&1
if exist "%WORK_DIR%" rmdir /s /q "%WORK_DIR%" >nul 2>&1
if exist "%SPEC_DIR%" rmdir /s /q "%SPEC_DIR%" >nul 2>&1
ie4uinit.exe -show >nul 2>&1

echo.
echo [OK] Compilacion completada exitosamente:
echo      "%APP_DIR%\PERA.exe"
echo      (Incluye carpeta de librerias "%APP_DIR%\_internal" para arranque rapido sin consola)
echo.
if /i not "%~1"=="--nopause" pause
endlocal
exit /b 0
