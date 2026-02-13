# Hospital Data ETL Pipeline with Apache Airflow

## Overview
This project implements an Extract, Transform, Load (ETL) pipeline for hospital records using Apache Airflow. The pipeline is designed to extract data from a source, transform it, and load it into a PostgreSQL database. This setup provides a robust and scalable solution for managing and processing healthcare data.

## Technologies Used
-   **Apache Airflow:** For orchestrating and scheduling the ETL workflows.
-   **Docker & Docker Compose:** For containerizing the Airflow environment and its dependencies.
-   **Python:** For implementing the ETL logic and data processing.
-   **PostgreSQL:** As the target database for storing processed hospital records.

## Project Structure

-   `airflow/`: Contains all the necessary files for setting up and running Apache Airflow.
    -   `docker-compose.yaml`: Defines the Airflow services (webserver, scheduler, worker, PostgreSQL, Redis).
    -   `Dockerfile`: Custom Dockerfile for Airflow, if any specific dependencies are needed.
    -   `requirements.txt`: Python dependencies for the Airflow environment.
    -   `dags/`: Stores the Airflow DAGs (Directed Acyclic Graphs) that define the ETL workflows.
        -   `etl_hospital_pipeline.py`: The main Airflow DAG for the hospital data ETL process.
    -   `config/`: Configuration files for Airflow.
        -   `airflow.cfg`: Airflow's main configuration file.
    -   `logs/`: Airflow task logs.
    -   `plugins/`: Custom Airflow plugins.
-   `hospital_records/`: Contains the core Python logic for the ETL process.
    -   `adapter/`: Database adapters (e.g., `postgres.py` for PostgreSQL interactions).
    -   `dags/`: (Potentially contains local DAG definitions or helper scripts, though the main DAG is in `airflow/dags`).
    -   `data/`: Placeholder for raw or processed data files.
    -   `interface/`: Defines interfaces for database interactions and use cases.
        -   `database.py`: Database connection and interaction logic.
        -   `usecase.py`: Defines abstract use cases for ETL operations.
    -   `usecase/`: Implements the concrete ETL use cases.
        -   `etl_data_hospital.py`: Contains the core logic for extracting, transforming, and loading hospital data.
        -   `export_data.py`: Logic for exporting data, if applicable.
-   `.sql/`: Directory for SQL scripts, potentially for database schema creation or initial data loading.
-   `requirements.txt`: Project-wide Python dependencies.
-   `exclude.txt`: Files or patterns to exclude from certain operations.

## Setup and Installation

1.  **Prerequisites:**
    -   Docker Desktop installed and running.
    -   Git installed.

2.  **Clone the Repository:**
    ```bash
    git clone <repository_url>
    cd airflow_rplus
    ```

3.  **Set up Airflow Environment:**
    Navigate to the `airflow` directory:
    ```bash
    cd airflow
    ```
    Build and start the Docker containers:
    ```bash
    docker-compose up --build -d
    ```
    This command will:
    -   Build the Docker images (if not already built).
    -   Start the Airflow webserver, scheduler, worker, PostgreSQL database, and Redis.
    -   The `-d` flag runs the containers in detached mode.

4.  **Initialize Airflow Database (if first time setup):**
    You might need to initialize the Airflow database. Check the Airflow documentation for the exact command, but it's typically run inside one of the Airflow containers:
    ```bash
    docker exec -it <airflow_container_id_or_name> airflow db init
    ```
    You can find the container ID/name using `docker ps`.

5.  **Create an Airflow User:**
    ```bash
    docker exec -it <airflow_container_id_or_name> airflow users create \
        --username admin \
        --firstname Admin \
        --lastname User \
        --role Admin \
        --email admin@example.com \
        -p admin
    ```
    (You can change the username, password, and email as needed.)

## Usage

1.  **Access Airflow UI:**
    Once the Docker containers are running, you can access the Airflow UI by navigating to `http://localhost:8080` in your web browser. Log in with the credentials you created (e.g., `admin`/`admin`).

2.  **Unpause and Trigger DAG:**
    -   In the Airflow UI, you should see the `hospital_data_etl_pipeline` DAG listed.
    -   Toggle the DAG to "On" (unpause it).
    -   You can manually trigger the DAG by clicking the "Play" button next to it, or wait for its scheduled run.

3.  **Monitor DAG Runs:**
    -   Monitor the progress of your ETL pipeline in the Airflow UI. You can view task logs, Gantt charts, and graph views to understand the execution flow and troubleshoot any issues.

## ETL Process Overview

The `hospital_data_etl_pipeline.py` DAG orchestrates the following high-level steps:

1.  **Extract:** Data is extracted from a source (e.g., CSV files, another database, API). The specific extraction logic is implemented within the `hospital_records/usecase/etl_data_hospital.py` module.
2.  **Transform:** The extracted raw data undergoes various transformations, such as cleaning, normalization, aggregation, and enrichment, to prepare it for loading. This logic is also handled in `hospital_records/usecase/etl_data_hospital.py`.
3.  **Load:** The transformed data is then loaded into the target PostgreSQL database. The `hospital_records/adapter/postgres.py` and `hospital_records/interface/database.py` modules manage the database connection and insertion operations.

## Key Files

-   `airflow/dags/etl_hospital_pipeline.py`: The main Airflow DAG definition.
-   `hospital_records/usecase/etl_data_hospital.py`: Contains the core ETL logic (extract, transform, load functions).
-   `hospital_records/adapter/postgres.py`: Handles interactions with the PostgreSQL database.
-   `hospital_records/interface/database.py`: Defines the database interface.

This README provides a comprehensive guide to understanding, setting up, and running the Hospital Data ETL Pipeline project.