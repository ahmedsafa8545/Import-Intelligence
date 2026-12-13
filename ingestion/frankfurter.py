import os, json, time, requests
from datetime import datetime, timezone
import logging
import os, glob
import pandas as pd
from requests.exceptions import ConnectionError, HTTPError
from APIExtractor import APIExtractor
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO)
class FrankfurterExtractor(APIExtractor):
    def __init__(self, URL, start_year, end_year):
        APIExtractor.__init__(self, URL, start_year, end_year)
        self.frames = []   # the dataframes built during extraction, kept for the bronze load

    def extract_data(self):
        os.makedirs("data_fx", exist_ok=True)
        logging.info("Data extraction started.")
        for year in range(self.start_year, self.end_year + 1):
            params = {"base": "usd", "quotes": "egp",
                        "from": f"{year}-01-01", "to": f"{year}-12-31"}
            logging.info(f"Fetching data for year: {year}")
            try:
                response = requests.get(self.URL, params=params)
                logging.info(f"Response status code for year {year}: {response.status_code}")
                response.raise_for_status()  # Raise an exception for HTTP errors
            except ConnectionError as con_err:
                logging.error(f"Connection error occurred for year {year}: {con_err}")
                continue  # Skip to the next iteration
            except HTTPError as http_err:
                logging.error(f"HTTP error occurred for year {year}: {http_err}")
                continue  # Skip to the next iteration

            if response.status_code == 200:
                records = response.json()
                logging.info(f"Records for year {year}: {len(records)}")

                if records:
                    extracted_at = datetime.now(timezone.utc).isoformat()
                    for row in records:
                        row["_ingested_at"] = extracted_at

                    df = pd.DataFrame(records)
                    df.to_csv(f"data_fx/{year}.csv", index=False)
                    self.frames.append(df)
                    logging.info(f"Saved {len(df)} rows to data_fx/{year}.csv")

            time.sleep(7)  # Sleep for 7 seconds to avoid hitting the API rate limit
        logging.info(f"Completed fetching data from {self.start_year} to {self.end_year}")

    def drop_bronze(self, table_name):
        # run this once, to replace the old (file, payload) table with the structured one
        engine = create_engine(f"postgresql+psycopg://postgres:{os.environ['POSTGRES_PASSWORD']}@db:5432/postgres")
        with engine.begin() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS bronze.{table_name}"))
        logging.info(f"Dropped bronze.{table_name}")

    def load_bronze(self, table_name, directory):
        engine = create_engine(f"postgresql+psycopg://postgres:{os.environ['POSTGRES_PASSWORD']}@db:5432/postgres")

        date_columns = {"date"}
        float_columns = {"rate"}

        # use the dataframes from extract_data, or the csv files if this is a reload on its own
        if self.frames:
            frames = self.frames
        else:
            paths = sorted(glob.glob(f"{directory}/*.csv"))
            if not paths:
                logging.warning("No data to load")
                return
            frames = [pd.read_csv(path) for path in paths]

        columns = []
        for frame in frames:
            for column in frame.columns:
                if column not in columns:
                    columns.append(column)

        definitions = []
        for column in columns:
            if column == "_ingested_at":
                column_type = "TIMESTAMPTZ"
            elif column in date_columns:
                column_type = "DATE"
            elif column in float_columns:
                column_type = "DOUBLE PRECISION"
            else:
                column_type = "TEXT"
            definitions.append(f'"{column}" {column_type}')

        with engine.begin() as conn:
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS bronze"))
            conn.execute(text(f"CREATE TABLE IF NOT EXISTS bronze.{table_name} ({', '.join(definitions)})"))
            conn.execute(text(f"TRUNCATE bronze.{table_name}"))  # once, before the load

            for frame in frames:
                df = frame.copy()
                for column in df.columns:
                    if column in date_columns:
                        values = pd.to_datetime(df[column], errors="coerce").dt.date
                        df[column] = values.map(lambda v: None if pd.isna(v) else v)
                    elif column in float_columns:
                        df[column] = pd.to_numeric(df[column], errors="coerce")
                if "_ingested_at" in df.columns:
                    df["_ingested_at"] = pd.to_datetime(df["_ingested_at"], errors="coerce", utc=True)

                df.to_sql(table_name, conn, schema="bronze", if_exists="append",
                          index=False, chunksize=500, method="multi")
                logging.info(f"Loaded {len(df)} rows into bronze.{table_name}")


URL = "https://api.frankfurter.dev/v2/rates"
Start_year = 1994
End_year = 2026
table_name = "raw_fx_data"
directory = "data_fx"
frankfurter_extractor = FrankfurterExtractor(URL, Start_year, End_year)
frankfurter_extractor.drop_bronze(table_name)   # run once, then delete this line
frankfurter_extractor.extract_data()
frankfurter_extractor.load_bronze(table_name, directory)
