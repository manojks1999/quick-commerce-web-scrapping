# 🛒 Price Comparison API

Real-Time Product Data Aggregator using Go, Python & Oxylabs

## 📘 Overview

This project is a modular system that compares product prices across **Blinkit**, **Zepto**, **Swiggy Instamart**, and **Bigbasket**. It scrapes real-time data daily using Oxylabs proxy API, stores raw data in MongoDB, transforms it with an ETL service into PostgreSQL, and exposes a GoLang API to query the data efficiently with caching through Redis.

## 🧠 System Architecture

```
 ┌──────────────────────────┐
 │ Blinkit Scraper (Python) │
 ├──────────────────────────┤
 │ Zepto Scraper (Python)   │
 ├──────────────────────────┤
 │ Instamart Scraper        │
 ├──────────────────────────┤
 │ Bigbasket Scraper        │
 └───────────┬──────────────┘
             │  (Daily via cron/APScheduler)
             ▼
     ┌────────────────────┐
     │ MongoDB (Raw Data) │
     └────────┬───────────┘
              │  (Daily ETL)
              ▼
   ┌────────────────────────┐
   │ PostgreSQL (Clean Data)│
   └────────┬───────────────┘
            ▼
 ┌──────────────────────────────┐
 │ Go API (/compare?product=)  │
 │ → Redis Cache (TTL)         │
 │ → Query Postgres (top 1 per)│
 └────────┬────────────────────┘
          ▼
   ┌────────────────────┐
   │  JSON Response     │
   └────────────────────┘
```

## ⚙️ Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| Scrapers | Python + Oxylabs API | Fetch product data daily |
| MongoDB | NoSQL DB | Raw scraped data storage |
| ETL | Python | Clean & transform data into PostgreSQL |
| PostgreSQL | SQL DB | Structured product data for API |
| Redis | In-memory cache | Cache search results with TTL |
| API | GoLang (Gin) | Serve /compare endpoint |
| Orchestration | Docker Compose | Local multi-service setup |
| Scheduler | APScheduler | Run scrapers & ETL daily |

## 🧩 Project Structure

```
price-comparison-api/
├── scrapers/
│   ├── blinkit_scraper/
│   │   ├── main.py
│   │   └── Dockerfile
│   ├── zepto_scraper/
│   │   ├── main.py
│   │   └── Dockerfile
│   ├── instamart_scraper/
│   │   ├── main.py
│   │   └── Dockerfile
│   ├── bigbasket_scraper/
│   │   ├── main.py
│   │   └── Dockerfile
│   └── common/
│       ├── oxylabs_client.py
│       ├── utils.py
│       └── database.py
│
├── etl/
│   ├── main.py
│   └── Dockerfile
│
├── api/
│   ├── main.go
│   ├── go.mod
│   ├── handlers/
│   │   └── compare.go
│   ├── db/
│   │   └── postgres.go
│   ├── cache/
│   │   └── redis.go
│   └── Dockerfile
│
├── docker-compose.yml
├── env.example
├── requirements.txt
└── README.md
```

## 🧰 Setup & Installation

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/<your-username>/price-comparison-api.git
cd price-comparison-api
```

### 2️⃣ Configure Environment Variables

Copy `env.example` → `.env` and fill in your Oxylabs credentials:

```bash
cp env.example .env
```

Edit `.env` file:

```env
# MongoDB
MONGO_URI=mongodb://mongodb:27017
MONGO_DB_NAME=price_comparison

# PostgreSQL
POSTGRES_USER=admin
POSTGRES_PASSWORD=admin
POSTGRES_DB=price_db
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# Redis
REDIS_HOST=redis
REDIS_PORT=6379
CACHE_TTL=1800  # seconds

# Oxylabs (REQUIRED - Get from https://oxylabs.io/)
OXYLABS_USERNAME=<your_oxylabs_username>
OXYLABS_PASSWORD=<your_oxylabs_password>
OXYLABS_ENDPOINT=https://realtime.oxylabs.io/v1/queries

# Scraping
SCRAPE_INTERVAL_HOURS=24

# API
API_PORT=8080
```

### 3️⃣ Install Dependencies (Optional - for local development)

```bash
pip install -r requirements.txt
```

### 4️⃣ Run with Docker Compose

```bash
docker-compose up --build
```

This will spin up:
- 🐍 4 Python scraping services (Blinkit, Zepto, Instamart, Bigbasket)
- 🗄️ MongoDB, PostgreSQL, Redis
- ⚙️ ETL Service
- 🚀 GoLang API Service

Each scraper will run once per day (configurable) and store data in MongoDB.
The ETL service runs daily to push cleaned data into PostgreSQL.

## 📤 API Usage

### Base URL
```
http://localhost:8080
```

### Endpoints

#### 1. Compare Products
```http
GET /api/v1/compare?product=<keyword>
```

**Example:**
```bash
curl "http://localhost:8080/api/v1/compare?product=coca+cola"
```

**Response:**
```json
{
  "query": "coca cola",
  "results": [
    {
      "platform": "Blinkit",
      "price": "₹45",
      "delivery_time": "15-20 mins",
      "url": "https://blinkit.com/product/...",
      "product_name": "Coca Cola 1L",
      "brand": "Coca Cola"
    },
    {
      "platform": "Zepto",
      "price": "₹47",
      "delivery_time": "10 mins",
      "url": "https://www.zepto.com/product/...",
      "product_name": "Coca Cola 1L",
      "brand": "Coca Cola"
    },
    {
      "platform": "Instamart",
      "price": "₹46",
      "delivery_time": "25-30 mins",
      "url": "https://www.swiggy.com/instamart/...",
      "product_name": "Coca Cola 1L",
      "brand": "Coca Cola"
    },
    {
      "platform": "Bigbasket",
      "price": "₹44",
      "delivery_time": "Next day",
      "url": "https://www.bigbasket.com/product/...",
      "product_name": "Coca Cola 1L",
      "brand": "Coca Cola"
    }
  ],
  "cached": false
}
```

#### 2. Get Products by Platform
```http
GET /api/v1/products/:platform?limit=<number>
```

**Example:**
```bash
curl "http://localhost:8080/api/v1/products/blinkit?limit=10"
```

#### 3. Get Statistics
```http
GET /api/v1/stats
```

**Example:**
```bash
curl "http://localhost:8080/api/v1/stats"
```

**Response:**
```json
{
  "total_products": 1250,
  "by_platform": {
    "blinkit": 320,
    "zepto": 315,
    "instamart": 310,
    "bigbasket": 305
  },
  "latest_update": "2025-10-14T08:00:00Z"
}
```

#### 4. Clear Cache
```http
POST /api/v1/cache/clear
```

#### 5. Health Check
```http
GET /health
```

## 🧮 Data Flow Summary

1. **Daily Scrapers (Python + Oxylabs)**
   - Fetch data from Blinkit/Zepto/Instamart/Bigbasket
   - Store raw data in MongoDB

2. **ETL Service (Python)**
   - Normalize, deduplicate, and clean data
   - Push to PostgreSQL

3. **GoLang API**
   - Accepts `/compare?product=keyword`
   - Checks Redis cache
   - If cache miss → Query PostgreSQL (keyword search)
   - Returns top 1 product per platform

## 🧱 Database Design

### MongoDB (Raw Data)
```json
{
  "_id": "uuid",
  "product_name": "Coca Cola 1L",
  "price": "₹45",
  "brand": "Coca Cola",
  "delivery_time": "15-20 mins",
  "url": "https://blinkit.com/product/...",
  "platform": "blinkit",
  "timestamp": "2025-10-14T08:00:00Z"
}
```

### PostgreSQL (Processed)
| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| product_name | TEXT | Product name |
| product_name_normalized | TEXT | Normalized name for search |
| brand | TEXT | Brand |
| price | NUMERIC | Price |
| price_text | TEXT | Original price text |
| delivery_time | TEXT | Delivery window |
| url | TEXT | Product URL |
| platform | TEXT | Platform name |
| mongo_id | TEXT | Reference to MongoDB document |
| created_at | TIMESTAMP | Insert timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

## 🔄 ETL Logic

1. **Extract** recent documents from MongoDB (within 24h)
2. **Transform** fields → normalize case, remove duplicates
3. **Load** cleaned data into PostgreSQL
4. Optionally truncate old records before insert

## ⚡ API Logic

1. Check if the query result exists in Redis cache
2. If cache miss → Run SQL search:
   ```sql
   SELECT DISTINCT ON (platform)
     *
   FROM products
   WHERE LOWER(product_name_normalized) LIKE LOWER('%<keyword>%')
      OR LOWER(product_name) LIKE LOWER('%<keyword>%')
      OR LOWER(brand) LIKE LOWER('%<keyword>%')
   ORDER BY platform, created_at DESC;
   ```
3. Store result in Redis with TTL
4. Return JSON response to client

## 🧩 Adding a New Platform

1. Create a new folder in `scrapers/` (e.g., `grofers_scraper/`)
2. Add `main.py` with Oxylabs-based scraping logic
3. Create `Dockerfile` for the new scraper
4. Update `docker-compose.yml` to include the new service
5. ETL service and API automatically handle the new platform

## 🚀 Development

### Running Individual Services

#### Run API only:
```bash
cd api
go run main.go
```

#### Run ETL only:
```bash
cd etl
python main.py
```

#### Run a specific scraper:
```bash
cd scrapers/blinkit_scraper
python main.py
```

### Environment Variables for Development

Create a `.env` file in the root directory with your local database connections:

```env
MONGO_URI=mongodb://localhost:27017
POSTGRES_HOST=localhost
REDIS_HOST=localhost
# ... other variables
```

## 🧪 Testing

### Test API Endpoints

```bash
# Test health
curl http://localhost:8080/health

# Test search
curl "http://localhost:8080/api/v1/compare?product=milk"

# Test stats
curl http://localhost:8080/api/v1/stats

# Clear cache
curl -X POST http://localhost:8080/api/v1/cache/clear
```

### Test Database Connections

```bash
# Test MongoDB
docker exec -it price_comparison_mongodb mongosh

# Test PostgreSQL
docker exec -it price_comparison_postgres psql -U admin -d price_db

# Test Redis
docker exec -it price_comparison_redis redis-cli
```

## 🔧 Configuration

### Scraping Interval
Change `SCRAPE_INTERVAL_HOURS` in your `.env` file to adjust how often scrapers run.

### Cache TTL
Modify `CACHE_TTL` (in seconds) to change how long search results are cached.

### Search Queries
Edit the `search_queries` list in each scraper's `main.py` to add/remove products to scrape.

## 📊 Monitoring

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f scraper-blinkit
docker-compose logs -f etl-service
```

### Database Status
```bash
# MongoDB
docker exec -it price_comparison_mongodb mongosh --eval "db.products.countDocuments()"

# PostgreSQL
docker exec -it price_comparison_postgres psql -U admin -d price_db -c "SELECT COUNT(*) FROM products;"

# Redis
docker exec -it price_comparison_redis redis-cli info keyspace
```

## 🚀 Future Enhancements

- 🕒 Incremental scraping instead of full refresh
- 📊 Dashboard (Grafana + Prometheus)
- 🔍 Full-text search via Postgres FTS or OpenSearch
- 🧱 CI/CD with GitHub Actions
- 🔔 Price alerts and notifications
- 📱 Mobile app integration
- 🤖 Machine learning for price prediction

## 🐛 Troubleshooting

### Common Issues

1. **Oxylabs Authentication Error**
   - Verify your `OXYLABS_USERNAME` and `OXYLABS_PASSWORD` in `.env`
   - Check your Oxylabs account balance

2. **Database Connection Issues**
   - Ensure all containers are running: `docker-compose ps`
   - Check network connectivity: `docker network ls`

3. **No Products Found**
   - Check scraper logs: `docker-compose logs scraper-blinkit`
   - Verify Oxylabs is returning data
   - Check if ETL service is running

4. **API Returns Empty Results**
   - Verify PostgreSQL has data: `SELECT COUNT(*) FROM products;`
   - Check if search query matches product names
   - Clear Redis cache: `POST /api/v1/cache/clear`

### Performance Optimization

1. **Increase Cache TTL** for less frequent database queries
2. **Add Database Indexes** for faster searches
3. **Implement Connection Pooling** for high-traffic scenarios
4. **Use Read Replicas** for PostgreSQL in production

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📞 Support

For issues and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the logs for error details

---

**Happy Price Comparing! 🛒💰**
