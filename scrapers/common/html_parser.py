#!/usr/bin/env python3
"""
Simple HTML Parser for Product Data
Extracts product information like name, price, quantity, etc. from HTML
"""

from bs4 import BeautifulSoup
import re
import logging

logger = logging.getLogger(__name__)


def extract_product_data(html_content, platform='blinkit'):
    """
    Extract product data from HTML content
    
    Args:
        html_content: HTML string containing product information
        platform: Platform name ('blinkit', etc.)
        
    Returns:
        List of dictionaries containing parsed product data
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    products = []
    seen_products = set()  # Track unique products to avoid duplicates
    
    # Find product containers that have name, price, and ADD button
    all_divs = soup.find_all('div')
    
    for container in all_divs:
        # Check if this div contains all key product elements
        has_product_name = container.find('div', class_=lambda x: x and 'font-semibold' in x and 'line-clamp' in x)
        has_price = container.find('div', string=lambda x: x and '₹' in str(x) and str(x).strip().startswith('₹'))
        has_add_button = container.find('div', string=lambda x: x and str(x).strip() == 'ADD')
        
        # If container has all three elements, it's likely a product card
        if has_product_name and has_price and has_add_button:
            product = extract_single_product(container)
            if product and product.get('name') and product.get('price'):
                # Create a unique key to avoid duplicates (name + price + quantity)
                product_key = f"{product['name']}|{product.get('price')}|{product.get('quantity', '')}"
                
                if product_key not in seen_products:
                    seen_products.add(product_key)
                    products.append(product)
    
    return products


def extract_single_product(container):
    """
    Extract data from a single product container
    
    Args:
        container: BeautifulSoup element containing product info
        
    Returns:
        Dictionary with product data
    """
    product = {}
    
    # Extract Product Name (Blinkit uses specific classes)
    name_elem = (
        container.find('div', class_=lambda x: x and 'font-semibold' in x and 'line-clamp' in x) or
        container.find(['h1', 'h2', 'h3', 'h4'], class_=lambda x: x and 'name' in x.lower() if x else False) or
        container.find(class_=lambda x: x and 'title' in x.lower() if x else False) or
        container.find(['h1', 'h2', 'h3', 'h4'])
    )
    if name_elem:
        product['name'] = name_elem.get_text(strip=True)
        product.update(parse_product_name(product['name']))
    
    # Extract Quantity/Size (usually in a separate div with grey color)
    quantity_elem = container.find('div', class_=lambda x: x and 'font-medium' in x and 'line-clamp' in x)
    if quantity_elem:
        quantity_text = quantity_elem.get_text(strip=True)
        # Override or add to parsed quantity
        if quantity_text and not product.get('quantity'):
            product['quantity'] = quantity_text
    
    # Extract Prices (Blinkit shows current price and optionally struck-through original price)
    price_divs = container.find_all('div', string=lambda x: x and '₹' in str(x) and str(x).strip().startswith('₹'))
    
    prices_found = []
    for price_div in price_divs:
        price_text = price_div.get_text(strip=True)
        price_value = extract_price(price_text)
        if price_value:
            # Check if this is a strikethrough (original) price
            is_strikethrough = price_div.find_parent('div', class_=lambda x: x and 'line-through' in x if x else False)
            prices_found.append({
                'value': price_value,
                'text': price_text,
                'is_original': bool(is_strikethrough)
            })
    
    # Set current price and original price
    if prices_found:
        # Current price is usually the non-strikethrough one or the first one
        current_prices = [p for p in prices_found if not p['is_original']]
        if current_prices:
            product['price'] = current_prices[0]['value']
            product['price_raw'] = current_prices[0]['text']
        
        # Original price (if discounted)
        original_prices = [p for p in prices_found if p['is_original']]
        if original_prices:
            product['original_price'] = original_prices[0]['value']
            product['original_price_raw'] = original_prices[0]['text']
            # Calculate discount
            if product.get('price') and product['original_price']:
                discount_pct = ((product['original_price'] - product['price']) / product['original_price']) * 100
                product['discount_percentage'] = round(discount_pct, 1)
    
    # Extract Product URL
    link_elem = container.find('a', href=True)
    if link_elem:
        product['url'] = link_elem['href']
    
    # Extract Image URL
    img_elem = container.find('img')
    if img_elem:
        product['image_url'] = img_elem.get('src') or img_elem.get('data-src')
    
    # Extract Delivery Time (Blinkit shows "8 mins", "10 mins", etc.)
    delivery_elem = container.find('div', class_=lambda x: x and 'uppercase' in x if x else False)
    if delivery_elem:
        delivery_text = delivery_elem.get_text(strip=True)
        if 'min' in delivery_text.lower():
            product['delivery_time'] = delivery_text
    
    # Extract Brand from name if not found separately
    if not product.get('brand') and product.get('name'):
        product['brand'] = extract_brand_from_name(product['name'])
    
    # Extract Discount Label (e.g., "7% OFF")
    discount_elem = container.find('div', string=lambda x: x and 'OFF' in str(x).upper())
    if discount_elem:
        product['discount_label'] = discount_elem.get_text(strip=True)
    
    return product


def parse_product_name(name):
    """
    Parse product name to extract additional details
    Example: "Pepsi Zero Sugar Soft Drink - Pack of 2 2 x 300 ml"
    
    Args:
        name: Product name string
        
    Returns:
        Dictionary with parsed components
    """
    data = {}
    
    # Extract quantity/volume (e.g., "2 x 300 ml", "1 kg", "500g")
    quantity_pattern = r'(\d+(?:\.\d+)?)\s*x?\s*(\d+(?:\.\d+)?)\s*(ml|l|g|kg|lb|oz|pcs?|pieces?)'
    match = re.search(quantity_pattern, name, re.IGNORECASE)
    if match:
        data['quantity'] = match.group(0)
        data['quantity_count'] = match.group(1)
        data['quantity_unit'] = match.group(3)
    
    # Extract pack size (e.g., "Pack of 2", "2-Pack")
    pack_pattern = r'pack\s+of\s+(\d+)|(\d+)-pack'
    match = re.search(pack_pattern, name, re.IGNORECASE)
    if match:
        data['pack_size'] = match.group(1) or match.group(2)
    
    # Extract volume for single items (e.g., "300ml", "1.5L")
    volume_pattern = r'(\d+(?:\.\d+)?)\s*(ml|l|g|kg|lb|oz)(?:\b|$)'
    match = re.search(volume_pattern, name, re.IGNORECASE)
    if match and 'quantity' not in data:
        data['volume'] = match.group(0)
        data['volume_value'] = match.group(1)
        data['volume_unit'] = match.group(2)
    
    return data


def extract_price(price_text):
    """
    Extract numeric price from text
    
    Args:
        price_text: Text containing price (e.g., "₹299", "$19.99")
        
    Returns:
        Float price value
    """
    # Remove currency symbols and extract number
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
    Usually the first word or first few words
    
    Args:
        product_name: Product name string
        
    Returns:
        Brand name string
    """
    # Common brand patterns
    words = product_name.split()
    if words:
        # Usually brand is the first 1-2 words
        return words[0]
    return ""
