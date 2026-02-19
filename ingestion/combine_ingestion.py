import pandas as pd
from ingestion.eia_client import fetch_eia_data
from ingestion.fastapi_client import fetch_fastapi_data
import logging


def fetch_all_sources():
    try:
        eia_df = fetch_eia_data()
    except Exception as e:
        logging.error(f"EIA fetch failed: {e}")
        eia_df = pd.DataFrame()

    try:
        fastapi_df = fetch_fastapi_data()
    except Exception as e:
        logging.error(f"FastAPI fetch failed: {e}")
        fastapi_df = pd.DataFrame()

    # Combine
    combined_df = pd.concat([eia_df, fastapi_df], ignore_index=True)
    logging.info(f"✅ Total combined records: {len(combined_df)}")
    return combined_df
