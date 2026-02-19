# Reports

Generate automated reports from the analytics data.

## Requirements

Create relevant reports of your choice, below are some examples, points for creativity (spin up Metabase and reports there?):

1. **Excel Report** - Metrics dashboard with charts and tables
2. **Jupyter Notebook** - Exploratory analysis with visualizations
3. **PDF Report** - Executive summary

## What We're Looking For

- Automated generation (triggered by orchestrator)
- Meaningful insights and visualizations
- Professional presentation
- Reproducible outputs

The reports should demonstrate the value of your data pipeline.

## Instructions - Dakota Energy Pipeline

This project runs a complete energy analytics pipeline using Docker and Prefect.

## Prerequisites

- Windows (or WSL/Git Bash)  
- Docker & Docker Compose installed  
- Python installed (for optional local testing)  

## Setup

1. Copy `.env.example` to `.env`.
2. Fill in required environment variables in .env (API keys), generate a key here - https://api.eia.gov/v2/total-energy/data/
3. Make sure `Docker` is running.

## Running the pipeline


All steps — cleaning old containers, building images, starting containers, running the Prefect pipeline, executing dbt tests, and generating reports — are handled automatically by run.bat.

```bat
.\run.bat
