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
    echo "NCT-POT Drugs data must be downloaded manually from:"
    echo "  https://github.com/TMO-HD/NCT-POT/tree/main/drugs"
    echo ""
    echo "Download these TSV files and place them in ./data/:"
    echo "  - drug.tsv"
    echo "  - drugClass.tsv"
    echo "  - drugTarget.tsv"
    echo "  - drugProduct.tsv"
    echo "  - approval.tsv"
    echo "  - approvalBiomarker.tsv"
    echo "  - manufacturer.tsv"
    echo "  - drug_drugClass.tsv"
    echo "  - drug_drugTarget.tsv"
    echo "  - drug_drugProduct.tsv"
    echo "  - drugClass_drugTarget.tsv"
    echo "  - approval_oncotree.tsv"
    echo "  - approval_approvalBiomarker.tsv"
    echo "  - drugProduct_manufacturer.tsv"
    echo ""
    echo "Note: Data is CC-BY-NC 4.0 licensed. Email TMO Heidelberg before use."
    echo ""
    exit 1
fi

echo "Data files found."

# Install dependencies
echo "Installing dependencies..."
pip install fastapi uvicorn pandas pydantic

echo ""
echo "Setup complete! Run the API with:"
echo "  python nct_pot_api.py --server"
echo ""
echo "Or use CLI:"
echo "  python nct_pot_api.py --search-drug sotorasib"
echo "  python nct_pot_api.py --search-target KRAS"
echo "  python nct_pot_api.py --search-biomarker 'KRAS G12C' --cancer-type 'Lung'"
