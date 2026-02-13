import os
import re
import warnings
import requests
import zipfile
import gdown
import asyncio
import pandas as pd
import platform
import sys
from loguru import logger
from dotenv import load_dotenv
from interface.usecase import UseCaseInterface
from adapter.postgres import PostgreSQL

load_dotenv()
warnings.filterwarnings("ignore")

class _DataLoadHospitalRecords(UseCaseInterface):
    """Use Case for loading hospital records data into PostgreSQL database."""
    def __init__(self):
        
        self.url = os.getenv('DATASET_URL')
        self.path = os.getenv('DATASET_PATH', './data')

        os.makedirs(self.path, exist_ok=True)

        credentials = {
            'host': os.getenv('DB_HOST', '127.0.0.1'),
            'port': int(os.getenv('DB_PORT', 5433)),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', 'root'),
            'db': os.getenv('DB_NAME', 'hospital_records')
        } 

        self.connection = PostgreSQL(credentials)

        self.hospital_general_info = os.path.join(self.path, 'hospital_general_info.csv')
        self.inpatient_charges_prefix = 'inpatient_charges_'
        self.outpatient_charges_prefix = 'outpatient_charges_'
        self.csv_suffix = ".csv"

    async def run(self) -> None:
        """Main method to execute the use case."""
        logger.info("Starting data load process for hospital records...")

        try:
            if self.url:
                logger.info(f"Downloading dataset from {self.url}...")
                self._download_dataset(self.url)
                logger.info("Dataset downloaded successfully.")
            else:
                logger.warning("No dataset URL provided. Skipping download.")

            await self.connection.connect()
            logger.info("Database connection established successfully.")

            await self.create_tables()
            await self.load_hospital_general_info()
            await self.load_inpatient_charges()
            await self.load_outpatient_charges()

        except Exception as e:
            logger.error(f"An error occurred during the data load process: {e}")
            raise 
        finally:
            await self.connection.disconnect()
            logger.info("Data load process completed successfully.")

    def _download_dataset(self, url: str) -> None:
        file_id = None
        file_id_match = re.search(r'/d/([a-zA-Z0-9_-]+)(?:/view)?', url)

        if file_id_match and file_id_match.group(1):
            file_id = file_id_match.group(1)
        
        local_zip_path = os.path.join(self.path, 'dataset.zip')
        logger.info(f"Downloading dataset from {file_id} to {local_zip_path}...")
        try:
            gdown.download(id=file_id, output=local_zip_path, quiet=False)
            logger.info(f'Downloaded to {local_zip_path}. Extracting')

            with zipfile.ZipFile(local_zip_path, 'r') as zip_ref:
                zip_ref.extractall(self.path)
                logger.info(f"Files extracted to {self.path}.")

        except gdown.exceptions.FileURLRetrievalError as e:
            print(f"gdown download error: {e}. This might be due to incorrect file ID, permissions, or a large file warning.")
            raise zipfile.BadZipFile(f"gdown failed to download valid ZIP: {e}") 
        except zipfile.BadZipFile: 
            print(f"Error: Downloaded file is not a valid ZIP file, even after gdown. {local_zip_path}. The downloaded content might be corrupted or not a ZIP.")
            raise
        except Exception as e:
            print(f"An unexpected error occurred during gdown download/extraction: {e}")
            raise
        finally:
            if os.path.exists(local_zip_path):
                os.remove(local_zip_path) # Clean up the temporary zip file
                print(f"Cleaned up temporary file: {local_zip_path}")

    async def create_tables(self) -> None:
        """Create necessary tables in the PostgreSQL database."""
        logger.info("Creating necessary tables in the database...")
        
        creare_tables_queries = f"""
            DROP TABLE IF EXISTS Hospitals CASCADE;
            DROP TABLE IF EXISTS InpatientCharges CASCADE;
            DROP TABLE IF EXISTS OutpatientCharges CASCADE;
            
            CREATE TABLE Hospitals (
                provider_id INT PRIMARY KEY,
                hospital_name VARCHAR(255),
                address VARCHAR(255),
                city VARCHAR(100),
                state VARCHAR(50),
                zip_code VARCHAR(20),
                county_name VARCHAR(100),
                phone_number VARCHAR(20),
                hospital_type VARCHAR(100),
                hospital_ownership VARCHAR(100),
                emergency_services BOOLEAN,
                meets_criteria_for_promoting_interoperability_of_ehrs BOOLEAN,
                hospital_overall_rating INT,
                hospital_overall_rating_footnote TEXT,
                mortality_group_measure_count INT,
                facility_mortaility_measures_count INT, 
                mortality_measures_better_count INT,
                mortality_measures_no_different_count INT,
                mortality_measures_worse_count INT,
                mortaility_group_footnote INT,
                mortality_group_footnote TEXT, 
                safety_measures_count INT,
                facility_care_safety_measures_count INT,
                safety_measures_better_count INT,
                safety_measures_no_different_count INT,
                safety_measures_worse_count INT,
                safety_group_footnote INT,
                readmission_measures_count INT,
                facility_readmission_measures_count INT,
                readmission_measures_better_count INT,
                readmission_measures_no_different_count INT,
                readmission_measures_worse_count INT,
                readmission_measures_footnote INT,
                patient_experience_measures_count INT,
                facility_patient_experience_measures_count INT,
                patient_experience_measures_footnote TEXT,
                timely_and_effective_care_measures_count INT,
                facility_timely_and_effective_care_measures_count INT,
                timely_and_effective_care_measures_footnote INT
                );
            
            CREATE TABLE InpatientCharges (
                inpatient_id SERIAL PRIMARY KEY,
                provider_id INT NOT NULL,
                provider_name VARCHAR(255), 
                drg_definition TEXT,
                total_discharges INT,
                average_covered_charges DECIMAL(15, 2),
                average_total_payments DECIMAL(15, 2),
                average_medicare_payments DECIMAL(15, 2),
                year INT NOT NULL,
                FOREIGN KEY (provider_id) REFERENCES Hospitals(provider_id)
            );

            CREATE TABLE OutpatientCharges (
                outpatient_id SERIAL PRIMARY KEY,
                provider_id INT NOT NULL,
                provider_name VARCHAR(255),
                apc TEXT,
                outpatient_services INT,
                average_estimated_submitted_charges DECIMAL(15, 2),
                average_total_payments DECIMAL(15, 2),
                year INT NOT NULL,
                FOREIGN KEY (provider_id) REFERENCES Hospitals(provider_id)
            );
        """
       
        await self.connection.execute_query(creare_tables_queries) # Using get_query to execute DDL
        print("Tables created successfully.")   

    async def load_hospital_general_info(self) -> None:
        """Load hospital general information into the Hospitals table."""
        logger.info("Loading hospital general information into the Hospitals table...")
        try:
            df = pd.read_csv(self.hospital_general_info, encoding='utf-8')

            df = df.where(pd.notna(df), None)
            df['hospital_overall_rating'] = pd.to_numeric(
                df['hospital_overall_rating'].replace('Not Available', 0), 
                errors='coerce'
            ).fillna(0).astype(int)  

            numeric_cols = [
                'provider_id', 'hospital_overall_rating','hospital_overall_rating_footnote', 'mortality_group_measure_count',
                'facility_mortaility_measures_count', 'mortality_measures_better_count',
                'mortality_measures_no_different_count', 'mortality_measures_worse_count',
                'mortaility_group_footnote','safety_measures_count', 'facility_care_safety_measures_count',
                'safety_measures_better_count', 'safety_measures_no_different_count',
                'safety_measures_worse_count', 'safety_group_footnote', 'readmission_measures_count',
                'facility_readmission_measures_count', 'readmission_measures_better_count',
                'readmission_measures_no_different_count', 'readmission_measures_footnote', 'readmission_measures_worse_count',
                'patient_experience_measures_count', 'facility_patient_experience_measures_count',
                'timely_and_effective_care_measures_count', 'facility_timely_and_effective_care_measures_count', 'timely_and_effective_care_measures_footnote'
            ]

            for col in numeric_cols:
                df[col] = pd.to_numeric(df[col], errors='coerce')
                if col in ['provider_id', 'hospital_overall_rating','hospital_overall_rating_footnote', 'mortality_group_measure_count',
                           'facility_mortaility_measures_count', 'mortality_measures_better_count',
                           'mortality_measures_no_different_count', 'mortality_measures_worse_count',
                           'mortaility_group_footnote','safety_measures_count', 'facility_care_safety_measures_count',
                           'safety_measures_better_count', 'safety_measures_no_different_count',
                           'safety_measures_worse_count', 'safety_group_footnote', 'readmission_measures_count',
                           'facility_readmission_measures_count', 'readmission_measures_better_count',
                           'readmission_measures_no_different_count', 'readmission_measures_worse_count', 'readmission_measures_footnote',
                           'patient_experience_measures_count', 'facility_patient_experience_measures_count',
                           'timely_and_effective_care_measures_count', 'facility_timely_and_effective_care_measures_count',
                           'timely_and_effective_care_measures_footnote']:
                    df[col] = df[col].fillna(0).astype(int) 
                else:
                    df[col] = df[col].where(df[col].notna(), None)
            
            df['emergency_services'] = df['emergency_services'].fillna(False) # Default to False if unknown
            df['meets_criteria_for_promoting_interoperability_of_ehrs'] = df['meets_criteria_for_promoting_interoperability_of_ehrs'].fillna(False)
            
            await self.connection.insert_data(df, 'Hospitals')
            logger.info('Hospital general information loaded successfully.')

            self.df_hospitals = df.copy()
        except FileNotFoundError:
            logger.error(f"File not found: {self.hospital_general_info}")
            raise 
        except Exception as e:
            logger.error(f"Error loading hospital general information: {e}")
            raise

    async def load_inpatient_charges(self) -> None:
        """Load inpatient charges data into the InpatientCharges table."""
        logger.info("Loading inpatient charges data into the InpatientCharges table...")

        inpatient_file = [f for f in os.listdir(self.path) if f.startswith(self.inpatient_charges_prefix) and f.endswith(self.csv_suffix)]

        if not inpatient_file:
            logger.warning(f"No inpatient charges files found in {self.path} matching prefix '{self.inpatient_charges_prefix}'.")
            return

        for filename in inpatient_file:
            filepath = os.path.join(self.path, filename)
            year_match = re.search(r'(\d{4})', filename)
            if year_match:
                year = int(year_match.group(1))
                logger.info(f'Loading data into InpatientCharges frpm {filepath} for year {year}')
                try:
                    df = pd.read_csv(filepath, encoding='utf-8')
                    df['year'] = year

                    valid_provider_ids = set(self.df_hospitals['provider_id'])  
                    df = df[df['provider_id'].isin(valid_provider_ids)]

                    expected_cols = ['provider_id', 'provider_name', 'drg_definition', 'total_discharges', 
                                    'average_covered_charges', 'average_total_payments', 'average_medicare_payments']
                    
                    missing_cols = [col for col in expected_cols if col not in df.columns]
                    if missing_cols:
                        logger.info(f"Warning: Missing columns in {filename}: {missing_cols}. Attempting to fill with None")
                        for col in missing_cols:
                            df[col] = None

                    df = df.where(pd.notna(df), None)

                    df['provider_id'] = pd.to_numeric(df['provider_id'], errors='coerce').fillna(0).astype(int)
                    df['total_discharges'] = pd.to_numeric(df['total_discharges'], errors='coerce').fillna(0).astype(int)
                    df['average_covered_charges'] = pd.to_numeric(df['average_covered_charges'], errors='coerce').fillna(0.0)
                    df['average_total_payments'] = pd.to_numeric(df['average_total_payments'], errors='coerce').fillna(0.0)
                    df['average_medicare_payments'] = pd.to_numeric(df['average_medicare_payments'], errors='coerce').fillna(0.0)
                    df['provider_name'] = df['provider_name'].astype(str).fillna('') # Ensure string, fill None with empty string
                    df['drg_definition'] = df['drg_definition'].astype(str).fillna('') # Ensure string, fill None with empty string

                    await self.connection.insert_data(df, "InpatientCharges")
                    logger.info(f"InpatientCharges data from {filename} loaded.")
                except FileNotFoundError:
                    logger.info(f"Error: {filepath} not found")
                    continue
                except Exception as e:
                    logger.info(f"Error loading inpatient charges data from {filepath}: {e}")
                    continue
            else:
                logger.info(f'Skipping {filename}: Could not extract year.')
            
    async def load_outpatient_charges(self) -> None:
        logger.info("Loading outpatient charges data into the InpatientCharges table...")
        outpatient_file = [f for f in os.listdir(self.path) if f.startswith(self.outpatient_charges_prefix) and f.endswith(self.csv_suffix)]
        
        if not outpatient_file:
            logger.warning(f"No inpatient charges files found in {self.path} matching prefix '{self.inpatient_charges_prefix}'.")
            return
        
        for filename in outpatient_file:
            filepath = os.path.join(self.path, filename)
            year_match = re.search(r'(\d{4})', filename)
            if year_match:
                year = int(year_match.group(1))
                logger.info(f'Loading data into InpatientCharges frpm {filepath} for year {year}')
                try: 
                    df = pd.read_csv(filepath, encoding='utf-8')
                    df['year'] = year

                    valid_provider_ids = set(self.df_hospitals['provider_id'])  
                    df = df[df['provider_id'].isin(valid_provider_ids)]

                    df = df.where(pd.notna(df), None)
                    df['provider_id'] = pd.to_numeric(df['provider_id'], errors='coerce').fillna(0).astype(int)
                    df['outpatient_services'] = pd.to_numeric(df['outpatient_services'], errors='coerce').fillna(0).astype(int)
                    df['average_estimated_submitted_charges'] = pd.to_numeric(df['average_estimated_submitted_charges'], errors='coerce').fillna(0.0)
                    df['average_total_payments'] = pd.to_numeric(df['average_total_payments'], errors='coerce').fillna(0.0)
                    
                    await self.connection.insert_data(df, "OutpatientCharges")
                    logger.info(f"OutpatientCharges data from {filename} loaded.")
                
                except FileNotFoundError:
                    logger.info(f"Error: {filepath} not found")
                    continue
                except Exception as e:
                    logger.info(f"Error loading outpatient charges data from {filepath}: {e}")
                    continue
            else:
                logger.info(f'Skipping {filename}: Could not extract year.')

async def run_etl_process():
    etl_data_hospital = _DataLoadHospitalRecords()
    await etl_data_hospital.run()

def run_etl_process_sync():
    asyncio.run(run_etl_process())

if __name__ == '__main__':
    if platform.system() == "Windows":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run_etl_process())