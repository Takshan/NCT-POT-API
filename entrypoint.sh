#!/bin/bash
set -e

if [ ! -f "/app/data/drug.tsv" ]; then
    echo "Downloading NCT-POT data..."
    bash /app/download_data.sh /app/data || true
fi

if [ ! -f "/app/data/drug.tsv" ]; then
    echo "⚠️  WARNING: NCT-POT data files not found in /app/data/"
    echo "Please mount your data directory: docker run -v /path/to/data:/app/data:ro ..."
    echo "Or download manually from: https://github.com/Takshan/NCT-POT/tree/main/drugs/tsv"
    echo "Starting API anyway (searches will return empty)..."
fi

exec python nct_pot_api.py --server --host 0.0.0.0 --port 8000
