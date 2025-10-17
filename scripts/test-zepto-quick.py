#!/usr/bin/env python3
"""
Quick Zepto Scraper Test
Tests Zepto scraping with a single query
"""

import os
import sys
import json
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers.common.oxylabs_client import OxylabsClient
from scrapers.common.html_parser import extract_product_data

# Load environment variables
load_dotenv()

def test_zepto_scraping():
    """Test Zepto scraping with a single query"""
    
    print("🧪 Testing Zepto Scraping")
    print("=" * 30)
    
    # Check credentials
    username = os.getenv('OXYLABS_USERNAME')
    password = os.getenv('OXYLABS_PASSWORD')
    
    if not username or not password:
        print("❌ Oxylabs credentials not found!")
        return
    
    print(f"✅ Using credentials for: {username}")
    
    # Initialize client
    client = OxylabsClient()
    
    # Test query
    test_query = "coca cola"
    print(f"🔍 Testing query: {test_query}")
    
    try:
        # Scrape Zepto
        result = client.scrape_search_results(test_query, "zepto")
        
        if not result:
            print("❌ No result from Oxylabs")
            return
        
        print(f"✅ Received response:")
        print(f"   URL: {result.get('url', 'N/A')}")
        print(f"   Status: {result.get('status_code', 'N/A')}")
        print(f"   Content length: {len(result.get('content', ''))}")
        
        # Parse HTML
        html_content = result.get('content', '')
        if html_content:
            products = extract_product_data(html_content)
            
            print(f"📦 Found {len(products)} products:")
            
            for i, product in enumerate(products[:5], 1):
                print(f"   {i}. {product.get('name', 'N/A')} - {product.get('price_raw', 'N/A')}")
            
            if len(products) > 5:
                print(f"   ... and {len(products) - 5} more")
            
            # Save sample to file
            if products:
                with open('zepto_sample.json', 'w') as f:
                    json.dump(products[:3], f, indent=2, default=str)
                print(f"💾 Saved sample to zepto_sample.json")
        
        else:
            print("❌ No HTML content received")
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_zepto_scraping()
