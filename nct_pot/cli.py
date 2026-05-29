"""Unified CLI for NCT-POT Drugs.

Usage:
    nct-pot serve [--host 0.0.0.0] [--port 8000]
    nct-pot search drug <query> [--limit 20]
    nct-pot search target <symbol>
    nct-pot search class <name>
    nct-pot search biomarker <name> [--cancer-type <type>]
    nct-pot drug <drug_id>
    nct-pot download [--output-dir ./data]
    nct-pot test [pytest arguments...]
    nct-pot notebook
    nct-pot stats [--data-dir ./data]
    nct-pot mcp [--data-dir ./data]
"""

import argparse
import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import uvicorn

from nct_pot.datastore import NCTPOTDataStore
from nct_pot.api import app


def cmd_serve(args: argparse.Namespace) -> int:
    """Start the FastAPI server."""
    print(f"🚀 Starting NCT-POT API server on http://{args.host}:{args.port}")
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    """Run a search query."""
    store = NCTPOTDataStore(data_dir=args.data_dir)
    sub = args.search_subcommand

    if sub == "drug":
        results = store.search_drugs(args.query, limit=args.limit)
        print(json.dumps([asdict(r) for r in results], indent=2))

    elif sub == "target":
        results = store.search_by_target(args.query)
        print(json.dumps([
            {"drug": asdict(r.drug), "targets": [asdict(t) for t in r.targets]}
            for r in results
        ], indent=2))

    elif sub == "class":
        results = store.search_by_drug_class(args.query)
        print(json.dumps([
            {"drug": asdict(r.drug), "classes": [asdict(c) for c in r.drug_classes]}
            for r in results
        ], indent=2))

    elif sub == "biomarker":
        results = store.search_by_biomarker(args.query, args.cancer_type)
        print(json.dumps(results, indent=2))

    return 0


def cmd_drug(args: argparse.Namespace) -> int:
    """Get full details for a drug ID."""
    store = NCTPOTDataStore(data_dir=args.data_dir)
    result = store.get_drug_details(args.drug_id)
    if result is None:
        print(f"❌ Drug not found: {args.drug_id}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


def cmd_download(args: argparse.Namespace) -> int:
    """Download NCT-POT TSV data."""
    script = Path(__file__).parent.parent / "scripts" / "download_data.sh"
    if not script.exists():
        print(f"❌ Download script not found: {script}", file=sys.stderr)
        return 1
    print(f"📥 Downloading data to {args.output_dir}...")
    return subprocess.call(["bash", str(script), args.output_dir])


def cmd_test(args: argparse.Namespace) -> int:
    """Run the test suite."""
    project_root = Path(__file__).parent.parent
    pytest_args = args.pytest_args if args.pytest_args else ["-v"]
    print(f"🧪 Running pytest {' '.join(pytest_args)}")
    return subprocess.call([sys.executable, "-m", "pytest"] + pytest_args, cwd=str(project_root))


def cmd_notebook(args: argparse.Namespace) -> int:
    """Launch Jupyter notebook."""
    notebook_dir = Path(__file__).parent.parent / "notebooks"
    print(f"📓 Starting Jupyter in {notebook_dir}...")
    return subprocess.call([sys.executable, "-m", "jupyter", "notebook"], cwd=str(notebook_dir))


def cmd_stats(args: argparse.Namespace) -> int:
    """Show database statistics."""
    store = NCTPOTDataStore(data_dir=args.data_dir)
    stats = {
        "drugs": len(store.drug_by_id),
        "drug_classes": len(store.drugClass_by_id),
        "targets": len(store.target_by_id),
        "approvals": len(store.approval_by_id),
        "biomarkers": len(store.biomarker_by_id),
    }
    for key, value in stats.items():
        print(f"  {key:20s}: {value}")
    return 0


def cmd_mcp(args: argparse.Namespace) -> int:
    """Start the MCP (Model Context Protocol) server over stdio."""
    from nct_pot.mcp_server import run_stdio
    run_stdio(data_dir=args.data_dir)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nct-pot",
        description="NCT-POT Drugs Search CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # serve
    serve_p = subparsers.add_parser("serve", help="Start the FastAPI server")
    serve_p.add_argument("--host", default="0.0.0.0", help="Server host (default: 0.0.0.0)")
    serve_p.add_argument("--port", type=int, default=8000, help="Server port (default: 8000)")
    serve_p.set_defaults(func=cmd_serve)

    # search
    search_p = subparsers.add_parser("search", help="Search the database")
    search_sub = search_p.add_subparsers(dest="search_subcommand", required=True)

    search_drug_p = search_sub.add_parser("drug", help="Search by drug name or synonym")
    search_drug_p.add_argument("query", help="Drug name query")
    search_drug_p.add_argument("--limit", type=int, default=20, help="Result limit")
    search_drug_p.add_argument("--data-dir", default="./data", help="Data directory")

    search_target_p = search_sub.add_parser("target", help="Search by target gene/protein")
    search_target_p.add_argument("query", help="Target symbol (e.g., KRAS, EGFR)")
    search_target_p.add_argument("--data-dir", default="./data", help="Data directory")

    search_class_p = search_sub.add_parser("class", help="Search by drug class")
    search_class_p.add_argument("query", help="Class name (e.g., 'kinase inhibitor')")
    search_class_p.add_argument("--data-dir", default="./data", help="Data directory")

    search_bio_p = search_sub.add_parser("biomarker", help="Search by biomarker")
    search_bio_p.add_argument("query", help="Biomarker name (e.g., 'KRAS G12C')")
    search_bio_p.add_argument("--cancer-type", default=None, help="Filter by cancer type")
    search_bio_p.add_argument("--data-dir", default="./data", help="Data directory")
    search_p.set_defaults(func=cmd_search)

    # drug
    drug_p = subparsers.add_parser("drug", help="Get full details for a drug ID")
    drug_p.add_argument("drug_id", help="Drug ID (e.g., DRUG-000001)")
    drug_p.add_argument("--data-dir", default="./data", help="Data directory")
    drug_p.set_defaults(func=cmd_drug)

    # download
    download_p = subparsers.add_parser("download", help="Download NCT-POT TSV data")
    download_p.add_argument("--output-dir", default="./data", help="Output directory")
    download_p.set_defaults(func=cmd_download)

    # test
    test_p = subparsers.add_parser("test", help="Run the test suite")
    test_p.add_argument("pytest_args", nargs="*", help="Arguments to pass to pytest")
    test_p.set_defaults(func=cmd_test)

    # notebook
    nb_p = subparsers.add_parser("notebook", help="Launch Jupyter notebook")
    nb_p.set_defaults(func=cmd_notebook)

    # stats
    stats_p = subparsers.add_parser("stats", help="Show database statistics")
    stats_p.add_argument("--data-dir", default="./data", help="Data directory")
    stats_p.set_defaults(func=cmd_stats)

    # mcp
    mcp_p = subparsers.add_parser("mcp", help="Start the MCP (Model Context Protocol) server")
    mcp_p.add_argument("--data-dir", default="./data", help="Data directory")
    mcp_p.set_defaults(func=cmd_mcp)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
