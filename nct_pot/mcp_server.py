"""MCP (Model Context Protocol) server for NCT-POT Drugs.

Exposes the NCT-POT datastore as tools that AI assistants can use.
Supports both stdio and SSE transports.

Usage:
    nct-pot mcp                          # stdio mode
    nct-pot serve                        # API server with /mcp SSE endpoint
"""

import json
from dataclasses import asdict
from typing import Optional

from mcp.server.fastmcp import FastMCP

from nct_pot.datastore import NCTPOTDataStore

# Initialize MCP server
mcp = FastMCP(
    "nct-pot-drugs",
    instructions=(
        "An MCP server for the NCT Precision Oncology Thesaurus (NCT-POT) Drugs dataset. "
        "Provides tools to search drugs, targets, biomarkers, drug classes, and approved indications."
    ),
)

# Lazy-initialized datastore
data_store: Optional[NCTPOTDataStore] = None


def _get_store() -> NCTPOTDataStore:
    global data_store
    if data_store is None:
        data_store = NCTPOTDataStore(data_dir="./data")
    return data_store


@mcp.tool()
def search_drugs(query: str, limit: int = 20) -> str:
    """Search drugs by name or synonym.

    Args:
        query: Drug name or synonym to search for.
        limit: Maximum number of results (default 20).
    """
    store = _get_store()
    results = store.search_drugs(query, limit=limit)
    return json.dumps(
        {"query": query, "count": len(results), "results": [asdict(r) for r in results]},
        indent=2,
    )


@mcp.tool()
def search_by_target(target_symbol: str) -> str:
    """Find all drugs targeting a specific gene or protein.

    Args:
        target_symbol: HGNC gene symbol or protein name (e.g., KRAS, EGFR, ALK).
    """
    store = _get_store()
    results = store.search_by_target(target_symbol)
    return json.dumps(
        {
            "target": target_symbol,
            "count": len(results),
            "results": [
                {
                    "drug": asdict(r.drug),
                    "drug_classes": [asdict(dc) for dc in r.drug_classes],
                    "targets": [asdict(t) for t in r.targets],
                }
                for r in results
            ],
        },
        indent=2,
    )


@mcp.tool()
def search_by_drug_class(class_name: str) -> str:
    """Find drugs by therapeutic class.

    Args:
        class_name: Drug class name (e.g., 'checkpoint inhibitor', 'tyrosine kinase inhibitor').
    """
    store = _get_store()
    results = store.search_by_drug_class(class_name)
    return json.dumps(
        {
            "class": class_name,
            "count": len(results),
            "results": [
                {
                    "drug": asdict(r.drug),
                    "drug_classes": [asdict(dc) for dc in r.drug_classes],
                    "targets": [asdict(t) for t in r.targets],
                }
                for r in results
            ],
        },
        indent=2,
    )


@mcp.tool()
def search_by_biomarker(biomarker: str, cancer_type: Optional[str] = None) -> str:
    """Search approved indications by biomarker and optional cancer type.

    Args:
        biomarker: Biomarker name or variant (e.g., 'KRAS G12C', 'BRAF V600E').
        cancer_type: Optional cancer type filter (Oncotree code or name).
    """
    store = _get_store()
    results = store.search_by_biomarker(biomarker, cancer_type)
    return json.dumps(
        {"biomarker": biomarker, "cancer_type": cancer_type, "count": len(results), "results": results},
        indent=2,
    )


@mcp.tool()
def search_combinations(class1: str, class2: str) -> str:
    """Find drug combinations for clinical trial design.

    Args:
        class1: First drug class (e.g., 'PD1 inhibitor').
        class2: Second drug class (e.g., 'FGFR2 inhibitor').
    """
    store = _get_store()
    result = store.search_combinations(class1, class2)
    return json.dumps(result, indent=2)


@mcp.tool()
def get_drug_details(drug_id: str) -> str:
    """Get complete relational details for a specific drug ID.

    Args:
        drug_id: Drug ID (e.g., DRUG-000001).
    """
    store = _get_store()
    result = store.get_drug_details(drug_id)
    if result is None:
        return json.dumps({"error": f"Drug not found: {drug_id}"})
    return json.dumps(result, indent=2)


@mcp.tool()
def get_stats() -> str:
    """Get database statistics (counts of drugs, classes, targets, approvals, biomarkers)."""
    store = _get_store()
    stats = {
        "drugs": len(store.drug_by_id),
        "drug_classes": len(store.drugClass_by_id),
        "targets": len(store.target_by_id),
        "approvals": len(store.approval_by_id),
        "biomarkers": len(store.biomarker_by_id),
    }
    return json.dumps(stats, indent=2)


def run_stdio(data_dir: str = "./data") -> None:
    """Run the MCP server over stdio transport."""
    import asyncio
    global data_store
    data_store = NCTPOTDataStore(data_dir=data_dir)
    asyncio.run(mcp.run_stdio_async())


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="NCT-POT MCP Server")
    parser.add_argument("--data-dir", default="./data", help="Path to TSV data directory")
    args = parser.parse_args()

    run_stdio(data_dir=args.data_dir)
