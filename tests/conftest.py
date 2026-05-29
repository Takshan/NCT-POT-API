"""Pytest fixtures for NCT-POT tests."""

import pytest
from pathlib import Path

from nct_pot.datastore import NCTPOTDataStore


@pytest.fixture
def fixture_dir() -> Path:
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def data_store(fixture_dir: Path) -> NCTPOTDataStore:
    return NCTPOTDataStore(data_dir=str(fixture_dir))


@pytest.fixture
def empty_data_store(tmp_path: Path) -> NCTPOTDataStore:
    return NCTPOTDataStore(data_dir=str(tmp_path))
