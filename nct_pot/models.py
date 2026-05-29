"""Data models for NCT-POT Drugs."""

from dataclasses import dataclass
from typing import List, Dict, Optional, Any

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
