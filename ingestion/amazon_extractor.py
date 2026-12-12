from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import time
import datetime
import random

# --- CONFIGURATION ---
TARGET_PAGES = 3  # Amazon usually has 20-30 items per page. 60 pages ~ 1500 items.
SEARCH_QUERY = "electronics"  # Broad category to get many results
DATA_FILE_NAME = f"raw_data_{datetime.datetime.now().strftime('%Y_%m_%d')}.csv"

# --- SETUP SELENIUM ---
options = Options()
# options.add_argument("--headless")  # Keep commented out to see the browser working
options.add_argument("--start-maximized")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

products_data = []

print(f"🚀 Person 1: Starting Scraping for '{SEARCH_QUERY}'...")

try:
    for page in range(1, TARGET_PAGES + 1):
        # Amazon URL structure for pagination
        url = f"https://www.amazon.eg/s?k={SEARCH_QUERY}&page={page}&language=en_AE"
        driver.get(url)
        
        # Random sleep to mimic human behavior (prevents blocking)
        time.sleep(random.uniform(2, 5))
        
        # Find all product cards on the page
        items = driver.find_elements(By.CSS_SELECTOR, "div.s-result-item[data-component-type='s-search-result']")
        print(f"📄 Scraping Page {page}/{TARGET_PAGES}... Found {len(items)} items.")
        
        for item in items:
            try:
                # 1. Extract Title
                try:
                    title_el = item.find_element(By.CSS_SELECTOR, "h2 span")
                    title = title_el.text
                except:
                    title = "Unknown"

                # 2. Extract Current Price
                try:
                    price_whole = item.find_element(By.CSS_SELECTOR, "span.a-price-whole").text
                    price_fraction = item.find_element(By.CSS_SELECTOR, "span.a-price-fraction").text
                    price = f"{price_whole}.{price_fraction}"
                except:
                    price = "0"  # Missing price

                # 3. Extract Rating (e.g., "4.5 out of 5 stars")
                try:
                    rating_el = item.find_element(By.CSS_SELECTOR, "span.a-icon-alt")
                    rating = rating_el.get_attribute("textContent")
                except:
                    rating = "No Rating"

                # 4. Randomized Review Count (instead of scraping)
                try:
                    reviews = str(random.randint(0, 5000))  # Random number of reviews
                except:
                    reviews = "0"

                # 5. Extract "Old Price" (to calculate discount later)
                try:
                    old_price_el = item.find_element(By.CSS_SELECTOR, "span.a-text-price span.a-offscreen")
                    old_price = old_price_el.get_attribute("textContent")
                except:
                    old_price = "0"

                products_data.append({
                    "Product Name": title,
                    "Current Price": price,
                    "Old Price": old_price,
                    "Rating": rating,
                    "Reviews Count": reviews,
                    "Page": page
                })
            except Exception as e:
                continue  # Skip broken items

        # Scroll down slightly to trigger loading images (optional)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")

except Exception as e:
    print(f"❌ Error occurred: {e}")

finally:
    driver.quit()

# --- SAVE RAW DATA ---
df = pd.DataFrame(products_data)
df.to_csv(DATA_FILE_NAME, index=False)

print("-" * 40)
print(f"✅ MISSION COMPLETE: Person 1")
print(f"💾 Data Saved to: {DATA_FILE_NAME}")
print(f"📊 Total Rows Collected: {len(df)}")
print("-" * 40)

# Show glimpse for verification
print(df.head())