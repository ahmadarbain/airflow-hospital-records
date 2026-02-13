from __future__ import annotations

import pendulum # Recommended for defining start_date
from airflow.models.dag import DAG
from airflow.operators.python import PythonOperator

# --- CORRECTED IMPORT ---
# This imports the `run_etl_process` function, which is the actual entry point
# defined in your `hospital_records/usecase/etl_data_hospital.py` script
from hospital_records.usecase.etl_data_hospital import run_etl_process

# Define the DAG
with DAG(
    dag_id="hospital_data_etl_pipeline",
    # --- MANDATORY: Add start_date for the DAG ---
    start_date=pendulum.datetime(2023, 1, 1, tz="UTC"),
    description='ETL pipeline for hospital data, including general info, inpatient charges, and outpatient charges.',
    schedule=None,  # Set to None for manual triggering, or use a cron schedule like "0 0 * * *" for daily
    catchup=False,  # Set to False to prevent backfilling old runs
    tags=["hospital", "etl", "data_load"],
) as dag:
    # Task to run the data loading script
    load_data = PythonOperator(
        task_id="etl_hospital_data",
        # --- CORRECTED PYTHON CALLABLE ---
        # This now correctly calls the `run_etl_process` function
        python_callable=run_etl_process
    )