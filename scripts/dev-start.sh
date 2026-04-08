#!/bin/bash

# Development startup script

echo "Starting ABC Energy Lead Qualifier Development Environment..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "Please edit .env file with your OpenAI API key"
    exit 1
fi

# Check if OpenAI API key is set
if ! grep -q "your_openai_api_key_here" .env; then
    echo "Starting services..."
else
    echo "Please set your OpenAI API key in .env file"
    exit 1
fi

# Start services with Docker Compose
docker-compose up -d postgres redis

echo "Waiting for database to be ready..."
sleep 10

# Start backend in development mode
echo "Starting backend..."
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Start frontend in development mode
echo "Starting frontend..."
cd ../frontend
npm start &
FRONTEND_PID=$!

echo "Services started!"
echo "Frontend: http://localhost:3000"
echo "Backend: http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"

# Wait for user to stop
echo "Press Ctrl+C to stop all services"
trap "kill $BACKEND_PID $FRONTEND_PID; docker-compose down" EXIT
wait
