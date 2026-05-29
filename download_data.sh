#!/bin/bash
# NCT-POT Drugs Data Downloader (Bash Version)
# ============================================
# Fallback script if Python downloader fails

# set -e  # disabled: script handles failures manually via FAILED counter

OUTPUT_DIR="${1:-./data}"
mkdir -p "$OUTPUT_DIR"

echo "=== NCT-POT Drugs Data Downloader ==="
echo "Output directory: $OUTPUT_DIR"
echo ""

BASE_URL="https://raw.githubusercontent.com/Takshan/NCT-POT/main/drugs/tsv/"

FILES=(
    "drug.tsv"
    "drugClass.tsv"
    "drugTarget.tsv"
    "drugProduct.tsv"
    "approval.tsv"
    "approvalBiomarker.tsv"
    "manufacturer.tsv"
    "drug_drugClass.tsv"
    "drug_drugTarget.tsv"
    "drug_drugProduct.tsv"
    "drugClass_drugTarget.tsv"
    "approval_oncotree.tsv"
    "approval_approvalBiomarker.tsv"
    "drugProduct_manufacturer.tsv"
)

DOWNLOADED=0
FAILED=0

for file in "${FILES[@]}"; do
    url="${BASE_URL}${file}"
    output="${OUTPUT_DIR}/${file}"

    echo -n "Downloading ${file}... "

    if command -v curl &> /dev/null; then
        if curl -fsSL "$url" -o "$output" 2>/dev/null; then
            size=$(stat -f%z "$output" 2>/dev/null || stat -c%s "$output" 2>/dev/null || echo "0")
            if [ "$size" -gt 100 ]; then
                echo "✓ (${size} bytes)"
                ((DOWNLOADED++))
            else
                echo "✗ (empty file)"
                rm -f "$output"
                ((FAILED++))
            fi
        else
            echo "✗ (download failed)"
            ((FAILED++))
        fi
    elif command -v wget &> /dev/null; then
        if wget -q "$url" -O "$output" 2>/dev/null; then
            size=$(stat -f%z "$output" 2>/dev/null || stat -c%s "$output" 2>/dev/null || echo "0")
            if [ "$size" -gt 100 ]; then
                echo "✓ (${size} bytes)"
                ((DOWNLOADED++))
            else
                echo "✗ (empty file)"
                rm -f "$output"
                ((FAILED++))
            fi
        else
            echo "✗ (download failed)"
            ((FAILED++))
        fi
    else
        echo "✗ (neither curl nor wget available)"
        exit 1
    fi
done

echo ""
echo "Downloaded: $DOWNLOADED/${#FILES[@]} files"
echo "Failed: $FAILED/${#FILES[@]} files"

if [ $DOWNLOADED -lt 5 ]; then
    echo ""
    echo "⚠️  Most downloads failed. The data may be hosted as an archive."
    echo "   Please download manually from: https://github.com/Takshan/NCT-POT/tree/main/drugs/tsv"
    echo "   Look for .zip or .tar.gz files, extract TSV files to: $OUTPUT_DIR"
    exit 1
fi

echo ""
echo "✅ Data download complete!"
