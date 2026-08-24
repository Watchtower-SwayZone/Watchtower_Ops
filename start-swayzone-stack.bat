@echo off
:: [ENVIRONMENT: OPTIPLEX 3050 | SWAYZONE_OPS]
:: [PATH: D:\SwayZone_Ops\start_swayzone_stack.bat]
:: [ROLE: SYSTEM STARTUP & COGNITIVE HYDRATION ORCHESTRATOR]

echo ======================================================
echo  %ESC%[1;36m[#] SWAYZONE COMMAND CENTER: STARTUP ENGINE%ESC%[0m
echo ======================================================

:: Ensure execution inside the correct directory
cd /d "D:\SwayZone_Ops"

:: Step 1: Initialize Docker Compose Container Stack
echo [*] Spinning up container runtimes via Docker Compose...
docker compose up -d
if %ERRORLEVEL% neq 0 (
    echo [!] WARNING: Docker compose failed to initialize containers.
    echo [*] Falling back strictly to bare-metal host services...
)

:: Step 2: Allow network interfaces and ports to bind (Prevent race conditions)
echo [*] Hydrating network adapters. Pausing 10 seconds for service bind...
timeout /t 10 /nobreak >nul

:: Step 3: Hydrate Local Ollama Model Registry
echo [*] Verifying model registry on bare-metal host daemon...
ollama list 2>nul | findstr /i "tinydolphin" >nul
if %ERRORLEVEL% neq 0 (
    echo [!] tinydolphin:latest not detected on bare-metal. Pulling model...
    ollama pull tinydolphin:latest
) else (
    echo [+] tinydolphin:latest model verified in bare-metal host registry.
)

:: Step 4: Validate Containerized Ollama Registry if container is active
docker compose ps | findstr /i "ollama" | findstr /i "Up" >nul
if %ERRORLEVEL% equ 0 (
    echo [+] Containerized Ollama service is active. Verifying model registry...
    docker compose exec -T ollama ollama list | findstr /i "tinydolphin" >nul
    if %ERRORLEVEL% neq 0 (
        echo [!] tinydolphin:latest not detected in container. Pulling model inside docker volume...
        docker compose exec -T ollama ollama pull tinydolphin:latest
    ) else (
        echo [+] tinydolphin:latest verified in containerized registry.
    )
) else (
    echo [!] WARNING: Containerized Ollama daemon is offline.
    echo [*] Pipeline fallback will route loopback queries to host on 127.0.0.1.
)

:: Step 5: Execute Telemetry Sweep & Discord Dispatch
echo [*] Activating virtual environment and dispatching sweep telemetry...
call .venv\Scripts\activate.bat
python mesh_sync_skill.py

echo ======================================================
echo  [+] SWAYZONE PIPELINE INITIALIZATION FINALIZED
echo ======================================================
pause
