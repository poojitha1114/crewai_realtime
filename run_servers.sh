#!/bin/bash

# run_servers.sh - Start both mock servers for CrewAI Hebrew support simulation
# This script starts the Phonikud server (port 8000) and Chatterbox TTS server (port 8001)

echo "Starting CrewAI Hebrew Support Mock Servers..."
echo "=============================================="

# Check if uvicorn is available
if ! command -v uvicorn &> /dev/null; then
    echo "Error: uvicorn is not installed or not in PATH"
    echo "Please install it with: pip install uvicorn"
    exit 1
fi

# Function to check if a port is in use
check_port() {
    local port=$1
    if netstat -an 2>/dev/null | grep -q ":$port "; then
        echo "Warning: Port $port appears to be in use"
        return 1
    fi
    return 0
}

# Check ports
echo "Checking ports..."
check_port 8000
check_port 8001

# Start Phonikud server in background
echo "Starting Phonikud mock server on port 8000..."
cd servers
uvicorn phonikud_server:app --host 0.0.0.0 --port 8000 --reload &
PHONIKUD_PID=$!
echo "Phonikud server started with PID: $PHONIKUD_PID"

# Wait a moment for the first server to start
sleep 2

# Start Chatterbox TTS server in background  
echo "Starting Chatterbox TTS mock server on port 8001..."
uvicorn chatterbox_server:app --host 0.0.0.0 --port 8001 --reload &
CHATTERBOX_PID=$!
echo "Chatterbox server started with PID: $CHATTERBOX_PID"

# Wait a moment for servers to fully start
sleep 3

echo ""
echo "Mock servers are starting up..."
echo "- Phonikud server: http://localhost:8000"
echo "- Chatterbox TTS server: http://localhost:8001"
echo ""
echo "Health check URLs:"
echo "- Phonikud health: http://localhost:8000/health"
echo "- Chatterbox health: http://localhost:8001/health"
echo ""
echo "Press Ctrl+C to stop both servers"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "Stopping servers..."
    kill $PHONIKUD_PID 2>/dev/null
    kill $CHATTERBOX_PID 2>/dev/null
    echo "Servers stopped."
    exit 0
}

# Set trap to cleanup on script exit
trap cleanup SIGINT SIGTERM

# Wait for background processes
wait
