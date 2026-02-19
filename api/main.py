from fastapi import FastAPI
from fastapi import HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime, timedelta
import random
import os
import pandas as pd
import uuid

app = FastAPI(title="Dakota Energy Enrichment API")
BASE_DIR = os.path.dirname(os.path.abspath(__file__)) 
MAPPING_FILE = os.path.join(BASE_DIR, "data", "msn_mapping.csv")

# Load mapping once at startup
mapping_df = pd.read_csv(MAPPING_FILE)


class EnergyEnrichment(BaseModel):
    energy: str
    msn: str
    sector: str
    energy_category: str

    period: str            # YYYY-MM → aligns with EIA
    user_id: str           # allows aggregation

    created_at: str        # ingestion timestamp



@app.get("/health")
def health_check():
    return {"status": "ok", "service": "FastAPI Enrichment API"}


@app.get("/enrichment/energy", response_model=List[EnergyEnrichment])
def get_energy_enrichment():

    enrichment = []

    now = datetime.now()

    created_at = now.strftime("%Y-%m-%d %H:%M:%S")

    # simulate number of users per energy type
    for _, row in mapping_df.iterrows():

        # generate random number of users per MSN
        num_users = random.randint(5, 50)

        for _ in range(num_users):
            random_days = random.randint(0, 365)
            random_date = now - timedelta(days=random_days)
            period = random_date.strftime("%Y-%m")

            enrichment.append(
                EnergyEnrichment(
                    energy="FASTAPI",
                    msn=row["fastapi_msn"],
                    sector=row["sector"],
                    energy_category=row["energy_category"],
                    period=period,
                    user_id=str(uuid.uuid4()),
                    created_at=created_at
                )
            )

    return enrichment


@app.get("/msn_mapping")
def get_msn_mapping():

    return mapping_df.to_dict(orient="records")


# Get mapping for one FASTAPI MSN
@app.get("/msn_mapping/{fastapi_msn}")
def get_mapping(fastapi_msn: str):
    result = mapping_df[mapping_df["fastapi_msn"] == fastapi_msn]
    if result.empty:
        raise HTTPException(status_code=404, detail="MSN not found")
    return result.to_dict(orient="records")[0]
