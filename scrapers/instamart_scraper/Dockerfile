FROM python:3.9-slim

WORKDIR /app

# Copy requirements from parent directory
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy common utilities
COPY scrapers/common ./common

# Copy scraper code
COPY scrapers/instamart_scraper .

# Run the scraper
CMD ["python", "main.py"]
