# 🚀 Price Comparison API - Core Services

This document describes the streamlined core services setup using `docker-compose.core.yml`.

## 📋 Services Included

### Database Services
- **MongoDB** (Port 27017) - Raw scraped data storage
- **PostgreSQL** (Port 5432) - Processed data for API queries  
- **Redis** (Port 6379) - API response caching

### Scraper Services
- **Blinkit Scraper** - Uses Oxylabs + custom HTML parser
- **Zepto Scraper** - E-commerce scraping
- **Instamart Scraper** - Swiggy Instamart products
- **Bigbasket Scraper** - Grocery products

### Processing Services
- **ETL Service** - MongoDB → PostgreSQL data transformation
- **API Service** (Port 8080) - REST API with Redis caching

## 🚀 Quick Start

### 1. Start All Core Services
```bash
./scripts/start-core-services.sh
```

### 2. Monitor Services
```bash
./scripts/monitor-core-services.sh
```

### 3. View Logs
```bash
# All services
docker-compose -f docker-compose.core.yml logs -f

# Specific service
docker-compose -f docker-compose.core.yml logs -f scraper-blinkit
```

## 🔧 Manual Commands

### Start Services
```bash
docker-compose -f docker-compose.core.yml up --build -d
```

### Stop Services
```bash
docker-compose -f docker-compose.core.yml down
```

### Restart Specific Service
```bash
docker-compose -f docker-compose.core.yml restart scraper-blinkit
```

### Scale Services
```bash
# Run multiple instances of a scraper
docker-compose -f docker-compose.core.yml up --scale scraper-blinkit=2 -d
```

## 📊 Service Health Checks

The core setup includes health checks for:
- ✅ PostgreSQL - `pg_isready` check
- ✅ Redis - `ping` check  
- ✅ API - HTTP health endpoint check

## 🔍 Monitoring & Debugging

### Check Service Status
```bash
docker-compose -f docker-compose.core.yml ps
```

### View Resource Usage
```bash
docker stats
```

### Access Database Directly
```bash
# MongoDB
docker exec -it price_comparison_mongodb mongosh

# PostgreSQL  
docker exec -it price_comparison_postgres psql -U admin -d price_db

# Redis
docker exec -it price_comparison_redis redis-cli
```

### Test API Endpoints
```bash
# Health check
curl http://localhost:8080/health

# Search products
curl "http://localhost:8080/api/v1/compare?product=coca+cola"

# Get statistics
curl http://localhost:8080/api/v1/stats
```

## 🔧 Configuration

### Environment Variables
The services use these key environment variables:

```env
# Oxylabs (for scrapers)
OXYLABS_USERNAME=your_username
OXYLABS_PASSWORD=your_password

# Database connections
MONGO_URI=mongodb://mongodb:27017
POSTGRES_HOST=postgres
REDIS_HOST=redis

# Scraping frequency
SCRAPE_INTERVAL_HOURS=24
```

### Default Credentials
- **PostgreSQL**: admin/admin
- **Database Name**: price_db
- **MongoDB Database**: price_comparison

## 📁 Volume Mounts

- `mongodb_data` - MongoDB data persistence
- `postgres_data` - PostgreSQL data persistence  
- `redis_data` - Redis data persistence
- `./logs` - Application logs (mounted to containers)

## 🌐 Network Configuration

All services run on the `price_comparison_network` with subnet `172.20.0.0/16`.

## 🔄 Data Flow

1. **Scrapers** → Fetch data via Oxylabs → Store in MongoDB
2. **ETL Service** → Transform MongoDB data → Load into PostgreSQL  
3. **API Service** → Query PostgreSQL → Cache in Redis → Return JSON

## 🛠️ Customization

### Add New Scraper
1. Create scraper directory in `scrapers/`
2. Add service to `docker-compose.core.yml`
3. Rebuild: `docker-compose -f docker-compose.core.yml up --build`

### Modify Scraping Frequency
Change `SCRAPE_INTERVAL_HOURS` environment variable and restart services.

### Scale for Production
```bash
# Multiple API instances behind load balancer
docker-compose -f docker-compose.core.yml up --scale api=3 -d
```

## 🚨 Troubleshooting

### Common Issues

1. **Services won't start**
   ```bash
   # Check Docker daemon
   docker info
   
   # Check port conflicts
   netstat -tulpn | grep -E ':(8080|5432|27017|6379)'
   ```

2. **Database connection errors**
   ```bash
   # Wait for health checks to pass
   docker-compose -f docker-compose.core.yml ps
   
   # Check logs
   docker-compose -f docker-compose.core.yml logs postgres
   ```

3. **API returns no data**
   ```bash
   # Check if scrapers are running
   docker-compose -f docker-compose.core.yml logs scraper-blinkit
   
   # Check if ETL processed data
   docker exec -it price_comparison_postgres psql -U admin -d price_db -c "SELECT COUNT(*) FROM products;"
   ```

4. **Oxylabs authentication errors**
   ```bash
   # Set up credentials
   ./scripts/setup-oxylabs.sh
   
   # Test Blinkit scraper
   python3 scripts/test-blinkit-scraper.py
   ```

## 📈 Performance Tips

- **Memory**: Allocate at least 4GB RAM for all services
- **CPU**: Multi-core recommended for concurrent scraping
- **Storage**: SSD recommended for database performance
- **Network**: Stable internet connection for Oxylabs API calls

## 🔐 Security Notes

- Change default database passwords in production
- Use environment files for sensitive credentials
- Consider using Docker secrets for production deployments
- Restrict network access to database ports

---

**Happy scraping! 🛒**
