#!/usr/bin/env python3
"""
Zepto Scraper Script
Scrapes product data from Zepto using Oxylabs API and custom HTML parser
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers.common.oxylabs_client import OxylabsClient
from scrapers.common.html_parser import extract_product_data
from scrapers.common.utils import create_product_document, extract_brand_from_name, validate_product_data
from scrapers.common.database import MongoDBClient

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ZeptoScraper:
    def __init__(self):
        self.oxylabs_client = OxylabsClient()
        self.mongo_client = MongoDBClient()
        self.platform = "zepto"
        
        # Zepto-specific search queries
        self.search_queries = [
            "coca cola", "pepsi", "sprite", "milk", "bread", "eggs",
            "rice", "dal", "oil", "sugar", "tea", "coffee",
            "biscuits", "chips", "maggi", "atta", "onion", "potato",
            "soft drinks", "beverages", "dairy", "snacks"
        ]
    
    def parse_zepto_products(self, html_content: str) -> list:
        """
        Parse product information from Zepto HTML using the custom parser
        
        Args:
            html_content: Raw HTML content from Oxylabs
            
        Returns:
            List of product dictionaries
        """
        products = []
        
        try:
            # Use the custom HTML parser
            parsed_products = extract_product_data(html_content)
            
            logger.info(f"HTML parser found {len(parsed_products)} products")
            
            for parsed_product in parsed_products:
                try:
                    # Map the parsed product to our standard format
                    product_name = parsed_product.get('name', '')
                    price_raw = parsed_product.get('price_raw', '')
                    brand = parsed_product.get('brand') or extract_brand_from_name(product_name)
                    product_url = parsed_product.get('url', '')
                    
                    # Ensure URL is absolute for Zepto
                    if product_url and product_url.startswith('/'):
                        product_url = f"https://www.zepto.com{product_url}"
                    
                    # Default delivery time for Zepto (known for 10-minute delivery)
                    delivery_time = parsed_product.get('delivery_time', '10 mins')
                    
                    if product_name and price_raw:
                        product = create_product_document(
                            product_name=product_name,
                            price=price_raw,
                            brand=brand,
                            delivery_time=delivery_time,
                            url=product_url,
                            platform=self.platform
                        )
                        
                        # Add additional parsed data
                        if parsed_product.get('quantity'):
                            product['quantity'] = parsed_product['quantity']
                        if parsed_product.get('volume'):
                            product['volume'] = parsed_product['volume']
                        if parsed_product.get('discount'):
                            product['discount'] = parsed_product['discount']
                        if parsed_product.get('image_url'):
                            product['image_url'] = parsed_product['image_url']
                        
                        if validate_product_data(product):
                            products.append(product)
                            logger.debug(f"Parsed product: {product_name} - {price_raw}")
                        
                except Exception as e:
                    logger.warning(f"Error processing parsed product: {str(e)}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error parsing HTML content: {str(e)}")
        
        return products
    
    def scrape_search_query(self, query: str) -> list:
        """
        Scrape products for a specific search query
        
        Args:
            query: Search query string
            
        Returns:
            List of product dictionaries
        """
        logger.info(f"Scraping Zepto for query: {query}")
        
        try:
            # Get search results from Oxylabs
            result = self.oxylabs_client.scrape_search_results(query, self.platform)
            
            if not result:
                logger.warning(f"No result received for query: {query}")
                return []
            
            # Check if we have content in the result
            html_content = result.get('content')
            if not html_content:
                logger.warning(f"No HTML content in result for query: {query}")
                return []
            
            # Log some info about the response
            logger.info(f"Received HTML content of length: {len(html_content)}")
            logger.info(f"Response URL: {result.get('url', 'N/A')}")
            logger.info(f"Status code: {result.get('status_code', 'N/A')}")
            
            products = self.parse_zepto_products(html_content)
            
            logger.info(f"Found {len(products)} products for query: {query}")
            return products
            
        except Exception as e:
            logger.error(f"Error scraping query '{query}': {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return []
    
    def scrape_all_queries(self) -> list:
        """
        Scrape all search queries and return combined results
        
        Returns:
            List of all products found
        """
        logger.info(f"Starting Zepto scraping job at {datetime.now()}")
        
        all_products = []
        
        for query in self.search_queries:
            try:
                products = self.scrape_search_query(query)
                all_products.extend(products)
                
                # Add delay between queries to be respectful
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error processing query '{query}': {str(e)}")
                continue
        
        logger.info(f"Zepto scraping job completed at {datetime.now()}")
        logger.info(f"Total products found: {len(all_products)}")
        
        return all_products
    
    def save_to_mongodb(self, products: list) -> bool:
        """
        Save products to MongoDB
        
        Args:
            products: List of product dictionaries
            
        Returns:
            True if successful, False otherwise
        """
        if not products:
            logger.warning("No products to save")
            return False
        
        try:
            self.mongo_client.connect()
            success = self.mongo_client.insert_products(products)
            
            if success:
                logger.info(f"Successfully saved {len(products)} products to MongoDB")
                return True
            else:
                logger.error("Failed to save products to MongoDB")
                return False
                
        except Exception as e:
            logger.error(f"Database error: {str(e)}")
            return False
        finally:
            self.mongo_client.close()
    
    def save_to_json(self, products: list, filename: str = None) -> str:
        """
        Save products to JSON file
        
        Args:
            products: List of product dictionaries
            filename: Optional filename (auto-generated if not provided)
            
        Returns:
            Filename of saved file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"zepto_products_{timestamp}.json"
        
        try:
            # Convert datetime objects to strings for JSON serialization
            json_products = []
            for product in products:
                json_product = product.copy()
                for key, value in json_product.items():
                    if isinstance(value, datetime):
                        json_product[key] = value.isoformat()
                json_products.append(json_product)
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(json_products, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved {len(products)} products to {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"Error saving to JSON: {str(e)}")
            return ""

def main():
    """Main function"""
    print("🛒 Zepto Product Scraper")
    print("=" * 40)
    
    # Check environment variables
    oxylabs_username = os.getenv('OXYLABS_USERNAME')
    oxylabs_password = os.getenv('OXYLABS_PASSWORD')
    
    if not oxylabs_username or not oxylabs_password:
        print("❌ Oxylabs credentials not found!")
        print("Please set OXYLABS_USERNAME and OXYLABS_PASSWORD environment variables")
        print("Or create a .env file with these credentials")
        return
    
    print(f"✅ Using Oxylabs credentials for user: {oxylabs_username}")
    print()
    
    # Initialize scraper
    scraper = ZeptoScraper()
    
    # Scrape products
    print("🔍 Starting product scraping...")
    products = scraper.scrape_all_queries()
    
    if not products:
        print("❌ No products found!")
        return
    
    print(f"✅ Found {len(products)} products")
    print()
    
    # Show sample products
    print("📦 Sample products:")
    for i, product in enumerate(products[:3], 1):
        print(f"{i}. {product.get('product_name', 'N/A')} - {product.get('price', 'N/A')}")
    
    if len(products) > 3:
        print(f"   ... and {len(products) - 3} more")
    print()
    
    # Save options
    save_choice = input("💾 Save products? (m=MongoDB, j=JSON, b=Both, n=No): ").lower()
    
    if save_choice in ['m', 'b']:
        print("💾 Saving to MongoDB...")
        if scraper.save_to_mongodb(products):
            print("✅ Saved to MongoDB successfully")
        else:
            print("❌ Failed to save to MongoDB")
    
    if save_choice in ['j', 'b']:
        print("💾 Saving to JSON...")
        filename = scraper.save_to_json(products)
        if filename:
            print(f"✅ Saved to {filename}")
        else:
            print("❌ Failed to save to JSON")
    
    print()
    print("🎉 Scraping completed!")

if __name__ == "__main__":
    main()
