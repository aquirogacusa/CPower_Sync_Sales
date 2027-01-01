# Guía de actualización del agente en el equipo de producción (vía GitHub)

Esta guía actualiza el agente **en el lugar** (misma carpeta, mismo venv, mismo .env),
usando GitHub como fuente. No requiere copiar archivos a mano.

> **Nota sobre el venv y OneDrive:** el entorno virtual (`venv/`) contiene archivos
> `.exe` que OneDrive corporativo no sincroniza. Por eso **el venv no debe vivir
> dentro de una carpeta de OneDrive**. Si la carpeta del proyecto está en OneDrive,
> crear el venv en la ruta local `%LOCALAPPDATA%\CPower_Sync_Sales\venv`
> (o definir la variable de entorno `CPOWER_VENV` apuntando a otro venv local).
> Los `.bat` resuelven el Python en este orden: `venv\` junto al script →
> `%CPOWER_VENV%` → `%LOCALAPPDATA%\CPower_Sync_Sales\venv`. En el servidor de
> producción (sin OneDrive) se puede seguir usando `venv\` junto al script.

Crear el venv fuera de OneDrive (solo si no existe):

```
python -m venv "%LOCALAPPDATA%\CPower_Sync_Sales\venv"
"%LOCALAPPDATA%\CPower_Sync_Sales\venv\Scripts\python.exe" -m pip install --no-index --find-links wheels mysql-connector-python python-dotenv openpyxl
```

## Requisitos

1. **Git instalado** en el equipo de producción. Verificar con:
   ```
   git --version
   ```
   Si no está: instalar "Git for Windows" (https://git-scm.com/download/win) con
   `winget install --id Git.Git -e` o descargando el instalador.
2. Acceso a `https://github.com/aquirogacusa/CPower_Sync_Sales.git`.
   Si el repo es privado, en el primer `git fetch` se abrirá una ventana de
   login de GitHub (Git Credential Manager). Si el servidor no tiene navegador,
   usar un token (PAT) en la URL (ver Plan B al final).

## Paso 0 — Respaldo (una línea, cero riesgo)

En la carpeta actual del agente en producción:

```
cd <carpeta-del-agente>
copy sync_sales.py sync_sales_respaldo_viejo.py
```

## Paso 1 — Conectar la carpeta con GitHub (una sola vez)

```
cd <carpeta-del-agente>
git init
git remote add origin https://github.com/aquirogacusa/CPower_Sync_Sales.git
git fetch origin
git checkout -f master
```

Qué hace esto:
- Descarga la versión nueva del agente (sync_sales.py, bats, wheels con openpyxl).
- **Sobrescribe solo los archivos del repo** (sync_sales.py, bats, requirements, etc.).
- **NO toca**: `.env`, `venv/`, logs, ni archivos de datos (*.csv / *.xlsx están
  ignorados por el repo). Todo eso queda como está.

Verificar:
```
git log --oneline -1
```
Debe mostrar el commit más reciente (ej. `7887669` o superior).

## Paso 2 — Instalar openpyxl (offline, desde los wheels del repo)

```
venv\Scripts\python.exe -m pip install --no-index --find-links wheels openpyxl
venv\Scripts\python.exe -c "import openpyxl; print('openpyxl OK', openpyxl.__version__)"
```

## Paso 3 — Revisar .env

Los paths deben apuntar a los archivos Excel nuevos:

```
SALES_DAILY_PATH=C:\sftp\CPower_Sales.xlsx
SALES_MONTHLY_PATH=C:\sftp\CPower_Sales_EndofMonth.xlsx
```

(ajustar a las rutas reales del servidor; el nombre de carpeta/puerto puede variar).

Nota de compatibilidad: mientras el .env apunte al CSV viejo, el agente nuevo
sigue funcionando en modo CSV (modo legacy). Se puede migrar el path cuando el
Excel nuevo esté disponible, sin apuro.

## Paso 4 — Prueba con dry-run (NO toca la base de datos)

```
venv\Scripts\python.exe sync_sales.py last_month --dry-run
venv\Scripts\python.exe sync_sales.py current_month --dry-run
```

Debe terminar con "Sync Sales Process finished successfully." y
"DRY RUN: Rolling back sales sync transactions."

## Paso 5 — Corridas reales

```
Run_Sync_Sales_LastMonth.bat   (cierre de mes)
Run_Sync_Sales_Daily.bat       (diario)
```

La tarea programada existente (14:20) puede seguir llamando al mismo bat:
los bats ahora son portables (%~dp0) y no dependen de rutas absolutas.

## Rollback (si algo sale mal)

```
copy sync_sales_respaldo_viejo.py sync_sales.py
```
o volver a la versión original del repo:
```
git checkout b72de52 -- sync_sales.py
```

## Actualizaciones futuras

```
git pull
```
(si se agregan wheels nuevos: repetir el Paso 2).

## Plan B — Token (PAT) si el servidor no tiene navegador

```
git remote set-url origin https://<usuario>:<TOKEN>@github.com/aquirogacusa/CPower_Sync_Sales.git
```
(token generado en GitHub > Settings > Developer settings > Personal access tokens)
