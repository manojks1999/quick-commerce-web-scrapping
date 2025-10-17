#!/usr/bin/env python3
"""
Quick test script to analyze Zepto HTML content and test the parser
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'scrapers'))

from bs4 import BeautifulSoup
import json
from common.html_parser import extract_product_data
import logging

logging.basicConfig(level=logging.DEBUG)

def analyze_html_file(html_file):
    """Analyze an HTML file to understand its structure"""
    print(f"\n{'='*80}")
    print(f"Analyzing HTML file: {html_file}")
    print(f"{'='*80}\n")
    
    try:
        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        print(f"HTML length: {len(html_content)} characters\n")
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Check for Next.js data
        print("1. Checking for __NEXT_DATA__ script tag...")
        next_data_script = soup.find('script', {'id': '__NEXT_DATA__'})
        if next_data_script:
            print("   ✓ Found __NEXT_DATA__")
            try:
                next_data = json.loads(next_data_script.string)
                print(f"   Data keys: {list(next_data.keys())}")
                
                # Try to find products in the structure
                def find_products_in_dict(d, path=""):
                    """Recursively find arrays that might be products"""
                    results = []
                    if isinstance(d, dict):
                        for key, value in d.items():
                            new_path = f"{path}.{key}" if path else key
                            if isinstance(value, list) and len(value) > 0:
                                # Check if first item looks like a product
                                if isinstance(value[0], dict):
                                    if any(k in str(value[0]).lower() for k in ['name', 'price', 'product']):
                                        results.append((new_path, len(value), value[0]))
                            results.extend(find_products_in_dict(value, new_path))
                    elif isinstance(d, list):
                        for i, item in enumerate(d):
                            results.extend(find_products_in_dict(item, f"{path}[{i}]"))
                    return results
                
                product_arrays = find_products_in_dict(next_data)
                if product_arrays:
                    print(f"\n   Found {len(product_arrays)} potential product arrays:")
                    for path, count, sample in product_arrays[:3]:  # Show first 3
                        print(f"   - {path}: {count} items")
                        print(f"     Sample keys: {list(sample.keys())[:10]}")
            except Exception as e:
                print(f"   ✗ Error parsing __NEXT_DATA__: {e}")
        else:
            print("   ✗ No __NEXT_DATA__ found")
        
        # Check for other JSON scripts
        print("\n2. Checking for other JSON script tags...")
        json_scripts = soup.find_all('script', type='application/json')
        print(f"   Found {len(json_scripts)} JSON scripts")
        for i, script in enumerate(json_scripts[:3]):  # Check first 3
            if script.string:
                try:
                    data = json.loads(script.string)
                    print(f"   Script {i+1}: {len(script.string)} chars, keys: {list(data.keys())[:5]}")
                except:
                    print(f"   Script {i+1}: {len(script.string)} chars (not parseable)")
        
        # Check for LD+JSON
        print("\n3. Checking for LD+JSON structured data...")
        ld_json_scripts = soup.find_all('script', type='application/ld+json')
        print(f"   Found {len(ld_json_scripts)} LD+JSON scripts")
        for i, script in enumerate(ld_json_scripts):
            if script.string:
                try:
                    data = json.loads(script.string)
                    print(f"   Script {i+1}: Type = {data.get('@type', 'Unknown')}")
                    if isinstance(data, list):
                        print(f"   (Array with {len(data)} items)")
                except:
                    pass
        
        # Check for product-like divs
        print("\n4. Checking for product containers in HTML...")
        
        # Look for common product patterns
        product_patterns = [
            ("divs with 'product' in class", soup.find_all('div', class_=lambda x: x and 'product' in x.lower())),
            ("divs with 'card' in class", soup.find_all('div', class_=lambda x: x and 'card' in x.lower())),
            ("elements with 'ADD' text", soup.find_all(string=lambda x: x and x.strip() == 'ADD')),
            ("elements with ₹ symbol", soup.find_all(string=lambda x: x and '₹' in str(x))),
        ]
        
        for pattern_name, elements in product_patterns:
            print(f"   {pattern_name}: {len(elements)}")
        
        # Now test the parser
        print("\n5. Testing extract_product_data function...")
        products = extract_product_data(html_content)
        print(f"   Found {len(products)} products")
        
        if products:
            print("\n   Sample products:")
            for i, product in enumerate(products[:3]):
                print(f"\n   Product {i+1}:")
                for key, value in product.items():
                    print(f"     {key}: {value}")
        
    except Exception as e:
        print(f"Error analyzing file: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        html_file = sys.argv[1]
    else:
        # Try to find the most recent debug HTML file
        import glob
        html_files = glob.glob("/tmp/zepto_html_*.html")
        if html_files:
            html_file = max(html_files, key=os.path.getctime)
            print(f"Using most recent debug file: {html_file}")
        else:
            print("Usage: python test-zepto-parser.py <html_file>")
            print("Or run the scraper first to generate debug HTML files in /tmp/")
            sys.exit(1)
    
    analyze_html_file(html_file)

