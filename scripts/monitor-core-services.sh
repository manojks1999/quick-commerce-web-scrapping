#!/bin/bash

# Price Comparison API - Core Services Monitor

echo "📊 Price Comparison API - Service Monitor"
echo "=" * 50

# Function to check service health
check_service_health() {
    local service_name=$1
    local container_name=$2
    
    if docker ps --format "table {{.Names}}\t{{.Status}}" | grep -q "$container_name.*Up"; then
        echo "✅ $service_name: Running"
        return 0
    else
        echo "❌ $service_name: Not running"
        return 1
    fi
}

# Function to check database connectivity
check_database_connectivity() {
    echo ""
    echo "🔍 Checking database connectivity..."
    
    # Check MongoDB
    if docker exec price_comparison_mongodb mongosh --eval "db.runCommand('ping')" &> /dev/null; then
        echo "✅ MongoDB: Connected"
    else
        echo "❌ MongoDB: Connection failed"
    fi
    
    # Check PostgreSQL
    if docker exec price_comparison_postgres pg_isready -U admin -d price_db &> /dev/null; then
        echo "✅ PostgreSQL: Connected"
    else
        echo "❌ PostgreSQL: Connection failed"
    fi
    
    # Check Redis
    if docker exec price_comparison_redis redis-cli ping &> /dev/null; then
        echo "✅ Redis: Connected"
    else
        echo "❌ Redis: Connection failed"
    fi
}

# Function to check API endpoints
check_api_endpoints() {
    echo ""
    echo "🌐 Checking API endpoints..."
    
    # Check health endpoint
    if curl -s http://localhost:8080/health &> /dev/null; then
        echo "✅ API Health endpoint: Responding"
    else
        echo "❌ API Health endpoint: Not responding"
    fi
    
    # Check stats endpoint
    if curl -s http://localhost:8080/api/v1/stats &> /dev/null; then
        echo "✅ API Stats endpoint: Responding"
    else
        echo "❌ API Stats endpoint: Not responding"
    fi
}

# Function to show resource usage
show_resource_usage() {
    echo ""
    echo "💾 Resource Usage:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}" | grep price_comparison
}

# Function to show recent logs
show_recent_logs() {
    echo ""
    echo "📝 Recent logs (last 10 lines per service):"
    
    services=("scraper-blinkit" "etl-service" "api")
    
    for service in "${services[@]}"; do
        echo ""
        echo "--- $service ---"
        docker-compose -f docker-compose.core.yml logs --tail=5 $service 2>/dev/null || echo "No logs available"
    done
}

# Main monitoring
echo "🔍 Checking service status..."

# Check core services
check_service_health "MongoDB" "price_comparison_mongodb"
check_service_health "PostgreSQL" "price_comparison_postgres"  
check_service_health "Redis" "price_comparison_redis"
check_service_health "Blinkit Scraper" "price_comparison_scraper_blinkit"
check_service_health "Zepto Scraper" "price_comparison_scraper_zepto"
check_service_health "Instamart Scraper" "price_comparison_scraper_instamart"
check_service_health "Bigbasket Scraper" "price_comparison_scraper_bigbasket"
check_service_health "ETL Service" "price_comparison_etl"
check_service_health "API Service" "price_comparison_api"

# Check database connectivity
check_database_connectivity

# Check API endpoints
check_api_endpoints

# Show resource usage
show_resource_usage

# Show recent logs if requested
if [ "$1" = "--logs" ] || [ "$1" = "-l" ]; then
    show_recent_logs
fi

echo ""
echo "📋 Commands:"
echo "- Full logs: docker-compose -f docker-compose.core.yml logs -f"
echo "- Restart service: docker-compose -f docker-compose.core.yml restart <service-name>"
echo "- Stop all: docker-compose -f docker-compose.core.yml down"
echo "- Monitor with logs: $0 --logs"

echo ""
echo "🔄 Monitor complete! Run again to refresh status."
