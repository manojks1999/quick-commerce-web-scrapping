package handlers

import (
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"strings"

	"price-comparison-api/cache"
	"price-comparison-api/db"

	"github.com/gin-gonic/gin"
)

type CompareHandler struct {
	db    *db.PostgresDB
	cache *cache.RedisCache
}

type CompareResponse struct {
	Query   string                `json:"query"`
	Results []db.ComparisonResult `json:"results"`
	Cached  bool                  `json:"cached,omitempty"`
}

type ErrorResponse struct {
	Error   string `json:"error"`
	Message string `json:"message,omitempty"`
}

func NewCompareHandler(database *db.PostgresDB, redisCache *cache.RedisCache) *CompareHandler {
	return &CompareHandler{
		db:    database,
		cache: redisCache,
	}
}

func (h *CompareHandler) Compare(c *gin.Context) {
	// Get the product query parameter
	query := c.Query("product")
	if query == "" {
		c.JSON(http.StatusBadRequest, ErrorResponse{
			Error:   "missing_parameter",
			Message: "Product query parameter is required",
		})
		return
	}

	// Normalize the query for caching
	normalizedQuery := strings.ToLower(strings.TrimSpace(query))
	cacheKey := cache.GenerateCacheKey("search", normalizedQuery)

	// Try to get from cache first
	cachedResult, err := h.cache.Get(cacheKey)
	if err != nil {
		log.Printf("Cache error: %v", err)
	}

	if cachedResult != nil {
		// Parse cached result
		var response CompareResponse
		jsonBytes, _ := json.Marshal(cachedResult)
		if err := json.Unmarshal(jsonBytes, &response); err == nil {
			response.Cached = true
			c.JSON(http.StatusOK, response)
			return
		}
	}

	// Cache miss - query the database
	results, err := h.db.SearchProducts(normalizedQuery)
	if err != nil {
		log.Printf("Database error: %v", err)
		c.JSON(http.StatusInternalServerError, ErrorResponse{
			Error:   "database_error",
			Message: "Failed to search products",
		})
		return
	}

	response := CompareResponse{
		Query:   query,
		Results: results,
		Cached:  false,
	}

	// Cache the result for future requests
	if err := h.cache.Set(cacheKey, response); err != nil {
		log.Printf("Failed to cache result: %v", err)
	}

	c.JSON(http.StatusOK, response)
}

func (h *CompareHandler) GetProductsByPlatform(c *gin.Context) {
	platform := c.Param("platform")
	if platform == "" {
		c.JSON(http.StatusBadRequest, ErrorResponse{
			Error:   "missing_parameter",
			Message: "Platform parameter is required",
		})
		return
	}

	// Get limit from query parameter (default 50)
	limit := 50
	if limitStr := c.Query("limit"); limitStr != "" {
		if parsedLimit, err := fmt.Sscanf(limitStr, "%d", &limit); err != nil || parsedLimit != 1 {
			limit = 50
		}
	}

	products, err := h.db.GetProductsByPlatform(platform, limit)
	if err != nil {
		log.Printf("Database error: %v", err)
		c.JSON(http.StatusInternalServerError, ErrorResponse{
			Error:   "database_error",
			Message: "Failed to get products",
		})
		return
	}

	c.JSON(http.StatusOK, gin.H{
		"platform": platform,
		"products": products,
		"count":    len(products),
	})
}

func (h *CompareHandler) GetStats(c *gin.Context) {
	stats, err := h.db.GetStats()
	if err != nil {
		log.Printf("Database error: %v", err)
		c.JSON(http.StatusInternalServerError, ErrorResponse{
			Error:   "database_error",
			Message: "Failed to get statistics",
		})
		return
	}

	c.JSON(http.StatusOK, stats)
}

func (h *CompareHandler) Health(c *gin.Context) {
	c.JSON(http.StatusOK, gin.H{
		"status":  "healthy",
		"service": "price-comparison-api",
	})
}

func (h *CompareHandler) ClearCache(c *gin.Context) {
	if err := h.cache.FlushAll(); err != nil {
		log.Printf("Failed to clear cache: %v", err)
		c.JSON(http.StatusInternalServerError, ErrorResponse{
			Error:   "cache_error",
			Message: "Failed to clear cache",
		})
		return
	}

	c.JSON(http.StatusOK, gin.H{
		"message": "Cache cleared successfully",
	})
}
