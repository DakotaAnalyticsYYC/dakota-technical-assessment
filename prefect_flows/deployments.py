import sys
sys.path.insert(0, '/root/.prefect/flows')

from prefect import flow
from prefect.runner.storage import LocalStorage
from datetime import timedelta
from energy_pipeline import energy_data_flow

energy_data_flow.from_source(
    source="/root/.prefect/flows",
    entrypoint="energy_pipeline.py:energy_data_flow"
).deploy(
    name="daily_eia_flow",
    parameters={"source": "eia"},
    cron="0 2 * * *",
    work_queue_name="dakota",
    work_pool_name="dakota_pool"
)

energy_data_flow.from_source(
    source="/root/.prefect/flows",
    entrypoint="energy_pipeline.py:energy_data_flow"
).deploy(
    name="frequent_fastapi_flow",
    interval=timedelta(minutes=5),
    parameters={"source": "fastapi"},
    work_queue_name="dakota",
    work_pool_name="dakota_pool"
)