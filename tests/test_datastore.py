"""Tests for NCTPOTDataStore."""

import pytest

from nct_pot.datastore import NCTPOTDataStore


class TestDataLoading:
    def test_loads_all_tables(self, data_store: NCTPOTDataStore):
        assert len(data_store.tables) == 14
        assert data_store.tables["drug"].shape[0] == 3
        assert data_store.tables["drugTarget"].shape[0] == 2

    def test_empty_directory(self, empty_data_store: NCTPOTDataStore):
        assert empty_data_store.tables["drug"].empty
        assert len(empty_data_store.drug_by_id) == 0


class TestDrugSearch:
    def test_search_by_name(self, data_store: NCTPOTDataStore):
        results = data_store.search_drugs("Test Drug One")
        assert len(results) == 1
        assert results[0].id == "DRUG-TEST-001"

    def test_search_by_synonym(self, data_store: NCTPOTDataStore):
        results = data_store.search_drugs("TD1")
        assert len(results) == 1
        assert results[0].id == "DRUG-TEST-001"

    def test_search_case_insensitive(self, data_store: NCTPOTDataStore):
        results = data_store.search_drugs("test drug one")
        assert len(results) == 1

    def test_search_limit(self, data_store: NCTPOTDataStore):
        results = data_store.search_drugs("Test", limit=2)
        assert len(results) == 2

    def test_search_no_match(self, data_store: NCTPOTDataStore):
        results = data_store.search_drugs("NonExistent")
        assert len(results) == 0


class TestTargetSearch:
    def test_search_by_target_symbol(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_target("KRAS")
        assert len(results) == 2
        drug_ids = {r.drug.id for r in results}
        assert drug_ids == {"DRUG-TEST-001", "DRUG-TEST-003"}

    def test_search_by_target_name(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_target("EGFR")
        assert len(results) == 2
        drug_ids = {r.drug.id for r in results}
        assert drug_ids == {"DRUG-TEST-002", "DRUG-TEST-003"}

    def test_search_no_match(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_target("BRAF")
        assert len(results) == 0


class TestDrugClassSearch:
    def test_search_by_class_name(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_drug_class("Kinase inhibitor")
        assert len(results) == 2
        drug_ids = {r.drug.id for r in results}
        assert drug_ids == {"DRUG-TEST-001", "DRUG-TEST-003"}

    def test_search_partial_match(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_drug_class("antibody")
        assert len(results) == 1
        assert results[0].drug.id == "DRUG-TEST-002"

    def test_search_no_match(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_drug_class("NonExistent")
        assert len(results) == 0


class TestBiomarkerSearch:
    def test_search_by_biomarker_symbol(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_biomarker("KRAS")
        assert len(results) == 1
        assert results[0]["approval_id"] == "DPAP-TEST-001"

    def test_search_by_variant(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_biomarker("G12C")
        assert len(results) == 1

    def test_search_with_cancer_type(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_biomarker("KRAS", cancer_type="NSCLC")
        assert len(results) == 1

    def test_search_cancer_type_filter_no_match(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_biomarker("KRAS", cancer_type="BLCA")
        assert len(results) == 0

    def test_search_no_match(self, data_store: NCTPOTDataStore):
        results = data_store.search_by_biomarker("BRAF")
        assert len(results) == 0


class TestCombinationSearch:
    def test_search_combinations(self, data_store: NCTPOTDataStore):
        result = data_store.search_combinations("Kinase inhibitor", "Monoclonal antibody")
        assert result["class1"] == "Kinase inhibitor"
        assert result["class2"] == "Monoclonal antibody"
        assert result["total_combinations"] == 2


class TestDrugDetails:
    def test_get_drug_details(self, data_store: NCTPOTDataStore):
        details = data_store.get_drug_details("DRUG-TEST-001")
        assert details is not None
        assert details["drug"]["id"] == "DRUG-TEST-001"
        assert len(details["drug_classes"]) == 1
        assert len(details["targets"]) == 1

    def test_get_drug_details_not_found(self, data_store: NCTPOTDataStore):
        details = data_store.get_drug_details("DRUG-NOT-FOUND")
        assert details is None


class TestIndexes:
    def test_drug_by_id_index(self, data_store: NCTPOTDataStore):
        assert "DRUG-TEST-001" in data_store.drug_by_id
        assert data_store.drug_by_id["DRUG-TEST-001"].name == "Test Drug One"

    def test_drug_by_name_index(self, data_store: NCTPOTDataStore):
        assert "test drug one" in data_store.drug_by_name

    def test_target_by_symbol_index(self, data_store: NCTPOTDataStore):
        assert "KRAS" in data_store.target_by_symbol
        assert data_store.target_by_symbol["KRAS"].name == "KRAS"
