#!/usr/bin/env python3
"""
Test script for Blinkit scraper with Oxylabs integration
"""

import os
import sys
import json
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers.common.oxylabs_client import OxylabsClient
from scrapers.common.html_parser import extract_product_data
from scrapers.blinkit_scraper.main import BlinkitScraper

# Load environment variables
load_dotenv()

def test_oxylabs_connection():
    """Test basic Oxylabs connection"""
    print("🔗 Testing Oxylabs connection...")
    
    try:
        client = OxylabsClient()
        
        # Test with the URL you provided
        test_url = "https://blinkit.com/cn/soft-drinks/cid/332/1102"
        result = client.scrape_url(test_url)
        
        if result:
            print("✅ Oxylabs connection successful!")
            print(f"📊 Response keys: {list(result.keys())}")
            print(f"📄 Content length: {len(result.get('content', ''))}")
            print(f"🌐 URL: {result.get('url', 'N/A')}")
            print(f"📈 Status code: {result.get('status_code', 'N/A')}")
            return result
        else:
            print("❌ Oxylabs connection failed!")
            return None
            
    except Exception as e:
        print(f"❌ Error testing Oxylabs: {str(e)}")
        return None

def test_html_parser(html_content):
    """Test HTML parser with actual content"""
    print("\n🔍 Testing HTML parser...")
    
    try:
        products = extract_product_data(html_content)
        
        if products:
            print(f"✅ HTML parser found {len(products)} products!")
            
            # Show first few products
            for i, product in enumerate(products[:3], 1):
                print(f"\n📦 Product {i}:")
                print(json.dumps(product, indent=2, ensure_ascii=False))
                
            return products
        else:
            print("⚠️ HTML parser found no products")
            
            # Debug: show a sample of the HTML
            print(f"\n🔍 HTML sample (first 500 chars):")
            print(html_content[:500])
            return []
            
    except Exception as e:
        print(f"❌ Error in HTML parser: {str(e)}")
        return []

def test_blinkit_scraper():
    """Test the complete Blinkit scraper"""
    print("\n🛒 Testing Blinkit scraper...")
    
    try:
        scraper = BlinkitScraper()
        
        # Test with a single query
        test_query = "soft drinks"
        products = scraper.scrape_search_query(test_query)
        
        if products:
            print(f"✅ Blinkit scraper found {len(products)} products!")
            
            # Show first product in detail
            if products:
                print(f"\n📦 Sample product:")
                print(json.dumps(products[0], indent=2, ensure_ascii=False))
                
            return products
        else:
            print("⚠️ Blinkit scraper found no products")
            return []
            
    except Exception as e:
        print(f"❌ Error in Blinkit scraper: {str(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return []

def main():
    """Main test function"""
    print("🧪 Blinkit Scraper Test Suite")
    print("=" * 50)
    
    # Check environment variables
    print(f"🔑 Oxylabs Username: {'✅ Set' if os.getenv('OXYLABS_USERNAME') else '❌ Not set'}")
    print(f"🔑 Oxylabs Password: {'✅ Set' if os.getenv('OXYLABS_PASSWORD') else '❌ Not set'}")
    print()
    
    # Test 1: Oxylabs connection
    result = test_oxylabs_connection()
    
    if result and result.get('content'):
        # Test 2: HTML parser
        products = test_html_parser(result['content'])
        
        # Test 3: Complete scraper
        scraper_products = test_blinkit_scraper()
        
        print(f"\n📊 Test Summary:")
        print(f"- Oxylabs connection: {'✅ Success' if result else '❌ Failed'}")
        print(f"- HTML parser: {'✅ Success' if products else '❌ Failed'}")
        print(f"- Blinkit scraper: {'✅ Success' if scraper_products else '❌ Failed'}")
        
    else:
        print("\n❌ Cannot proceed with further tests - Oxylabs connection failed")
        print("\n💡 Troubleshooting tips:")
        print("1. Check your Oxylabs credentials in .env file")
        print("2. Verify your Oxylabs account has sufficient balance")
        print("3. Check network connectivity")

if __name__ == "__main__":
    main()
