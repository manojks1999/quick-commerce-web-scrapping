#!/usr/bin/env python3
"""
Zepto HTML Parser - Extract product data from Zepto HTML
Handles both raw HTML and JSON-wrapped HTML from Oxylabs responses
Integrated with the Price Comparison API project structure
"""

import os
import sys
from bs4 import BeautifulSoup
import re
import json
from datetime import datetime
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers.common.utils import create_product_document, extract_brand_from_name, validate_product_data
from scrapers.common.database import MongoDBClient

# Load environment variables
load_dotenv()


def analyze_html_structure(html_content, show_sample=True):
    """
    Analyze HTML structure to understand the page layout
    
    Args:
        html_content: HTML string
        show_sample: Whether to show HTML sample
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    
    print("🔍 HTML Structure Analysis:")
    print(f"   Total length: {len(html_content):,} characters")
    
    # Check for common elements
    divs = soup.find_all('div')
    print(f"   Total divs: {len(divs)}")
    
    # Look for elements with class attributes
    elements_with_classes = soup.find_all(attrs={'class': True})
    print(f"   Elements with classes: {len(elements_with_classes)}")
    
    # Look for common e-commerce indicators
    indicators = {
        'price_symbols': len(soup.find_all(string=re.compile(r'[₹Rs]\s*\d+'))),
        'images': len(soup.find_all('img')),
        'links': len(soup.find_all('a', href=True)),
        'buttons': len(soup.find_all(['button', 'input'], type='button')) + len(soup.find_all(string=re.compile(r'add|cart|buy', re.I)))
    }
    
    for indicator, count in indicators.items():
        print(f"   {indicator}: {count}")
    
    # Show unique class names (first 20)
    unique_classes = set()
    for elem in elements_with_classes[:100]:  # Check first 100 elements
        classes = elem.get('class', [])
        if isinstance(classes, list):
            unique_classes.update(classes)
    
    if unique_classes:
        print(f"   Sample classes: {list(unique_classes)[:20]}")
    
    # Show sample content if requested
    if show_sample:
        print(f"\n📄 HTML Sample (first 1000 characters):")
        print("-" * 50)
        print(html_content[:1000])
        print("-" * 50)


def load_html_from_file(filepath):
    """
    Load HTML content from file, handles both raw HTML and JSON-wrapped format
    
    Args:
        filepath: Path to the file
        
    Returns:
        HTML content string
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check if it's JSON wrapped (from Oxylabs)
    if content.strip().startswith('{'):
        try:
            # Try to parse as JSON
            data = json.loads(content)
            if 'results' in data and len(data['results']) > 0:
                return data['results'][0].get('content', content)
        except json.JSONDecodeError:
            # If JSON parsing fails, treat as raw HTML
            # Try to extract HTML from malformed JSON
            match = re.search(r'"content"\s*:\s*"(.*?)"\s*}', content, re.DOTALL)
            if match:
                html_content = match.group(1)
                # Unescape common JSON escapes
                html_content = html_content.replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t')
                return html_content
    
    return content


def extract_zepto_products_from_json(html_content):
    """
    Extract product data from JSON embedded in Zepto HTML
    Zepto embeds product data as escaped JSON in the page source
    
    Args:
        html_content: HTML string containing embedded JSON
        
    Returns:
        List of product dictionaries
    """
    products = []
    products_found = 0
    
    print(f"🔍 Extracting from embedded JSON data...")
    
    # Look for product entries with escaped JSON pattern
    # Pattern: \\"product\\":{\\"id\\":\\"...\\",\\"name\\":\\"...\\",\\"brand\\":\\"...\\"
    # The backslashes are escaped in the HTML, so we need to match \\" which is 2 backslashes in regex
    product_matches = re.finditer(
        r'\\"product\\":\{\\"id\\":\\"([^"\\]+)\\",\\"name\\":\\"([^"\\]+)\\",\\"brand\\":\\"([^"\\]+)\\"',
        html_content
    )
    
    for match in product_matches:
        try:
            product_id = match.group(1)
            product_name = match.group(2)
            brand = match.group(3)
            
            # Get a chunk around this match to extract more data
            start_pos = match.start()
            end_pos = min(start_pos + 5000, len(html_content))
            chunk = html_content[start_pos:end_pos]
            
            # Extract price (prices are in paise, divide by 100 for rupees)
            # Using 2 backslashes to match escaped quotes in the HTML
            mrp_match = re.search(r'\\"mrp\\":(\d+)', chunk)
            mrp = int(mrp_match.group(1)) / 100 if mrp_match else None
            
            selling_price_match = re.search(r'\\"discountedSellingPrice\\":(\d+)', chunk)
            selling_price = int(selling_price_match.group(1)) / 100 if selling_price_match else None
            
            if not selling_price:
                selling_price_match = re.search(r'\\"sellingPrice\\":(\d+)', chunk)
                selling_price = int(selling_price_match.group(1)) / 100 if selling_price_match else None
            
            # Extract discount
            discount_match = re.search(r'\\"discountPercent\\":(\d+)', chunk)
            discount_percent = int(discount_match.group(1)) if discount_match else 0
            
            # Extract package info
            packsize_match = re.search(r'\\"formattedPacksize\\":\\"([^"\\]+)\\"', chunk)
            packsize = packsize_match.group(1) if packsize_match else ""
            
            # Extract unit of measure
            uom_match = re.search(r'\\"unitOfMeasure\\":\\"([^"\\]+)\\"', chunk)
            unit = uom_match.group(1) if uom_match else ""
            
            # Extract availability
            out_of_stock_match = re.search(r'\\"outOfStock\\":(true|false)', chunk)
            in_stock = out_of_stock_match.group(1) == 'false' if out_of_stock_match else True
            
            # Extract image
            image_match = re.search(r'\\"path\\":\\"([^"\\]+\\.(?:jpg|jpeg|png))\\"', chunk)
            image_url = f"https://cdn.zeptonow.com/{image_match.group(1)}" if image_match else ""
            
            # Extract ratings
            rating_match = re.search(r'\\"averageRating\\":([\\d.]+)', chunk)
            rating = float(rating_match.group(1)) if rating_match else None
            
            total_ratings_match = re.search(r'\\"totalRatings\\":(\d+)', chunk)
            total_ratings = int(total_ratings_match.group(1)) if total_ratings_match else 0
            
            # Extract category
            category_match = re.search(r'\\"primaryCategoryName\\":\\"([^"\\]+)\\"', chunk)
            category = category_match.group(1) if category_match else ""
            
            subcategory_match = re.search(r'\\"primarySubcategoryName\\":\\"([^"\\]+)\\"', chunk)
            subcategory = subcategory_match.group(1) if subcategory_match else ""
            
            # Create product using the standard format
            if product_name and selling_price:
                # Pass price as string without ₹ symbol (create_product_document will format it)
                product = create_product_document(
                    product_name=product_name,
                    price=str(selling_price),
                    brand=brand,
                    delivery_time="10 mins",
                    url=f"https://www.zeptonow.com/pn/{product_id}",
                    platform="zepto"
                )
                
                # Ensure 'name' field is set (some functions may use 'product_name' instead)
                if 'name' not in product:
                    product['name'] = product_name
                
                # Add additional fields
                product['product_id'] = product_id
                product['mrp'] = mrp
                product['discount_percentage'] = discount_percent
                product['packsize'] = packsize
                product['unit'] = unit
                product['in_stock'] = in_stock
                product['image_url'] = image_url
                product['rating'] = rating
                product['total_ratings'] = total_ratings
                product['category'] = category
                product['subcategory'] = subcategory
                product['quantity_display'] = packsize
                
                products.append(product)
                products_found += 1
                
                if products_found <= 5:
                    print(f"✅ Product {products_found}: {product_name[:50]}... - ₹{selling_price:.2f}")
        
        except Exception as e:
            continue
    
    # Remove duplicates based on product_id
    seen_ids = set()
    unique_products = []
    for product in products:
        prod_id = product.get('product_id', '')
        if prod_id and prod_id not in seen_ids:
            seen_ids.add(prod_id)
            unique_products.append(product)
    
    print(f"📦 Total products found: {len(products)}")
    print(f"📦 Unique products: {len(unique_products)}")
    
    return unique_products


def extract_zepto_products(html_content):
    """
    Extract product data from Zepto HTML
    Tries JSON extraction first, then falls back to HTML parsing
    
    Args:
        html_content: HTML string
        
    Returns:
        List of product dictionaries
    """
    print(f"🔍 Analyzing HTML content ({len(html_content):,} characters)")
    
    # First, try JSON extraction (for newer Zepto pages)
    products = extract_zepto_products_from_json(html_content)
    
    if products:
        return products
    
    # Fallback to HTML parsing
    print("\n🔄 JSON extraction found no products, trying HTML parsing...")
    
    soup = BeautifulSoup(html_content, 'html.parser')
    products = []
    
    # Strategy 1: Look for Zepto-specific selectors
    zepto_selectors = [
        {'name': 'div', 'attrs': {'data-testid': lambda x: x and 'product' in str(x).lower()}},
        {'name': 'div', 'class': lambda x: x and any(k in str(x).lower() for k in ['product-card', 'productcard', 'product_card'])},
        {'name': 'article', 'class': lambda x: x and 'product' in str(x).lower()},
        {'name': 'div', 'class': lambda x: x and 'card' in str(x).lower()},
        {'name': 'li', 'class': lambda x: x and 'product' in str(x).lower()},
    ]
    
    product_containers = []
    for i, selector in enumerate(zepto_selectors, 1):
        try:
            containers = soup.find_all(**selector)
            if containers:
                product_containers = containers
                print(f"✅ Strategy 1.{i}: Found {len(containers)} containers with selector: {selector}")
                break
        except Exception as e:
            print(f"❌ Strategy 1.{i} failed: {str(e)}")
            continue
    
    # Strategy 2: Look for price patterns if no containers found
    if not product_containers:
        print("🔍 Strategy 2: Looking for price patterns...")
        all_elements = soup.find_all(['div', 'article', 'section', 'li'])
        
        for element in all_elements:
            text = element.get_text(strip=True)
            # Check if contains price pattern and reasonable amount of text
            if re.search(r'[₹Rs]\s*\d+', text) and 20 < len(text) < 500:
                # Also check if it has some product-like characteristics
                if any(keyword in text.lower() for keyword in ['ml', 'kg', 'g', 'pack', 'bottle', 'can']):
                    product_containers.append(element)
        
        print(f"✅ Strategy 2: Found {len(product_containers)} elements with price patterns")
    
    print(f"📊 Total containers to process: {len(product_containers)}")
    
    # Extract data from each container
    successful_extractions = 0
    for i, container in enumerate(product_containers[:50], 1):  # Limit to first 50
        try:
            product = extract_zepto_single_product(container)
            if product and product.get('product_name'):
                products.append(product)
                successful_extractions += 1
                print(f"✅ Product {successful_extractions}: {product.get('product_name', 'N/A')[:50]}...")
        except Exception as e:
            print(f"❌ Error processing container {i}: {str(e)}")
            continue
    
    print(f"📦 Successfully extracted {len(products)} products from {len(product_containers)} containers")
    return products


def extract_zepto_single_product(container):
    """
    Extract data from a single Zepto product container
    Compatible with the project's create_product_document format
    
    Args:
        container: BeautifulSoup element
        
    Returns:
        Dictionary with product data in standard format
    """
    # Extract Product Name
    # Zepto typically uses h4 or specific classes for product names
    name_elem = (
        container.find('h4') or
        container.find('h3') or
        container.find('h5') or
        container.find(class_=lambda x: x and any(k in str(x).lower() for k in ['name', 'title', 'product-name'])) or
        container.find('a', href=True)
    )
    
    if not name_elem:
        return None
    
    product_name = name_elem.get_text(strip=True)
    
    # Extract Price
    price_elem = container.find(class_=lambda x: x and 'price' in str(x).lower())
    if not price_elem:
        # Look for currency symbols (using 'string' instead of deprecated 'text')
        price_elem = container.find(string=re.compile(r'[₹₨]\s*\d+'))
    
    price_raw = ""
    if price_elem:
        price_raw = price_elem.get_text(strip=True) if hasattr(price_elem, 'get_text') else str(price_elem)
    
    # Extract MRP (Maximum Retail Price) if shown
    mrp_elem = container.find(class_=lambda x: x and 'mrp' in str(x).lower())
    original_price = ""
    if mrp_elem:
        original_price = mrp_elem.get_text(strip=True)
    
    # Extract Product URL
    product_url = ""
    link_elem = container.find('a', href=True)
    if link_elem:
        href = link_elem['href']
        if href.startswith('/'):
            product_url = f"https://www.zepto.com{href}"
        else:
            product_url = href
    
    # Extract Image URL
    image_url = ""
    img_elem = container.find('img')
    if img_elem:
        image_url = img_elem.get('src') or img_elem.get('data-src') or img_elem.get('srcset', '').split(',')[0].split()[0]
    
    # Extract Brand (if shown separately)
    brand_elem = container.find(class_=lambda x: x and 'brand' in str(x).lower())
    if brand_elem:
        brand = brand_elem.get_text(strip=True)
    else:
        # Try to extract brand from product name
        brand = extract_brand_from_name(product_name)
    
    # Extract Delivery Time (Zepto's famous 10-minute delivery)
    delivery_elem = container.find(class_=lambda x: x and any(k in str(x).lower() for k in ['delivery', 'time', 'mins']))
    if delivery_elem:
        delivery_time = delivery_elem.get_text(strip=True)
    else:
        delivery_time = "10 mins"  # Zepto's default
    
    # Extract Discount if available
    discount_elem = container.find(class_=lambda x: x and any(k in str(x).lower() for k in ['discount', 'save', 'off']))
    discount = ""
    if discount_elem:
        discount = discount_elem.get_text(strip=True)
    
    # Extract weight/quantity
    weight_elem = container.find(class_=lambda x: x and any(k in str(x).lower() for k in ['weight', 'quantity', 'size']))
    quantity = ""
    if weight_elem:
        quantity = weight_elem.get_text(strip=True)
    
    # Parse additional details from name
    parsed_details = parse_zepto_product_name(product_name)
    if not quantity and parsed_details.get('quantity_display'):
        quantity = parsed_details['quantity_display']
    
    # Create standard product document
    if product_name and price_raw:
        product = create_product_document(
            product_name=product_name,
            price=price_raw,
            brand=brand,
            delivery_time=delivery_time,
            url=product_url,
            platform="zepto"
        )
        
        # Add additional Zepto-specific fields
        if quantity:
            product['quantity'] = quantity
        if image_url:
            product['image_url'] = image_url
        if discount:
            product['discount'] = discount
        if original_price:
            product['original_price'] = original_price
            
        # Add parsed details
        for key, value in parsed_details.items():
            if value:
                product[key] = value
        
        # Calculate discount percentage if MRP and price are available
        price_numeric = extract_price_value(price_raw)
        mrp_numeric = extract_price_value(original_price) if original_price else None
        
        if price_numeric and mrp_numeric and mrp_numeric > price_numeric:
            discount_pct = ((mrp_numeric - price_numeric) / mrp_numeric) * 100
            product['discount_percentage'] = round(discount_pct, 1)
        
        return product
    
    return None


def parse_zepto_product_name(name):
    """
    Parse Zepto product name to extract additional details
    Example: "Pepsi Zero Sugar Soft Drink - Pack of 2 2 x 300 ml"
    
    Args:
        name: Product name string
        
    Returns:
        Dictionary with parsed components
    """
    data = {}
    
    # Extract pack information (e.g., "Pack of 2", "2-Pack", "Combo")
    pack_pattern = r'(?:pack\s+of\s+(\d+)|(\d+)-pack|combo)'
    match = re.search(pack_pattern, name, re.IGNORECASE)
    if match:
        pack_size = match.group(1) or match.group(2) or 'combo'
        data['pack_info'] = pack_size
    
    # Extract quantity/volume (e.g., "2 x 300 ml", "1 kg", "500g", "750ml")
    # Pattern 1: "N x Volume" (e.g., "2 x 300 ml")
    quantity_pattern = r'(\d+)\s*x\s*(\d+(?:\.\d+)?)\s*(ml|l|g|kg|gm|gms|litre|litres?)'
    match = re.search(quantity_pattern, name, re.IGNORECASE)
    if match:
        data['pack_count'] = match.group(1)
        data['unit_volume'] = match.group(2)
        data['volume_unit'] = match.group(3).lower()
        data['quantity_display'] = match.group(0)
    
    # Pattern 2: Single volume (e.g., "750 ml", "1kg", "500g")
    if 'quantity_display' not in data:
        volume_pattern = r'(\d+(?:\.\d+)?)\s*(ml|l|g|kg|gm|gms|litre|litres?|oz|lb)(?:\b|$)'
        match = re.search(volume_pattern, name, re.IGNORECASE)
        if match:
            data['volume'] = match.group(1)
            data['volume_unit'] = match.group(2).lower()
            data['quantity_display'] = match.group(0)
    
    # Extract category hints from name
    category_keywords = {
        'beverages': ['drink', 'juice', 'water', 'soda', 'cola', 'pepsi', 'coke'],
        'dairy': ['milk', 'curd', 'cheese', 'butter', 'paneer', 'yogurt'],
        'snacks': ['chips', 'biscuit', 'namkeen', 'wafer', 'cracker'],
        'staples': ['rice', 'dal', 'atta', 'flour', 'oil', 'sugar', 'salt'],
        'personal_care': ['soap', 'shampoo', 'toothpaste', 'cream', 'lotion']
    }
    
    name_lower = name.lower()
    for category, keywords in category_keywords.items():
        if any(keyword in name_lower for keyword in keywords):
            data['category_hint'] = category
            break
    
    return data


def extract_price_value(price_text):
    """
    Extract numeric price from text
    
    Args:
        price_text: Text containing price (e.g., "₹299", "Rs 19.99")
        
    Returns:
        Float price value or None
    """
    # Remove currency symbols and commas, extract number
    price_match = re.search(r'[\d,]+\.?\d*', price_text)
    if price_match:
        price_str = price_match.group(0).replace(',', '')
        try:
            return float(price_str)
        except ValueError:
            return None
    return None


def extract_brand_from_name(product_name):
    """
    Extract brand from product name
    
    Args:
        product_name: Product name string
        
    Returns:
        Brand name string
    """
    if not product_name:
        return ""
    
    # Common brands to look for
    common_brands = [
        'Pepsi', 'Coca Cola', 'Sprite', 'Fanta', 'Amul', 'Mother Dairy',
        'Britannia', 'Parle', 'ITC', 'Lays', 'Kurkure', 'Haldiram',
        'Nestle', 'Maggi', 'Colgate', 'Dove', 'Surf Excel', 'Vim',
        'Fortune', 'Aashirvaad', 'Tata', 'Cadbury', 'Oreo'
    ]
    
    name_lower = product_name.lower()
    for brand in common_brands:
        if brand.lower() in name_lower:
            return brand
    
    # If no known brand found, take first word (usually the brand)
    words = product_name.split()
    if words:
        return words[0]
    
    return ""


def display_products(products):
    """
    Display extracted products in a readable format
    
    Args:
        products: List of product dictionaries
    """
    print("\n" + "="*100)
    print("EXTRACTED ZEPTO PRODUCT DATA")
    print("="*100 + "\n")
    
    for i, product in enumerate(products, 1):
        print(f"Product {i}:")
        # Handle both 'name' and 'product_name' field names
        name = product.get('name') or product.get('product_name', 'N/A')
        print(f"  Name: {name}")
        print(f"  Brand: {product.get('brand', 'N/A')}")
        
        # Handle price - it might already have ₹ symbol or might be numeric
        price = product.get('price', 'N/A')
        if isinstance(price, (int, float)):
            print(f"  Price: ₹{price:.2f}")
        elif isinstance(price, str) and price != 'N/A':
            # Check if it already has ₹ symbol
            if '₹' in price:
                print(f"  Price: {price}")
            else:
                print(f"  Price: ₹{price}")
        else:
            print(f"  Price: N/A")
        
        if 'mrp' in product and product['mrp']:
            print(f"  MRP: ₹{product.get('mrp'):.2f}")
        
        if 'discount_percentage' in product and product.get('discount_percentage', 0) > 0:
            print(f"  Discount: {product.get('discount_percentage')}% OFF")
        
        if 'packsize' in product and product['packsize']:
            print(f"  Pack Size: {product.get('packsize')}")
        elif 'quantity_display' in product and product['quantity_display']:
            print(f"  Quantity: {product.get('quantity_display')}")
        
        if 'rating' in product and product['rating']:
            print(f"  Rating: {product.get('rating')} ⭐ ({product.get('total_ratings', 0)} reviews)")
        
        print(f"  Delivery: {product.get('delivery_time', 'N/A')}")
        
        if 'category' in product and product['category']:
            category_str = product['category']
            if 'subcategory' in product and product['subcategory']:
                category_str += f" > {product['subcategory']}"
            print(f"  Category: {category_str}")
        elif 'category_hint' in product:
            print(f"  Category: {product.get('category_hint')}")
        
        if 'in_stock' in product:
            print(f"  In Stock: {'Yes' if product['in_stock'] else 'No'}")
        
        if 'url' in product:
            print(f"  URL: {product.get('url')}")
        
        print("-" * 100 + "\n")
    
    print(f"\n{'='*100}")
    print(f"Total products extracted: {len(products)}")
    print(f"{'='*100}\n")


def save_products_to_json(products, output_file):
    """
    Save products to JSON file
    
    Args:
        products: List of product dictionaries
        output_file: Output file path
    """
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(products, f, indent=2, ensure_ascii=False)
    print(f"Products saved to {output_file}")


if __name__ == "__main__":
    # Check if file path is provided
    if len(sys.argv) < 2:
        print("Usage: python3 zepto_html_parser.py <html_file>")
        print("Example: python3 zepto_html_parser.py scripts/zepto")
        sys.exit(1)
    
    filepath = sys.argv[1]
    
    try:
        print(f"📄 Loading HTML from: {filepath}")
        html_content = load_html_from_file(filepath)
        print(f"✅ HTML content loaded ({len(html_content):,} characters)")
        
        # Analyze HTML structure first
        analyze_html_structure(html_content, show_sample=False)
        
        print("\n🔍 Extracting product data...")
        products = extract_zepto_products(html_content)
        
        if products:
            print(f"\n🎉 Successfully extracted {len(products)} products!")
            
            # Display products
            display_products(products)
            
            # Save options
            print("\n💾 Save Options:")
            save_choice = input("Save to? (j=JSON, m=MongoDB, b=Both, s=Show sample HTML, n=No): ").lower().strip()
            
            if save_choice == 's':
                # Show HTML sample for debugging
                analyze_html_structure(html_content, show_sample=True)
                sys.exit(0)
            
            if save_choice in ['j', 'b']:
                # Save to JSON
                output_file = filepath.replace('.html', '_products.json').replace('scripts/', 'scripts/parsed_')
                save_products_to_json(products, output_file)
            
            if save_choice in ['m', 'b']:
                # Save to MongoDB
                print("\n💾 Saving to MongoDB...")
                try:
                    mongo_client = MongoDBClient()
                    mongo_client.connect()
                    
                    # Validate products before saving
                    valid_products = []
                    for product in products:
                        if validate_product_data(product):
                            valid_products.append(product)
                    
                    if valid_products:
                        success = mongo_client.insert_products(valid_products)
                        if success:
                            print(f"✅ Successfully saved {len(valid_products)} products to MongoDB")
                        else:
                            print("❌ Failed to save products to MongoDB")
                    else:
                        print("❌ No valid products to save")
                        
                except Exception as e:
                    print(f"❌ MongoDB error: {str(e)}")
                finally:
                    mongo_client.close()
            
            print("\n🎉 Processing completed!")
            
        else:
            print("\n❌ No products found in the HTML content.")
            print("\nPossible reasons:")
            print("1. The HTML structure is different than expected")
            print("2. The file doesn't contain product data")
            print("3. The selectors need to be adjusted")
            print("4. The content might be JavaScript-rendered")
            
            # Show analysis to help debug
            print("\n🔍 Let's analyze the HTML structure:")
            analyze_html_structure(html_content, show_sample=True)
            
    except FileNotFoundError:
        print(f"Error: File not found: {filepath}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

