from email.mime import text
import os, json, time, requests
from datetime import datetime, timezone
import logging
import os, glob
import pandas as pd
from requests.exceptions import RequestException
from APIExtractor import APIExtractor
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO)

class UNComtradeExtractor(APIExtractor):
    def __init__(self, URL, start_year, end_year, flow:list):
        APIExtractor.__init__(self, URL, start_year, end_year)
        self.flow = flow
        self.frames = []   # the dataframes built during extraction, kept for the bronze load
    
    def extract_data(self):
        headers = {"Ocp-Apim-Subscription-Key": os.environ["API_KEY"]}
        for flow in self.flow:
            os.makedirs(f"data_{flow}", exist_ok=True)

            for year in range(self.start_year, self.end_year + 1):
                params = {
                            "reporterCode": 818,
                            "flowCode": flow,
                            "period": str(year),
                            "cmdCode": "AG6",
                            "maxRecords": 100000,
                            "includeDesc": "true"
                        }
                logging.info(f"Fetching {flow} - {year}")

                response = None
                for attempt in range(1, 4):  # 3 tries per year
                    try:
                        response = requests.get(self.URL, headers=headers, params=params)
                        logging.info(f"Response status code: {response.status_code}")
                        response.raise_for_status()  # Raise an exception for HTTP errors
                        break
                    except RequestException as req_err:
                        logging.error(f"Attempt {attempt} of 3 failed for {flow} - {year}: {req_err}")
                        response = None
                        time.sleep(3)

                if response is None:
                    logging.error(f"Gave up on {flow} - {year} after 3 attempts")
                    continue  # Skip to the next year

                if response.status_code == 200:
                    records = response.json().get("data", [])
                    logging.info(f"Fetched {len(records)} records for {flow} - {year}")

                    if records:
                        extracted_at = datetime.now(timezone.utc).isoformat()
                        for row in records:
                            row["_ingested_at"] = extracted_at
                            row["_flow"] = flow
                        logging.info(f"metadata added for {flow} - {year}")
                        df = pd.DataFrame(records)
                        df.to_csv(f"data_{flow}/{year}.csv", index=False)
                        self.frames.append(df)
                        logging.info(f"Saved {len(df)} rows to data_{flow}/{year}.csv")
                time.sleep(3)  # Sleep for 3 seconds to avoid hitting the API rate limit
            
            logging.info(f"Completed fetching data for {flow} from {self.start_year} to {self.end_year}")

    def drop_bronze(self, table_name):
        # run this once, to replace the old (file, payload) table with the structured one
        engine = create_engine(f"postgresql+psycopg://postgres:{os.environ['POSTGRES_PASSWORD']}@db:5432/postgres")
        with engine.begin() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS bronze.{table_name}"))
        logging.info(f"Dropped bronze.{table_name}")

    def load_bronze(self, table_name):
        engine = create_engine(f"postgresql+psycopg://postgres:{os.environ['POSTGRES_PASSWORD']}@db:5432/postgres")

        int_columns = {"refYear", "refMonth", "reporterCode", "partnerCode", "partner2Code",
                       "aggrLevel", "motCode", "qtyUnitCode", "altQtyUnitCode"}
        float_columns = {"qty", "altQty", "netWgt", "grossWgt", "cifvalue", "fobvalue", "primaryValue"}
        bool_columns = {"isLeaf", "isQtyEstimated", "isAltQtyEstimated", "isNetWgtEstimated",
                        "isGrossWgtEstimated", "isReported", "isAggregate"}

        # use the dataframes from extract_data, or the csv files if this is a reload on its own
        if self.frames:
            frames = self.frames
        else:
            paths = sorted(glob.glob("data_*/*.csv"))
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
            elif column in int_columns:
                column_type = "INTEGER"
            elif column in float_columns:
                column_type = "DOUBLE PRECISION"
            elif column in bool_columns:
                column_type = "BOOLEAN"
            else:
                column_type = "TEXT"
            definitions.append(f'"{column}" {column_type}')

        with engine.begin() as conn:
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS bronze"))
            conn.execute(text(f"CREATE TABLE IF NOT EXISTS bronze.{table_name} ({', '.join(definitions)})"))
            conn.execute(text(f"TRUNCATE bronze.{table_name}"))  # once, before all flows

            for frame in frames:
                df = frame.copy()
                for column in df.columns:
                    if column in int_columns:
                        values = pd.to_numeric(df[column], errors="coerce")
                        df[column] = values.map(lambda v: int(v) if pd.notna(v) else None)
                    elif column in float_columns:
                        df[column] = pd.to_numeric(df[column], errors="coerce")
                    elif column in bool_columns:
                        df[column] = df[column].map(
                            lambda v: None if pd.isna(v) else str(v).strip().lower() in ("true", "t", "1", "yes")
                        )
                if "_ingested_at" in df.columns:
                    df["_ingested_at"] = pd.to_datetime(df["_ingested_at"], errors="coerce", utc=True)

                df.to_sql(table_name, conn, schema="bronze", if_exists="append",
                            index=False, chunksize=500, method="multi")
                logging.info(f"Loaded {len(df)} rows into bronze.{table_name}")



flow = ["M", "X"]
url = "https://comtradeapi.un.org/data/v1/get/C/A/HS?"
headers = {"Ocp-Apim-Subscription-Key": os.environ["API_KEY"]}
start_year = 1994
end_year = 2026
table_name = "raw_uncomtrade_data"
uncomtrade_extractor = UNComtradeExtractor(url, start_year, end_year, flow)
uncomtrade_extractor.drop_bronze(table_name)   # run once, then delete this line
uncomtrade_extractor.extract_data()
uncomtrade_extractor.load_bronze(table_name)
