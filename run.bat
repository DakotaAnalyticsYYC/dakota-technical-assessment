@echo off
setlocal enabledelayedexpansion

REM ============================
REM Dakota Energy Pipeline Startup Script
REM ============================

REM Get script directory
set SCRIPT_DIR=%~dp0
if "%SCRIPT_DIR:~-1%"=="\" set SCRIPT_DIR=%SCRIPT_DIR:~0,-1%
set PROJECT_ROOT=%SCRIPT_DIR%

REM Step 0: Create logs folder if missing
if not exist "%PROJECT_ROOT%\logs" mkdir "%PROJECT_ROOT%\logs"
if not exist "%PROJECT_ROOT%\reports" mkdir "%PROJECT_ROOT%\reports"
REM Step 0b: Clean Python cache
echo ==========================================
echo Cleaning Python environments and cache...
echo ==========================================

REM Delete virtual environments
for /D /R "%PROJECT_ROOT%" %%d in (venv) do (
    if exist "%%d" (
        echo Removing virtual environment: %%d
        rmdir /s /q "%%d"
    )
)

REM Delete __pycache__ folders
for /D /R "%PROJECT_ROOT%" %%d in (__pycache__) do (
    if exist "%%d" (
        echo Removing __pycache__: %%d
        rmdir /s /q "%%d"
    )
)

REM Delete .pytest_cache folders
for /D /R "%PROJECT_ROOT%" %%d in (.pytest_cache) do (
    if exist "%%d" (
        echo Removing pytest cache: %%d
        rmdir /s /q "%%d"
    )
)

REM Delete .ipynb_checkpoints folders
for /D /R "%PROJECT_ROOT%" %%d in (.ipynb_checkpoints) do (
    if exist "%%d" (
        echo Removing notebook checkpoints: %%d
        rmdir /s /q "%%d"
    )
)

REM Delete .pyc files
for /R "%PROJECT_ROOT%" %%f in (*.pyc) do (
    if exist "%%f" (
        del /f /q "%%f"
    )
)
REM Delete dbt target folder
if exist "%PROJECT_ROOT%\dbt\target" (
    echo Removing dbt target folder...
    rmdir /s /q "%PROJECT_ROOT%\dbt\target"
)

REM Delete dbt logs folder
if exist "%PROJECT_ROOT%\dbt\logs" (
    echo Removing dbt logs folder...
    rmdir /s /q "%PROJECT_ROOT%\dbt\logs"
)


echo Cleanup complete.
echo ==========================================

REM Step 1: Check .env file exists
if not exist "%PROJECT_ROOT%\.env" (
    echo ERROR: .env file not found!
    echo Please create .env file before running.
    exit /b 1
)
echo .env file found

REM Step 2: Clean Start
echo Stopping and removing old containers...
docker-compose -f "%PROJECT_ROOT%\docker-compose.yml" down >> "%PROJECT_ROOT%\logs\docker_down.log" 2>&1

REM Step 3: Build Docker containers
echo.
echo Building Docker containers...
docker-compose -f "%PROJECT_ROOT%\docker-compose.yml" build >> "%PROJECT_ROOT%\logs\docker_build.log" 2>&1
if %ERRORLEVEL% neq 0 (
    echo ERROR: Docker build failed. Check logs\docker_build.log
    exit /b 1
)

REM Step 4: Start Docker services
echo.
echo Starting Docker services...
docker-compose -f "%PROJECT_ROOT%\docker-compose.yml" up -d >> "%PROJECT_ROOT%\logs\docker_up.log" 2>&1
if %ERRORLEVEL% neq 0 (
    echo ERROR: Docker startup failed. Check logs\docker_up.log
    exit /b 1
)
echo Docker services started successfully

REM Step 5: Poll for Prefect worker to be healthy
echo.
echo Waiting for dakota_prefect_worker to be ready...
set MAX_TRIES=30
set /A COUNT=0

:poll_worker
docker inspect -f "{{.State.Health.Status}}" dakota_prefect_worker 2>nul | findstr /C:"healthy" >nul
if %ERRORLEVEL%==0 (
    echo Prefect worker is healthy!
) else (
    set /A COUNT+=1
    if !COUNT! geq %MAX_TRIES% (
        echo ERROR: Prefect worker did not become healthy after %MAX_TRIES% tries.
        exit /b 1
    )
    timeout /t 5 >nul
    goto poll_worker
)

REM Step 6: Run Prefect pipeline inside the container
echo.
echo Running Prefect pipeline inside dakota_prefect_worker...
docker exec dakota_prefect_worker python /root/.prefect/flows/deployments.py >> "%PROJECT_ROOT%\logs\pipeline.log" 2>&1
if %ERRORLEVEL% neq 0 (
    echo ERROR: Prefect pipeline failed. Check logs\pipeline.log
    exit /b 1
)
REM Step 6b: Start Prefect agent (if not already running)
docker exec -d dakota_prefect_worker prefect agent start -q dakota >> "%PROJECT_ROOT%\logs\prefect_agent.log" 2>&1


REM Step 7: Success
echo.
echo ========================================
echo Pipeline completed successfully!
echo Logs:
echo   Docker Build: logs\docker_build.log
echo   Docker Up   : logs\docker_up.log
echo   Pipeline    : logs\pipeline.log
echo Reports available at:
echo   reports\energy_report_output.ipynb
echo ========================================

pause
