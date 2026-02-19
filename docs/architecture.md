# Energy Analytics Pipeline Architecture

## 1. System Overview
This system ingests energy data from multiple sources (EIA – total energy consolidated across all sources, and FastAPI synthetic enrichment data), performs cleaning and enrichment, stores it in PostgreSQL, runs transformations with dbt, and generates automated reports.  
The goal is to have a modular, reproducible, and scalable pipeline that can handle new energy sources and transformations without major rewrites.

## 2. Technology Stack
| Component                | Technology           | Purpose |
|--------------------------|--------------------|---------|
| API / Enrichment         | FastAPI            | Serve synthetic energy data |
| Workflow Orchestration   | Prefect            | Schedule, orchestrate pipelines, and handle retries |
| Data Storage             | PostgreSQL         | Store raw and transformed datasets with relational integrity |
| Transformation Layer     | dbt (dbt-core, dbt-postgres) | Clean, transform, test, and version datasets |
| Reporting                | Jupyter / Papermill | Automated reports, notebooks, and dashboards |
| Dependency Management    | pip + requirements.txt | Reproducible Python environments |
| Containerization         | Docker, Docker Compose | Deployment, isolation, and environment consistency |
| Logging & Monitoring     | Prefect logs + PostgreSQL logs | Track pipeline runs, errors, and performance |

## 3. Data Flow
1. **EIA API ingestion** – Prefect runs a daily batch to fetch EIA total energy data → stored in PostgreSQL raw table (`raw_eia_energy`).  
2. **FastAPI enrichment** – Prefect runs a frequent ingestion pipeline to fetch synthetic enrichment data → stored in PostgreSQL raw table (`raw_api_energy`).  
3. **Data transformations** – dbt runs to clean, deduplicate, and merge raw tables → produce analytics-ready / silver-layer tables. (`eia_energy_clean`, `api_energy_clean`) 
4. **Reporting** – Jupyter notebooks executed via Papermill generate `.ipynb` and `.html` reports automatically, stored for sharing and historical tracking.  
5. **Optional dashboards** – In the future, connect to BI tools (e.g., Metabase or Superset) directly to visualize dbt models.  

## 4. Scalability Considerations
- **Data volume growth**: PostgreSQL schemas are separated (raw vs analytics) to isolate high-frequency writes from analytics queries. Indexes on `date` and `source_id` allow efficient querying as tables grow.  
- **Parallel ingestion**: Prefect allows running multiple flows in parallel; new sources can be added without blocking existing pipelines.  
- **Transformations**: dbt models are modular. Adding new transformations or models doesn’t require touching the old ones.  
- **Containerization**: Docker ensures consistent environments across dev, staging, and prod. Scaling workers horizontally is straightforward if pipelines need more throughput.  
- **Monitoring & Alerts**: Prefect logs + database health checks help catch failures quickly. Alerts can be added via email or Slack for critical pipeline failures.  

## 5. Future Enhancements
- Introduce versioned datasets (e.g., `eia_raw_total_energy_v1`) for traceability.  
- Add a caching layer for frequent API requests to reduce load.  
- Implement incremental dbt models and snapshots for better performance with growing datasets.  
- Set up automated deployment (CI/CD) using GitHub Actions or GitLab pipelines.  
