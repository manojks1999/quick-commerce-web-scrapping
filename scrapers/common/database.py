import os
from pymongo import MongoClient
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class MongoDBClient:
    def __init__(self):
        self.mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
        self.db_name = os.getenv('MONGO_DB_NAME', 'price_comparison')
        self.client = None
        self.db = None
        self.collection = None
        
    def connect(self):
        """Establish connection to MongoDB"""
        try:
            self.client = MongoClient(self.mongo_uri)
            self.db = self.client[self.db_name]
            self.collection = self.db['products']
            
            # Test connection
            self.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB")
            
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {str(e)}")
            raise
    
    def insert_products(self, products: List[Dict[str, Any]]) -> bool:
        """
        Insert multiple products into MongoDB
        
        Args:
            products: List of product documents
            
        Returns:
            True if successful, False otherwise
        """
        if not products:
            logger.warning("No products to insert")
            return False
            
        try:
            if self.collection is None:
                self.connect()
                
            result = self.collection.insert_many(products)
            logger.info(f"Inserted {len(result.inserted_ids)} products")
            return True
            
        except Exception as e:
            logger.error(f"Failed to insert products: {str(e)}")
            return False
    
    def insert_product(self, product: Dict[str, Any]) -> bool:
        """
        Insert a single product into MongoDB
        
        Args:
            product: Product document
            
        Returns:
            True if successful, False otherwise
        """
        return self.insert_products([product])
    
    def get_recent_products(self, platform: Optional[str] = None, 
                          hours: int = 24) -> List[Dict[str, Any]]:
        """
        Get products from the last N hours
        
        Args:
            platform: Filter by platform (optional)
            hours: Number of hours to look back
            
        Returns:
            List of product documents
        """
        try:
            if self.collection is None:
                self.connect()
                
            from datetime import datetime, timedelta
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            
            query = {"timestamp": {"$gte": cutoff_time}}
            if platform:
                query["platform"] = platform.lower()
                
            products = list(self.collection.find(query))
            logger.info(f"Retrieved {len(products)} recent products")
            return products
            
        except Exception as e:
            logger.error(f"Failed to retrieve products: {str(e)}")
            return []
    
    def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")
