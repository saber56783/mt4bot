@echo off
echo ========================================
echo Market Monitor Bot - Quick Start Script
echo ========================================
echo.

:: Check if Docker is running
docker --version >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not installed or not in PATH
    echo Please install Docker Desktop first: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running
    echo Please start Docker Desktop first
    pause
    exit /b 1
)

:: Check if .env exists
if not exist ".env" (
    echo Creating .env file from template...
    copy ".env.example" ".env"
    echo.
    echo IMPORTANT: Please edit .env file with your WxPusher configuration
    echo - WXPUSHER_APP_TOKEN: Your WxPusher app token
    echo - WXPUSHER_UIDS: Your WxPusher UIDs (comma separated)
    echo.
    pause
)

:: Build and start
echo Building Docker image...
docker compose build

if errorlevel 1 (
    echo Error: Docker build failed
    pause
    exit /b 1
)

echo Starting services...
docker compose up -d

if errorlevel 1 (
    echo Error: Failed to start services
    pause
    exit /b 1
)

echo.
echo ========================================
echo Service started successfully!
echo ========================================
echo.
echo Health check: http://localhost:8088/healthz
echo API docs: http://localhost:8088/docs
echo Test push: http://localhost:8088/test/push
echo.
echo View logs: docker compose logs -f market-bot
echo Stop service: docker compose down
echo.
echo Press any key to test health check...
pause >nul

curl -s http://localhost:8088/healthz
echo.

echo.
echo Press any key to exit...
pause >nul