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

class _ExportHospitalRecords(UseCaseInterface):
    """Use Case for loading hospital records data into PostgreSQL database."""
    def __init__(self):
        
        OUTPUT_DIR = "./output"       
        os.makedirs(OUTPUT_DIR, exist_ok=True)

        credentials = {
            'host': os.getenv('DB_HOST', '127.0.0.1'),
            'port': int(os.getenv('DB_PORT', 5433)),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', 'root'),
            'db': os.getenv('DB_NAME', 'hospital_records')
        } 

        self.connection = PostgreSQL(credentials)

    async def run(self) -> None:
        logger.info(f"""Fetch data from database""")
        await self.connection.connect()
        await self.top_5_inpatient_california()
        await self.top_3_hospital_in_states()
        await self.cities_exceeded_50000_all_services()
        await self.unique_services_code()
        await self.connection.disconnect()

    async def top_5_inpatient_california(self) -> None:
        logger.info(f"""Fetch top 5 inpatient charges from california""")
        query = f"""
            SELECT
                H.HOSPITAL_NAME AS "HOSPITAL NAME",
                SUM(I.TOTAL_DISCHARGES) AS "TOTAL DISCARGES"
            FROM
                HOSPITALS H
            JOIN 
                INPATIENTCHARGES I ON
                H.PROVIDER_ID = I.PROVIDER_ID
            WHERE 
                H.STATE = 'CA'
                AND YEAR BETWEEN 2011 AND 2013
            GROUP BY
                HOSPITAL_NAME
            ORDER BY 
                "TOTAL DISCARGES" DESC
            LIMIT 5;"""
        
        column_names, data = await self.connection.get_query(query)
        df = pd.DataFrame(data, columns=column_names)
        return df.to_csv(f"./output/top_5_inpatient_california.csv", index=False) 

    async def top_3_hospital_in_states(self) -> None:
        logger.info(f"""Fetch Top 3 Hospitals in each State""")
        query = f"""
            WITH HOSPITALRANK AS (
                SELECT
                    H.STATE,
                    H.HOSPITAL_NAME,
                    AVG(IC.AVERAGE_TOTAL_PAYMENTS) AS AVERAGE_INPATIENT_PAYMENTS,
                    RANK() OVER (PARTITION BY H.STATE
                ORDER BY
                    AVG(IC.AVERAGE_TOTAL_PAYMENTS) DESC) AS RN
                FROM
                    HOSPITALS AS H
                JOIN
                        INPATIENTCHARGES AS IC ON
                    H.PROVIDER_ID = IC.PROVIDER_ID
                GROUP BY
                    H.STATE,
                    H.HOSPITAL_NAME
                )
                SELECT
                    STATE AS "STATE",
                    HOSPITAL_NAME AS "HOSPITAL NAME",
                    AVERAGE_INPATIENT_PAYMENTS AS "AVERAGE INPATIENT PAYMENTS",
                    RN AS "RANK"
                FROM
                    HOSPITALRANK
                WHERE
                    RN <= 3
                ORDER BY
                    STATE,
                    RN;"""

        column_names, data = await self.connection.get_query(query)
        df = pd.DataFrame(data, columns=column_names)
        return df.to_csv(f"./output/top_3_hospital_in_states.csv", index=False)
    
    async def cities_exceeded_50000_all_services(self) -> None:
        logger.info(f"""Cities that exceed $50,000 for all services""")
        query = f"""
            SELECT
                H.CITY AS "CITY",
                SUM(COALESCE(I.AVG_TOTAL_INPATIENT_PAYMENTS, 0) + COALESCE(O.AVG_TOTAL_OUTPATIENT_PAYMENTS, 0)) AS "COMBINED AVERAGE TOTAL PAYMENTS"
            FROM
                HOSPITALS AS H
            LEFT JOIN (
                SELECT
                    PROVIDER_ID,
                    AVG(AVERAGE_TOTAL_PAYMENTS) AS AVG_TOTAL_INPATIENT_PAYMENTS
                FROM
                    INPATIENTCHARGES
                WHERE
                    YEAR = 2013
                GROUP BY
                    PROVIDER_ID
            ) AS I ON
                H.PROVIDER_ID = I.PROVIDER_ID
            LEFT JOIN (
                SELECT
                    PROVIDER_ID,
                    AVG(AVERAGE_TOTAL_PAYMENTS) AS AVG_TOTAL_OUTPATIENT_PAYMENTS
                FROM
                    OUTPATIENTCHARGES
                WHERE
                    YEAR = 2013
                GROUP BY
                    PROVIDER_ID
            ) AS O ON
                H.PROVIDER_ID = O.PROVIDER_ID
            GROUP BY
                H.CITY
            HAVING 
                SUM(COALESCE(I.AVG_TOTAL_INPATIENT_PAYMENTS, 0) + COALESCE(O.AVG_TOTAL_OUTPATIENT_PAYMENTS, 0)) > 50000
            ORDER BY
                "COMBINED AVERAGE TOTAL PAYMENTS" DESC;"""
    
        column_names, data = await self.connection.get_query(query)
        df = pd.DataFrame(data, columns=column_names)
        return df.to_csv(f"./output/cities_exceeded_50000_all_services.csv", index=False)
    
    async def unique_services_code(self) -> None:
        logger.info(f"""Fetch unique_services_code""")
        query = f"""
            SELECT
                H.CITY AS "CITY",
                SUM(COALESCE(I.AVG_TOTAL_INPATIENT_PAYMENTS, 0) + COALESCE(O.AVG_TOTAL_OUTPATIENT_PAYMENTS, 0)) AS "COMBINED AVERAGE TOTAL PAYMENTS"
            FROM
                HOSPITALS AS H
            LEFT JOIN (
                SELECT
                    PROVIDER_ID,
                    AVG(AVERAGE_TOTAL_PAYMENTS) AS AVG_TOTAL_INPATIENT_PAYMENTS
                FROM
                    INPATIENTCHARGES
                WHERE
                    YEAR = 2013
                GROUP BY
                    PROVIDER_ID
            ) AS I ON
                H.PROVIDER_ID = I.PROVIDER_ID
            LEFT JOIN (
                SELECT
                    PROVIDER_ID,
                    AVG(AVERAGE_TOTAL_PAYMENTS) AS AVG_TOTAL_OUTPATIENT_PAYMENTS
                FROM
                    OUTPATIENTCHARGES
                WHERE
                    YEAR = 2013
                GROUP BY
                    PROVIDER_ID
            ) AS O ON
                H.PROVIDER_ID = O.PROVIDER_ID
            GROUP BY
                H.CITY
            HAVING 
                SUM(COALESCE(I.AVG_TOTAL_INPATIENT_PAYMENTS, 0) + COALESCE(O.AVG_TOTAL_OUTPATIENT_PAYMENTS, 0)) > 50000
            ORDER BY
                "COMBINED AVERAGE TOTAL PAYMENTS" DESC;"""
    
        column_names, data = await self.connection.get_query(query)
        df = pd.DataFrame(data, columns=column_names)
        return df.to_csv(f"./output/unique_services_code.csv", index=False)
    
async def run_export_process():
    etl_data_hospital = _ExportHospitalRecords()
    await etl_data_hospital.run()

def run_export_process_sync():
    asyncio.run(run_export_process())

# if __name__ == '__main__':
#     if platform.system() == "Windows":
#         asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
#     asyncio.run(run_export_process())