"""Tests for FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient

from nct_pot.api import app
from nct_pot.datastore import NCTPOTDataStore


@pytest.fixture
def client(fixture_dir) -> TestClient:
    # Override the global data_store in api.py
    from nct_pot import api as api_module
    api_module.data_store = NCTPOTDataStore(data_dir=str(fixture_dir))
    return TestClient(app)


class TestRoot:
    def test_root(self, client: TestClient):
        response = client.get("/")
        assert response.status_code == 200
        assert response.json()["message"] == "NCT-POT Drugs API"


class TestSearchDrugs:
    def test_search_by_name(self, client: TestClient):
        response = client.get("/search/drugs?q=Test%20Drug%20One")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["results"][0]["id"] == "DRUG-TEST-001"

    def test_search_no_match(self, client: TestClient):
        response = client.get("/search/drugs?q=NonExistent")
        assert response.status_code == 200
        assert response.json()["count"] == 0

    def test_search_limit(self, client: TestClient):
        response = client.get("/search/drugs?q=Test&limit=2")
        assert response.status_code == 200
        assert response.json()["count"] == 2


class TestSearchTarget:
    def test_search_by_target(self, client: TestClient):
        response = client.get("/search/target/KRAS")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 2
        assert data["target"] == "KRAS"

    def test_search_no_match(self, client: TestClient):
        response = client.get("/search/target/BRAF")
        assert response.status_code == 200
        assert response.json()["count"] == 0


class TestSearchDrugClass:
    def test_search_by_class(self, client: TestClient):
        response = client.get("/search/drug-class/Kinase%20inhibitor")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 2

    def test_search_no_match(self, client: TestClient):
        response = client.get("/search/drug-class/NonExistent")
        assert response.status_code == 200
        assert response.json()["count"] == 0


class TestSearchBiomarker:
    def test_search_by_biomarker(self, client: TestClient):
        response = client.get("/search/biomarker?biomarker=KRAS")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["biomarker"] == "KRAS"

    def test_search_with_cancer_type(self, client: TestClient):
        response = client.get("/search/biomarker?biomarker=KRAS&cancer_type=NSCLC")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1

    def test_search_cancer_filter_no_match(self, client: TestClient):
        response = client.get("/search/biomarker?biomarker=KRAS&cancer_type=BLCA")
        assert response.status_code == 200
        assert response.json()["count"] == 0


class TestSearchCombinations:
    def test_combinations(self, client: TestClient):
        response = client.get("/search/combinations?class1=Kinase%20inhibitor&class2=Monoclonal%20antibody")
        assert response.status_code == 200
        data = response.json()
        assert data["total_combinations"] == 2


class TestDrugDetails:
    def test_get_drug(self, client: TestClient):
        response = client.get("/drug/DRUG-TEST-001")
        assert response.status_code == 200
        data = response.json()
        assert data["drug"]["id"] == "DRUG-TEST-001"

    def test_get_drug_not_found(self, client: TestClient):
        response = client.get("/drug/DRUG-NOT-FOUND")
        assert response.status_code == 404


class TestStats:
    def test_stats(self, client: TestClient):
        response = client.get("/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["drugs"] == 3
        assert data["drug_classes"] == 2
        assert data["targets"] == 2
