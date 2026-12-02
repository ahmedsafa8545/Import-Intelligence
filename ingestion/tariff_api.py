import ast
import os, re, time, logging
from datetime import datetime, timezone

import requests
import pandas as pd
from bs4 import BeautifulSoup
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import URL
from APIExtractor import APIExtractor

logging.basicConfig(level=logging.INFO)


def to_list(v):
    """Make sure a tax value is a real list/dict (or None) so JSONB accepts it."""
    if isinstance(v, (list, dict)):
        return v
    if v is None or (isinstance(v, float) and v != v):
        return None
    return ast.literal_eval(v)  # string like "['a', 'b']" -> list


class TariffAPI(APIExtractor):
    def __init__(self, URL, start_year, end_year, types: list, chapters: range):
        APIExtractor.__init__(self, URL, start_year, end_year)
        self.types = types
        self.chapters = chapters

    # ------------------------------------------------------------------ DB
    def _engine(self):
        url = URL.create(
            "postgresql+psycopg",
            username="postgres",
            password=os.environ["POSTGRES_PASSWORD"],
            host="db",            # use "localhost" if running outside Docker
            port=5432,
            database="postgres",
        )
        return create_engine(url)

    def init_bronze(self, table_name, truncate=True):
        engine = self._engine()
        try:
            with engine.begin() as conn:
                conn.execute(text("CREATE SCHEMA IF NOT EXISTS bronze"))
                conn.execute(text(
                    f"CREATE TABLE IF NOT EXISTS bronze.{table_name} "
                    "(type INT, chapter INT, hs_code TEXT, tax JSONB, "
                    "_ingested_time TIMESTAMPTZ, _source TEXT)"
                ))
                if truncate:
                    conn.execute(text(f"TRUNCATE bronze.{table_name}"))  # avoids duplicates on reruns
        finally:
            engine.dispose()

    def load_bronze(self, table_name, df):
        if df.empty:
            logging.warning("Empty DataFrame, nothing to load")
            return

        cols = ["type", "chapter", "hs_code", "tax", "_ingested_time", "_source"]
        out = df.copy()
        out["type"] = pd.to_numeric(out["type"]).astype("Int64")
        out["chapter"] = pd.to_numeric(out["chapter"]).astype("Int64")
        out["hs_code"] = out["hs_code"].astype("string")
        out["tax"] = out["tax"].map(to_list)
        out["_ingested_time"] = pd.to_datetime(out["_ingested_time"], utc=True)
        out = out[cols]  # drop extra columns, enforce order

        engine = self._engine()
        try:
            with engine.begin() as conn:
                out.to_sql(
                    table_name,
                    conn,
                    schema="bronze",
                    if_exists="append",
                    index=False,
                    chunksize=1000,
                    dtype={"tax": JSONB},
                )
            logging.info(f"Loaded {len(out)} rows into bronze.{table_name}")
        finally:
            engine.dispose()

    # ------------------------------------------------------------- extract
    def extract_data(self, table_name="raw_tariff_data", out_dir="data_tariff"):
        PAGE_PARAM = "page"            # <-- verify the real name in DevTools
        BACKOFF = [2, 5, 10, 20, 40]
        os.makedirs(out_dir, exist_ok=True)
        logging.info("Data extraction started.")

        self.init_bronze(table_name)   # truncate once, before scraping

        s = requests.Session()
        s.headers.update({"User-Agent": "Mozilla/5.0"})

        rows, failed = [], []

        for tp in self.types:
            for chapter in self.chapters:
                chapter_start = len(rows)
                seen = set()
                page_no = 1
                logging.info(f"Fetching type {tp} chapter {chapter}")

                while True:
                    # ---------- list page (with retry) ----------
                    page = None
                    for attempt in range(5):
                        try:
                            page = s.get(f"{self.URL}/Services/Tarif",
                                            params={"type": tp, "chapterId": chapter,
                                                    "textSearch": "", PAGE_PARAM: page_no},
                                            timeout=30)
                            page.raise_for_status()
                            break
                        except requests.exceptions.RequestException as e:
                            logging.warning(f"List page retry {attempt + 1}/5 "
                                            f"(type {tp}, chapter {chapter}, page {page_no}): {type(e).__name__}")
                            page = None
                            s.close()
                            s = requests.Session()
                            s.headers.update({"User-Agent": "Mozilla/5.0"})
                            time.sleep(BACKOFF[attempt])

                    if page is None:
                        logging.error(f"Giving up on list page: type {tp}, chapter {chapter}, page {page_no}")
                        failed.append({"type": tp, "chapter": chapter, "code": f"LIST_PAGE_{page_no}"})
                        break

                    page.encoding = "utf-8"
                    soup = BeautifulSoup(page.text, "lxml")
                    tok = soup.find("input", {"name": "__RequestVerificationToken"})
                    token = tok["value"] if tok else None

                    codes = set(re.findall(r"ShowTariffDetails\(\s*(?:&#39;|')([\d/]+)", page.text))
                    new_codes = sorted(codes - seen)
                    if not new_codes:          # no new codes = last page
                        break
                    seen |= codes
                    logging.info(f"type {tp} chapter {chapter} page {page_no}: {len(new_codes)} codes")

                    # ---------- details for each code (with retry) ----------
                    for code in new_codes:
                        headers = {
                            "Referer": page.url,
                            "Origin": self.URL,
                            "X-Requested-With": "XMLHttpRequest",
                            "Accept": "application/json, text/javascript, */*; q=0.01",
                        }
                        if token:
                            headers["RequestVerificationToken"] = token

                        ok = False
                        for attempt in range(5):
                            try:
                                r = s.post(f"{self.URL}/Services/TrfDetails",
                                            params={"trfNumber": code, "trfType": tp},
                                            headers=headers, timeout=30)
                                r.encoding = "utf-8"
                                if r.ok and "json" in r.headers.get("content-type", ""):
                                    d = r.json()
                                    rows.append({
                                        "type": tp,
                                        "chapter": chapter,
                                        "hs_code": d.get("Number"),
                                        "tax": d.get("Taxes"),
                                        "_ingested_time": datetime.now(timezone.utc).isoformat(),
                                        "_source": f"{self.URL}/Services/TrfDetails",
                                    })
                                    ok = True
                                    break
                                logging.warning(f"Bad response for {code}: status {r.status_code} (attempt {attempt + 1}/5)")
                            except requests.exceptions.RequestException as e:
                                logging.warning(f"Details retry {attempt + 1}/5 for {code}: {type(e).__name__}")
                                s.close()
                                s = requests.Session()
                                s.headers.update({"User-Agent": "Mozilla/5.0"})
                                try:
                                    page = s.get(f"{self.URL}/Services/Tarif",
                                                    params={"type": tp, "chapterId": chapter,
                                                            "textSearch": "", PAGE_PARAM: page_no},
                                                    timeout=30)
                                    soup = BeautifulSoup(page.text, "lxml")
                                    tok = soup.find("input", {"name": "__RequestVerificationToken"})
                                    token = tok["value"] if tok else None
                                    headers["Referer"] = page.url
                                    if token:
                                        headers["RequestVerificationToken"] = token
                                except requests.exceptions.RequestException:
                                    logging.error("Session refresh failed")
                            time.sleep(BACKOFF[attempt])

                        if not ok:
                            logging.error(f"Failed after retries: type {tp} chapter {chapter} code {code}")
                            failed.append({"type": tp, "chapter": chapter, "code": code})
                        time.sleep(0.5)

                    page_no += 1
                    time.sleep(0.5)

                # ---------- after each chapter: load to bronze, then refresh CSV replica ----------
                try:
                    self.load_bronze(table_name, pd.DataFrame(rows[chapter_start:]))
                except Exception:
                    logging.exception(f"Bronze load failed for type {tp} chapter {chapter}")
                    failed.append({"type": tp, "chapter": chapter, "code": "BRONZE_LOAD"})

                pd.DataFrame([r for r in rows if r["type"] == tp]).to_csv(
                    f"{out_dir}/tariff_type{tp}.csv", index=False, encoding="utf-8-sig")
                logging.info(f"Chapter {chapter} done, total rows: {len(rows)}")

        if failed:
            pd.DataFrame(failed).to_csv(f"{out_dir}/failed.csv", index=False)
            logging.error(f"{len(failed)} failures saved to {out_dir}/failed.csv")

        logging.info(f"Data extraction finished: {len(rows)} rows.")
        return pd.DataFrame(rows)


if __name__ == "__main__":
    api = TariffAPI("https://customs.gov.eg", None, None, types=[1, 2], chapters=range(1, 98))
    api.extract_data()