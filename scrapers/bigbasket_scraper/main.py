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

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BigbasketScraper:
    def __init__(self):
        self.oxylabs_client = OxylabsClient()
        self.mongo_client = MongoDBClient()
        self.platform = "bigbasket"
        
        # Common search queries for grocery items
        self.search_queries = [
            "coca cola", "pepsi", "sprite", "milk", "bread", "eggs",
            "rice", "dal", "oil", "sugar", "tea", "coffee",
            "biscuits", "chips", "maggi", "atta", "onion", "potato"
        ]
    
    def parse_product_from_html(self, html_content: str) -> list:
        """
        Parse product information from Bigbasket HTML
        
        Args:
            html_content: Raw HTML content
            
        Returns:
            List of product dictionaries
        """
        products = []
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Bigbasket product containers (these selectors may need adjustment)
            product_containers = soup.find_all(['div'], class_=['SKUDeck', 'product-tile', 'product-card'])
            
            if not product_containers:
                # Try alternative selectors for Bigbasket
                product_containers = soup.find_all('div', attrs={'data-testid': lambda x: x and 'product' in x.lower()})
            
            if not product_containers:
                # Fallback to any div that might contain product info
                product_containers = soup.find_all('div', class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['product', 'item', 'sku', 'tile']
                ))
            
            logger.info(f"Found {len(product_containers)} product containers")
            
            for container in product_containers[:20]:  # Limit to first 20 products
                try:
                    # Extract product name
                    name_elem = container.find(['h3', 'h4', 'div', 'p', 'a'], class_=lambda x: x and any(
                        keyword in x.lower() for keyword in ['name', 'title', 'product']
                    ))
                    
                    if not name_elem:
                        name_elem = container.find('a', href=True)
                    
                    if not name_elem:
                        # Try to find any text that looks like a product name
                        text_elements = container.find_all(text=True)
                        for text in text_elements:
                            if len(text.strip()) > 10 and not text.strip().startswith('₹') and not text.strip().startswith('Rs'):
                                name_elem = text.parent
                                break
                    
                    product_name = name_elem.get_text(strip=True) if name_elem else ""
                    
                    # Extract price
                    price_elem = container.find(['span', 'div', 'p'], class_=lambda x: x and any(
                        keyword in x.lower() for keyword in ['price', 'cost', 'amount']
                    ))
                    
                    if not price_elem:
                        # Look for currency symbols
                        price_elem = container.find(text=lambda x: x and ('₹' in str(x) or 'Rs' in str(x)))
                        if price_elem:
                            price_elem = price_elem.parent
                    
                    price = price_elem.get_text(strip=True) if price_elem else ""
                    
                    # Extract product URL
                    link_elem = container.find('a', href=True)
                    product_url = ""
                    if link_elem:
                        href = link_elem.get('href', '')
                        if href.startswith('/'):
                            product_url = f"https://www.bigbasket.com{href}"
                        elif href.startswith('http'):
                            product_url = href
                    
                    # Extract delivery time (Bigbasket typically promises next day or same day)
                    delivery_elem = container.find(['span', 'div'], class_=lambda x: x and any(
                        keyword in x.lower() for keyword in ['delivery', 'time', 'mins', 'hours']
                    ))
                    delivery_time = delivery_elem.get_text(strip=True) if delivery_elem else "Next day"
                    
                    # Extract or infer brand
                    brand = extract_brand_from_name(product_name)
                    
                    if product_name and price:
                        product = create_product_document(
                            product_name=product_name,
                            price=price,
                            brand=brand,
                            delivery_time=delivery_time,
                            url=product_url,
                            platform=self.platform
                        )
                        
                        if validate_product_data(product):
                            products.append(product)
                            logger.debug(f"Parsed product: {product_name} - {price}")
                        
                except Exception as e:
                    logger.warning(f"Error parsing product container: {str(e)}")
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
        logger.info(f"Scraping Bigbasket for query: {query}")
        
        try:
            # Get search results from Oxylabs
            result = self.oxylabs_client.scrape_search_results(query, self.platform)
            
            if not result or 'content' not in result:
                logger.warning(f"No content received for query: {query}")
                return []
            
            html_content = result['content']
            products = self.parse_product_from_html(html_content)
            
            logger.info(f"Found {len(products)} products for query: {query}")
            return products
            
        except Exception as e:
            logger.error(f"Error scraping query '{query}': {str(e)}")
            return []
    
    def run_scraping_job(self):
        """Run the complete scraping job for all queries"""
        logger.info(f"Starting Bigbasket scraping job at {datetime.now()}")
        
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
        
        logger.info(f"Bigbasket scraping job completed at {datetime.now()}")

def main():
    """Main function to run the scraper"""
    scraper = BigbasketScraper()
    
    # Get scraping interval from environment
    interval_hours = int(os.getenv('SCRAPE_INTERVAL_HOURS', 24))
    
    logger.info(f"Bigbasket scraper starting with {interval_hours}h interval")
    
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
