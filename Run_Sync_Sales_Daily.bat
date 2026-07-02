@echo off
:: ============================================================
:: SAL - Import Sales Daily (CPower Sync Sales)
:: Reemplaza el proceso PowerBuilder de sincronizacion de ventas
:: Ejecutar todos los dias laborales
:: ============================================================
SETLOCAL

SET PYTHON_EXE=C:\AIWorkspace\CPower_Aut\CPower_Sync_Sales\venv\Scripts\python.exe
SET SCRIPT=C:\AIWorkspace\CPower_Aut\CPower_Sync_Sales\sync_sales.py
SET LOG=%~dp0sync_sales_daily.log

echo [%DATE% %TIME%] Starting daily sales sync... >> "%LOG%"

"%PYTHON_EXE%" "%SCRIPT%" current_month >> "%LOG%" 2>&1

IF %ERRORLEVEL% NEQ 0 (
    echo [%DATE% %TIME%] ERROR: sync_sales.py exited with code %ERRORLEVEL% >> "%LOG%"
    EXIT /B %ERRORLEVEL%
) ELSE (
    echo [%DATE% %TIME%] Daily sales sync completed successfully. >> "%LOG%"
)

ENDLOCAL
