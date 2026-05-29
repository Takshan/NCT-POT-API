FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc curl wget git \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application package
COPY nct_pot/ ./nct_pot/

# Copy scripts
COPY scripts/entrypoint.sh ./entrypoint.sh
COPY scripts/download_data.sh ./download_data.sh

# Create data directory
RUN mkdir -p /app/data

# Make scripts executable
RUN chmod +x /app/entrypoint.sh /app/download_data.sh

# Expose API port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/stats || exit 1

CMD ["/app/entrypoint.sh"]
