import requests 
from bs4 import BeautifulSoup
import json 
import random
import time
import pandas as pd
import os

url = "https://www.tori.fi/recommerce/forsale/search?q=transformerit%2C+espoo&sort=RELEVANCE"

response = requests.get(url, timeout=20)

#print("Status: ", response.status_code)
#print("Content-Type:")
#print(response.headers.get("Content-Type"))
#print("HTML length: ", len(..........................-response.text))

soup = BeautifulSoup(response.text, "html.parser")
json_scripts = soup.find_all("script", attrs={"type": "application/ld+json"})

print("-= STEP 1 =-")
print("Found JSON-LD scripts:", len(json_scripts))

for script in json_scripts: 
        raw_json = script.string

        if not raw_json:
            raw_json = script.get_text(strip=True)

        try: 
              data = json.loads(raw_json)
              print(data)
        except json.JSONDecodeError: 
              print("Invalid JSON")

        print(type(data))

print("-= STEP =-")
def find_products(obj, position=None):
      if isinstance(obj, list):
            for element in obj:
                  yield from find_products(element, position)

      elif isinstance(obj, dict): 
            if obj.get("@type") == "ListItem":
                  position = obj.get("position", position)

                  if isinstance(obj.get("item"), dict): 
                        yield from find_products(obj["item"], position)

                  return 

            if obj.get("@type") == "Product":
                  yield position, obj
                  return

            for value in obj.values():
                  yield from find_products(value, position)

products = []
seen = set()

print("-= STEP 3 =-")
for script in json_scripts:
      raw_json = script.string

      if not raw_json: 
            raw_json = script.get_text(strip=True)

      try: 
            data = json.loads(raw_json)

            for position, product in find_products(data): 
                  print("Position: ", position)
                  print("Available fields: ", list(product.keys()))

                  print(json.dumps(
                        product, 
                        ensure_ascii=False, 
                        indent=2
                  ))

                  break
      except json.JSONDecodeError: 
          continue

      for position, product in find_products(data): 
            offers = product.get("offers", {})

            if isinstance(offers, list): 
                  offers = offers[0] if offers else {}

            if not isinstance(offers, dict): 
                  offers = {}

            row = {
                  "position": position, 
                  "name": product.get("name"),
                  "description": product.get("description"), 
                  "price": offers.get("price"), 
                  "currency": offers.get("priceCurrency"), 
                  "url": product.get("url"), 
                  "image": product.get("image")
            }

            key = row["url"] or (row["name"], row["price"])

            if key not in seen: 
                  seen.add(key)
                  products.append(row)

print("Total products: ", len(products))
for product in products[:5]: 
      print(product)

print("-= STEP 4 =-")
base_url = "https://www.tori.fi/recommerce/forsale/search"

products = []
seen = set()
pages_to_scrape = 10

for page in range(1, pages_to_scrape + 1):
      params = {
      "q": "transformerit", 
      "sort": "RELEVANCE",
      "page": page
      }

      response = requests.get(base_url, params=params, timeout=20)
      print("Page", page, "Status: ", response.status_code)

      response.raise_for_status()

      soup = BeautifulSoup(response.text, "html.parser")

      json_scripts = soup.find_all("script", attrs={"type": "application/ld+json"})

      page_count = 0

      for script in json_scripts:
            raw_json = script.string

            if not raw_json: 
                  raw_json = script.get_text(strip=True)

            try: 
                  data = json.loads(raw_json)
            except json.JSONDecodeError: 
                  continue

            for position, product in find_products(data):
                  offers = product.get("offers", {})

                  if isinstance(offers, list): 
                        offers = offers[0] if offers else {}

                  if not isinstance(offers, dict): 
                        offers = {}

                  row = {
                        "page": page, 
                        "name": product.get("name"), 
                        "position": position, 
                        "description": product.get("description"), 
                        "price": offers.get("price"), 
                        "currency": offers.get("priceCurrency"), 
                        "condition": product.get("itemCondition") or offers.get("itemCondition"),
                        "url": product.get("url"), 
                        "image": product.get("image"), 
                        "availability": offers.get("availability")
                  }

                  key = row["url"] or (row["name"], row["price"])

                  if key not in seen: 
                        seen.add(key)
                        products.append(row)

                        page_count =+ 1

      print("Pages: ", page_count)                 

      time.sleep(random.uniform(0.9, 5.1))

for product in products[:3]: 
      print(
            product["name"], 
            product["price"], 
            product["page"], 
            product["position"], 
            product["url"]
      )

print("-= STEP 5 =-")
for product in products[:5]:
      response = requests.get(product["url"], timeout=20)
      response.raise_for_status()

      detail_soup = BeautifulSoup(response.text, "html.parser")

      address_tag = detail_soup.select_one("span", class_="pl-4")

      if address_tag:
            product["address"] = address_tag.get_text(strip=True)
      else: 
            product["address"] = "N/A"

      print("Name: ", product["name"])
      print("Address: ", product["address"])
      time.sleep(random.uniform(0.9, 5.1))

print(len(products))

print("-= STEP 6 =-")
df = pd.DataFrame(products)

df["price_e"] = pd.to_numeric(df["price"], errors="coerce")

print("Data-types: ", df[["price", "price_e"]].dtypes)
print(df["price_e"].head(5))

print("-= STEP 7 =-")
print(df.head(3))
print("Columns: ", df.columns)
print("Missing values: ", df.isna().sum())
print("URL duplicates: ", df.duplicated(subset="url").sum())
print("Unique values: ", df["url"].nunique())

print("-= STEP 6 =-")
df.to_csv( "tori_transformers.csv", index=False, encoding="utf-8-sig")

check = pd.read_csv("tori_transformers.csv")
print("Saved rows: ", len(check))
print(check.head(1))

print("-= STEP 8 =-")
test_product = products[0]

response = requests.get(test_product["url"], timeout=20)
print("Status: ", response.status_code)
print("URL: ", response.url)
print("Lenght: ", len(response.text))
print("object-address exists:", "object-address" in response.text)
print("object number exists:", "90130" in response.text)

detailed_soup = BeautifulSoup(response.text, "html.parser")
address_tag = detail_soup.select_one(
    'span[data-testid="object-address"]'
)

print("Found:", address_tag)

address = address_tag.get_text("", strip=True)
print("Address: ", repr(address))
print("Length: ", len(address))

print("-= STEP 9 =-")
csv_path = os.path.abspath("tori_transformers.csv")

print("File: ", os.path.exists(csv_path))
check = pd.read_csv(csv_path)

print("Rows: ", len(check))
print("Columns: ", len(check.columns))
print("Columns-2: ", check.columns)
print("Location: ", csv_path)
print("------------------------------------------------")