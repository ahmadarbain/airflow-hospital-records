
from __future__ import annotations
import sys
import os
import pendulum
from airflow.models.dag import DAG
from airflow.operators.python import PythonOperator

sys.path.append(os.path.join(os.path.dirname(__file__), '..')) 
sys.path.append("/opt/projects/hospital_records")
sys.path.append("/opt/projects")

from hospital_records.usecase.etl_data_hospital import run_etl_process_sync
from hospital_records.usecase.export_data import run_export_process_sync

with DAG(
    dag_id="hospital_data_etl_pipeline",
    start_date=pendulum.datetime(2023, 1, 1, tz="UTC"),
    description='ETL pipeline for hospital data, including general info, inpatient charges, and outpatient charges.',
    schedule=None,
    catchup=False,
    tags=["hospital", "etl", "data_load"],
) as dag:
    
    load_data = PythonOperator(
        task_id="etl_hospital_data",
        python_callable=run_etl_process_sync
    )

    export_data = PythonOperator(
        task_id="export_hospital_data",
        python_callable=run_export_process_sync
    )
