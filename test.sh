#!/bin/bash

# Market Monitor Bot - Test Script
echo "========================================"
echo "Market Monitor Bot - Test Script"
echo "========================================"

# Function to test health endpoint
test_health() {
    echo "Testing health endpoint..."
    response=$(curl -s http://localhost:8088/healthz)
    if [[ $? -eq 0 ]]; then
        echo "✅ Health endpoint responded:"
        echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"
    else
        echo "❌ Health endpoint failed"
        return 1
    fi
}

# Function to test push notification
test_push() {
    echo "Testing push notification..."
    response=$(curl -s "http://localhost:8088/test/push?symbol=BTCUSDT&direction=up&change_pct=1.5")
    if [[ $? -eq 0 ]]; then
        echo "✅ Push test responded:"
        echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"
    else
        echo "❌ Push test failed"
        return 1
    fi
}

# Function to check Docker status
check_docker() {
    echo "Checking Docker status..."
    if ! docker --version > /dev/null 2>&1; then
        echo "❌ Docker is not installed"
        return 1
    fi
    
    if ! docker info > /dev/null 2>&1; then
        echo "❌ Docker daemon is not running"
        return 1
    fi
    
    echo "✅ Docker is running"
}

# Function to build and start services
start_services() {
    echo "Building and starting services..."
    docker compose build
    if [[ $? -ne 0 ]]; then
        echo "❌ Docker build failed"
        return 1
    fi
    
    docker compose up -d
    if [[ $? -ne 0 ]]; then
        echo "❌ Failed to start services"
        return 1
    fi
    
    echo "✅ Services started"
    sleep 5  # Wait for services to be ready
}

# Function to show logs
show_logs() {
    echo "Showing recent logs..."
    docker compose logs --tail=20 market-bot
}

# Main execution
main() {
    case "${1:-all}" in
        "docker")
            check_docker
            ;;
        "start")
            check_docker && start_services
            ;;
        "health")
            test_health
            ;;
        "push")
            test_push
            ;;
        "logs")
            show_logs
            ;;
        "all")
            check_docker && start_services && sleep 3 && test_health && test_push
            ;;
        "stop")
            echo "Stopping services..."
            docker compose down
            echo "✅ Services stopped"
            ;;
        *)
            echo "Usage: $0 [docker|start|health|push|logs|all|stop]"
            echo "  docker  - Check Docker status"
            echo "  start   - Build and start services"
            echo "  health  - Test health endpoint"
            echo "  push    - Test push notification"
            echo "  logs    - Show recent logs"
            echo "  all     - Run all tests (default)"
            echo "  stop    - Stop services"
            exit 1
            ;;
    esac
}

main "$@"