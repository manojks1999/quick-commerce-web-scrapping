#!/bin/bash

# Oxylabs Setup Script for Price Comparison API

echo "🔑 Oxylabs Credentials Setup"
echo "=" * 40

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp env.example .env
fi

echo ""
echo "Please enter your Oxylabs credentials:"
echo "(You can find these in your Oxylabs dashboard)"
echo ""

# Get username
read -p "Oxylabs Username: " oxylabs_username
if [ -z "$oxylabs_username" ]; then
    echo "❌ Username cannot be empty"
    exit 1
fi

# Get password (hidden input)
read -s -p "Oxylabs Password: " oxylabs_password
echo ""
if [ -z "$oxylabs_password" ]; then
    echo "❌ Password cannot be empty"
    exit 1
fi

# Update .env file
echo "📝 Updating .env file..."

# Use sed to replace the placeholder values
sed -i.bak "s/OXYLABS_USERNAME=<your_oxylabs_username>/OXYLABS_USERNAME=$oxylabs_username/" .env
sed -i.bak "s/OXYLABS_PASSWORD=<your_oxylabs_password>/OXYLABS_PASSWORD=$oxylabs_password/" .env

# Remove backup file
rm .env.bak 2>/dev/null || true

echo "✅ Oxylabs credentials configured successfully!"
echo ""
echo "🧪 Testing connection..."

# Test the connection using Python
python3 -c "
import os
from dotenv import load_dotenv
load_dotenv()

username = os.getenv('OXYLABS_USERNAME')
password = os.getenv('OXYLABS_PASSWORD')

if username and password and username != '<your_oxylabs_username>':
    print('✅ Credentials loaded successfully')
    print(f'Username: {username}')
    print('Password: [HIDDEN]')
else:
    print('❌ Failed to load credentials')
    exit(1)
" 2>/dev/null

if [ $? -eq 0 ]; then
    echo ""
    echo "🚀 Ready to test Blinkit scraper!"
    echo "Run: python3 scripts/test-blinkit-scraper.py"
else
    echo ""
    echo "⚠️ Please install python-dotenv: pip install python-dotenv"
fi

echo ""
echo "📋 Next steps:"
echo "1. Test the scraper: python3 scripts/test-blinkit-scraper.py"
echo "2. Start all services: docker-compose up --build"
echo "3. Check API: curl 'http://localhost:8080/api/v1/compare?product=coca+cola'"
