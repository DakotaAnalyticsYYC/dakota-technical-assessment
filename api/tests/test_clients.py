import pytest
from unittest.mock import patch
from ingestion.fastapi_client import fetch_fastapi_data
from ingestion.eia_client import fetch_eia_data
import pandas as pd


# Mock the requests.get call
@patch("ingestion.fastapi_client.requests.get")
def test_fetch_fastapi_enrichment(mock_get):
    # Define fake API response
    fake_response = [
        {
            "energy": "FASTAPI",
            "msn": "AVTCPUS",
            "sector": "Biofuels",
            "energy_category": "Transportation",
            "period": "2026-01",
            "user_id": "uuid-123",
            "created_at": "2026-02-17 12:00:00"
        }
    ]

    # Configure the mock to return the fake response
    mock_get.return_value.json.return_value = fake_response
    mock_get.return_value.raise_for_status = lambda: None

    # Call the client function
    result = fetch_fastapi_data()
    
    assert isinstance(result, pd.DataFrame)
    assert len(result) == 1

    # Assertions
    assert len(result) == 1
    row = result.iloc[0]
    assert row['msn'] == "AVTCPUS"
    assert row['energy_category'] == "Transportation"


@patch("ingestion.fastapi_client.requests.get")
def test_fetch_fastapi_enrichment_empty(mock_get):
    # Configure the mock to return empty list
    mock_get.return_value.json.return_value = []
    mock_get.return_value.raise_for_status = lambda: None

    # Call the client function
    result = fetch_fastapi_data()

    # Assertions
    assert isinstance(result, pd.DataFrame)
    assert result.empty  # DataFrame should be empty


@patch("ingestion.eia_client.requests.get")
def test_fetch_eia_data_success(mock_get):
    # Fake API response
    fake_response = {
        "response": {
            "data": [
                {
                    "msn": "AVTCPUS",
                    "period": "2026-01",
                    "value": 123.45,
                    "unit": "GWh",
                    "seriesDescription": "This is a test series"
                }
            ]
        }
    }

    # Configure mock
    mock_get.return_value.json.return_value = fake_response
    mock_get.return_value.raise_for_status = lambda: None

    # Call function
    df = fetch_eia_data()

    # Assertions
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert df.iloc[0]["msn"] == "AVTCPUS"
    assert df.iloc[0]["value"] == 123.45


@patch("ingestion.eia_client.requests.get")
def test_fetch_eia_data_empty(mock_get):
    # Fake API response missing 'data'
    fake_response = {"response": {}}

    # Configure mock
    mock_get.return_value.json.return_value = fake_response
    mock_get.return_value.raise_for_status = lambda: None

    # Call function
    df = fetch_eia_data()

    # Assertions
    assert isinstance(df, pd.DataFrame)
    assert df.empty
