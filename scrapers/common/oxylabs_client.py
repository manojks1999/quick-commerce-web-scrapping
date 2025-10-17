import requests
import json
import os
from typing import Dict, Any, Optional
import time
import logging
import base64

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OxylabsClient:
    def __init__(self):
        self.username = os.getenv('OXYLABS_USERNAME', 'manoj_f8LxZ')
        self.password = os.getenv('OXYLABS_PASSWORD', '987654321Mm_')
        self.endpoint = os.getenv('OXYLABS_ENDPOINT', 'https://realtime.oxylabs.io/v1/queries')
        
        if not self.username or not self.password:
            logger.warning("Oxylabs credentials not found in environment variables. Using demo mode.")
            # Set demo credentials for testing (replace with actual credentials)
            self.username = "demo_user"
            self.password = "demo_pass"
    
    def scrape_url(self, url: str, render: str = 'html', parse: bool = False, 
                   geo_location: str = 'lat: 12.9366, lng: 77.6859, rad: 25000', max_retries: int = 3) -> Optional[Dict[Any, Any]]:
        """
        Scrape a URL using Oxylabs API
        
        Args:
            url: Target URL to scrape
            render: Rendering type ('html' or 'png')
            parse: Whether to use Oxylabs parsing
            geo_location: Geographic location for the request (lat/lng format)
            max_retries: Maximum number of retry attempts
            
        Returns:
            Response data or None if failed
        """
        payload = {
            'source': 'universal',
            'url': url,
            'render': render,
            'geo_location': geo_location
        }
        
        # Create authorization header
        auth_string = f"{self.username}:{self.password}"
        auth_bytes = auth_string.encode('ascii')
        auth_b64 = base64.b64encode(auth_bytes).decode('ascii')
        
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Basic {auth_b64}'
        }
        
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    self.endpoint,
                    headers=headers,
                    json=payload,
                    timeout=120  # Increased timeout for Oxylabs
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('results') and len(data['results']) > 0:
                        result = data['results'][0]
                        # Check if we have content in the result
                        if result.get('content'):
                            return result
                        else:
                            logger.warning(f"No content in response for URL: {url}")
                            return None
                    else:
                        logger.warning(f"No results in response for URL: {url}")
                        return None
                else:
                    logger.error(f"HTTP {response.status_code} for URL: {url}")
                    logger.error(f"Response: {response.text}")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed for URL {url}: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                    
        return None
    
    def scrape_search_results(self, query: str, platform: str, max_retries: int = 3) -> Optional[Dict[Any, Any]]:
        """
        Scrape search results for a specific query on a platform
        
        Args:
            query: Search query
            platform: Platform name (blinkit, zepto, etc.)
            max_retries: Maximum retry attempts
            
        Returns:
            Response data or None if failed
        """
        # Platform-specific search URLs and category URLs
        platform_urls = {
            'blinkit': {
                'search': f'https://blinkit.com/s/?q={query}',
                'categories': [
                    'https://blinkit.com/cn/soft-drinks/cid/332/1102',
                    'https://blinkit.com/cn/beverages/cid/1487',
                    'https://blinkit.com/cn/dairy-bread-eggs/cid/1487',
                    'https://blinkit.com/cn/fruits-vegetables/cid/1487'
                ]
            },
            'zepto': {
                'search': f'https://www.zeptonow.com/search?query={query}',
                'categories': [
                    'https://www.zeptonow.com/cn/cold-drinks-juices/cold-drinks-juices/cid/947a72ae-b371-45cb-ad3a-778c05b64399/scid/7dceec53-78f9-4f06-83d7-c8edd9c2f71a',
                    'https://www.zeptonow.com/cn/dairy-bread-eggs/dairy-bread-eggs/cid/6a81d51d-9c8b-479e-b2e3-9cb39fbe8e89',
                    'https://www.zeptonow.com/cn/snacks-munchies/snacks-munchies/cid/c5e54b07-9597-450f-ae84-02c0e5cd1e21',
                    'https://www.zeptonow.com/cn/fruits-vegetables/fruits-vegetables/cid/8ff5c5ab-38bf-4f5d-8f54-d5094c9bf0e7'
                ]
            },
            'instamart': {
                'search': f'https://www.swiggy.com/instamart/search?query={query}',
                'categories': []
            },
            'bigbasket': {
                'search': f'https://www.bigbasket.com/ps/?q={query}',
                'categories': []
            }
        }
        
        if platform not in platform_urls:
            logger.error(f"Unsupported platform: {platform}")
            return None
        
        # For Blinkit and Zepto, try category URLs first as they tend to have more products
        if platform in ['blinkit', 'zepto'] and platform_urls[platform]['categories']:
            # Use the first category URL (cold drinks/soft drinks) for better results
            url = platform_urls[platform]['categories'][0]
            logger.info(f"Using category URL for {platform}: {url}")
        else:
            url = platform_urls[platform]['search']
            logger.info(f"Using search URL for {platform}: {url}")
            
        return self.scrape_url(url, max_retries=max_retries)
