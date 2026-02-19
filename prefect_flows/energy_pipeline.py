# prefect_flows/energy_pipeline.py
import os
import sys
import logging
import subprocess
from prefect import flow, task
from typing import Literal

sys.path.append("/opt/project")  # noqa: E402
from ingestion.eia_client import fetch_eia_data
from ingestion.fastapi_client import fetch_fastapi_data 
from ingestion.postgres_client import save_to_postgres

logging.basicConfig(level=logging.INFO)


# ---------------------------
# Tasks
# ---------------------------


@task(name="pytest_run")
def run_pytest():
    print("⚡ Running API tests via pytest...")
    env = os.environ.copy()
    env["PYTHONPATH"] = "/opt/project" 
    # runs pytest in api container folder
    subprocess.run(["pytest", "api/tests/"], cwd="/opt/project",
                   env=env, check=True)


@task(name='dbt_tests')
def run_dbt_tests():
    """Run dbt data quality tests"""
    logging.info("⚡ Running dbt tests...")
    subprocess.run(
        ["dbt", "test", "--profiles-dir", "/root/.prefect/dbt"],
        cwd="/root/.prefect/dbt",
        check=True
    )
    logging.info("✅ dbt tests completed")


@task
def generate_report():
    """Generate automated report (Jupyter Notebook / Excel)"""
    logging.info("⚡ Generating report...")
    report_path = "reports/energy_report_output.ipynb"
    subprocess.run(
        ["papermill", "reports/energy_report.ipynb", report_path,   "-k", "python3"],
        cwd="/opt/project",
        check=True
    )
    logging.info(f"✅ Report generated: {report_path}")


# ---------------------------
# Flows
# ---------------------------

@task(name='raw_fetch_and_save_dataset',retries=3, retry_delay_seconds=10)
def fetch_and_save(df_fetcher, table_name, schema="raw"):
    """Fetch data and save to Postgres"""
    df = df_fetcher()
    if df.empty:
        logging.warning(f"No data returned for {table_name}")
        return None
    save_to_postgres(df, table_name, schema=schema)
    logging.info(f"✅ Saved {len(df)} rows to {schema}.{table_name}")
    return table_name


@task(name='dbt_transform_models')
def run_dbt(target_model=None):
    """Run dbt transformations"""
    cmd = ["dbt", "run", "--profiles-dir", "/root/.prefect/dbt"]
    if target_model:
        cmd.extend(["--select", target_model])
    logging.info(f"⚡ Running dbt: {' '.join(cmd)}")
    subprocess.run(cmd, cwd="/root/.prefect/dbt", check=True)
    logging.info("✅ dbt run completed")


@task(name='seed_dbt')
def run_dbt_seed():
    """Run dbt seeds to populate mapping tables"""
    logging.info("⚡ Running dbt seeds...")
    subprocess.run(
        ["dbt", "seed", "--profiles-dir", "/root/.prefect/dbt"],
        cwd="/root/.prefect/dbt",
        check=True
    )
    logging.info("✅ dbt seed completed")


# ---------------------------
# Flows
# ---------------------------
@flow(name="Energy Data Flow")
def energy_data_flow(source: Literal["eia", "fastapi", "both"] = "both"):
    """
    Unified flow for energy data:
    - source="eia" -> fetch only EIA data (daily)
    - source="fastapi" -> fetch only FastAPI data (every 3 min)
    - source="both" -> fetch both (if needed)

    Unified flow: data-driven orchestration
    1. Fetch raw data from APIs
    2. Save to Postgres raw schema
    3. Build silver tables
    4. Build analytics tables
    5. Generate report
    """

    eia_table = None
    fastapi_table = None

    if source in ["eia", "both"]:
        eia_table = fetch_and_save(fetch_eia_data, "raw_eia_energy")

    if source in ["fastapi", "both"]:
        fastapi_table = fetch_and_save(fetch_fastapi_data, "raw_api_energy")


    # -------------------
    # Only run dbt silver if raw tables exist
    # -------------------
    if eia_table or fastapi_table:
        run_pytest()
        run_dbt_seed()
        run_dbt("silver+") 
        run_dbt_tests()
    else:
        logging.warning("""No raw data available. 
                        Skipping silver & analytics transformations.""")
        return

    # -------------------
    # Run analytics if silver tables exist
    # -------------------
    run_dbt("analytics+")
    
    # -------------------
    # Generate report if analytics tables created
    # -------------------
    generate_report()


if __name__ == "__main__":
    energy_data_flow()