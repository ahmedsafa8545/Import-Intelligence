from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from sqlalchemy import create_engine, text
import pandas as pd
import logging
import time
import datetime
import random
import re
import os

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


class AlibabaExtractor:
    def __init__(self, search_queries, output_dir="/app/data_alibaba", target_pages=3, bronze_table="alibaba_products"):
        self.search_queries = search_queries  # HS6 code -> search keyword
        self.output_dir = output_dir
        self.target_pages = target_pages  # Alibaba shows 60 items per page
        self.bronze_table = bronze_table

        os.makedirs(self.output_dir, exist_ok=True)
        self.data_file_name = f"{self.output_dir}/alibaba_raw_data_{datetime.datetime.now().strftime('%Y_%m_%d_%H%M%S')}.csv"
        self.df = pd.DataFrame()

    def extract_data(self):
        # --- SETUP SELENIUM ---
        options = Options()
        options.binary_location = "/usr/bin/chromium"
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--disable-blink-features=AutomationControlled")

        driver = webdriver.Chrome(options=options)  # Selenium picks the driver that matches Chromium

        products_data = []
        pull_date = datetime.date.today().isoformat()

        logging.info(f"Starting Alibaba scraping for {len(self.search_queries)} keywords...")

        try:
            for hs6, query in self.search_queries.items():
                try:
                    for page in range(1, self.target_pages + 1):
                        # Alibaba URL structure for pagination
                        url = f"https://www.alibaba.com/search/page?SearchScene=proSearch&SearchText={query.replace(' ', '+')}&pro=true&page={page}"

                        # Retry the page load (network can fail for a moment)
                        loaded = False
                        for attempt in range(3):
                            try:
                                driver.get(url)
                                loaded = True
                                break
                            except Exception as e:
                                logging.warning(f"Page load failed ({attempt + 1}/3): {e.__class__.__name__}")
                                time.sleep(15)
                        if not loaded:
                            continue  # skip this page after 3 failed attempts

                        # Random sleep to mimic human behavior (prevents blocking)
                        time.sleep(random.uniform(4, 7))

                        # Scroll down in steps so the lazy-loaded products appear
                        for i in range(1, 6):
                            driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight*{i}/5);")
                            time.sleep(random.uniform(0.8, 1.5))

                        # Find all product cards on the page
                        items = driver.find_elements(By.CSS_SELECTOR, "div.fy26-product-card-content")
                        if len(items) == 0:
                            time.sleep(30)  # wait once more, the page may still be loading
                            items = driver.find_elements(By.CSS_SELECTOR, "div.fy26-product-card-content")
                        logging.info(f"Scraping '{query}' page {page}/{self.target_pages}... Found {len(items)} items.")
                        if len(items) == 0:
                            break  # no results (or blocked), go to the next keyword

                        for item in items:
                            try:
                                # 1. Extract Title
                                try:
                                    title = item.find_element(By.CSS_SELECTOR, "h2.searchx-product-e-title").text
                                except:
                                    title = "Unknown"

                                # 2. Extract Link
                                try:
                                    link = item.find_element(By.CSS_SELECTOR, "h2.searchx-product-e-title a").get_attribute("href")
                                except:
                                    link = ""

                                # 3. Extract Price and MOQ (e.g., "EGP 32.11-44.59" and "Min. order: 800 pieces")
                                try:
                                    price_lines = item.find_element(By.CSS_SELECTOR, "div[data-role='price-area']").text.split("\n")
                                    price = price_lines[0]
                                    moq = next((l for l in price_lines if "order" in l.lower()), "")
                                except:
                                    price = "0"
                                    moq = ""

                                # 4. Extract Supplier (name first, then e.g. "6 yrs | CN | 4.5/5.0 | (103)")
                                try:
                                    sup_lines = item.find_element(By.CSS_SELECTOR, "div[data-role='supplier-area']").text.split("\n")
                                    supplier = sup_lines[0]
                                    supplier_info = " | ".join(sup_lines[1:])
                                except:
                                    supplier = ""
                                    supplier_info = ""

                                # 5. Extract Rating and Reviews from the supplier info
                                rating_match = re.search(r"(\d(?:\.\d)?)\s*/\s*5(?:\.0)?\s*\|?\s*\((\d+)\)", supplier_info)
                                rating = rating_match.group(1) if rating_match else "No Rating"
                                reviews = rating_match.group(2) if rating_match else "0"

                                # 6. Is the product related to the keyword?
                                words = [w.rstrip("s") for w in query.lower().split() if len(w) >= 4]
                                is_relevant = any(w in title.lower() for w in words)

                                # 7. Split the price into currency, min and max
                                currency = re.match(r"\s*([A-Za-z]{3}|[$€£])", price)
                                numbers = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", price)]

                                products_data.append({
                                    "HS6": hs6,
                                    "Keyword": query,
                                    "Product Name": title,
                                    "Is Relevant": is_relevant,
                                    "Currency": currency.group(1) if currency else "",
                                    "Price Min": numbers[0] if numbers else None,
                                    "Price Max": numbers[-1] if numbers else None,
                                    "MOQ": moq,
                                    "Supplier": supplier,
                                    "Supplier Info": supplier_info,
                                    "Rating": rating,
                                    "Reviews Count": reviews,
                                    "Product URL": link,
                                    "Page": page,
                                    "pullDate": pull_date,
                                })
                            except Exception as e:
                                continue  # Skip broken items

                        # Save after every page so nothing is lost if the run stops
                        pd.DataFrame(products_data).to_csv(self.data_file_name, index=False, encoding="utf-8-sig")
                        time.sleep(random.uniform(6, 12))

                except Exception as e:
                    logging.error(f"Error on keyword '{query}': {e.__class__.__name__}, moving to the next keyword")
                    continue

        except Exception as e:
            logging.error(f"Error occurred: {e}")

        finally:
            driver.quit()

        # --- SAVE RAW DATA ---
        self.df = pd.DataFrame(products_data)
        self.df["_ingested_date"] = datetime.date.today()
        self.df.to_csv(self.data_file_name, index=False, encoding="utf-8-sig")

        logging.info("-" * 40)
        logging.info(f"Data Saved to: {self.data_file_name}")
        logging.info(f"Total Rows Collected: {len(self.df)}")
        logging.info("-" * 40)

    def load_bronze(self):
        if len(self.df) == 0:
            logging.warning("No data to load, run extract_data() first")
            return

        engine = create_engine(f"postgresql+psycopg://postgres:{os.environ['POSTGRES_PASSWORD']}@db:5432/postgres")
        with engine.begin() as conn:
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS bronze"))

        self.df["Is Relevant"] = self.df["Is Relevant"].astype(bool)
        self.df.to_sql(self.bronze_table, engine, schema="bronze", if_exists="replace", index=False)
        logging.info(f"Loaded {len(self.df)} rows into bronze.{self.bronze_table}")


if __name__ == "__main__":
    # HS6 code -> search keyword
    SEARCH_QUERIES = {
        "390210": "polypropylene granules",
        "390120": "HDPE granules",
        "390110": "LDPE granules",
        "392190": "plastic film roll",
        "390690": "acrylic resin",
        "848180": "industrial valve",
        "841370": "centrifugal pump",
        "847290": "office machine",
        "851779": "telecom equipment parts",
        "852491": "LCD display module",
        "851762": "network switch router",
        "851714": "feature phone",
        "850440": "static converter",
        "870899": "car spare parts",
        "871410": "motorcycle parts",
        "870850": "drive axle differential",
        "871120": "motorcycle",
    }

    extractor = AlibabaExtractor(SEARCH_QUERIES, target_pages=10)
    extractor.extract_data()   # scrape Alibaba -> CSV
    extractor.load_bronze()    # CSV data -> bronze.alibaba_products