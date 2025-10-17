# 🎭 Modular Services Architecture

This document describes the modular Docker Compose setup where each service category has its own compose file and management script.

## 📁 Service Categories

### 1. 🗄️ Database Services (`docker-compose.databases.yml`)
- **MongoDB** - Raw scraped data storage
- **PostgreSQL** - Processed data for API queries
- **Redis** - API response caching

### 2. 🕷️ Scraper Services (`docker-compose.scrapers.yml`)
- **Blinkit Scraper** - Optimized with custom HTML parser + Oxylabs
- **Zepto Scraper** - 10-minute delivery platform
- **Instamart Scraper** - Swiggy grocery products
- **Bigbasket Scraper** - Online grocery store

### 3. ⚙️ ETL Service (`docker-compose.etl.yml`)
- **ETL Service** - MongoDB → PostgreSQL data transformation

### 4. 🌐 API Service (`docker-compose.api.yml`)
- **API Service** - REST API with Redis caching

## 🚀 Quick Start

### Option 1: Full Stack (Recommended)
```bash
# Start everything in correct order
./scripts/orchestrate.sh full-start

# Monitor all services
./scripts/orchestrate.sh monitor

# Stop everything
./scripts/orchestrate.sh full-stop
```

### Option 2: Individual Services
```bash
# Start databases first (required by other services)
./scripts/manage-databases.sh start

# Start scrapers
./scripts/manage-scrapers.sh start

# Start ETL
./scripts/manage-etl.sh start

# Start API
./scripts/manage-api.sh start
```

## 🔧 Individual Service Management

### Database Services
```bash
./scripts/manage-databases.sh [start|stop|restart|status|logs|health]

# Examples:
./scripts/manage-databases.sh start     # Start all databases
./scripts/manage-databases.sh health    # Check connectivity
./scripts/manage-databases.sh logs      # View logs
```

### Scraper Services
```bash
./scripts/manage-scrapers.sh [start|stop|restart|status|logs|build] [service-name]

# Examples:
./scripts/manage-scrapers.sh start                    # Start all scrapers
./scripts/manage-scrapers.sh start scraper-blinkit    # Start only Blinkit
./scripts/manage-scrapers.sh logs scraper-blinkit     # View Blinkit logs
./scripts/manage-scrapers.sh build                    # Rebuild all scrapers
```

### ETL Service
```bash
./scripts/manage-etl.sh [start|stop|restart|status|logs|build|run-once]

# Examples:
./scripts/manage-etl.sh start      # Start ETL service
./scripts/manage-etl.sh run-once   # Run ETL job once
./scripts/manage-etl.sh status     # Show data statistics
```

### API Service
```bash
./scripts/manage-api.sh [start|stop|restart|status|logs|build|test|clear-cache]

# Examples:
./scripts/manage-api.sh start        # Start API service
./scripts/manage-api.sh test         # Test all endpoints
./scripts/manage-api.sh clear-cache  # Clear Redis cache
```

## 🎭 Orchestration Commands

The master orchestration script provides high-level management:

```bash
./scripts/orchestrate.sh [command]
```

### Quick Start Commands
- `full-start` - Start all services in correct order
- `full-stop` - Stop all services
- `full-restart` - Restart all services
- `full-status` - Show status of all services

### Individual Service Commands
- `databases [action]` - Manage database services
- `scrapers [action] [service]` - Manage scraper services
- `etl [action]` - Manage ETL service
- `api [action]` - Manage API service

### Monitoring Commands
- `monitor` - Real-time monitoring of all services
- `logs-all` - Show logs from all services
- `health-check` - Comprehensive health check

### Utility Commands
- `setup` - Initial setup (databases + network)
- `cleanup` - Stop all services and cleanup
- `rebuild` - Rebuild all service images

## 🌐 Network Architecture

All services communicate through a shared Docker network:
- **Network Name**: `price_comparison_network`
- **Subnet**: `172.20.0.0/16`
- **Driver**: Bridge

The network is automatically created when starting database services or using the orchestration script.

## 📊 Service Dependencies

```
┌─────────────┐
│ Databases   │ ← Base layer (no dependencies)
└─────────────┘
       ↑
┌─────────────┐
│ Scrapers    │ ← Depends on MongoDB
└─────────────┘
       ↑
┌─────────────┐
│ ETL         │ ← Depends on MongoDB + PostgreSQL
└─────────────┘
       ↑
┌─────────────┐
│ API         │ ← Depends on PostgreSQL + Redis
└─────────────┘
```

## 🔍 Health Checks

Each service category includes health checks:

### Database Health Checks
- **MongoDB**: `mongosh --eval "db.runCommand('ping')"`
- **PostgreSQL**: `pg_isready -U admin -d price_db`
- **Redis**: `redis-cli ping`

### Application Health Checks
- **Scrapers**: MongoDB connectivity check
- **ETL**: PostgreSQL connectivity check
- **API**: HTTP health endpoint check

## 📈 Monitoring & Debugging

### Real-time Monitoring
```bash
# Monitor all services
./scripts/orchestrate.sh monitor

# Monitor specific service category
./scripts/manage-scrapers.sh status
```

### Log Management
```bash
# All service logs
./scripts/orchestrate.sh logs-all

# Specific service logs
./scripts/manage-api.sh logs
./scripts/manage-scrapers.sh logs scraper-blinkit
```

### Health Checks
```bash
# Comprehensive health check
./scripts/orchestrate.sh health-check

# Database connectivity
./scripts/manage-databases.sh health

# API endpoint testing
./scripts/manage-api.sh test
```

## 🔧 Configuration

### Environment Variables
Each service uses environment variables for configuration:

```env
# Oxylabs (for scrapers)
OXYLABS_USERNAME=your_username
OXYLABS_PASSWORD=your_password

# Database connections
MONGO_URI=mongodb://mongodb:27017
POSTGRES_HOST=postgres
REDIS_HOST=redis

# Application settings
SCRAPE_INTERVAL_HOURS=24
CACHE_TTL=1800
API_PORT=8080
```

### Service Ports
- **MongoDB**: 27017
- **PostgreSQL**: 5432
- **Redis**: 6379
- **API**: 8080

## 🚀 Scaling & Production

### Horizontal Scaling
```bash
# Scale API service
docker-compose -f docker-compose.api.yml up --scale api=3 -d

# Scale specific scraper
docker-compose -f docker-compose.scrapers.yml up --scale scraper-blinkit=2 -d
```

### Load Balancing
For production, add a load balancer (nginx/traefik) in front of scaled API services.

### Resource Management
```bash
# View resource usage
docker stats

# Limit resources in compose files
services:
  api:
    deploy:
      resources:
        limits:
          memory: 512M
          cpus: '0.5'
```

## 🛠️ Development Workflow

### 1. Initial Setup
```bash
./scripts/orchestrate.sh setup
./scripts/setup-oxylabs.sh  # Configure credentials
```

### 2. Development Cycle
```bash
# Start databases for development
./scripts/manage-databases.sh start

# Develop and test individual services
./scripts/manage-scrapers.sh start scraper-blinkit
./scripts/manage-scrapers.sh logs scraper-blinkit

# Rebuild after changes
./scripts/manage-scrapers.sh build scraper-blinkit
./scripts/manage-scrapers.sh restart scraper-blinkit
```

### 3. Testing
```bash
# Test API endpoints
./scripts/manage-api.sh test

# Run ETL once for testing
./scripts/manage-etl.sh run-once

# Check data flow
./scripts/manage-etl.sh status
```

## 🔐 Security Considerations

### Production Deployment
1. **Change Default Passwords**: Update database credentials
2. **Use Docker Secrets**: For sensitive configuration
3. **Network Isolation**: Restrict external access to databases
4. **SSL/TLS**: Enable encryption for API endpoints
5. **Resource Limits**: Set memory and CPU limits

### Environment Security
```bash
# Use environment files for secrets
echo "OXYLABS_PASSWORD=secret" >> .env.production

# Restrict file permissions
chmod 600 .env.production
```

## 🧩 Adding New Services

### 1. Create New Compose File
```yaml
# docker-compose.newservice.yml
version: '3.8'
services:
  new-service:
    build: ./new-service
    networks:
      - price_comparison_network
networks:
  price_comparison_network:
    external: true
```

### 2. Create Management Script
```bash
# scripts/manage-newservice.sh
# Follow the pattern of existing management scripts
```

### 3. Update Orchestration
Add new service to `scripts/orchestrate.sh` for full-stack management.

## 📋 Troubleshooting

### Common Issues

1. **Network Not Found**
   ```bash
   # Create network manually
   docker network create --driver bridge --subnet=172.20.0.0/16 price_comparison_network
   ```

2. **Port Conflicts**
   ```bash
   # Check port usage
   netstat -tulpn | grep -E ':(8080|5432|27017|6379)'
   
   # Change ports in compose files if needed
   ```

3. **Service Dependencies**
   ```bash
   # Start services in correct order
   ./scripts/orchestrate.sh full-start
   
   # Or start databases first
   ./scripts/manage-databases.sh start
   ```

4. **Resource Issues**
   ```bash
   # Check Docker resources
   docker system df
   docker system prune  # Clean up unused resources
   ```

### Debug Commands
```bash
# Check service status
docker-compose -f docker-compose.databases.yml ps

# Inspect networks
docker network ls
docker network inspect price_comparison_network

# Check logs
docker logs price_comparison_mongodb

# Execute commands in containers
docker exec -it price_comparison_postgres psql -U admin -d price_db
```

## 🎯 Benefits of Modular Architecture

### ✅ Advantages
- **Independent Management**: Start/stop services individually
- **Easier Debugging**: Isolated logs and status per service category
- **Flexible Scaling**: Scale only what you need
- **Development Friendly**: Work on specific services without affecting others
- **Resource Optimization**: Run only required services
- **Clear Separation**: Better organization and maintenance

### 📊 Use Cases
- **Development**: Start only databases + API for frontend development
- **Testing**: Run scrapers independently to test data collection
- **Production**: Scale API and databases separately based on load
- **Debugging**: Isolate issues to specific service categories

---

**Happy orchestrating! 🎭**
