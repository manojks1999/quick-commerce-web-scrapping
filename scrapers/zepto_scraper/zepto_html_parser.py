#!/usr/bin/env python3
"""
Zepto-specific HTML Parser
Extracts product data from Zepto's HTML structure (React/Next.js based)
"""

from bs4 import BeautifulSoup
import re
import json
import logging

logger = logging.getLogger(__name__)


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
    
    logger.info("Extracting from embedded JSON data...")
    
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
            
            # Create product in standard format
            if product_name and selling_price:
                product = {
                    'name': product_name,
                    'product_name': product_name,
                    'price': selling_price,
                    'price_raw': f"₹{selling_price}",
                    'brand': brand,
                    'delivery_time': '10 mins',
                    'url': f"https://www.zeptonow.com/pn/{product_id}",
                    'platform': 'zepto',
                    'product_id': product_id,
                    'mrp': mrp,
                    'discount_percentage': discount_percent,
                    'packsize': packsize,
                    'unit': unit,
                    'in_stock': in_stock,
                    'image_url': image_url,
                    'rating': rating,
                    'total_ratings': total_ratings,
                    'category': category,
                    'subcategory': subcategory,
                    'quantity': packsize
                }
                
                products.append(product)
                products_found += 1
                
                if products_found <= 5:
                    logger.info(f"Product {products_found}: {product_name[:50]}... - ₹{selling_price:.2f}")
        
        except Exception as e:
            logger.debug(f"Error parsing product match: {e}")
            continue
    
    # Remove duplicates based on product_id
    seen_ids = set()
    unique_products = []
    for product in products:
        prod_id = product.get('product_id', '')
        if prod_id and prod_id not in seen_ids:
            seen_ids.add(prod_id)
            unique_products.append(product)
    
    logger.info(f"Total products found: {len(products)}")
    logger.info(f"Unique products: {len(unique_products)}")
    
    return unique_products


def extract_product_data(html_content):
    """
    Extract product data from Zepto HTML content
    Zepto uses React/Next.js with embedded JSON data
    
    Args:
        html_content: HTML string containing product information
        
    Returns:
        List of dictionaries containing parsed product data
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    products = []
    
    try:
        # Strategy 1: Extract from escaped JSON patterns in HTML (most reliable for Zepto)
        logger.info("Attempting to extract from escaped JSON patterns...")
        escaped_json_products = extract_zepto_products_from_json(html_content)
        if escaped_json_products:
            logger.info(f"Found {len(escaped_json_products)} products from escaped JSON patterns")
            products.extend(escaped_json_products)
        
        # Strategy 2: Extract from __NEXT_DATA__ (Next.js data)
        if not products:
            logger.info("Attempting to extract from __NEXT_DATA__...")
            next_data_products = extract_from_next_data(soup)
            if next_data_products:
                logger.info(f"Found {len(next_data_products)} products from __NEXT_DATA__")
                products.extend(next_data_products)
        
        # Strategy 3: Extract from LD+JSON structured data
        if not products:
            logger.info("Attempting to extract from LD+JSON...")
            ld_json_products = extract_from_ld_json(soup)
            if ld_json_products:
                logger.info(f"Found {len(ld_json_products)} products from LD+JSON")
                products.extend(ld_json_products)
        
        # Strategy 4: Extract from other JSON script tags
        if not products:
            logger.info("Attempting to extract from JSON scripts...")
            json_products = extract_from_json_scripts(soup)
            if json_products:
                logger.info(f"Found {len(json_products)} products from JSON scripts")
                products.extend(json_products)
        
        # Remove duplicates based on name + price
        unique_products = []
        seen = set()
        for product in products:
            # Use product_name or name field
            name = product.get('name') or product.get('product_name', '')
            price = product.get('price', '')
            key = f"{name}|{price}"
            if key not in seen and name and price:
                seen.add(key)
                unique_products.append(product)
        
        logger.info(f"Total unique products extracted: {len(unique_products)}")
        return unique_products
        
    except Exception as e:
        logger.error(f"Error extracting Zepto products: {str(e)}")
        return []


def extract_from_next_data(soup):
    """
    Extract products from Next.js __NEXT_DATA__ script tag
    
    Args:
        soup: BeautifulSoup object
        
    Returns:
        List of product dictionaries
    """
    products = []
    
    try:
        next_data_script = soup.find('script', {'id': '__NEXT_DATA__'})
        if not next_data_script or not next_data_script.string:
            logger.debug("No __NEXT_DATA__ script tag found")
            return products
        
        next_data = json.loads(next_data_script.string)
        logger.debug(f"Parsed __NEXT_DATA__ with keys: {list(next_data.keys())}")
        
        # Navigate through common Next.js data structures
        # Pattern 1: props.pageProps.initialData.storeProducts
        try:
            store_products = next_data['props']['pageProps']['initialData']['storeProducts']
            if isinstance(store_products, list):
                logger.info(f"Found {len(store_products)} products in storeProducts array")
                for item in store_products:
                    product = parse_zepto_product_json(item)
                    if product:
                        products.append(product)
        except (KeyError, TypeError):
            logger.debug("storeProducts path not found in __NEXT_DATA__")
        
        # Pattern 2: Recursive search if Pattern 1 failed
        if not products:
            logger.debug("Trying recursive search in __NEXT_DATA__")
            products = search_products_recursively(next_data)
        
    except json.JSONDecodeError as e:
        logger.debug(f"Could not parse __NEXT_DATA__ JSON: {e}")
    except Exception as e:
        logger.debug(f"Error extracting from __NEXT_DATA__: {e}")
    
    return products


def extract_from_ld_json(soup):
    """
    Extract products from LD+JSON structured data
    
    Args:
        soup: BeautifulSoup object
        
    Returns:
        List of product dictionaries
    """
    products = []
    
    try:
        ld_json_scripts = soup.find_all('script', type='application/ld+json')
        logger.debug(f"Found {len(ld_json_scripts)} LD+JSON script tags")
        
        for script in ld_json_scripts:
            if not script.string:
                continue
            
            try:
                ld_data = json.loads(script.string)
                
                # Handle single Product
                if isinstance(ld_data, dict) and ld_data.get('@type') == 'Product':
                    product = parse_ld_json_product(ld_data)
                    if product:
                        products.append(product)
                
                # Handle ItemList
                elif isinstance(ld_data, dict) and ld_data.get('@type') == 'ItemList':
                    items = ld_data.get('itemListElement', [])
                    logger.info(f"Found ItemList with {len(items)} items")
                    for item in items:
                        # ItemList items can have @type: ListItem with item: {...Product...}
                        if isinstance(item, dict):
                            if item.get('@type') == 'ListItem' and 'item' in item:
                                product = parse_ld_json_product(item['item'])
                                if product:
                                    products.append(product)
                            elif item.get('@type') == 'Product':
                                product = parse_ld_json_product(item)
                                if product:
                                    products.append(product)
                
                # Handle array of Products
                elif isinstance(ld_data, list):
                    for item in ld_data:
                        if isinstance(item, dict) and item.get('@type') == 'Product':
                            product = parse_ld_json_product(item)
                            if product:
                                products.append(product)
                
            except json.JSONDecodeError as e:
                logger.debug(f"Could not parse LD+JSON script: {e}")
            except Exception as e:
                logger.debug(f"Error processing LD+JSON script: {e}")
    
    except Exception as e:
        logger.error(f"Error extracting from LD+JSON: {e}")
    
    return products


def extract_from_json_scripts(soup):
    """
    Extract products from other JSON script tags
    
    Args:
        soup: BeautifulSoup object
        
    Returns:
        List of product dictionaries
    """
    products = []
    
    try:
        json_scripts = soup.find_all('script', type='application/json')
        logger.debug(f"Found {len(json_scripts)} application/json script tags")
        
        for script in json_scripts:
            if not script.string or script.get('id') == '__NEXT_DATA__':
                continue  # Skip __NEXT_DATA__ as it's handled separately
            
            try:
                data = json.loads(script.string)
                found_products = search_products_recursively(data)
                if found_products:
                    products.extend(found_products)
            except json.JSONDecodeError as e:
                logger.debug(f"Could not parse JSON script: {e}")
            except Exception as e:
                logger.debug(f"Error processing JSON script: {e}")
    
    except Exception as e:
        logger.error(f"Error extracting from JSON scripts: {e}")
    
    return products


def search_products_recursively(data, depth=0, max_depth=10):
    """
    Recursively search for product data in nested JSON structures
    
    Args:
        data: JSON data (dict or list)
        depth: Current recursion depth
        max_depth: Maximum recursion depth
        
    Returns:
        List of product dictionaries
    """
    products = []
    
    if depth > max_depth:
        return products
    
    try:
        if isinstance(data, dict):
            # Check if this dict is a product
            if is_zepto_product_dict(data):
                product = parse_zepto_product_json(data)
                if product:
                    products.append(product)
                    return products  # Don't recurse further if we found a product
            
            # Look for common product array keys
            for key in ['products', 'storeProducts', 'items', 'results', 'data', 'list', 'itemListElement']:
                if key in data:
                    sub_products = search_products_recursively(data[key], depth + 1, max_depth)
                    products.extend(sub_products)
            
            # Recurse into other dict values
            for key, value in data.items():
                if key not in ['products', 'storeProducts', 'items', 'results', 'data', 'list', 'itemListElement']:
                    if isinstance(value, (dict, list)):
                        sub_products = search_products_recursively(value, depth + 1, max_depth)
                        products.extend(sub_products)
        
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    if is_zepto_product_dict(item):
                        product = parse_zepto_product_json(item)
                        if product:
                            products.append(product)
                    else:
                        sub_products = search_products_recursively(item, depth + 1, max_depth)
                        products.extend(sub_products)
    
    except Exception as e:
        logger.debug(f"Error in recursive search at depth {depth}: {e}")
    
    return products


def is_zepto_product_dict(data):
    """
    Check if a dictionary looks like a Zepto product
    
    Args:
        data: Dictionary to check
        
    Returns:
        Boolean
    """
    if not isinstance(data, dict):
        return False
    
    # Zepto-specific product indicators
    zepto_indicators = [
        ('name', 'price'),
        ('name', 'mrp'),
        ('product_name', 'price'),
        ('productName', 'price'),
        ('title', 'price'),
    ]
    
    for name_key, price_key in zepto_indicators:
        if name_key in data and price_key in data:
            return True
    
    return False


def parse_zepto_product_json(data):
    """
    Parse a Zepto product from JSON data
    
    Args:
        data: Dictionary containing product data
        
    Returns:
        Parsed product dictionary or None
    """
    try:
        product = {}
        
        # Extract name (try multiple possible keys)
        for name_key in ['name', 'product_name', 'productName', 'title', 'display_name']:
            if name_key in data and data[name_key]:
                product['name'] = str(data[name_key]).strip()
                break
        
        if not product.get('name'):
            return None
        
        # Extract price (try multiple possible keys)
        price_found = False
        for price_key in ['price', 'selling_price', 'sellingPrice', 'mrp', 'current_price', 'cost']:
            if price_key in data and data[price_key]:
                price_value = data[price_key]
                if isinstance(price_value, (int, float)):
                    product['price'] = float(price_value)
                    product['price_raw'] = f"₹{price_value}"
                    price_found = True
                    break
                elif isinstance(price_value, str):
                    price_num = extract_price_from_string(price_value)
                    if price_num:
                        product['price'] = price_num
                        product['price_raw'] = price_value
                        price_found = True
                        break
        
        if not price_found:
            return None
        
        # Extract brand
        if 'brand' in data and data['brand']:
            if isinstance(data['brand'], dict) and 'name' in data['brand']:
                product['brand'] = str(data['brand']['name'])
            else:
                product['brand'] = str(data['brand'])
        
        # Extract URL
        for url_key in ['url', 'link', 'product_url', 'productUrl', 'slug']:
            if url_key in data and data[url_key]:
                url = str(data[url_key])
                # Ensure absolute URL
                if url.startswith('/'):
                    product['url'] = f"https://www.zeptonow.com{url}"
                else:
                    product['url'] = url
                break
        
        # Extract image URL
        for img_key in ['image', 'image_url', 'imageUrl', 'thumbnail', 'picture']:
            if img_key in data and data[img_key]:
                img_value = data[img_key]
                if isinstance(img_value, str):
                    product['image_url'] = img_value
                elif isinstance(img_value, list) and len(img_value) > 0:
                    product['image_url'] = str(img_value[0])
                elif isinstance(img_value, dict) and 'url' in img_value:
                    product['image_url'] = str(img_value['url'])
                break
        
        # Extract quantity/size
        for qty_key in ['quantity', 'size', 'weight', 'volume', 'pack_size']:
            if qty_key in data and data[qty_key]:
                product['quantity'] = str(data[qty_key])
                break
        
        # Extract discount
        if 'discount' in data and data['discount']:
            product['discount'] = str(data['discount'])
        elif 'discount_percentage' in data and data['discount_percentage']:
            product['discount'] = str(data['discount_percentage'])
        
        # Extract original price (MRP)
        if 'mrp' in data and data['mrp'] and product.get('price'):
            try:
                mrp = float(data['mrp'])
                if mrp > product['price']:
                    product['original_price'] = mrp
                    discount_pct = ((mrp - product['price']) / mrp) * 100
                    product['discount'] = f"{round(discount_pct)}% OFF"
            except (ValueError, TypeError):
                pass
        
        # Extract delivery time (Zepto default)
        if 'delivery_time' in data:
            product['delivery_time'] = str(data['delivery_time'])
        else:
            product['delivery_time'] = '10 mins'  # Zepto default
        
        # Extract volume from name if not present
        if not product.get('volume') and product.get('name'):
            volume = extract_volume_from_name(product['name'])
            if volume:
                product['volume'] = volume
        
        return product
    
    except Exception as e:
        logger.debug(f"Error parsing Zepto product JSON: {e}")
        return None


def parse_ld_json_product(ld_data):
    """
    Parse a product from LD+JSON structured data
    
    Args:
        ld_data: Dictionary containing LD+JSON product data
        
    Returns:
        Parsed product dictionary or None
    """
    try:
        product = {}
        
        # Extract name
        if 'name' in ld_data and ld_data['name']:
            product['name'] = str(ld_data['name']).strip()
        else:
            return None
        
        # Extract price from offers
        price_found = False
        if 'offers' in ld_data:
            offers = ld_data['offers']
            if isinstance(offers, dict):
                price = offers.get('price') or offers.get('lowPrice')
                if price:
                    product['price'] = float(price)
                    product['price_raw'] = f"₹{price}"
                    price_found = True
            elif isinstance(offers, list) and len(offers) > 0:
                price = offers[0].get('price') or offers[0].get('lowPrice')
                if price:
                    product['price'] = float(price)
                    product['price_raw'] = f"₹{price}"
                    price_found = True
        
        if not price_found:
            return None
        
        # Extract brand
        if 'brand' in ld_data:
            brand = ld_data['brand']
            if isinstance(brand, dict) and 'name' in brand:
                product['brand'] = str(brand['name'])
            elif isinstance(brand, str):
                product['brand'] = brand
        
        # Extract URL
        if 'url' in ld_data and ld_data['url']:
            url = str(ld_data['url'])
            if url.startswith('/'):
                product['url'] = f"https://www.zeptonow.com{url}"
            else:
                product['url'] = url
        
        # Extract image
        if 'image' in ld_data:
            image = ld_data['image']
            if isinstance(image, str):
                product['image_url'] = image
            elif isinstance(image, list) and len(image) > 0:
                product['image_url'] = str(image[0])
        
        # Extract description for additional info
        if 'description' in ld_data:
            desc = ld_data['description']
            volume = extract_volume_from_name(desc)
            if volume:
                product['quantity'] = volume
        
        # Default delivery time
        product['delivery_time'] = '10 mins'
        
        return product
    
    except Exception as e:
        logger.debug(f"Error parsing LD+JSON product: {e}")
        return None


def extract_price_from_string(price_text):
    """
    Extract numeric price from text
    
    Args:
        price_text: Text containing price (e.g., "₹299", "299.00")
        
    Returns:
        Float price value or None
    """
    try:
        # Remove currency symbols and extract number
        price_match = re.search(r'[\d,]+\.?\d*', str(price_text))
        if price_match:
            price_str = price_match.group(0).replace(',', '')
            return float(price_str)
    except (ValueError, AttributeError):
        pass
    return None


def extract_volume_from_name(name):
    """
    Extract volume/weight from product name
    
    Args:
        name: Product name string
        
    Returns:
        Volume string or None
    """
    try:
        # Pattern: number + unit (e.g., "500ml", "1.5L", "2kg")
        volume_pattern = r'(\d+(?:\.\d+)?)\s*(ml|l|g|kg|gm|litre|liter)(?:\b|$)'
        match = re.search(volume_pattern, name, re.IGNORECASE)
        if match:
            return match.group(0)
    except Exception:
        pass
    return None

