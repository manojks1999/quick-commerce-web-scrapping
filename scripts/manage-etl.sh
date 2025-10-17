#!/bin/bash

# ETL Service Management Script

COMPOSE_FILE="docker-compose.etl.yml"

show_usage() {
    echo "⚙️ ETL Service Management"
    echo "Usage: $0 [start|stop|restart|status|logs|build|run-once]"
    echo ""
    echo "Commands:"
    echo "  start    - Start ETL service"
    echo "  stop     - Stop ETL service"
    echo "  restart  - Restart ETL service"
    echo "  status   - Show ETL service status"
    echo "  logs     - Show ETL service logs"
    echo "  build    - Rebuild ETL service image"
    echo "  run-once - Run ETL job once and exit"
    echo ""
}

start_etl() {
    echo "🚀 Starting ETL service..."
    docker-compose -f $COMPOSE_FILE up -d
    echo "✅ ETL service started"
    echo ""
    echo "📊 ETL Service Info:"
    echo "- Transforms MongoDB data to PostgreSQL"
    echo "- Runs every 24 hours by default"
    echo "- Normalizes product names and prices"
    echo "- Removes duplicates and cleans data"
}

stop_etl() {
    echo "🛑 Stopping ETL service..."
    docker-compose -f $COMPOSE_FILE down
    echo "✅ ETL service stopped"
}

restart_etl() {
    echo "🔄 Restarting ETL service..."
    docker-compose -f $COMPOSE_FILE restart
    echo "✅ ETL service restarted"
}

show_status() {
    echo "📊 ETL Service Status:"
    docker-compose -f $COMPOSE_FILE ps
    echo ""
    echo "💾 Resource Usage:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}" | grep etl
    echo ""
    echo "🔍 Health Status:"
    docker-compose -f $COMPOSE_FILE ps --format "table {{.Name}}\t{{.Status}}"
    
    # Show data counts
    echo ""
    echo "📈 Data Statistics:"
    check_data_counts
}

show_logs() {
    echo "📝 ETL Service Logs:"
    docker-compose -f $COMPOSE_FILE logs -f
}

build_etl() {
    echo "🔨 Building ETL service..."
    docker-compose -f $COMPOSE_FILE build
    echo "✅ ETL service built"
}

run_once() {
    echo "▶️ Running ETL job once..."
    docker-compose -f $COMPOSE_FILE run --rm etl-service python main.py --run-once
    echo "✅ ETL job completed"
}

check_data_counts() {
    # Check MongoDB count
    mongo_count=$(docker exec price_comparison_mongodb mongosh --quiet --eval "db.products.countDocuments()" price_comparison 2>/dev/null || echo "N/A")
    echo "📦 MongoDB products: $mongo_count"
    
    # Check PostgreSQL count
    pg_count=$(docker exec price_comparison_postgres psql -U admin -d price_db -t -c "SELECT COUNT(*) FROM products;" 2>/dev/null | tr -d ' ' || echo "N/A")
    echo "🗃️ PostgreSQL products: $pg_count"
    
    # Check recent data
    recent_mongo=$(docker exec price_comparison_mongodb mongosh --quiet --eval "db.products.countDocuments({timestamp: {\$gte: new Date(Date.now() - 24*60*60*1000)}})" price_comparison 2>/dev/null || echo "N/A")
    echo "🕒 Recent MongoDB (24h): $recent_mongo"
    
    recent_pg=$(docker exec price_comparison_postgres psql -U admin -d price_db -t -c "SELECT COUNT(*) FROM products WHERE created_at >= NOW() - INTERVAL '24 hours';" 2>/dev/null | tr -d ' ' || echo "N/A")
    echo "🕒 Recent PostgreSQL (24h): $recent_pg"
}

check_dependencies() {
    echo "🔍 Checking ETL dependencies..."
    
    # Check if MongoDB is running
    if docker ps --format "table {{.Names}}" | grep -q "price_comparison_mongodb"; then
        echo "✅ MongoDB: Running"
    else
        echo "❌ MongoDB: Not running (required for ETL)"
        echo "   Start with: ./scripts/manage-databases.sh start"
    fi
    
    # Check if PostgreSQL is running
    if docker ps --format "table {{.Names}}" | grep -q "price_comparison_postgres"; then
        echo "✅ PostgreSQL: Running"
    else
        echo "❌ PostgreSQL: Not running (required for ETL)"
        echo "   Start with: ./scripts/manage-databases.sh start"
    fi
}

# Main script logic
case "$1" in
    start)
        check_dependencies
        start_etl
        ;;
    stop)
        stop_etl
        ;;
    restart)
        restart_etl
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    build)
        build_etl
        ;;
    run-once)
        check_dependencies
        run_once
        ;;
    *)
        show_usage
        exit 1
        ;;
esac
