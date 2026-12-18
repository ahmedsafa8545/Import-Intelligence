import os
from pathlib import Path
import pandas as pd
import psycopg

env = {}
for line in Path("/app/.env").read_text().splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip("'").strip('"')

conn = psycopg.connect(
    host="db",
    port=5432,
    dbname="postgres",
    user="postgres",
    password=env["POSTGRES_PASSWORD"],
)
conn.autocommit = True
cur = conn.cursor()

cur.execute("CALL silver.sp_create_tables();")
cur.execute("CALL silver.sp_load_tables();")

out = "/app/data_silver"
os.makedirs(out, exist_ok=True)

for t in ["comtrade_imports", "tariff_taxes", "fx_rates", "alibaba_products"]:
    df = pd.read_sql(f"SELECT * FROM silver.{t}", conn)
    df.to_csv(f"{out}/{t}.csv", index=False)
    print(t, df.shape)

cur.close()
conn.close()