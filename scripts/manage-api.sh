#!/bin/bash

# API Service Management Script

COMPOSE_FILE="docker-compose.api.yml"

show_usage() {
    echo "🌐 API Service Management"
    echo "Usage: $0 [start|stop|restart|status|logs|build|test|clear-cache]"
    echo ""
    echo "Commands:"
    echo "  start       - Start API service"
    echo "  stop        - Stop API service"
    echo "  restart     - Restart API service"
    echo "  status      - Show API service status"
    echo "  logs        - Show API service logs"
    echo "  build       - Rebuild API service image"
    echo "  test        - Test API endpoints"
    echo "  clear-cache - Clear Redis cache"
    echo ""
}

start_api() {
    echo "🚀 Starting API service..."
    docker-compose -f $COMPOSE_FILE up -d
    echo "✅ API service started"
    echo ""
    echo "🌐 API Endpoints:"
    echo "- Health: http://localhost:8080/health"
    echo "- Compare: http://localhost:8080/api/v1/compare?product=<query>"
    echo "- Stats: http://localhost:8080/api/v1/stats"
    echo "- Products: http://localhost:8080/api/v1/products/<platform>"
    echo "- Clear Cache: POST http://localhost:8080/api/v1/cache/clear"
    echo ""
    echo "📖 API Documentation: http://localhost:8080"
}

stop_api() {
    echo "🛑 Stopping API service..."
    docker-compose -f $COMPOSE_FILE down
    echo "✅ API service stopped"
}

restart_api() {
    echo "🔄 Restarting API service..."
    docker-compose -f $COMPOSE_FILE restart
    echo "✅ API service restarted"
}

show_status() {
    echo "📊 API Service Status:"
    docker-compose -f $COMPOSE_FILE ps
    echo ""
    echo "💾 Resource Usage:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}" | grep api
    echo ""
    echo "🔍 Health Status:"
    docker-compose -f $COMPOSE_FILE ps --format "table {{.Name}}\t{{.Status}}"
    
    # Test API health
    echo ""
    echo "🌐 API Health Check:"
    test_health
}

show_logs() {
    echo "📝 API Service Logs:"
    docker-compose -f $COMPOSE_FILE logs -f
}

build_api() {
    echo "🔨 Building API service..."
    docker-compose -f $COMPOSE_FILE build
    echo "✅ API service built"
}

test_health() {
    if curl -s http://localhost:8080/health > /dev/null 2>&1; then
        echo "✅ API Health: Responding"
        
        # Get health response
        health_response=$(curl -s http://localhost:8080/health)
        echo "📊 Response: $health_response"
    else
        echo "❌ API Health: Not responding"
    fi
}

test_endpoints() {
    echo "🧪 Testing API Endpoints..."
    echo ""
    
    # Test health endpoint
    echo "1️⃣ Testing Health Endpoint..."
    if curl -s http://localhost:8080/health > /dev/null; then
        echo "✅ Health endpoint: OK"
        curl -s http://localhost:8080/health | jq . 2>/dev/null || curl -s http://localhost:8080/health
    else
        echo "❌ Health endpoint: Failed"
    fi
    echo ""
    
    # Test stats endpoint
    echo "2️⃣ Testing Stats Endpoint..."
    if curl -s http://localhost:8080/api/v1/stats > /dev/null; then
        echo "✅ Stats endpoint: OK"
        stats_response=$(curl -s http://localhost:8080/api/v1/stats)
        echo "$stats_response" | jq . 2>/dev/null || echo "$stats_response"
    else
        echo "❌ Stats endpoint: Failed"
    fi
    echo ""
    
    # Test compare endpoint
    echo "3️⃣ Testing Compare Endpoint..."
    test_queries=("coca cola" "milk" "bread")
    
    for query in "${test_queries[@]}"; do
        encoded_query=$(echo "$query" | sed 's/ /+/g')
        echo "   🔍 Testing query: $query"
        
        if curl -s "http://localhost:8080/api/v1/compare?product=$encoded_query" > /dev/null; then
            echo "   ✅ Query successful"
            response=$(curl -s "http://localhost:8080/api/v1/compare?product=$encoded_query")
            results_count=$(echo "$response" | jq '.results | length' 2>/dev/null || echo "0")
            echo "   📊 Results found: $results_count"
        else
            echo "   ❌ Query failed"
        fi
    done
    echo ""
    
    # Test platform endpoints
    echo "4️⃣ Testing Platform Endpoints..."
    platforms=("blinkit" "zepto" "instamart" "bigbasket")
    
    for platform in "${platforms[@]}"; do
        echo "   🏪 Testing platform: $platform"
        
        if curl -s "http://localhost:8080/api/v1/products/$platform?limit=5" > /dev/null; then
            echo "   ✅ Platform endpoint: OK"
            response=$(curl -s "http://localhost:8080/api/v1/products/$platform?limit=5")
            count=$(echo "$response" | jq '.count' 2>/dev/null || echo "0")
            echo "   📦 Products found: $count"
        else
            echo "   ❌ Platform endpoint: Failed"
        fi
    done
    
    echo ""
    echo "🏁 API testing complete!"
}

clear_cache() {
    echo "🗑️ Clearing Redis cache..."
    
    if curl -s -X POST http://localhost:8080/api/v1/cache/clear > /dev/null; then
        echo "✅ Cache cleared successfully"
        response=$(curl -s -X POST http://localhost:8080/api/v1/cache/clear)
        echo "📊 Response: $response"
    else
        echo "❌ Failed to clear cache"
    fi
}

check_dependencies() {
    echo "🔍 Checking API dependencies..."
    
    # Check if PostgreSQL is running
    if docker ps --format "table {{.Names}}" | grep -q "price_comparison_postgres"; then
        echo "✅ PostgreSQL: Running"
    else
        echo "❌ PostgreSQL: Not running (required for API)"
        echo "   Start with: ./scripts/manage-databases.sh start"
    fi
    
    # Check if Redis is running
    if docker ps --format "table {{.Names}}" | grep -q "price_comparison_redis"; then
        echo "✅ Redis: Running"
    else
        echo "❌ Redis: Not running (required for API caching)"
        echo "   Start with: ./scripts/manage-databases.sh start"
    fi
}

# Main script logic
case "$1" in
    start)
        check_dependencies
        start_api
        ;;
    stop)
        stop_api
        ;;
    restart)
        restart_api
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    build)
        build_api
        ;;
    test)
        test_endpoints
        ;;
    clear-cache)
        clear_cache
        ;;
    *)
        show_usage
        exit 1
        ;;
esac
