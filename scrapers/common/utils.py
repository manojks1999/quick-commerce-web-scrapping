import re
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

def clean_price(price_str: str) -> Optional[float]:
    """
    Extract numeric price from price string
    
    Args:
        price_str: Raw price string (e.g., "₹45.99", "Rs. 50")
        
    Returns:
        Cleaned price as float or None if parsing fails
    """
    if not price_str:
        return None
        
    # Remove currency symbols and extra spaces
    cleaned = re.sub(r'[₹Rs.,\s]', '', price_str)
    
    try:
        return float(cleaned)
    except ValueError:
        logger.warning(f"Could not parse price: {price_str}")
        return None

def clean_delivery_time(delivery_str: str) -> str:
    """
    Standardize delivery time format
    
    Args:
        delivery_str: Raw delivery time string
        
    Returns:
        Cleaned delivery time string
    """
    if not delivery_str:
        return "Not specified"
        
    # Common patterns for delivery time
    delivery_str = delivery_str.lower().strip()
    
    # Extract time patterns like "15-20 mins", "30 minutes", etc.
    time_pattern = r'(\d+)[-–]?(\d+)?\s*(min|minute|mins|minutes|hr|hour|hrs|hours)'
    match = re.search(time_pattern, delivery_str)
    
    if match:
        start_time = match.group(1)
        end_time = match.group(2) if match.group(2) else start_time
        unit = match.group(3)
        
        # Standardize unit
        if unit in ['min', 'mins', 'minute', 'minutes']:
            unit = 'mins'
        else:
            unit = 'hrs'
            
        if start_time == end_time:
            return f"{start_time} {unit}"
        else:
            return f"{start_time}-{end_time} {unit}"
    
    return delivery_str

def create_product_document(product_name: str, price: str, brand: str, 
                          delivery_time: str, url: str, platform: str) -> Dict[str, Any]:
    """
    Create a standardized product document for MongoDB
    
    Args:
        product_name: Product name
        price: Price string
        brand: Brand name
        delivery_time: Delivery time string
        url: Product URL
        platform: Platform name
        
    Returns:
        Standardized product document
    """
    return {
        "_id": str(uuid.uuid4()),
        "product_name": product_name.strip() if product_name else "",
        "price": price.strip() if price else "",
        "price_numeric": clean_price(price),
        "brand": brand.strip() if brand else "",
        "delivery_time": clean_delivery_time(delivery_time),
        "url": url.strip() if url else "",
        "platform": platform.lower(),
        "timestamp": datetime.utcnow(),
        "created_at": datetime.utcnow()
    }

def extract_brand_from_name(product_name: str) -> str:
    """
    Extract brand name from product name using common patterns
    
    Args:
        product_name: Full product name
        
    Returns:
        Extracted brand name or empty string
    """
    if not product_name:
        return ""
    
    # Common brand patterns
    brands = [
        'coca cola', 'pepsi', 'sprite', 'fanta', 'thums up',
        'maggi', 'nestle', 'britannia', 'parle', 'cadbury',
        'amul', 'mother dairy', 'tata', 'reliance', 'patanjali',
        'dabur', 'himalaya', 'marico', 'godrej', 'unilever'
    ]
    
    product_lower = product_name.lower()
    
    for brand in brands:
        if brand in product_lower:
            return brand.title()
    
    # If no known brand found, try to extract first word as brand
    words = product_name.split()
    if words:
        return words[0]
    
    return ""

def validate_product_data(product: Dict[str, Any]) -> bool:
    """
    Validate that product data contains required fields
    
    Args:
        product: Product dictionary
        
    Returns:
        True if valid, False otherwise
    """
    required_fields = ['product_name', 'price', 'platform']
    
    for field in required_fields:
        if not product.get(field):
            logger.warning(f"Missing required field: {field}")
            return False
    
    # Validate price is parseable
    if not clean_price(product.get('price', '')):
        logger.warning(f"Invalid price format: {product.get('price')}")
        return False
    
    return True

def normalize_product_name(name: str) -> str:
    """
    Normalize product name for better matching
    
    Args:
        name: Raw product name
        
    Returns:
        Normalized product name
    """
    if not name:
        return ""
    
    # Convert to lowercase and remove extra spaces
    normalized = re.sub(r'\s+', ' ', name.lower().strip())
    
    # Remove common suffixes/prefixes that don't affect matching
    patterns_to_remove = [
        r'\b(pack of \d+|combo|offer|deal|special)\b',
        r'\b(\d+\s*(ml|l|g|kg|gm|gram|liter|litre))\b',
        r'\([^)]*\)',  # Remove content in parentheses
    ]
    
    for pattern in patterns_to_remove:
        normalized = re.sub(pattern, '', normalized)
    
    # Clean up extra spaces
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    
    return normalized
