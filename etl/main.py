import os
import sys
import time
import logging
from datetime import datetime, timedelta
import schedule
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers.common.database import MongoDBClient
from scrapers.common.utils import clean_price, normalize_product_name

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ETLService:
    def __init__(self):
        self.mongo_client = MongoDBClient()
        
        # PostgreSQL connection parameters
        self.pg_config = {
            'host': os.getenv('POSTGRES_HOST', 'localhost'),
            'port': int(os.getenv('POSTGRES_PORT', 5432)),
            'database': os.getenv('POSTGRES_DB', 'price_db'),
            'user': os.getenv('POSTGRES_USER', 'postgres'),
            'password': os.getenv('POSTGRES_PASSWORD', 'postgres')
        }
        
        self.pg_conn = None
    
    def connect_postgres(self):
        """Establish connection to PostgreSQL"""
        try:
            self.pg_conn = psycopg2.connect(**self.pg_config)
            self.pg_conn.autocommit = True
            logger.info("Successfully connected to PostgreSQL")
            
            # Create table if it doesn't exist
            self.create_products_table()
            
        except Exception as e:
            logger.error(f"Failed to connect to PostgreSQL: {str(e)}")
            raise
    
    def create_products_table(self):
        """Create the products table if it doesn't exist"""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS products (
            id SERIAL PRIMARY KEY,
            product_name TEXT NOT NULL,
            product_name_normalized TEXT,
            brand TEXT,
            price NUMERIC(10,2),
            price_text TEXT,
            delivery_time TEXT,
            url TEXT,
            platform TEXT NOT NULL,
            mongo_id TEXT UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_products_platform ON products(platform);
        CREATE INDEX IF NOT EXISTS idx_products_name_normalized ON products(product_name_normalized);
        CREATE INDEX IF NOT EXISTS idx_products_created_at ON products(created_at);
        CREATE INDEX IF NOT EXISTS idx_products_mongo_id ON products(mongo_id);
        """
        
        try:
            with self.pg_conn.cursor() as cursor:
                cursor.execute(create_table_sql)
            logger.info("Products table created/verified successfully")
            
        except Exception as e:
            logger.error(f"Failed to create products table: {str(e)}")
            raise
    
    def extract_from_mongodb(self, hours_back: int = 25) -> list:
        """
        Extract recent products from MongoDB
        
        Args:
            hours_back: Number of hours to look back for new data
            
        Returns:
            List of product documents
        """
        logger.info(f"Extracting products from MongoDB (last {hours_back} hours)")
        
        try:
            self.mongo_client.connect()
            products = self.mongo_client.get_recent_products(hours=hours_back)
            
            logger.info(f"Extracted {len(products)} products from MongoDB")
            return products
            
        except Exception as e:
            logger.error(f"Failed to extract from MongoDB: {str(e)}")
            return []
        finally:
            self.mongo_client.close()
    
    def transform_product(self, mongo_product: dict) -> dict:
        """
        Transform a MongoDB product document for PostgreSQL
        
        Args:
            mongo_product: Raw product document from MongoDB
            
        Returns:
            Transformed product dictionary
        """
        try:
            # Extract and clean data
            product_name = mongo_product.get('product_name', '').strip()
            price_text = mongo_product.get('price', '').strip()
            price_numeric = clean_price(price_text)
            
            # Normalize product name for better searching
            product_name_normalized = normalize_product_name(product_name)
            
            transformed = {
                'product_name': product_name,
                'product_name_normalized': product_name_normalized,
                'brand': mongo_product.get('brand', '').strip(),
                'price': price_numeric,
                'price_text': price_text,
                'delivery_time': mongo_product.get('delivery_time', '').strip(),
                'url': mongo_product.get('url', '').strip(),
                'platform': mongo_product.get('platform', '').lower().strip(),
                'mongo_id': str(mongo_product.get('_id', '')),
                'created_at': mongo_product.get('timestamp') or mongo_product.get('created_at')
            }
            
            return transformed
            
        except Exception as e:
            logger.warning(f"Failed to transform product: {str(e)}")
            return None
    
    def load_to_postgres(self, products: list) -> int:
        """
        Load transformed products into PostgreSQL
        
        Args:
            products: List of transformed product dictionaries
            
        Returns:
            Number of products successfully loaded
        """
        if not products:
            logger.info("No products to load")
            return 0
        
        insert_sql = """
        INSERT INTO products (
            product_name, product_name_normalized, brand, price, price_text,
            delivery_time, url, platform, mongo_id, created_at
        ) VALUES (
            %(product_name)s, %(product_name_normalized)s, %(brand)s, %(price)s, %(price_text)s,
            %(delivery_time)s, %(url)s, %(platform)s, %(mongo_id)s, %(created_at)s
        ) ON CONFLICT (mongo_id) DO UPDATE SET
            product_name = EXCLUDED.product_name,
            product_name_normalized = EXCLUDED.product_name_normalized,
            brand = EXCLUDED.brand,
            price = EXCLUDED.price,
            price_text = EXCLUDED.price_text,
            delivery_time = EXCLUDED.delivery_time,
            url = EXCLUDED.url,
            platform = EXCLUDED.platform,
            updated_at = CURRENT_TIMESTAMP;
        """
        
        loaded_count = 0
        
        try:
            with self.pg_conn.cursor() as cursor:
                for product in products:
                    try:
                        cursor.execute(insert_sql, product)
                        loaded_count += 1
                        
                    except Exception as e:
                        logger.warning(f"Failed to insert product {product.get('mongo_id')}: {str(e)}")
                        continue
            
            logger.info(f"Successfully loaded {loaded_count} products to PostgreSQL")
            return loaded_count
            
        except Exception as e:
            logger.error(f"Failed to load products to PostgreSQL: {str(e)}")
            return 0
    
    def cleanup_old_data(self, days_to_keep: int = 7):
        """
        Clean up old data from PostgreSQL
        
        Args:
            days_to_keep: Number of days of data to keep
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            delete_sql = "DELETE FROM products WHERE created_at < %s"
            
            with self.pg_conn.cursor() as cursor:
                cursor.execute(delete_sql, (cutoff_date,))
                deleted_count = cursor.rowcount
                
            logger.info(f"Cleaned up {deleted_count} old records (older than {days_to_keep} days)")
            
        except Exception as e:
            logger.error(f"Failed to cleanup old data: {str(e)}")
    
    def run_etl_job(self):
        """Run the complete ETL job"""
        logger.info(f"Starting ETL job at {datetime.now()}")
        
        try:
            # Connect to PostgreSQL
            if not self.pg_conn:
                self.connect_postgres()
            
            # Extract from MongoDB
            mongo_products = self.extract_from_mongodb()
            
            if not mongo_products:
                logger.info("No new products found in MongoDB")
                return
            
            # Transform products
            transformed_products = []
            for product in mongo_products:
                transformed = self.transform_product(product)
                if transformed:
                    transformed_products.append(transformed)
            
            logger.info(f"Transformed {len(transformed_products)} products")
            
            # Load to PostgreSQL
            loaded_count = self.load_to_postgres(transformed_products)
            
            # Cleanup old data (optional)
            self.cleanup_old_data(days_to_keep=7)
            
            logger.info(f"ETL job completed successfully. Processed {loaded_count} products.")
            
        except Exception as e:
            logger.error(f"ETL job failed: {str(e)}")
        
        logger.info(f"ETL job finished at {datetime.now()}")
    
    def close_connections(self):
        """Close all database connections"""
        if self.pg_conn:
            self.pg_conn.close()
            logger.info("PostgreSQL connection closed")

def main():
    """Main function to run the ETL service"""
    etl_service = ETLService()
    
    # Get ETL interval from environment (default to 24 hours)
    interval_hours = int(os.getenv('SCRAPE_INTERVAL_HOURS', 24))
    
    logger.info(f"ETL service starting with {interval_hours}h interval")
    
    try:
        # Run immediately on startup
        etl_service.run_etl_job()
        
        # Schedule regular runs
        schedule.every(interval_hours).hours.do(etl_service.run_etl_job)
        
        # Keep the script running
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
            
    except KeyboardInterrupt:
        logger.info("ETL service stopped by user")
    except Exception as e:
        logger.error(f"ETL service error: {str(e)}")
    finally:
        etl_service.close_connections()

if __name__ == "__main__":
    main()
