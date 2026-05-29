
"""
NCT-POT Drugs Search API
========================
A searchable API endpoint for the NCT Precision Oncology Thesaurus Drugs dataset.

Prerequisites:
    pip install fastapi uvicorn pandas

Data Setup:
    Download TSV files from: https://github.com/TMO-HD/NCT-POT/tree/main/drugs
    Place them in: ./data/ directory

Usage:
    # Start API server
    uvicorn nct_pot_api:app --host 0.0.0.0 --port 8000

    # Or use CLI
    python nct_pot_api.py --search-drug "sotorasib"
    python nct_pot_api.py --search-target "KRAS"
    python nct_pot_api.py --search-biomarker "KRAS G12C" --cancer "Lung"
"""

import pandas as pd
import json
import argparse
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class Drug:
    id: str
    name: str
    synonyms: Optional[str] = None
    usage: Optional[str] = None
    id_ncit: Optional[str] = None
    def_ncit: Optional[str] = None

@dataclass
class DrugClass:
    id: str
    name: str
    domain: Optional[str] = None
    basket: Optional[str] = None
    subbasket: Optional[str] = None
    targetFamily: Optional[str] = None
    chemStructure: Optional[str] = None

@dataclass
class DrugTarget:
    id: str
    name: str
    class_: Optional[str] = None  # 'protein', 'fusion_protein', 'isoform'
    ids_hgncGene: Optional[str] = None
    symbol_hgncGene: Optional[str] = None
    proteinGeneMutation: Optional[str] = None
    id_isoform: Optional[str] = None

@dataclass
class Approval:
    id: str
    authority: Optional[str] = None  # 'fda', 'ema'
    date: Optional[str] = None

@dataclass
class ApprovalBiomarker:
    id: str
    name: Optional[str] = None
    originOfVariant_id_seqOnt: Optional[str] = None
    functionalEffect_id_seqOnt: Optional[str] = None
    structuralVariant_id_seqOnt: Optional[str] = None
    symbol_geneHgnc: Optional[str] = None
    fused_symbol_geneHgnc: Optional[str] = None
    proteinAlteringVariant: Optional[str] = None

@dataclass
class SearchResult:
    drug: Drug
    drug_classes: List[DrugClass]
    targets: List[DrugTarget]
    approvals: List[Dict[str, Any]]
    biomarkers: List[ApprovalBiomarker]

# ============================================================================
# DATA LOADER
# ============================================================================

class NCTPOTDataStore:
    """Loads and indexes NCT-POT Drugs TSV files for fast searching."""

    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.tables = {}
        self._load_all()
        self._build_indexes()

    def _load_tsv(self, filename: str) -> pd.DataFrame:
        filepath = self.data_dir / filename
        if not filepath.exists():
            # Return empty DataFrame with expected columns if file missing
            return pd.DataFrame()
        return pd.read_csv(filepath, sep='\t', dtype=str, keep_default_na=False)

    def _load_all(self):
        """Load all relational tables."""
        table_files = {
            'drug': 'drug.tsv',
            'drugClass': 'drugClass.tsv',
            'drugTarget': 'drugTarget.tsv',
            'drugProduct': 'drugProduct.tsv',
            'approval': 'approval.tsv',
            'approvalBiomarker': 'approvalBiomarker.tsv',
            'manufacturer': 'manufacturer.tsv',
            'drug_drugClass': 'drug_drugClass.tsv',
            'drug_drugTarget': 'drug_drugTarget.tsv',
            'drug_drugProduct': 'drug_drugProduct.tsv',
            'drugClass_drugTarget': 'drugClass_drugTarget.tsv',
            'approval_oncotree': 'approval_oncotree.tsv',
            'approval_approvalBiomarker': 'approval_approvalBiomarker.tsv',
            'drugProduct_manufacturer': 'drugProduct_manufacturer.tsv'
        }

        for key, filename in table_files.items():
            self.tables[key] = self._load_tsv(filename)
            print(f"Loaded {key}: {len(self.tables[key])} rows")

    def _build_indexes(self):
        """Build lookup dictionaries for fast querying."""
        self.drug_by_id = {}
        self.drug_by_name = {}
        self.target_by_id = {}
        self.target_by_symbol = {}
        self.drugClass_by_id = {}
        self.approval_by_id = {}
        self.biomarker_by_id = {}

        # Index drugs
        if not self.tables['drug'].empty:
            for _, row in self.tables['drug'].iterrows():
                drug = Drug(
                    id=row.get('id', ''),
                    name=row.get('name', ''),
                    synonyms=row.get('synonyms') if 'synonyms' in row else None,
                    usage=row.get('usage') if 'usage' in row else None,
                    id_ncit=row.get('id@ncit') if 'id@ncit' in row else None,
                    def_ncit=row.get('def@ncit') if 'def@ncit' in row else None
                )
                self.drug_by_id[drug.id] = drug
                self.drug_by_name[drug.name.lower()] = drug
                if drug.synonyms:
                    for syn in drug.synonyms.split(','):
                        self.drug_by_name[syn.strip().lower()] = drug

        # Index targets
        if not self.tables['drugTarget'].empty:
            for _, row in self.tables['drugTarget'].iterrows():
                target = DrugTarget(
                    id=row.get('id', ''),
                    name=row.get('name', ''),
                    class_=row.get('class') if 'class' in row else None,
                    ids_hgncGene=row.get('ids_hgncGene') if 'ids_hgncGene' in row else None,
                    symbol_hgncGene=row.get('symbol_hgncGene') if 'symbol_hgncGene' in row else None,
                    proteinGeneMutation=row.get('proteinGeneMutation') if 'proteinGeneMutation' in row else None,
                    id_isoform=row.get('id_isoform') if 'id_isoform' in row else None
                )
                self.target_by_id[target.id] = target
                if target.symbol_hgncGene:
                    self.target_by_symbol[target.symbol_hgncGene.upper()] = target
                self.target_by_symbol[target.name.upper()] = target

        # Index drug classes
        if not self.tables['drugClass'].empty:
            for _, row in self.tables['drugClass'].iterrows():
                dc = DrugClass(
                    id=row.get('id', ''),
                    name=row.get('name', ''),
                    domain=row.get('domain') if 'domain' in row else None,
                    basket=row.get('basket') if 'basket' in row else None,
                    subbasket=row.get('subbasket') if 'subbasket' in row else None,
                    targetFamily=row.get('targetFamily') if 'targetFamily' in row else None,
                    chemStructure=row.get('chemStructure') if 'chemStructure' in row else None
                )
                self.drugClass_by_id[dc.id] = dc

        # Index approvals
        if not self.tables['approval'].empty:
            for _, row in self.tables['approval'].iterrows():
                app = Approval(
                    id=row.get('id', ''),
                    authority=row.get('authority') if 'authority' in row else None,
                    date=row.get('date') if 'date' in row else None
                )
                self.approval_by_id[app.id] = app

        # Index biomarkers
        if not self.tables['approvalBiomarker'].empty:
            for _, row in self.tables['approvalBiomarker'].iterrows():
                bio = ApprovalBiomarker(
                    id=row.get('id', ''),
                    name=row.get('name') if 'name' in row else None,
                    originOfVariant_id_seqOnt=row.get('originOfVariant_id@seqOnt') if 'originOfVariant_id@seqOnt' in row else None,
                    functionalEffect_id_seqOnt=row.get('functionalEffect_id@seqOnt') if 'functionalEffect_id@seqOnt' in row else None,
                    structuralVariant_id_seqOnt=row.get('structuralVariant_id@seqOnt') if 'structuralVariant_id@seqOnt' in row else None,
                    symbol_geneHgnc=row.get('symbol_geneHgnc') if 'symbol_geneHgnc' in row else None,
                    fused_symbol_geneHgnc=row.get('fused_symbol_geneHgnc') if 'fused_symbol_geneHgnc' in row else None,
                    proteinAlteringVariant=row.get('proteinAlteringVariant') if 'proteinAlteringVariant' in row else None
                )
                self.biomarker_by_id[bio.id] = bio

    # ========================================================================
    # SEARCH METHODS
    # ========================================================================

    def search_drugs(self, query: str, limit: int = 20) -> List[Drug]:
        """Fuzzy search drugs by name or synonym."""
        query_lower = query.lower()
        results = []

        for name, drug in self.drug_by_name.items():
            if query_lower in name:
                if drug not in results:
                    results.append(drug)
            if len(results) >= limit:
                break

        # Also search NCIT definitions
        for drug in self.drug_by_id.values():
            if drug.def_ncit and query_lower in drug.def_ncit.lower():
                if drug not in results:
                    results.append(drug)
            if len(results) >= limit:
                break

        return results[:limit]

    def search_by_target(self, target_symbol: str) -> List[SearchResult]:
        """Find all drugs targeting a specific gene/protein (e.g., 'KRAS', 'EGFR')."""
        target_symbol = target_symbol.upper()
        results = []

        # Find target IDs matching the symbol
        target_ids = []
        for tid, target in self.target_by_id.items():
            if (target.symbol_hgncGene and target.symbol_hgncGene.upper() == target_symbol) or \
               (target.name.upper() == target_symbol):
                target_ids.append(tid)

        if not target_ids:
            return results

        # Find drugs linked to these targets
        dd_target = self.tables['drug_drugTarget']
        if not dd_target.empty:
            drug_ids = dd_target[dd_target['id_drugTarget'].isin(target_ids)]['id_drug'].unique()

            for did in drug_ids:
                result = self._build_drug_result(did)
                if result:
                    results.append(result)

        return results

    def search_by_drug_class(self, class_name: str) -> List[SearchResult]:
        """Find drugs by drug class (e.g., 'checkpoint inhibitor', 'tyrosine kinase inhibitor')."""
        query_lower = class_name.lower()
        class_ids = []

        for cid, dc in self.drugClass_by_id.items():
            if query_lower in dc.name.lower():
                class_ids.append(cid)

        if not class_ids:
            return []

        dd_class = self.tables['drug_drugClass']
        results = []

        if not dd_class.empty:
            drug_ids = dd_class[dd_class['id_drugClass'].isin(class_ids)]['id_drug'].unique()
            for did in drug_ids:
                result = self._build_drug_result(did)
                if result:
                    results.append(result)

        return results

    def search_by_biomarker(self, biomarker_query: str, cancer_type: Optional[str] = None) -> List[Dict]:
        """
        Search by biomarker (e.g., 'KRAS G12C', 'BRAF V600E').
        Optionally filter by cancer type (Oncotree code or name).
        """
        query_upper = biomarker_query.upper()
        matching_biomarker_ids = []

        for bid, bio in self.biomarker_by_id.items():
            match = False
            if bio.name and query_upper in bio.name.upper():
                match = True
            if bio.symbol_geneHgnc and query_upper in bio.symbol_geneHgnc.upper():
                match = True
            if bio.proteinAlteringVariant and query_upper in bio.proteinAlteringVariant.upper():
                match = True
            if match:
                matching_biomarker_ids.append(bid)

        if not matching_biomarker_ids:
            return []

        # Find approvals linked to these biomarkers
        app_bio = self.tables['approval_approvalBiomarker']
        approval_ids = []

        if not app_bio.empty:
            approval_ids = app_bio[app_bio['id_approvalBiomarker'].isin(matching_biomarker_ids)]['id_approval'].unique()

        # Get approval details and linked drugs
        results = []
        for app_id in approval_ids:
            approval_row = self.tables['approval'][self.tables['approval']['id'] == app_id]
            if approval_row.empty:
                continue

            # Find oncotree (cancer type) info
            app_tree = self.tables['approval_oncotree']
            cancer_types = []
            if not app_tree.empty:
                tree_rows = app_tree[app_tree['id_approval'] == app_id]
                cancer_types = tree_rows['code_oncotree'].tolist()

            # Filter by cancer type if specified
            if cancer_type:
                cancer_found = any(cancer_type.upper() in ct.upper() for ct in cancer_types)
                if not cancer_found:
                    continue

            # Find drug linked to this approval (through drugProduct or direct)
            # This requires joining through the relational structure
            result = {
                'approval_id': app_id,
                'authority': approval_row.iloc[0].get('authority'),
                'date': approval_row.iloc[0].get('date'),
                'biomarkers': [asdict(self.biomarker_by_id[bid]) for bid in matching_biomarker_ids 
                              if bid in self.biomarker_by_id],
                'cancer_types': cancer_types
            }
            results.append(result)

        return results

    def search_combinations(self, class1: str, class2: str) -> List[Dict]:
        """
        Find drugs suitable for combination trials.
        Example: checkpoint inhibitor + FGFR2 inhibitor
        """
        drugs1 = self.search_by_drug_class(class1)
        drugs2 = self.search_by_drug_class(class2)

        # Return structured combination info
        return {
            'class1': class1,
            'class2': class2,
            'drugs_class1': [asdict(r.drug) for r in drugs1],
            'drugs_class2': [asdict(r.drug) for r in drugs2],
            'total_combinations': len(drugs1) * len(drugs2),
            'note': 'Cross-reference with clinical trial databases (ClinicalTrials.gov) for active trials'
        }

    def _build_drug_result(self, drug_id: str) -> Optional[SearchResult]:
        """Build a complete SearchResult for a drug ID by joining all tables."""
        if drug_id not in self.drug_by_id:
            return None

        drug = self.drug_by_id[drug_id]

        # Get drug classes
        drug_classes = []
        dd_class = self.tables['drug_drugClass']
        if not dd_class.empty:
            class_ids = dd_class[dd_class['id_drug'] == drug_id]['id_drugClass'].unique()
            for cid in class_ids:
                if cid in self.drugClass_by_id:
                    drug_classes.append(self.drugClass_by_id[cid])

        # Get targets
        targets = []
        dd_target = self.tables['drug_drugTarget']
        if not dd_target.empty:
            target_ids = dd_target[dd_target['id_drug'] == drug_id]['id_drugTarget'].unique()
            for tid in target_ids:
                if tid in self.target_by_id:
                    targets.append(self.target_by_id[tid])

        # Get approvals (need to join through drugProduct or direct links)
        approvals = []
        # Simplified: in real implementation, join through drug_drugProduct -> approval

        # Get biomarkers
        biomarkers = []

        return SearchResult(
            drug=drug,
            drug_classes=drug_classes,
            targets=targets,
            approvals=approvals,
            biomarkers=biomarkers
        )

    def get_drug_details(self, drug_id: str) -> Optional[Dict]:
        """Get complete details for a specific drug."""
        result = self._build_drug_result(drug_id)
        if not result:
            return None

        return {
            'drug': asdict(result.drug),
            'drug_classes': [asdict(dc) for dc in result.drug_classes],
            'targets': [asdict(t) for t in result.targets],
            'approvals': result.approvals,
            'biomarkers': [asdict(b) for b in result.biomarkers]
        }


# ============================================================================
# FASTAPI APPLICATION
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
# CLI ENTRYPOINT
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description="NCT-POT Drugs CLI Search")
    parser.add_argument("--data-dir", default="./data", help="Path to TSV data directory")
    parser.add_argument("--search-drug", help="Search drugs by name")
    parser.add_argument("--search-target", help="Search drugs by target gene/protein")
    parser.add_argument("--search-class", help="Search drugs by drug class")
    parser.add_argument("--search-biomarker", help="Search by biomarker")
    parser.add_argument("--cancer-type", help="Filter biomarker search by cancer type")
    parser.add_argument("--drug-id", help="Get details for specific drug ID")
    parser.add_argument("--server", action="store_true", help="Start FastAPI server")
    parser.add_argument("--host", default="0.0.0.0", help="Server host")
    parser.add_argument("--port", type=int, default=8000, help="Server port")
    parser.add_argument("--limit", type=int, default=20, help="Result limit")

    args = parser.parse_args()

    if args.server:
        uvicorn.run(app, host=args.host, port=args.port)
        return

    # Initialize store
    store = NCTPOTDataStore(data_dir=args.data_dir)

    if args.search_drug:
        results = store.search_drugs(args.search_drug, args.limit)
        print(json.dumps([asdict(r) for r in results], indent=2))

    elif args.search_target:
        results = store.search_by_target(args.search_target)
        print(json.dumps([
            {"drug": asdict(r.drug), "targets": [asdict(t) for t in r.targets]}
            for r in results
        ], indent=2))

    elif args.search_class:
        results = store.search_by_drug_class(args.search_class)
        print(json.dumps([
            {"drug": asdict(r.drug), "classes": [asdict(c) for c in r.drug_classes]}
            for r in results
        ], indent=2))

    elif args.search_biomarker:
        results = store.search_by_biomarker(args.search_biomarker, args.cancer_type)
        print(json.dumps(results, indent=2))

    elif args.drug_id:
        result = store.get_drug_details(args.drug_id)
        print(json.dumps(result, indent=2))

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
