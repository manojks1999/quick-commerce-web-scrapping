#!/usr/bin/env python3
"""
Multi-Platform Scraper
Scrapes product data from multiple platforms using Oxylabs API
"""

import os
import sys
import json
import time
import logging
import argparse
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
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

class MultiPlatformScraper:
    def __init__(self):
        self.oxylabs_client = OxylabsClient()
        self.mongo_client = MongoDBClient()
        
        # Platform configurations
        self.platforms = {
            'blinkit': {
                'name': 'Blinkit',
                'delivery_time': '10-15 mins',
                'base_url': 'https://blinkit.com'
            },
            'zepto': {
                'name': 'Zepto', 
                'delivery_time': '10 mins',
                'base_url': 'https://www.zepto.com'
            },
            'instamart': {
                'name': 'Instamart',
                'delivery_time': '25-30 mins', 
                'base_url': 'https://www.swiggy.com'
            },
            'bigbasket': {
                'name': 'Bigbasket',
                'delivery_time': 'Next day',
                'base_url': 'https://www.bigbasket.com'
            }
        }
        
        # Common search queries
        self.search_queries = [
            "coca cola", "pepsi", "sprite", "thums up", "fanta",
            "milk", "bread", "eggs", "rice", "dal", "oil", "sugar",
            "tea", "coffee", "biscuits", "chips", "maggi", "atta"
        ]
    
    def scrape_platform_query(self, platform: str, query: str) -> list:
        """
        Scrape a single platform for a single query
        
        Args:
            platform: Platform name (blinkit, zepto, etc.)
            query: Search query
            
        Returns:
            List of product dictionaries
        """
        logger.info(f"Scraping {platform} for: {query}")
        
        try:
            # Get search results from Oxylabs
            result = self.oxylabs_client.scrape_search_results(query, platform)
            
            if not result or not result.get('content'):
                logger.warning(f"No content for {platform} - {query}")
                return []
            
            # Parse HTML content
            html_content = result['content']
            parsed_products = extract_product_data(html_content)
            
            products = []
            platform_config = self.platforms.get(platform, {})
            
            for parsed_product in parsed_products:
                try:
                    product_name = parsed_product.get('name', '')
                    price_raw = parsed_product.get('price_raw', '')
                    
                    if not product_name or not price_raw:
                        continue
                    
                    # Build product URL
                    product_url = parsed_product.get('url', '')
                    if product_url and product_url.startswith('/'):
                        base_url = platform_config.get('base_url', '')
                        product_url = f"{base_url}{product_url}"
                    
                    # Create product document
                    product = create_product_document(
                        product_name=product_name,
                        price=price_raw,
                        brand=parsed_product.get('brand') or extract_brand_from_name(product_name),
                        delivery_time=parsed_product.get('delivery_time') or platform_config.get('delivery_time', 'N/A'),
                        url=product_url,
                        platform=platform
                    )
                    
                    # Add extra fields
                    for field in ['quantity', 'volume', 'discount', 'image_url']:
                        if parsed_product.get(field):
                            product[field] = parsed_product[field]
                    
                    if validate_product_data(product):
                        products.append(product)
                
                except Exception as e:
                    logger.debug(f"Error processing product: {str(e)}")
                    continue
            
            logger.info(f"Found {len(products)} products from {platform} - {query}")
            return products
            
        except Exception as e:
            logger.error(f"Error scraping {platform} - {query}: {str(e)}")
            return []
    
    def scrape_platform(self, platform: str, queries: list = None) -> list:
        """
        Scrape all queries for a single platform
        
        Args:
            platform: Platform name
            queries: List of queries (uses default if None)
            
        Returns:
            List of all products from the platform
        """
        if queries is None:
            queries = self.search_queries
        
        logger.info(f"Starting {platform} scraping with {len(queries)} queries")
        
        all_products = []
        
        for query in queries:
            try:
                products = self.scrape_platform_query(platform, query)
                all_products.extend(products)
                
                # Respectful delay between queries
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error with {platform} - {query}: {str(e)}")
                continue
        
        logger.info(f"Completed {platform}: {len(all_products)} total products")
        return all_products
    
    def scrape_all_platforms(self, platforms: list = None, queries: list = None, parallel: bool = False) -> dict:
        """
        Scrape all platforms
        
        Args:
            platforms: List of platforms to scrape (all if None)
            queries: List of queries to use (default if None)
            parallel: Whether to scrape platforms in parallel
            
        Returns:
            Dictionary with platform names as keys and product lists as values
        """
        if platforms is None:
            platforms = list(self.platforms.keys())
        
        if queries is None:
            queries = self.search_queries
        
        logger.info(f"Starting multi-platform scraping")
        logger.info(f"Platforms: {', '.join(platforms)}")
        logger.info(f"Queries: {len(queries)} queries")
        logger.info(f"Parallel: {parallel}")
        
        results = {}
        
        if parallel:
            # Parallel scraping
            with ThreadPoolExecutor(max_workers=2) as executor:
                future_to_platform = {
                    executor.submit(self.scrape_platform, platform, queries): platform 
                    for platform in platforms
                }
                
                for future in as_completed(future_to_platform):
                    platform = future_to_platform[future]
                    try:
                        products = future.result()
                        results[platform] = products
                    except Exception as e:
                        logger.error(f"Error with {platform}: {str(e)}")
                        results[platform] = []
        else:
            # Sequential scraping
            for platform in platforms:
                try:
                    products = self.scrape_platform(platform, queries)
                    results[platform] = products
                    
                    # Delay between platforms
                    time.sleep(2)
                    
                except Exception as e:
                    logger.error(f"Error with {platform}: {str(e)}")
                    results[platform] = []
        
        # Summary
        total_products = sum(len(products) for products in results.values())
        logger.info(f"Multi-platform scraping completed: {total_products} total products")
        
        for platform, products in results.items():
            logger.info(f"  {platform}: {len(products)} products")
        
        return results
    
    def save_results(self, results: dict, save_to_mongo: bool = True, save_to_json: bool = True) -> dict:
        """
        Save scraping results
        
        Args:
            results: Dictionary of platform results
            save_to_mongo: Whether to save to MongoDB
            save_to_json: Whether to save to JSON files
            
        Returns:
            Dictionary with save status
        """
        save_status = {}
        
        # Combine all products for MongoDB
        if save_to_mongo:
            all_products = []
            for platform, products in results.items():
                all_products.extend(products)
            
            if all_products:
                try:
                    self.mongo_client.connect()
                    success = self.mongo_client.insert_products(all_products)
                    save_status['mongodb'] = {'success': success, 'count': len(all_products)}
                    
                    if success:
                        logger.info(f"Saved {len(all_products)} products to MongoDB")
                    else:
                        logger.error("Failed to save to MongoDB")
                        
                except Exception as e:
                    logger.error(f"MongoDB error: {str(e)}")
                    save_status['mongodb'] = {'success': False, 'error': str(e)}
                finally:
                    self.mongo_client.close()
        
        # Save individual platform files
        if save_to_json:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_status['json_files'] = {}
            
            for platform, products in results.items():
                if products:
                    filename = f"{platform}_products_{timestamp}.json"
                    try:
                        # Convert datetime objects for JSON
                        json_products = []
                        for product in products:
                            json_product = product.copy()
                            for key, value in json_product.items():
                                if isinstance(value, datetime):
                                    json_product[key] = value.isoformat()
                            json_products.append(json_product)
                        
                        with open(filename, 'w', encoding='utf-8') as f:
                            json.dump(json_products, f, indent=2, ensure_ascii=False)
                        
                        save_status['json_files'][platform] = {
                            'success': True, 
                            'filename': filename, 
                            'count': len(products)
                        }
                        logger.info(f"Saved {platform} products to {filename}")
                        
                    except Exception as e:
                        logger.error(f"Error saving {platform} to JSON: {str(e)}")
                        save_status['json_files'][platform] = {'success': False, 'error': str(e)}
        
        return save_status

def main():
    """Main function with command line interface"""
    parser = argparse.ArgumentParser(description='Multi-Platform Product Scraper')
    parser.add_argument('--platforms', nargs='+', 
                       choices=['blinkit', 'zepto', 'instamart', 'bigbasket'],
                       help='Platforms to scrape (default: all)')
    parser.add_argument('--queries', nargs='+',
                       help='Search queries (default: predefined list)')
    parser.add_argument('--parallel', action='store_true',
                       help='Scrape platforms in parallel')
    parser.add_argument('--no-mongo', action='store_true',
                       help='Skip MongoDB saving')
    parser.add_argument('--no-json', action='store_true',
                       help='Skip JSON file saving')
    parser.add_argument('--test', action='store_true',
                       help='Test mode: single query per platform')
    
    args = parser.parse_args()
    
    print("🛒 Multi-Platform Product Scraper")
    print("=" * 50)
    
    # Check credentials
    username = os.getenv('OXYLABS_USERNAME')
    password = os.getenv('OXYLABS_PASSWORD')
    
    if not username or not password:
        print("❌ Oxylabs credentials not found!")
        print("Please set OXYLABS_USERNAME and OXYLABS_PASSWORD environment variables")
        return
    
    print(f"✅ Using Oxylabs credentials for: {username}")
    
    # Initialize scraper
    scraper = MultiPlatformScraper()
    
    # Configure scraping parameters
    platforms = args.platforms or list(scraper.platforms.keys())
    queries = args.queries or (['coca cola'] if args.test else scraper.search_queries)
    
    print(f"🎯 Platforms: {', '.join(platforms)}")
    print(f"🔍 Queries: {len(queries)} queries")
    print(f"⚡ Parallel: {args.parallel}")
    print()
    
    # Start scraping
    start_time = datetime.now()
    results = scraper.scrape_all_platforms(platforms, queries, args.parallel)
    end_time = datetime.now()
    
    # Show results
    total_products = sum(len(products) for products in results.values())
    duration = (end_time - start_time).total_seconds()
    
    print(f"✅ Scraping completed in {duration:.1f} seconds")
    print(f"📦 Total products found: {total_products}")
    print()
    
    for platform, products in results.items():
        print(f"  {platform.title()}: {len(products)} products")
        if products:
            # Show sample products
            for i, product in enumerate(products[:2], 1):
                print(f"    {i}. {product.get('product_name', 'N/A')} - {product.get('price', 'N/A')}")
    print()
    
    # Save results
    if total_products > 0:
        save_status = scraper.save_results(
            results, 
            save_to_mongo=not args.no_mongo,
            save_to_json=not args.no_json
        )
        
        print("💾 Save Status:")
        if 'mongodb' in save_status:
            mongo_status = save_status['mongodb']
            if mongo_status['success']:
                print(f"  ✅ MongoDB: {mongo_status['count']} products saved")
            else:
                print(f"  ❌ MongoDB: Failed")
        
        if 'json_files' in save_status:
            for platform, file_status in save_status['json_files'].items():
                if file_status['success']:
                    print(f"  ✅ {platform}.json: {file_status['count']} products")
                else:
                    print(f"  ❌ {platform}.json: Failed")
    
    print()
    print("🎉 Multi-platform scraping completed!")

if __name__ == "__main__":
    main()
