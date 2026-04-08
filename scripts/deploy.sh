#!/bin/bash

# Production deployment script

echo "Deploying ABC Energy Lead Qualifier to Production..."

# Build and deploy with Docker Compose
docker-compose -f docker-compose.yml --profile production up -d --build

echo "Waiting for services to start..."
sleep 30

# Health checks
echo "Checking service health..."

# Check backend health
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "Backend is healthy"
else
    echo "Backend health check failed"
    exit 1
fi

# Check frontend health
if curl -f http://localhost:3000/health > /dev/null 2>&1; then
    echo "Frontend is healthy"
else
    echo "Frontend health check failed"
    exit 1
fi

echo "Deployment complete!"
echo "Application is running at http://localhost"
echo "API is available at http://localhost/api"
echo "API documentation at http://localhost/api/docs"
