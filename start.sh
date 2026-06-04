#!/bin/bash

# --- Color Definitions for Premium Look ---
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color
BOLD='\033[1m'

echo -e "${CYAN}${BOLD}=================================================="
echo -e "   🎙️  AI AUDIO TO TEXT / CAPTION GENERATOR 🎬   "
echo -e "              Launcher & Orchestrator             "
echo -e "==================================================${NC}\n"

# --- Function to clean up background processes on exit ---
cleanup() {
    echo -e "\n${YELLOW}⚠️  Shutting down all services gracefully...${NC}"
    
    # Terminate background processes
    if [ ! -z "$API_PID" ]; then
        echo -e "Stopping FastAPI Server (PID $API_PID)..."
        kill $API_PID 2>/dev/null
    fi
    if [ ! -z "$CELERY_PID" ]; then
        echo -e "Stopping Celery Worker (PID $CELERY_PID)..."
        kill $CELERY_PID 2>/dev/null
    fi
    if [ ! -z "$FRONTEND_PID" ]; then
        echo -e "Stopping Next.js Frontend (PID $FRONTEND_PID)..."
        kill $FRONTEND_PID 2>/dev/null
    fi
    
    # Stop Docker container
    echo -e "Stopping Redis Docker container..."
    docker compose down 2>/dev/null
    
    echo -e "${GREEN}✅ All services stopped. Goodbye!${NC}"
    exit 0
}

# Trap Ctrl+C (SIGINT) and exit
trap cleanup SIGINT SIGTERM EXIT

# --- Prerequisites Checks ---

echo -e "${BLUE}🔍 Checking prerequisites...${NC}"

# 1. Check if FFmpeg is installed
if ! command -v ffmpeg &> /dev/null; then
    echo -e "${RED}❌ FFmpeg is not installed or not in PATH!${NC}"
    echo -e "${YELLOW}Please install FFmpeg to process videos: ${CYAN}brew install ffmpeg${NC}"
    exit 1
else
    echo -e "${GREEN}✅ FFmpeg is installed.${NC}"
fi

# 2. Check if Docker is running
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed!${NC}"
    echo -e "${YELLOW}Please install Docker Desktop and start it to run Redis.${NC}"
    exit 1
fi

if ! docker info &> /dev/null; then
    echo -e "${RED}❌ Docker daemon is not running!${NC}"
    echo -e "${YELLOW}Please launch Docker Desktop and try again.${NC}"
    exit 1
else
    echo -e "${GREEN}✅ Docker is running.${NC}"
fi

# --- Starting Services ---

# 1. Start Redis
echo -e "\n${BLUE}🚀 1. Starting Redis container via Docker Compose...${NC}"
docker compose up -d
if [ $? -ne 0 ]; then
    echo -e "${RED}❌ Failed to start Redis!${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Redis is up and running on port 6379.${NC}"

# 2. Setup & Start Backend
echo -e "\n${BLUE}🐍 2. Setting up & Starting Backend (FastAPI)...${NC}"
cd backend

if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating Python virtual environment...${NC}"
    python3 -m venv venv
fi

source venv/bin/activate

echo -e "Checking/Installing backend dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
if [ $? -ne 0 ]; then
    echo -e "${RED}❌ Failed to install python packages!${NC}"
    exit 1
fi

# Start FastAPI server in background
echo -e "${CYAN}Starting FastAPI Server on http://localhost:8000...${NC}"
uvicorn main:app --port 8000 --reload > uvicorn.log 2>&1 &
API_PID=$!
sleep 2

# Start Celery worker in background
echo -e "${CYAN}Starting Celery Worker...${NC}"
celery -A celery_worker.celery_app worker --loglevel=info > celery.log 2>&1 &
CELERY_PID=$!

cd ..

# 3. Setup & Start Frontend
echo -e "\n${BLUE}⚛️  3. Setting up & Starting Frontend (Next.js)...${NC}"
cd frontend

if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}node_modules not found. Running npm install...${NC}"
    npm install
fi

# Start Next.js in background
echo -e "${CYAN}Starting Next.js development server on http://localhost:3000...${NC}"
npm run dev > nextjs.log 2>&1 &
FRONTEND_PID=$!

cd ..

echo -e "\n${GREEN}${BOLD}🎉 All systems are go!${NC}"
echo -e "${CYAN}--------------------------------------------------${NC}"
echo -e "🔗 Web Interface:    ${BOLD}http://localhost:3000${NC}"
echo -e "🔗 Backend API Docs:  ${BOLD}http://localhost:8000/docs${NC}"
echo -e "📂 Logs directory:   ${BOLD}backend/uvicorn.log, backend/celery.log, frontend/nextjs.log${NC}"
echo -e "${CYAN}--------------------------------------------------${NC}"
echo -e "${YELLOW}Press [Ctrl+C] to stop all services simultaneously.${NC}\n"

# Keep the script running to hold background processes
while true; do
    sleep 1
done
