@echo off
:: ============================================================
:: SAL - Import Sales Last Month / Cierre de Mes (CPower Sync Sales)
:: Reemplaza el proceso PowerBuilder de sincronizacion de ventas
:: Ejecutar los dias 1 de cada mes (cierre del mes anterior)
:: ============================================================
SETLOCAL

SET PYTHON_EXE=C:\AIWorkspace\CPower_Aut\CPower_Sync_Sales\venv\Scripts\python.exe
SET SCRIPT=C:\AIWorkspace\CPower_Aut\CPower_Sync_Sales\sync_sales.py
SET LOG=%~dp0sync_sales_monthly.log

echo [%DATE% %TIME%] Starting end-of-month sales sync... >> "%LOG%"

"%PYTHON_EXE%" "%SCRIPT%" last_month >> "%LOG%" 2>&1

IF %ERRORLEVEL% NEQ 0 (
    echo [%DATE% %TIME%] ERROR: sync_sales.py exited with code %ERRORLEVEL% >> "%LOG%"
    EXIT /B %ERRORLEVEL%
) ELSE (
    echo [%DATE% %TIME%] End-of-month sales sync completed successfully. >> "%LOG%"
)

ENDLOCAL
