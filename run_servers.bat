@echo off
REM run_servers.bat - Start both mock servers for CrewAI Hebrew support simulation
REM This script starts the Phonikud server (port 8000) and Chatterbox TTS server (port 8001)

echo Starting CrewAI Hebrew Support Mock Servers...
echo ==============================================

REM Check if uvicorn is available
uvicorn --version >nul 2>&1
if errorlevel 1 (
    echo Error: uvicorn is not installed or not in PATH
    echo Please install it with: pip install uvicorn
    pause
    exit /b 1
)

REM Check if ports are in use (basic check)
echo Checking ports...
netstat -an | findstr ":8000 " >nul 2>&1
if not errorlevel 1 (
    echo Warning: Port 8000 appears to be in use
)

netstat -an | findstr ":8001 " >nul 2>&1
if not errorlevel 1 (
    echo Warning: Port 8001 appears to be in use
)

REM Change to servers directory
cd servers

REM Start Phonikud server
echo Starting Phonikud mock server on port 8000...
start "Phonikud Server" cmd /k "uvicorn phonikud_server:app --host 0.0.0.0 --port 8000 --reload"

REM Wait a moment
timeout /t 2 /nobreak >nul

REM Start Chatterbox TTS server
echo Starting Chatterbox TTS mock server on port 8001...
start "Chatterbox TTS Server" cmd /k "uvicorn chatterbox_server:app --host 0.0.0.0 --port 8001 --reload"

REM Wait for servers to start
timeout /t 3 /nobreak >nul

echo.
echo Mock servers are starting up...
echo - Phonikud server: http://localhost:8000
echo - Chatterbox TTS server: http://localhost:8001
echo.
echo Health check URLs:
echo - Phonikud health: http://localhost:8000/health
echo - Chatterbox health: http://localhost:8001/health
echo.
echo Both servers are running in separate windows.
echo Close those windows to stop the servers.
echo.
pause
