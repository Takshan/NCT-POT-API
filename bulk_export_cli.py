#!/usr/bin/env python3
"""
NCT-POT Drugs Bulk Export CLI
=============================
Standalone script for bulk exporting data without running the server.

Usage:
    python bulk_export_cli.py --target KRAS --format csv
    python bulk_export_cli.py --biomarker-landscape --cancer-type Lung --format json
    python bulk_export_cli.py --drug-matrix --format tsv
    python bulk_export_cli.py --all-drugs --format csv
"""

import argparse
import sys
import json
import csv
from pathlib import Path

# Add parent dir to path to import the API module
sys.path.insert(0, str(Path(__file__).parent))

try:
    from nct_pot_api import NCTPOTDataStore, BulkExporter
except ImportError as e:
    print(f"Error: Cannot import from nct_pot_api.py. Make sure it's in the same directory.")
    print(f"Details: {e}")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Bulk export NCT-POT Drugs data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --target KRAS --format csv -o krasi_drugs.csv
  %(prog)s --biomarker-landscape --cancer-type NSCLC --format json
  %(prog)s --drug-matrix --format tsv -o matrix.tsv
  %(prog)s --all-drugs --format csv -o all_drugs.csv
        """
    )

    parser.add_argument("--data-dir", default="./data", help="Path to TSV data directory")
    parser.add_argument("--format", default="csv", choices=["csv", "tsv", "json"], 
                       help="Output format (default: csv)")
    parser.add_argument("-o", "--output", help="Output file path (default: stdout)")

    # Export modes
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--target", help="Export drugs targeting specific gene (e.g., KRAS)")
    group.add_argument("--biomarker-landscape", action="store_true", 
                      help="Export full biomarker-drug-approval landscape")
    group.add_argument("--drug-matrix", action="store_true",
                      help="Export drug × class × target matrix")
    group.add_argument("--all-drugs", action="store_true",
                      help="Export complete drug catalog")

    # Filters
    parser.add_argument("--cancer-type", help="Filter by cancer type (Oncotree code)")

    args = parser.parse_args()

    # Load data
    print(f"Loading data from {args.data_dir}...", file=sys.stderr)
    store = NCTPOTDataStore(data_dir=args.data_dir)
    exporter = BulkExporter(store)
    print(f"Loaded: {len(store.drug_by_id)} drugs, {len(store.target_by_id)} targets", 
          file=sys.stderr)

    # Execute export
    if args.target:
        response = exporter.export_drugs_by_target(args.target, args.format)
        filename = f"drugs_targeting_{args.target}.{args.format}"

    elif args.biomarker_landscape:
        response = exporter.export_biomarker_landscape(args.cancer_type, args.format)
        filename = "biomarker_landscape." + args.format

    elif args.drug_matrix:
        response = exporter.export_drug_class_matrix(args.format)
        filename = "drug_class_matrix." + args.format

    elif args.all_drugs:
        # Use the API endpoint logic directly
        rows = []
        for drug_id, drug in store.drug_by_id.items():
            result = store._build_drug_result(drug_id)
            if result:
                rows.append({
                    "drug_id": drug_id,
                    "drug_name": drug.name,
                    "synonyms": drug.synonyms or "",
                    "usage": drug.usage or "",
                    "ncit_id": drug.id@ncit or "",
                    "drug_classes": ";".join([dc.name for dc in result.drug_classes]),
                    "targets": ";".join([t.name for t in result.targets]),
                    "target_symbols": ";".join([t.symbol_hgncGene or "" for t in result.targets])
                })

        if args.format == "json":
            content = json.dumps(rows, indent=2)
            response = type('Response', (), {
                'body': content.encode(),
                'media_type': 'application/json'
            })()
        else:
            delimiter = "," if args.format == "csv" else "\t"
            output = io.StringIO()
            if rows:
                writer = csv.DictWriter(output, fieldnames=rows[0].keys(), delimiter=delimiter)
                writer.writeheader()
                writer.writerows(rows)
            content = output.getvalue()
            output.close()
            response = type('Response', (), {
                'body': content.encode(),
                'media_type': 'text/plain'
            })()

        filename = "all_drugs." + args.format

    # Output
    content = response.body.decode() if hasattr(response, 'body') else response.body

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Exported to: {args.output}", file=sys.stderr)
    else:
        # Write to stdout
        sys.stdout.write(content)
        sys.stdout.flush()


if __name__ == "__main__":
    main()
