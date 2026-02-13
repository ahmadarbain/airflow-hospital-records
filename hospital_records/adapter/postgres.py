import os
import aiopg
import pandas as pd
from dotenv import load_dotenv
from interface.database import DatabaseInterface # Asumsi path ini benar

load_dotenv()

class _PostgreSQL(DatabaseInterface):
    def __init__(self, credentials: dict):
        self.host = credentials['host']
        self.port = credentials['port']
        self.user = credentials['user']
        self.password = credentials['password']
        self.db = credentials['db']
        self.connection = None 

    async def connect(self) -> None: 
        """PostgreSQL: open database connection pool"""
        dsn = f"dbname={self.db} user={self.user} password={self.password} host={self.host} port={self.port}"
        self.connection = await aiopg.create_pool(dsn, minsize=5, maxsize=20)
        print(f"Successfully connected to PostgreSQL database '{self.db}'.")

    async def get_query(self, query: str, params: tuple = ()) -> tuple[list, list]: # type: ignore
        """Executes a SELECT query and returns column names and fetched rows."""
        if not self.connection:
            raise ConnectionError("Database connection pool not established. Call connect() first.")
        
        async with self.connection.acquire() as conn: #
            async with conn.cursor() as curr:
                await curr.execute(query, params)
                column_names = [i[0] for i in curr.description]
                r = await curr.fetchall()
                return (column_names, list(r))

    async def execute_query(self, query: str, params: tuple = ()) -> None:
        """Executes a non-SELECT SQL query like CREATE, INSERT, UPDATE, DELETE."""
        if not self.connection:
            raise ConnectionError("Database connection pool not established. Call connect() first.")

        async with self.connection.acquire() as conn:
            async with conn.cursor() as curr:
                await curr.execute(query, params)   
    async def insert_data(self, df: pd.DataFrame, table: str) -> None:
        """
        Inserts DataFrame rows into the specified PostgreSQL table using executemany for efficiency.
        Handles column quoting and basic error logging.
        """
        if not self.connection:
            raise ConnectionError("Database connection pool not established. Call connect() first.")

        if df.empty:
            print(f"DataFrame for table '{table}' is empty, skipping insert.")
            return

        async with self.connection.acquire() as conn:
            async with conn.cursor() as curr:
                # Quote column names to handle potential SQL keywords or special characters
                cols = ", ".join([f'"{c}"' for c in df.columns.tolist()])
                values_placeholder = ", ".join(["%s"] * len(df.columns))
                
                on_conflict_clause = ""
                if table == "Hospitals":
                    on_conflict_clause = "ON CONFLICT (provider_id) DO NOTHING"
                
                query = f"INSERT INTO {table} ({cols}) VALUES ({values_placeholder}) {on_conflict_clause}"

                data_to_insert = [tuple(row) for row in df.values]

                try:
                    for row in data_to_insert:
                        await curr.execute(query, row)
                    print(f"Successfully inserted {len(data_to_insert)} rows into table '{table}'.")
                except Exception as e:
                    conn.rollback() # Rollback if any error occurs
                    print(f"Error inserting data into table '{table}': {e}")
                    raise e # Re-raise the exception to be handled by the caller
            
    async def disconnect(self) -> None:
        """PostgreSQL: close database connection pool"""
        if self.connection:
            self.connection.close() # Menutup pool koneksi
            await self.connection.wait_closed()
            print("PostgreSQL connection pool closed.")


def PostgreSQL(credentials: dict) -> DatabaseInterface:
    """Generate new PostgreSQL adapter class
    
    returns:
        DatabaseInterface: PostgreSQL class that implements Database interface
    """
    return _PostgreSQL(credentials)