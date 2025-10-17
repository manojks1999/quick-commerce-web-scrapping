package main

import (
	"log"
	"os"

	"price-comparison-api/cache"
	"price-comparison-api/db"
	"price-comparison-api/handlers"

	"github.com/gin-gonic/gin"
	"github.com/joho/godotenv"
)

func main() {
	// Load environment variables
	if err := godotenv.Load(); err != nil {
		log.Println("No .env file found, using system environment variables")
	}

	// Initialize database connection
	database, err := db.NewPostgresDB()
	if err != nil {
		log.Fatalf("Failed to connect to database: %v", err)
	}
	defer database.Close()

	// Initialize Redis cache
	redisCache, err := cache.NewRedisCache()
	if err != nil {
		log.Fatalf("Failed to connect to Redis: %v", err)
	}
	defer redisCache.Close()

	// Initialize handlers
	compareHandler := handlers.NewCompareHandler(database, redisCache)

	// Setup Gin router
	router := gin.Default()

	// Add CORS middleware
	router.Use(func(c *gin.Context) {
		c.Header("Access-Control-Allow-Origin", "*")
		c.Header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
		c.Header("Access-Control-Allow-Headers", "Content-Type")

		if c.Request.Method == "OPTIONS" {
			c.AbortWithStatus(204)
			return
		}

		c.Next()
	})

	// API routes
	api := router.Group("/api/v1")
	{
		api.GET("/compare", compareHandler.Compare)
		api.GET("/products/:platform", compareHandler.GetProductsByPlatform)
		api.GET("/stats", compareHandler.GetStats)
		api.POST("/cache/clear", compareHandler.ClearCache)
	}

	// Health check route
	router.GET("/health", compareHandler.Health)

	// Root route with API documentation
	router.GET("/", func(c *gin.Context) {
		c.JSON(200, gin.H{
			"service": "Price Comparison API",
			"version": "1.0.0",
			"endpoints": gin.H{
				"compare":           "GET /api/v1/compare?product=<query>",
				"products_by_platform": "GET /api/v1/products/:platform?limit=<number>",
				"stats":             "GET /api/v1/stats",
				"clear_cache":       "POST /api/v1/cache/clear",
				"health":            "GET /health",
			},
			"example": "GET /api/v1/compare?product=coca+cola",
		})
	})

	// Get port from environment or default to 8080
	port := os.Getenv("API_PORT")
	if port == "" {
		port = "8080"
	}

	log.Printf("Starting Price Comparison API on port %s", port)
	log.Fatal(router.Run(":" + port))
}
