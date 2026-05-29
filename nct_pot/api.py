"""FastAPI application for NCT-POT Drugs."""

from typing import Optional
from dataclasses import asdict

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from nct_pot.datastore import NCTPOTDataStore
from nct_pot.models import SearchResult

# Import MCP server for optional SSE mount
try:
    from nct_pot.mcp_server import mcp as _mcp
    _HAS_MCP = True
except Exception:
    _HAS_MCP = False

# ============================================================================

app = FastAPI(
    title="NCT-POT Drugs API",
    description="Search endpoint for NCT Precision Oncology Thesaurus Drugs",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize data store (lazy loading or startup event)
data_store: Optional[NCTPOTDataStore] = None

@app.on_event("startup")
async def load_data():
    global data_store
    data_store = NCTPOTDataStore(data_dir="./data")

@app.get("/")
async def root():
    return {"message": "NCT-POT Drugs API", "docs": "/docs"}

@app.get("/search/drugs")
async def search_drugs(q: str = Query(..., description="Drug name or synonym"), 
                       limit: int = 20):
    """Search drugs by name or synonym."""
    if not data_store:
        raise HTTPException(status_code=503, detail="Data not loaded")
    results = data_store.search_drugs(q, limit)
    return {"query": q, "count": len(results), "results": [asdict(r) for r in results]}

@app.get("/search/target/{target_symbol}")
async def search_by_target(target_symbol: str):
    """Find all drugs targeting a specific gene/protein (e.g., KRAS, EGFR, ALK)."""
    if not data_store:
        raise HTTPException(status_code=503, detail="Data not loaded")
    results = data_store.search_by_target(target_symbol)
    return {
        "target": target_symbol,
        "count": len(results),
        "results": [
            {
                "drug": asdict(r.drug),
                "drug_classes": [asdict(dc) for dc in r.drug_classes],
                "targets": [asdict(t) for t in r.targets]
            }
            for r in results
        ]
    }

@app.get("/search/drug-class/{class_name}")
async def search_by_drug_class(class_name: str):
    """Find drugs by class (e.g., 'checkpoint inhibitor', 'tyrosine kinase inhibitor')."""
    if not data_store:
        raise HTTPException(status_code=503, detail="Data not loaded")
    results = data_store.search_by_drug_class(class_name)
    return {
        "class": class_name,
        "count": len(results),
        "results": [
            {
                "drug": asdict(r.drug),
                "drug_classes": [asdict(dc) for dc in r.drug_classes],
                "targets": [asdict(t) for t in r.targets]
            }
            for r in results
        ]
    }

@app.get("/search/biomarker")
async def search_by_biomarker(
    biomarker: str = Query(..., description="Biomarker name (e.g., KRAS G12C, BRAF V600E)"),
    cancer_type: Optional[str] = Query(None, description="Cancer type (Oncotree code or name)")
):
    """Search approved indications by biomarker and optional cancer type."""
    if not data_store:
        raise HTTPException(status_code=503, detail="Data not loaded")
    results = data_store.search_by_biomarker(biomarker, cancer_type)
    return {"biomarker": biomarker, "cancer_type": cancer_type, "count": len(results), "results": results}

@app.get("/search/combinations")
async def search_combinations(
    class1: str = Query(..., description="First drug class (e.g., PD1 inhibitor)"),
    class2: str = Query(..., description="Second drug class (e.g., FGFR2 inhibitor)")
):
    """Find drug combinations for trial design."""
    if not data_store:
        raise HTTPException(status_code=503, detail="Data not loaded")
    return data_store.search_combinations(class1, class2)

@app.get("/drug/{drug_id}")
async def get_drug_details(drug_id: str):
    """Get complete details for a specific drug by ID."""
    if not data_store:
        raise HTTPException(status_code=503, detail="Data not loaded")
    result = data_store.get_drug_details(drug_id)
    if not result:
        raise HTTPException(status_code=404, detail="Drug not found")
    return result

@app.get("/stats")
async def get_stats():
    """Get database statistics."""
    if not data_store:
        raise HTTPException(status_code=503, detail="Data not loaded")
    return {
        "drugs": len(data_store.drug_by_id),
        "drug_classes": len(data_store.drugClass_by_id),
        "targets": len(data_store.target_by_id),
        "approvals": len(data_store.approval_by_id),
        "biomarkers": len(data_store.biomarker_by_id)
    }


# ============================================================================
# MCP SSE Endpoint
# ============================================================================

if _HAS_MCP:
    app.mount("/mcp", _mcp.sse_app())
