#!/bin/bash
# NCT-POT Drugs API Setup Script
# ==============================

set -e

echo "=== NCT-POT Drugs API Setup ==="

# Create data directory
mkdir -p data

# Check if data files exist
if [ ! -f "data/drug.tsv" ]; then
    echo ""
    echo "WARNING: Data files not found in ./data/"
    echo ""
    echo "NCT-POT Drugs data can be downloaded automatically:"
    echo "  bash scripts/download_data.sh ./data"
    echo ""
    echo "Or manually from: https://github.com/TMO-HD/NCT-POT/tree/main/drugs"
    echo ""
    echo "Note: Data is CC-BY-NC 4.0 licensed. Email TMO Heidelberg before use."
    echo ""
    exit 1
fi

echo "Data files found."

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "Setup complete! Run the API with:"
echo "  nct-pot serve"
echo ""
echo "Or use CLI:"
echo "  nct-pot search drug sotorasib"
echo "  nct-pot search target KRAS"
echo "  nct-pot search biomarker 'KRAS G12C' --cancer-type 'Lung'"
