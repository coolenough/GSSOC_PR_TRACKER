FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copy application
COPY . .

# Create database directory
RUN mkdir -p /app/instance

# Initialize database
RUN python -c "from app import app, db; app.app_context().push(); db.create_all()"

# Expose port
EXPOSE 5000

# Set environment
ENV FLASK_APP=app.py

# Run with Gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "120", "app:app"]
