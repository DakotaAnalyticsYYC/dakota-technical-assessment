import os
import requests
import pandas as pd
import logging
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)

EIA_API_KEY = os.getenv("EIA_API_KEY", "")

if not EIA_API_KEY:
    raise ValueError(
        "EIA_API_KEY not set. Please configure it in your .env file."
    )
PARAMS = {
    "frequency": "monthly",
    "data[0]": "value",
    "sort[0][column]": "period",
    "sort[0][direction]": "desc",
    "offset": 0,
    "length": 5000,
    "api_key": EIA_API_KEY,
}

EIA_URL = os.getenv("EIA_URL", "https://api.eia.gov/v2/totalenergy/data")


class RateLimitException(Exception):
    """Raised when an API request is throttled (HTTP 429)."""
    pass


@retry(
    retry=retry_if_exception_type((requests.RequestException, RateLimitException)),
    wait=wait_exponential(multiplier=2, min=5, max=60),
    stop=stop_after_attempt(5),)
def fetch_eia_data():
    try:
        response = requests.get(EIA_URL, params=PARAMS, timeout=30)
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 10))
            logging.warning(f" Rate limit hit. Retrying after {retry_after}s")
            raise RateLimitException(f"Rate limit exceeded, wait {retry_after}s")
        
        if response.status_code == 401:
            raise ValueError("""EIA_API_KEY invalid: received 401 Unauthorized
                                from EIA API""")
        if response.status_code == 403:
            raise ValueError("""EIA_API_KEY invalid or forbidden: received 403
                                from EIA API""")

        response.raise_for_status()
        data = response.json()
        if "response" in data and "data" in data["response"]:
            df = pd.DataFrame(data["response"]["data"])
            logging.info(f"✅ Fetched {len(df)} EIA records")
            return df
        else:
            logging.warning("No EIA data returned")
            return pd.DataFrame()
    except requests.RequestException as e:
        logging.error(f" EIA fetch error: {e}")
        raise 
