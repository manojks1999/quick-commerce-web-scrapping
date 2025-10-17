#!/bin/bash

# Database Services Management Script

COMPOSE_FILE="docker-compose.databases.yml"

show_usage() {
    echo "🗄️ Database Services Management"
    echo "Usage: $0 [start|stop|restart|status|logs|health]"
    echo ""
    echo "Commands:"
    echo "  start   - Start all database services"
    echo "  stop    - Stop all database services"
    echo "  restart - Restart all database services"
    echo "  status  - Show service status"
    echo "  logs    - Show service logs"
    echo "  health  - Check database connectivity"
    echo ""
}

start_databases() {
    echo "🚀 Starting database services..."
    docker-compose -f $COMPOSE_FILE up -d
    echo "✅ Database services started"
    echo ""
    echo "📊 Services:"
    echo "- MongoDB: mongodb://localhost:27017"
    echo "- PostgreSQL: postgresql://admin:admin@localhost:5432/price_db"
    echo "- Redis: redis://localhost:6379"
}

stop_databases() {
    echo "🛑 Stopping database services..."
    docker-compose -f $COMPOSE_FILE down
    echo "✅ Database services stopped"
}

restart_databases() {
    echo "🔄 Restarting database services..."
    docker-compose -f $COMPOSE_FILE restart
    echo "✅ Database services restarted"
}

show_status() {
    echo "📊 Database Services Status:"
    docker-compose -f $COMPOSE_FILE ps
    echo ""
    echo "💾 Resource Usage:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}" | grep -E "(mongodb|postgres|redis)"
}

show_logs() {
    echo "📝 Database Services Logs:"
    docker-compose -f $COMPOSE_FILE logs -f
}

check_health() {
    echo "🔍 Checking database connectivity..."
    echo ""
    
    # Check MongoDB
    if docker exec price_comparison_mongodb mongosh --eval "db.runCommand('ping')" &> /dev/null; then
        echo "✅ MongoDB: Connected and responsive"
    else
        echo "❌ MongoDB: Connection failed"
    fi
    
    # Check PostgreSQL
    if docker exec price_comparison_postgres pg_isready -U admin -d price_db &> /dev/null; then
        echo "✅ PostgreSQL: Connected and responsive"
    else
        echo "❌ PostgreSQL: Connection failed"
    fi
    
    # Check Redis
    if docker exec price_comparison_redis redis-cli ping &> /dev/null; then
        echo "✅ Redis: Connected and responsive"
    else
        echo "❌ Redis: Connection failed"
    fi
    
    echo ""
    echo "📈 Health Check Summary:"
    docker-compose -f $COMPOSE_FILE ps --format "table {{.Name}}\t{{.Status}}"
}

# Main script logic
case "$1" in
    start)
        start_databases
        ;;
    stop)
        stop_databases
        ;;
    restart)
        restart_databases
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    health)
        check_health
        ;;
    *)
        show_usage
        exit 1
        ;;
esac
