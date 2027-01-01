@echo off
:: ============================================================
:: SAL - Import Sales Last Month / Cierre de Mes (CPower Sync Sales)
:: Reemplaza el proceso PowerBuilder de sincronizacion de ventas
:: Ejecutar los dias 1 de cada mes (cierre del mes anterior)
:: ============================================================
SETLOCAL

SET SCRIPT=%~dp0sync_sales.py
SET LOG=%~dp0sync_sales_monthly.log

:: Resolver Python: 1) venv junto al script, 2) variable CPOWER_VENV, 3) venv local fuera de OneDrive
SET "PYTHON_EXE=%~dp0venv\Scripts\python.exe"
IF NOT EXIST "%PYTHON_EXE%" IF DEFINED CPOWER_VENV SET "PYTHON_EXE=%CPOWER_VENV%\Scripts\python.exe"
IF NOT EXIST "%PYTHON_EXE%" SET "PYTHON_EXE=%LOCALAPPDATA%\CPower_Sync_Sales\venv\Scripts\python.exe"
IF NOT EXIST "%PYTHON_EXE%" (
    echo [%DATE% %TIME%] ERROR: No se encontro el entorno virtual de Python. Cree el venv en "%LOCALAPPDATA%\CPower_Sync_Sales\venv" o configure CPOWER_VENV. Ver DESPLEGUE.md. >> "%LOG%"
    EXIT /B 1
)

echo [%DATE% %TIME%] Starting end-of-month sales sync... >> "%LOG%"

"%PYTHON_EXE%" "%SCRIPT%" last_month >> "%LOG%" 2>&1

IF %ERRORLEVEL% NEQ 0 (
    echo [%DATE% %TIME%] ERROR: sync_sales.py exited with code %ERRORLEVEL% >> "%LOG%"
    EXIT /B %ERRORLEVEL%
) ELSE (
    echo [%DATE% %TIME%] End-of-month sales sync completed successfully. >> "%LOG%"
)

ENDLOCAL
