import asyncio
import asyncpg
import os
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class AsyncPostgresDB:
    def __init__(self):
        self.host = os.getenv('POSTGRES_HOST', 'localhost')
        self.port = int(os.getenv('POSTGRES_PORT', 5432))
        self.user = os.getenv('POSTGRES_USER', 'admin')
        self.password = os.getenv('POSTGRES_PASSWORD', 'admin')
        self.database = os.getenv('POSTGRES_DB', 'price_db')
        self.pool = None

    async def connect(self):
        """Create connection pool"""
        try:
            self.pool = await asyncpg.create_pool(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                min_size=1,
                max_size=10
            )
            logger.info("Successfully connected to PostgreSQL with asyncpg")
            
            # Create table if it doesn't exist
            await self.create_products_table()
            
        except Exception as e:
            logger.error(f"Failed to connect to PostgreSQL: {str(e)}")
            raise

    async def create_products_table(self):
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
            async with self.pool.acquire() as conn:
                await conn.execute(create_table_sql)
            logger.info("Products table created/verified successfully")
            
        except Exception as e:
            logger.error(f"Failed to create products table: {str(e)}")
            raise

    async def insert_products(self, products: List[Dict[str, Any]]) -> int:
        """Insert products using asyncpg"""
        if not products:
            return 0

        insert_sql = """
        INSERT INTO products (
            product_name, product_name_normalized, brand, price, price_text,
            delivery_time, url, platform, mongo_id, created_at
        ) VALUES (
            $1, $2, $3, $4, $5, $6, $7, $8, $9, $10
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
            async with self.pool.acquire() as conn:
                for product in products:
                    try:
                        await conn.execute(
                            insert_sql,
                            product['product_name'],
                            product['product_name_normalized'],
                            product['brand'],
                            product['price'],
                            product['price_text'],
                            product['delivery_time'],
                            product['url'],
                            product['platform'],
                            product['mongo_id'],
                            product['created_at']
                        )
                        loaded_count += 1
                        
                    except Exception as e:
                        logger.warning(f"Failed to insert product {product.get('mongo_id')}: {str(e)}")
                        continue
            
            logger.info(f"Successfully loaded {loaded_count} products to PostgreSQL")
            return loaded_count
            
        except Exception as e:
            logger.error(f"Failed to load products to PostgreSQL: {str(e)}")
            return 0

    async def close(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("PostgreSQL connection pool closed")
