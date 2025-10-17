FROM python:3.9-slim

WORKDIR /app

# Copy requirements from parent directory
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy common utilities
COPY scrapers/common ./scrapers/common

# Copy ETL code
COPY etl .

# Run the ETL service
CMD ["python", "main.py"]
