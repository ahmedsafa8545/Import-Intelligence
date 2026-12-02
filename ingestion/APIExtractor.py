import os, json, time, requests
from datetime import datetime, timezone
import logging
import os, glob
from sqlalchemy import create_engine, text

class APIExtractor:
    def __init__(self, URL, start_year, end_year):
        self.URL = URL
        self.start_year = start_year
        self.end_year = end_year
    
    
    def load_bronze(self, table_name, data_directory):
            engine = create_engine(f"postgresql+psycopg://postgres:{os.environ['POSTGRES_PASSWORD']}@db:5432/postgres")
    
            with engine.begin() as conn:
                conn.execute(text("CREATE SCHEMA IF NOT EXISTS bronze"))
                conn.execute(text(f"CREATE TABLE IF NOT EXISTS bronze.{table_name} (file TEXT, payload JSONB)"))
                conn.execute(text(f"TRUNCATE bronze.{table_name}"))  # avoids duplicates on reruns

                for path in sorted(glob.glob(f"{data_directory}/*.json")):  # one file per year
                    with open(path) as f:
                        payload = f.read()
                    conn.execute(text(f"INSERT INTO bronze.{table_name} VALUES (:f, CAST(:p AS JSONB))"),
                                    {"f": path, "p": payload})
                    logging.info(f"Loaded {path} into bronze.{table_name}")