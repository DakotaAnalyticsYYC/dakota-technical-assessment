import os
import logging
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from tenacity import retry, stop_after_attempt, wait_fixed
from dotenv import load_dotenv
import json

load_dotenv()

logging.basicConfig(level=logging.INFO)

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_DB = os.getenv("POSTGRES_DB", "energy_analytics")
POSTGRES_USER = os.getenv("POSTGRES_USER", "dakota_user")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "password")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")


def get_connection():
    """Create PostgreSQL connection"""
    return psycopg2.connect(
        host=POSTGRES_HOST,
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        port=POSTGRES_PORT
    )


@retry(stop=stop_after_attempt(5), wait=wait_fixed(5))
def save_to_postgres(
    df: pd.DataFrame,
    table_name: str,
    schema: str = "raw",
    mode: str = "json"  # options: "json" or "typed"
):
    """
    Save DataFrame to PostgreSQL table

    :param df: pandas DataFrame
    :param table_name: name of the table to write
    :param schema: schema in Postgres (default: "raw")
    :param mode: "json" -> store full JSON payload
                 "typed" -> flatten columns and store as TEXT
    """

    if df.empty:
        logging.warning(f"No data to save for table {table_name}")
        return

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(f"CREATE SCHEMA IF NOT EXISTS {schema};")

        full_table_name = f"{schema}.{table_name}"

        if mode == "json":
            # Store entire row as JSON
            df_json = df.to_dict(orient="records")
            # Create table if not exists
            create_table_query = f"""
            CREATE TABLE IF NOT EXISTS {full_table_name} (
                id SERIAL PRIMARY KEY,
                raw_json JSONB,
                fetched_at TIMESTAMP DEFAULT now()
            );
            """
            cursor.execute(create_table_query)

            # Insert data
            values = [(json.dumps(record),) for record in df_json]

            insert_query = f"""
            INSERT INTO {full_table_name} (raw_json) VALUES %s
            """
            execute_values(cursor, insert_query, values)

        elif mode == "typed":
            # Flatten columns
            columns = df.columns.tolist()
            column_defs = ", ".join([f"{col} TEXT" for col in columns])

            create_table_query = f"""
            CREATE TABLE IF NOT EXISTS {full_table_name} (
                {column_defs}
            );
            """
            cursor.execute(create_table_query)

            # Insert data
            values = df.astype(str).values.tolist()
            insert_query = f"""
            INSERT INTO {full_table_name} ({', '.join(columns)}) VALUES %s
            """
            execute_values(cursor, insert_query, values)

        else:
            raise ValueError("mode must be either 'json' or 'typed'")

        conn.commit()
        logging.info(f"✅ Saved {len(df)} records to {full_table_name} in mode '{mode}'")

    except Exception as e:
        logging.error(f"❌ Failed to save data to Postgres: {e}")
        raise

    finally:
        if conn:
            conn.close()
