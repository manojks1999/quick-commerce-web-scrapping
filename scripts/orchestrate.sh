#!/bin/bash

# Price Comparison API - Service Orchestration Script

show_usage() {
    echo "🎭 Price Comparison API - Service Orchestration"
    echo "Usage: $0 [command] [options]"
    echo ""
    echo "🚀 Quick Start Commands:"
    echo "  full-start    - Start all services in correct order"
    echo "  full-stop     - Stop all services"
    echo "  full-restart  - Restart all services"
    echo "  full-status   - Show status of all services"
    echo ""
    echo "🔧 Individual Service Commands:"
    echo "  databases [start|stop|restart|status|logs|health]"
    echo "  scrapers  [start|stop|restart|status|logs|build] [service-name]"
    echo "  etl       [start|stop|restart|status|logs|build|run-once]"
    echo "  api       [start|stop|restart|status|logs|build|test|clear-cache]"
    echo ""
    echo "📊 Monitoring Commands:"
    echo "  monitor       - Real-time monitoring of all services"
    echo "  logs-all      - Show logs from all services"
    echo "  health-check  - Comprehensive health check"
    echo ""
    echo "🛠️ Utility Commands:"
    echo "  setup         - Initial setup (databases + network)"
    echo "  cleanup       - Stop all services and cleanup"
    echo "  rebuild       - Rebuild all service images"
    echo ""
    echo "Examples:"
    echo "  $0 full-start                    # Start everything"
    echo "  $0 scrapers start scraper-blinkit # Start only Blinkit scraper"
    echo "  $0 api test                      # Test API endpoints"
}

create_network() {
    if ! docker network ls | grep -q "price_comparison_network"; then
        echo "🌐 Creating Docker network..."
        docker network create --driver bridge --subnet=172.20.0.0/16 price_comparison_network
        echo "✅ Network created"
    else
        echo "✅ Network already exists"
    fi
}

full_start() {
    echo "🚀 Starting Price Comparison API - Full Stack"
    echo "=" * 50
    
    # Create network first
    create_network
    
    # Start databases first
    echo ""
    echo "1️⃣ Starting Database Services..."
    ./scripts/manage-databases.sh start
    
    # Wait for databases to be ready
    echo ""
    echo "⏳ Waiting for databases to be ready..."
    sleep 15
    
    # Start scrapers
    echo ""
    echo "2️⃣ Starting Scraper Services..."
    ./scripts/manage-scrapers.sh start
    
    # Start ETL
    echo ""
    echo "3️⃣ Starting ETL Service..."
    ./scripts/manage-etl.sh start
    
    # Start API
    echo ""
    echo "4️⃣ Starting API Service..."
    ./scripts/manage-api.sh start
    
    # Final status check
    echo ""
    echo "🎉 Full stack startup complete!"
    echo ""
    full_status
}

full_stop() {
    echo "🛑 Stopping Price Comparison API - Full Stack"
    echo "=" * 50
    
    echo "1️⃣ Stopping API Service..."
    ./scripts/manage-api.sh stop
    
    echo ""
    echo "2️⃣ Stopping ETL Service..."
    ./scripts/manage-etl.sh stop
    
    echo ""
    echo "3️⃣ Stopping Scraper Services..."
    ./scripts/manage-scrapers.sh stop
    
    echo ""
    echo "4️⃣ Stopping Database Services..."
    ./scripts/manage-databases.sh stop
    
    echo ""
    echo "✅ All services stopped"
}

full_restart() {
    echo "🔄 Restarting Price Comparison API - Full Stack"
    full_stop
    sleep 5
    full_start
}

full_status() {
    echo "📊 Price Comparison API - System Status"
    echo "=" * 50
    
    echo ""
    echo "🗄️ Database Services:"
    ./scripts/manage-databases.sh status
    
    echo ""
    echo "🕷️ Scraper Services:"
    ./scripts/manage-scrapers.sh status
    
    echo ""
    echo "⚙️ ETL Service:"
    ./scripts/manage-etl.sh status
    
    echo ""
    echo "🌐 API Service:"
    ./scripts/manage-api.sh status
}

monitor_services() {
    echo "📊 Real-time Service Monitoring"
    echo "Press Ctrl+C to exit"
    echo ""
    
    while true; do
        clear
        echo "🕐 $(date)"
        echo "=" * 60
        
        # Show running containers
        echo "🐳 Running Containers:"
        docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | grep price_comparison
        
        echo ""
        echo "💾 Resource Usage:"
        docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}" | grep price_comparison
        
        echo ""
        echo "🔄 Refreshing in 10 seconds... (Ctrl+C to exit)"
        sleep 10
    done
}

show_all_logs() {
    echo "📝 All Service Logs (Press Ctrl+C to exit)"
    echo ""
    
    # Start log streaming from all compose files
    docker-compose -f docker-compose.databases.yml -f docker-compose.scrapers.yml -f docker-compose.etl.yml -f docker-compose.api.yml logs -f
}

health_check() {
    echo "🔍 Comprehensive Health Check"
    echo "=" * 40
    
    echo ""
    echo "🗄️ Database Health:"
    ./scripts/manage-databases.sh health
    
    echo ""
    echo "🌐 API Health:"
    ./scripts/manage-api.sh test
    
    echo ""
    echo "📊 Overall System Health:"
    
    # Count running services
    total_services=9  # 3 databases + 4 scrapers + 1 etl + 1 api
    running_services=$(docker ps | grep price_comparison | wc -l)
    
    echo "Running services: $running_services/$total_services"
    
    if [ "$running_services" -eq "$total_services" ]; then
        echo "✅ All services are running"
    elif [ "$running_services" -gt 0 ]; then
        echo "⚠️ Some services are running"
    else
        echo "❌ No services are running"
    fi
}

setup_system() {
    echo "🛠️ Initial System Setup"
    echo "=" * 30
    
    # Create network
    create_network
    
    # Create logs directory
    mkdir -p logs
    echo "✅ Logs directory created"
    
    # Check environment
    if [ ! -f .env ]; then
        echo "📝 Creating .env file..."
        cp env.example .env
        echo "⚠️ Please configure your Oxylabs credentials in .env"
        echo "   You can use: ./scripts/setup-oxylabs.sh"
    else
        echo "✅ Environment file exists"
    fi
    
    # Start databases only for initial setup
    echo ""
    echo "🗄️ Starting databases for initial setup..."
    ./scripts/manage-databases.sh start
    
    echo ""
    echo "✅ Initial setup complete!"
    echo ""
    echo "📋 Next steps:"
    echo "1. Configure Oxylabs credentials: ./scripts/setup-oxylabs.sh"
    echo "2. Start all services: $0 full-start"
    echo "3. Test the system: $0 health-check"
}

cleanup_system() {
    echo "🧹 System Cleanup"
    echo "=" * 20
    
    # Stop all services
    full_stop
    
    # Remove containers
    echo ""
    echo "🗑️ Removing containers..."
    docker container prune -f
    
    # Remove unused images
    echo ""
    echo "🖼️ Removing unused images..."
    docker image prune -f
    
    # Remove volumes (optional - commented out to preserve data)
    # echo ""
    # echo "💾 Removing volumes..."
    # docker volume prune -f
    
    echo ""
    echo "✅ Cleanup complete!"
}

rebuild_all() {
    echo "🔨 Rebuilding All Services"
    echo "=" * 30
    
    echo "1️⃣ Rebuilding Scrapers..."
    ./scripts/manage-scrapers.sh build
    
    echo ""
    echo "2️⃣ Rebuilding ETL..."
    ./scripts/manage-etl.sh build
    
    echo ""
    echo "3️⃣ Rebuilding API..."
    ./scripts/manage-api.sh build
    
    echo ""
    echo "✅ All services rebuilt!"
}

# Main script logic
case "$1" in
    full-start)
        full_start
        ;;
    full-stop)
        full_stop
        ;;
    full-restart)
        full_restart
        ;;
    full-status)
        full_status
        ;;
    databases)
        shift
        ./scripts/manage-databases.sh "$@"
        ;;
    scrapers)
        shift
        ./scripts/manage-scrapers.sh "$@"
        ;;
    etl)
        shift
        ./scripts/manage-etl.sh "$@"
        ;;
    api)
        shift
        ./scripts/manage-api.sh "$@"
        ;;
    monitor)
        monitor_services
        ;;
    logs-all)
        show_all_logs
        ;;
    health-check)
        health_check
        ;;
    setup)
        setup_system
        ;;
    cleanup)
        cleanup_system
        ;;
    rebuild)
        rebuild_all
        ;;
    *)
        show_usage
        exit 1
        ;;
esac
