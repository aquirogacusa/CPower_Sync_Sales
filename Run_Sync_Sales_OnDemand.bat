@echo off
:: ============================================================
:: SAL - Import Sales On Demand (CPower Sync Sales)
:: Permite sincronizar un periodo especifico del pasado de forma interactiva.
:: ============================================================
SETLOCAL

SET SCRIPT=%~dp0sync_sales.py
SET LOG=%~dp0sync_sales_ondemand.log

:: Resolver Python: 1) venv junto al script, 2) variable CPOWER_VENV, 3) venv local fuera de OneDrive
SET "PYTHON_EXE=%~dp0venv\Scripts\python.exe"
IF NOT EXIST "%PYTHON_EXE%" IF DEFINED CPOWER_VENV SET "PYTHON_EXE=%CPOWER_VENV%\Scripts\python.exe"
IF NOT EXIST "%PYTHON_EXE%" SET "PYTHON_EXE=%LOCALAPPDATA%\CPower_Sync_Sales\venv\Scripts\python.exe"
IF NOT EXIST "%PYTHON_EXE%" (
    echo [%DATE% %TIME%] ERROR: No se encontro el entorno virtual de Python. Cree el venv en "%LOCALAPPDATA%\CPower_Sync_Sales\venv" o configure CPOWER_VENV. Ver DESPLEGUE.md. >> "%LOG%"
    echo ERROR: No se encontro el entorno virtual de Python. Revise DESPLEGUE.md.
    pause
    EXIT /B 1
)

echo ============================================================
echo      CPOWER - Sincronizacion de Ventas On Demand
echo ============================================================
echo.

:GET_YEAR
set /p YEAR="Ingrese el ano a sincronizar (ej: 2026): "
if "%YEAR%"=="" (
    echo El ano no puede estar vacio.
    goto GET_YEAR
)

:GET_MONTH
set /p MONTH="Ingrese el mes a sincronizar (1-12, ej: 3): "
if "%MONTH%"=="" (
    echo El mes no puede estar vacio.
    goto GET_MONTH
)

:GET_FILE
set /p FILE_PATH="Ingrese la ruta al archivo Excel (CPower_Sales_EndofMonth.xlsx, deje en blanco para usar la configuracion por defecto del .env): "

echo.
echo Periodo a sincronizar: %YEAR%-%MONTH%
if "%FILE_PATH%"=="" (
    echo Archivo: [Configurado en .env / predeterminado]
) else (
    echo Archivo: %FILE_PATH%
)
echo.
set /p CONFIRM="Esta seguro de proceder? (S/N): "
if /i "%CONFIRM%" neq "S" (
    echo Operacion cancelada por el usuario.
    pause
    exit /b 0
)

echo [%DATE% %TIME%] Starting On-Demand sales sync for %YEAR%-%MONTH%... >> "%LOG%"

if "%FILE_PATH%"=="" (
    "%PYTHON_EXE%" "%SCRIPT%" current_month --year %YEAR% --month %MONTH% >> "%LOG%" 2>&1
) else (
    "%PYTHON_EXE%" "%SCRIPT%" current_month --year %YEAR% --month %MONTH% --file "%FILE_PATH%" >> "%LOG%" 2>&1
)

IF %ERRORLEVEL% NEQ 0 (
    echo [%DATE% %TIME%] ERROR: sync_sales.py exited with code %ERRORLEVEL% >> "%LOG%"
    echo.
    echo ERROR: El proceso fallo. Por favor revise el archivo de log: %LOG%
) ELSE (
    echo [%DATE% %TIME%] On-Demand sales sync completed successfully. >> "%LOG%"
    echo.
    echo PROCESO COMPLETADO CON EXITO.
)

pause
ENDLOCAL
