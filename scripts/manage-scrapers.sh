#!/bin/bash

# Scraper Services Management Script

COMPOSE_FILE="docker-compose.scrapers.yml"

show_usage() {
    echo "🕷️ Scraper Services Management"
    echo "Usage: $0 [start|stop|restart|status|logs|build] [service-name]"
    echo ""
    echo "Commands:"
    echo "  start   - Start all or specific scraper services"
    echo "  stop    - Stop all or specific scraper services"
    echo "  restart - Restart all or specific scraper services"
    echo "  status  - Show scraper status"
    echo "  logs    - Show scraper logs"
    echo "  build   - Rebuild scraper images"
    echo ""
    echo "Available scrapers:"
    echo "  - scraper-blinkit"
    echo "  - scraper-zepto"
    echo "  - scraper-instamart"
    echo "  - scraper-bigbasket"
    echo ""
    echo "Examples:"
    echo "  $0 start                    # Start all scrapers"
    echo "  $0 start scraper-blinkit    # Start only Blinkit scraper"
    echo "  $0 logs scraper-blinkit     # Show Blinkit scraper logs"
}

start_scrapers() {
    local service=$1
    if [ -n "$service" ]; then
        echo "🚀 Starting $service..."
        docker-compose -f $COMPOSE_FILE up -d $service
        echo "✅ $service started"
    else
        echo "🚀 Starting all scraper services..."
        docker-compose -f $COMPOSE_FILE up -d
        echo "✅ All scraper services started"
    fi
    
    echo ""
    echo "📊 Scraper Services:"
    echo "- Blinkit: Optimized with custom HTML parser + Oxylabs"
    echo "- Zepto: 10-minute delivery scraping"
    echo "- Instamart: Swiggy grocery products"
    echo "- Bigbasket: Online grocery store"
}

stop_scrapers() {
    local service=$1
    if [ -n "$service" ]; then
        echo "🛑 Stopping $service..."
        docker-compose -f $COMPOSE_FILE stop $service
        echo "✅ $service stopped"
    else
        echo "🛑 Stopping all scraper services..."
        docker-compose -f $COMPOSE_FILE down
        echo "✅ All scraper services stopped"
    fi
}

restart_scrapers() {
    local service=$1
    if [ -n "$service" ]; then
        echo "🔄 Restarting $service..."
        docker-compose -f $COMPOSE_FILE restart $service
        echo "✅ $service restarted"
    else
        echo "🔄 Restarting all scraper services..."
        docker-compose -f $COMPOSE_FILE restart
        echo "✅ All scraper services restarted"
    fi
}

show_status() {
    echo "📊 Scraper Services Status:"
    docker-compose -f $COMPOSE_FILE ps
    echo ""
    echo "💾 Resource Usage:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}" | grep scraper
    echo ""
    echo "🔍 Health Status:"
    docker-compose -f $COMPOSE_FILE ps --format "table {{.Name}}\t{{.Status}}"
}

show_logs() {
    local service=$1
    if [ -n "$service" ]; then
        echo "📝 $service Logs:"
        docker-compose -f $COMPOSE_FILE logs -f $service
    else
        echo "📝 All Scraper Services Logs:"
        docker-compose -f $COMPOSE_FILE logs -f
    fi
}

build_scrapers() {
    local service=$1
    if [ -n "$service" ]; then
        echo "🔨 Building $service..."
        docker-compose -f $COMPOSE_FILE build $service
        echo "✅ $service built"
    else
        echo "🔨 Building all scraper services..."
        docker-compose -f $COMPOSE_FILE build
        echo "✅ All scraper services built"
    fi
}

check_oxylabs_config() {
    echo "🔑 Checking Oxylabs configuration..."
    if [ -z "$OXYLABS_USERNAME" ] && [ ! -f .env ]; then
        echo "⚠️  Oxylabs credentials not found!"
        echo "   Run: ./scripts/setup-oxylabs.sh"
        echo "   Or set OXYLABS_USERNAME and OXYLABS_PASSWORD environment variables"
    else
        echo "✅ Oxylabs credentials configured"
    fi
}

# Main script logic
case "$1" in
    start)
        check_oxylabs_config
        start_scrapers "$2"
        ;;
    stop)
        stop_scrapers "$2"
        ;;
    restart)
        restart_scrapers "$2"
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs "$2"
        ;;
    build)
        build_scrapers "$2"
        ;;
    *)
        show_usage
        exit 1
        ;;
esac
