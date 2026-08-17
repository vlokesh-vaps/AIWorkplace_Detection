# Use official Python runtime as base image
FROM python:3.12-slim

# Set working directory in container
WORKDIR /app

# Install system dependencies required for pyodbc and SQL Server connectivity
RUN apt-get update && apt-get install -y \
    curl \
    gnupg \
    tzdata \
    unixodbc \
    unixodbc-dev \
    && curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add - \
    && curl https://packages.microsoft.com/config/debian/11/prod.list > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql18 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements.txt and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY main.py config.py database.py ./

# Create .env file location (will be mounted or provided at runtime)
# If you want to use a default .env, copy it here:
# COPY .env .

# Run the application
CMD ["python", "-u", "main.py"]
