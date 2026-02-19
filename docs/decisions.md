# Key Technical Decisions

This document explains the key technical choices made while building the energy analytics pipeline, including alternatives considered and rationale.

## Workflow Orchestrations

### Chosen: Prefect


Alternatives considered: Airflow, Dagster

Why Prefect:


 - Prefect is lightweight, easy to set up locally, and works well with Docker. It allows defining pipelines in pure Python, which makes debugging and testing straightforward. 
  - Flexible scheduling for different ingestion frequencies (daily EIA, frequent FastAPI).


Trade-offs:

 - Fewer enterprise features than Airflow (e.g., complex DAG scheduling, rich UI monitoring).
 - Some advanced scheduling patterns are less mature.
 - Best suited for medium-scale pipelines where simplicity and Python-native flows are prioritized.

## Database

Chosen: PostgreSQL

Alternatives considered: MySQL, SQLite, NoSQL (MongoDB, DynamoDB)

PostgreSQL is reliable, production-grade, and works well with dbt and Docker. It supports schemas, and scalable storage. It also integrates easily with Python using psycopg2.

## Containerization

Chosen: Docker + Docker Compose

Alternatives considered: Local environment setup, Kubernetes

Why Docker:

Docker ensures reproducible environments and simplifies running multiple services such as:

PostgreSQL,
Prefect,
FastAPI,
dbt,
Jupyter

Docker Compose allows starting the full pipeline with a single command.

Trade-offs:

Slight overhead in setup and debugging. 

## Data Ingestion

Chosen: FastAPI + Prefect

FastAPI provides a clean API layer to simulate or fetch data. Prefect orchestrates ingestion, transformation, and testing in a structured workflow.

This enables:

- Automated ingestion of EIA and synthetic enrichment data

- Structured logging for all pipeline steps

- Retry handling for API failures (using tenacity)

- Pipeline monitoring and task-level visibility in Prefect

- Integration of dbt for transformation, testing, and analytics tables

- Automated report generation using Jupyter notebooks

- Optional API testing via pytest within the pipeline

Implementation notes:

- FastAPI endpoints return synthetic enrichment data with expected columns 

- Prefect tasks handle fetching, saving to Postgres, running dbt seeds, transformations, tests, and report generation

- Error handling included for empty API responses and missing columns

- Containerized Docker environment ensures reproducible pipeline runs

- Pytest integrated in the pipeline to validate API data models

Trade-offs & Alternatives to be Considered:


 - Could implement more sophisticated synthetic data generation, e.g., sector-wise distributions or correlated energy metrics.

 - Could integrate FastAPI dependency injection and Pydantic models more strictly for validation.

 - Could separate test execution from the main flow, but embedding pytest in Prefect provides automated validation on every run.

Improvements:

 - Add Uvicorn process management to automatically start FastAPI inside Prefect or Docker, improving startup consistency.

 - Add more realistic synthetic enrichment data, e.g., seasonal trends or statistical correlations with EIA data.

 - Add additional health-check endpoints for API and DB connectivity.

## dbt Transformation Layer

**Chosen:** dbt models with layered architecture (Raw → Silver → Gold)

- **Implementation Details:**
  - Raw tables are ingested via Prefect tasks (`fetch_and_save`) into PostgreSQL `raw` schema.
  - Silver tables are generated using dbt models after data cleaning and enrichment.
  - Gold/analytics tables are built on top of silver tables to support reporting and business analytics.
  - dbt seeds populate mapping/reference tables used in transformations.
  - dbt tests enforce data quality checks:
    - `not_null` on critical columns
    - `unique` constraints on identifiers
  - dbt documentation (`schema.yml`) provides lineage and column-level descriptions.

- **Trade-offs:**
  - Incremental models can reduce runtime but need careful handling of keys and partitions.
  - Full pipeline run may take longer on first build due to seed and model execution.

- **Opportunities / Improvements:**
  - Could implement more complex transformations like:
    - Sector-wise aggregations
    - Time-series rolling calculations
    - Correlation metrics with EIA data
  - Incremental models could be added for larger datasets to improve efficiency.
  - Could add automated snapshotting for historical data.
  - More extensive dbt tests could be added for anomaly detection.

- **Why Medallion Architecture:**
  - Clear separation between raw ingestion, cleaned/validated silver, and aggregated gold tables.
  - Makes it easier to monitor quality and trace issues back to source.
  - Simplifies building reports and downstream analytics.

- **Integration Notes:**
  - Prefect orchestrates dbt runs after raw ingestion.
  - dbt seeds, models, and tests are all executed within the same flow.
 
