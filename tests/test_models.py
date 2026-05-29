"""Tests for NCT-POT data models."""

from dataclasses import asdict

from nct_pot.models import Drug, DrugClass, DrugTarget, Approval, ApprovalBiomarker, SearchResult


class TestDrug:
    def test_drug_creation(self):
        drug = Drug(id="DRUG-001", name="Test Drug", usage="clinical")
        assert drug.id == "DRUG-001"
        assert drug.name == "Test Drug"
        assert drug.usage == "clinical"
        assert drug.synonyms is None
        assert drug.id_ncit is None

    def test_drug_asdict(self):
        drug = Drug(id="DRUG-001", name="Test Drug", synonyms="Syn1#Syn2")
        d = asdict(drug)
        assert d["id"] == "DRUG-001"
        assert d["synonyms"] == "Syn1#Syn2"
        assert d["usage"] is None


class TestDrugClass:
    def test_drug_class_creation(self):
        dc = DrugClass(id="DCLA-001", name="Kinase inhibitor", domain="antineoplastic")
        assert dc.name == "Kinase inhibitor"
        assert dc.domain == "antineoplastic"


class TestDrugTarget:
    def test_drug_target_creation(self):
        target = DrugTarget(id="DTAR-001", name="EGFR", class_="protein")
        assert target.name == "EGFR"
        assert target.class_ == "protein"


class TestApproval:
    def test_approval_creation(self):
        app = Approval(id="DPAP-001", authority="FDA", date="2023-01-01")
        assert app.authority == "FDA"
        assert app.date == "2023-01-01"


class TestApprovalBiomarker:
    def test_biomarker_creation(self):
        bio = ApprovalBiomarker(id="DABM-001", symbol_geneHgnc="KRAS", proteinAlteringVariant="G12C")
        assert bio.symbol_geneHgnc == "KRAS"
        assert bio.proteinAlteringVariant == "G12C"


class TestSearchResult:
    def test_search_result_creation(self):
        drug = Drug(id="DRUG-001", name="Test Drug")
        result = SearchResult(
            drug=drug,
            drug_classes=[],
            targets=[],
            approvals=[],
            biomarkers=[],
        )
        assert result.drug.name == "Test Drug"
