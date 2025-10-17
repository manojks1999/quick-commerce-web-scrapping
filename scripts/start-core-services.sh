#!/bin/bash

# Price Comparison API - Core Services Startup Script

echo "🚀 Starting Price Comparison API Core Services"
echo "=" * 50

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose not found. Please install docker-compose."
    exit 1
fi

# Create logs directory
mkdir -p logs

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp env.example .env
    echo "⚠️  Please edit .env file and add your Oxylabs credentials."
    echo "   You can use: ./scripts/setup-oxylabs.sh"
fi

echo ""
echo "🐳 Starting core services with docker-compose.core.yml..."
echo ""

# Start the services
docker-compose -f docker-compose.core.yml up --build -d

# Wait a moment for services to initialize
echo "⏳ Waiting for services to initialize..."
sleep 10

echo ""
echo "🔍 Checking service status..."

# Check each service
services=("mongodb" "postgres" "redis" "scraper-blinkit" "etl-service" "api")

for service in "${services[@]}"; do
    if docker-compose -f docker-compose.core.yml ps | grep -q "$service.*Up"; then
        echo "✅ $service is running"
    else
        echo "❌ $service is not running"
    fi
done

echo ""
echo "📊 Service URLs:"
echo "- API: http://localhost:8080"
echo "- API Health: http://localhost:8080/health"
echo "- MongoDB: mongodb://localhost:27017"
echo "- PostgreSQL: postgresql://admin:admin@localhost:5432/price_db"
echo "- Redis: redis://localhost:6379"

echo ""
echo "📋 Useful commands:"
echo "- View logs: docker-compose -f docker-compose.core.yml logs -f"
echo "- Stop services: docker-compose -f docker-compose.core.yml down"
echo "- Restart services: docker-compose -f docker-compose.core.yml restart"
echo "- View specific service logs: docker-compose -f docker-compose.core.yml logs -f <service-name>"

echo ""
echo "🧪 Test the API:"
echo "curl 'http://localhost:8080/api/v1/compare?product=coca+cola'"

echo ""
echo "🎉 Core services startup complete!"
