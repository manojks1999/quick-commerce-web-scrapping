#!/bin/bash

# Price Comparison API Test Script

API_BASE="http://localhost:8080"

echo "🧪 Testing Price Comparison API..."
echo "Base URL: $API_BASE"
echo ""

# Test 1: Health Check
echo "1️⃣ Testing Health Check..."
response=$(curl -s -w "%{http_code}" "$API_BASE/health")
http_code="${response: -3}"
if [ "$http_code" = "200" ]; then
    echo "✅ Health check passed"
else
    echo "❌ Health check failed (HTTP $http_code)"
fi
echo ""

# Test 2: API Root
echo "2️⃣ Testing API Root..."
response=$(curl -s -w "%{http_code}" "$API_BASE/")
http_code="${response: -3}"
if [ "$http_code" = "200" ]; then
    echo "✅ API root accessible"
else
    echo "❌ API root failed (HTTP $http_code)"
fi
echo ""

# Test 3: Stats Endpoint
echo "3️⃣ Testing Stats Endpoint..."
response=$(curl -s -w "%{http_code}" "$API_BASE/api/v1/stats")
http_code="${response: -3}"
if [ "$http_code" = "200" ]; then
    echo "✅ Stats endpoint working"
    echo "Response: ${response%???}" | jq . 2>/dev/null || echo "${response%???}"
else
    echo "❌ Stats endpoint failed (HTTP $http_code)"
fi
echo ""

# Test 4: Search Endpoint
echo "4️⃣ Testing Search Endpoint..."
queries=("coca cola" "milk" "bread" "rice")

for query in "${queries[@]}"; do
    echo "   🔍 Searching for: $query"
    encoded_query=$(echo "$query" | sed 's/ /+/g')
    response=$(curl -s -w "%{http_code}" "$API_BASE/api/v1/compare?product=$encoded_query")
    http_code="${response: -3}"
    
    if [ "$http_code" = "200" ]; then
        echo "   ✅ Search successful"
        # Extract results count
        results_count=$(echo "${response%???}" | jq '.results | length' 2>/dev/null || echo "0")
        echo "   📊 Found $results_count results"
    else
        echo "   ❌ Search failed (HTTP $http_code)"
    fi
    echo ""
done

# Test 5: Platform Endpoint
echo "5️⃣ Testing Platform Endpoints..."
platforms=("blinkit" "zepto" "instamart" "bigbasket")

for platform in "${platforms[@]}"; do
    echo "   🏪 Testing platform: $platform"
    response=$(curl -s -w "%{http_code}" "$API_BASE/api/v1/products/$platform?limit=5")
    http_code="${response: -3}"
    
    if [ "$http_code" = "200" ]; then
        echo "   ✅ Platform endpoint working"
        products_count=$(echo "${response%???}" | jq '.count' 2>/dev/null || echo "0")
        echo "   📦 Found $products_count products"
    else
        echo "   ❌ Platform endpoint failed (HTTP $http_code)"
    fi
    echo ""
done

# Test 6: Cache Clear (POST)
echo "6️⃣ Testing Cache Clear..."
response=$(curl -s -w "%{http_code}" -X POST "$API_BASE/api/v1/cache/clear")
http_code="${response: -3}"
if [ "$http_code" = "200" ]; then
    echo "✅ Cache clear successful"
else
    echo "❌ Cache clear failed (HTTP $http_code)"
fi
echo ""

echo "🏁 API testing complete!"
echo ""
echo "💡 Tips:"
echo "- If searches return no results, wait for scrapers to collect data"
echo "- Check logs with: docker-compose logs -f"
echo "- Monitor services with: docker-compose ps"
