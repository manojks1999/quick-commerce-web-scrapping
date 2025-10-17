import os
import sys
import time
import logging
from datetime import datetime
from bs4 import BeautifulSoup
import schedule
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.oxylabs_client import OxylabsClient
from common.utils import create_product_document, extract_brand_from_name, validate_product_data
from common.database import MongoDBClient
from common.html_parser import extract_product_data

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BlinkitScraper:
    def __init__(self):
        self.oxylabs_client = OxylabsClient()
        self.mongo_client = MongoDBClient()
        self.platform = "blinkit"
        
        # Common search queries for grocery items
        # For Blinkit, we'll use category browsing instead of search queries
        # as it tends to return more consistent results
        self.search_queries = [
            "soft drinks"
            # "beverages", "dairy", "snacks", "groceries"
        ]
    
    def parse_product_from_html(self, html_content: str) -> list:
        """
        Parse product information from Blinkit HTML using the custom HTML parser
        
        Args:
            html_content: Raw HTML content from Oxylabs
            
        Returns:
            List of product dictionaries
        """
        products = []
        
        try:
            # Use the custom HTML parser to extract products
            parsed_products = extract_product_data(html_content)
            
            logger.info(f"HTML parser found {len(parsed_products)} products")
            
            for parsed_product in parsed_products:
                try:
                    # Map the parsed product to our standard format
                    product_name = parsed_product.get('name', '')
                    price_raw = parsed_product.get('price_raw', '')
                    brand = parsed_product.get('brand') or extract_brand_from_name(product_name)
                    product_url = parsed_product.get('url', '')
                    
                    # Ensure URL is absolute
                    if product_url and product_url.startswith('/'):
                        product_url = f"https://blinkit.com{product_url}"
                    
                    # Default delivery time for Blinkit
                    delivery_time = parsed_product.get('delivery_time', '10-15 mins')
                    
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
        logger.info(f"Scraping Blinkit for query: {query}")
        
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
                logger.debug(f"Result keys: {list(result.keys())}")
                return []
            
            # Log some info about the response
            logger.info(f"Received HTML content of length: {len(html_content)}")
            logger.info(f"Response URL: {result.get('url', 'N/A')}")
            logger.info(f"Status code: {result.get('status_code', 'N/A')}")
            
            products = self.parse_product_from_html(html_content)
            
            logger.info(f"Found {len(products)} products for query: {query}")
            return products
            
        except Exception as e:
            logger.error(f"Error scraping query '{query}': {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return []
    
    def run_scraping_job(self):
        """Run the complete scraping job for all queries"""
        logger.info(f"Starting Blinkit scraping job at {datetime.now()}")
        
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
        
        # Save all products to MongoDB
        if all_products:
            try:
                self.mongo_client.connect()
                success = self.mongo_client.insert_products(all_products)
                
                if success:
                    logger.info(f"Successfully saved {len(all_products)} products to MongoDB")
                else:
                    logger.error("Failed to save products to MongoDB")
                    
            except Exception as e:
                logger.error(f"Database error: {str(e)}")
            finally:
                self.mongo_client.close()
        else:
            logger.warning("No products found to save")
        
        logger.info(f"Blinkit scraping job completed at {datetime.now()}")

def main():
    """Main function to run the scraper"""
    scraper = BlinkitScraper()
    
    # Get scraping interval from environment
    interval_hours = int(os.getenv('SCRAPE_INTERVAL_HOURS', 24))
    
    logger.info(f"Blinkit scraper starting with {interval_hours}h interval")
    
    # Run immediately on startup
    scraper.run_scraping_job()
    
    # Schedule regular runs
    schedule.every(interval_hours).hours.do(scraper.run_scraping_job)
    
    # Keep the script running
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    main()
