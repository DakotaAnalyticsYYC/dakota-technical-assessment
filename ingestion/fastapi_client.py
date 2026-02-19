import os
import requests
import pandas as pd
import logging
from tenacity import retry, wait_fixed, stop_after_attempt, retry_if_exception_type

logging.basicConfig(level=logging.INFO)

FASTAPI_URL = os.getenv("FASTAPI_URL", "http://api:8000/enrichment/energy")


class RateLimitException(Exception):
    """Raised when FastAPI responds with HTTP 429 Too Many Requests"""
    pass


@retry(
    retry=retry_if_exception_type((requests.RequestException, RateLimitException)),
    wait=wait_fixed(5),
    stop=stop_after_attempt(3),
)
def fetch_fastapi_data():
    """
    Fetch synthetic enrichment energy data from FastAPI
    """
    expected_columns = ["energy", "msn", "sector",
                        "energy_category", "period",
                        "user_id", "created_at"]

    try:
        response = requests.get(FASTAPI_URL, timeout=30)
        if response.status_code == 429:
            logging.warning("Rate limit hit. Retrying...")
            raise RateLimitException("HTTP 429: Too Many Requests")
        
        response.raise_for_status()
        data = response.json()
        logging.info(f"Fetched {len(data)} records from FastAPI")

        df = pd.DataFrame(data)

        if df.empty:
            logging.warning("No data returned from FastAPI")
            return pd.DataFrame(columns=expected_columns)

        # Ensure all expected columns exist
        missing_cols = [col for col in expected_columns
                        if col not in df.columns]
        if missing_cols:
            logging.warning(f"""Missing columns in FastAPI
                             response: {missing_cols}""")
            for col in missing_cols:
                df[col] = None  # Fill missing columns with None

        df = df[expected_columns]
        return df

    except requests.RequestException as e:
        logging.error(f"Error fetching FastAPI data: {e}")
        return pd.DataFrame()

