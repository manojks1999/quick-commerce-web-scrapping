package db

import (
	"database/sql"
	"fmt"
	"log"
	"os"
	"strconv"
	"strings"
	"time"

	_ "github.com/lib/pq"
)

type Product struct {
	ID                    int       `json:"id" db:"id"`
	ProductName           string    `json:"product_name" db:"product_name"`
	ProductNameNormalized string    `json:"product_name_normalized" db:"product_name_normalized"`
	Brand                 string    `json:"brand" db:"brand"`
	Price                 *float64  `json:"price" db:"price"`
	PriceText             string    `json:"price_text" db:"price_text"`
	DeliveryTime          string    `json:"delivery_time" db:"delivery_time"`
	URL                   string    `json:"url" db:"url"`
	Platform              string    `json:"platform" db:"platform"`
	MongoID               string    `json:"mongo_id" db:"mongo_id"`
	CreatedAt             time.Time `json:"created_at" db:"created_at"`
	UpdatedAt             time.Time `json:"updated_at" db:"updated_at"`
}

type ComparisonResult struct {
	Platform     string `json:"platform"`
	Price        string `json:"price"`
	DeliveryTime string `json:"delivery_time"`
	URL          string `json:"url"`
	ProductName  string `json:"product_name"`
	Brand        string `json:"brand"`
}

type PostgresDB struct {
	conn *sql.DB
}

func NewPostgresDB() (*PostgresDB, error) {
	host := os.Getenv("POSTGRES_HOST")
	if host == "" {
		host = "localhost"
	}

	portStr := os.Getenv("POSTGRES_PORT")
	if portStr == "" {
		portStr = "5432"
	}
	port, err := strconv.Atoi(portStr)
	if err != nil {
		return nil, fmt.Errorf("invalid POSTGRES_PORT: %v", err)
	}

	user := os.Getenv("POSTGRES_USER")
	if user == "" {
		user = "postgres"
		// user = "admin"
	}

	password := os.Getenv("POSTGRES_PASSWORD")
	if password == "" {
		// password = "admin"
		password = "postgres"
	}

	dbname := os.Getenv("POSTGRES_DB")
	if dbname == "" {
		dbname = "price_db"
	}

	psqlInfo := fmt.Sprintf("host=%s port=%d user=%s password=%s dbname=%s sslmode=disable",
		host, port, user, password, dbname)

	db, err := sql.Open("postgres", psqlInfo)
	if err != nil {
		return nil, fmt.Errorf("failed to open database: %v", err)
	}

	// Test the connection
	if err := db.Ping(); err != nil {
		return nil, fmt.Errorf("failed to ping database: %v", err)
	}

	log.Println("Successfully connected to PostgreSQL")

	return &PostgresDB{conn: db}, nil
}

func (db *PostgresDB) Close() error {
	if db.conn != nil {
		return db.conn.Close()
	}
	return nil
}

func (db *PostgresDB) SearchProducts(query string) ([]ComparisonResult, error) {
	// Normalize the search query for fuzzy matching
	normalizedQuery := strings.ToLower(strings.TrimSpace(query))

	// Create multiple search patterns for fuzzy matching
	searchPatterns := []string{
		"%" + normalizedQuery + "%",                               // exact phrase
		"%" + strings.ReplaceAll(normalizedQuery, " ", "%") + "%", // words with wildcards between
		"%" + strings.ReplaceAll(normalizedQuery, "-", "%") + "%", // handle hyphens
		"%" + strings.ReplaceAll(normalizedQuery, " ", "") + "%",  // no spaces
		"%" + strings.ReplaceAll(normalizedQuery, "-", "") + "%",  // no hyphens
	}

	// Build dynamic WHERE clause for fuzzy matching
	whereConditions := []string{}
	args := []interface{}{}
	argIndex := 1

	for _, pattern := range searchPatterns {
		whereConditions = append(whereConditions, fmt.Sprintf(`
			(LOWER(product_name) LIKE $%d 
			 OR LOWER(product_name_normalized) LIKE $%d 
			 OR LOWER(brand) LIKE $%d)`, argIndex, argIndex, argIndex))
		args = append(args, pattern)
		argIndex++
	}

	// Also search individual words
	words := strings.Fields(normalizedQuery)
	for _, word := range words {
		if len(word) > 2 { // Only search words longer than 2 characters
			wordPattern := "%" + word + "%"
			whereConditions = append(whereConditions, fmt.Sprintf(`
				(LOWER(product_name) LIKE $%d 
				 OR LOWER(product_name_normalized) LIKE $%d 
				 OR LOWER(brand) LIKE $%d)`, argIndex, argIndex, argIndex))
			args = append(args, wordPattern)
			argIndex++
		}
	}

	// SQL query to get the most recent product from each platform that matches the search
	sqlQuery := fmt.Sprintf(`
		SELECT DISTINCT ON (platform)
			platform,
			price_text,
			delivery_time,
			url,
			product_name,
			brand,
			created_at
		FROM products 
		WHERE %s
		ORDER BY platform, created_at DESC
	`, strings.Join(whereConditions, " OR "))

	rows, err := db.conn.Query(sqlQuery, args...)
	if err != nil {
		return nil, fmt.Errorf("failed to execute search query: %v", err)
	}
	defer rows.Close()

	var results []ComparisonResult
	for rows.Next() {
		var result ComparisonResult
		var createdAt time.Time

		err := rows.Scan(
			&result.Platform,
			&result.Price,
			&result.DeliveryTime,
			&result.URL,
			&result.ProductName,
			&result.Brand,
			&createdAt,
		)
		if err != nil {
			log.Printf("Error scanning row: %v", err)
			continue
		}

		// Capitalize platform name for display
		result.Platform = strings.Title(result.Platform)

		results = append(results, result)
	}

	if err = rows.Err(); err != nil {
		return nil, fmt.Errorf("error iterating over rows: %v", err)
	}

	return results, nil
}

func (db *PostgresDB) GetProductsByPlatform(platform string, limit int) ([]Product, error) {
	if limit <= 0 {
		limit = 50
	}

	sqlQuery := `
		SELECT id, product_name, product_name_normalized, brand, price, price_text,
		       delivery_time, url, platform, mongo_id, created_at, updated_at
		FROM products 
		WHERE platform = $1 
		ORDER BY created_at DESC 
		LIMIT $2
	`

	rows, err := db.conn.Query(sqlQuery, strings.ToLower(platform), limit)
	if err != nil {
		return nil, fmt.Errorf("failed to execute query: %v", err)
	}
	defer rows.Close()

	var products []Product
	for rows.Next() {
		var product Product
		err := rows.Scan(
			&product.ID,
			&product.ProductName,
			&product.ProductNameNormalized,
			&product.Brand,
			&product.Price,
			&product.PriceText,
			&product.DeliveryTime,
			&product.URL,
			&product.Platform,
			&product.MongoID,
			&product.CreatedAt,
			&product.UpdatedAt,
		)
		if err != nil {
			log.Printf("Error scanning product row: %v", err)
			continue
		}

		products = append(products, product)
	}

	if err = rows.Err(); err != nil {
		return nil, fmt.Errorf("error iterating over product rows: %v", err)
	}

	return products, nil
}

func (db *PostgresDB) GetStats() (map[string]interface{}, error) {
	stats := make(map[string]interface{})

	// Get total products count
	var totalProducts int
	err := db.conn.QueryRow("SELECT COUNT(*) FROM products").Scan(&totalProducts)
	if err != nil {
		return nil, fmt.Errorf("failed to get total products count: %v", err)
	}
	stats["total_products"] = totalProducts

	// Get products count by platform
	platformQuery := `
		SELECT platform, COUNT(*) as count 
		FROM products 
		GROUP BY platform 
		ORDER BY count DESC
	`
	rows, err := db.conn.Query(platformQuery)
	if err != nil {
		return nil, fmt.Errorf("failed to get platform stats: %v", err)
	}
	defer rows.Close()

	platformStats := make(map[string]int)
	for rows.Next() {
		var platform string
		var count int
		if err := rows.Scan(&platform, &count); err != nil {
			continue
		}
		platformStats[platform] = count
	}
	stats["by_platform"] = platformStats

	// Get latest update time
	var latestUpdate time.Time
	err = db.conn.QueryRow("SELECT MAX(created_at) FROM products").Scan(&latestUpdate)
	if err != nil {
		log.Printf("Failed to get latest update time: %v", err)
	} else {
		stats["latest_update"] = latestUpdate
	}

	return stats, nil
}
