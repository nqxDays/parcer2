import requests
from bs4 import BeautifulSoup
import json
import csv
import time
import os  

BASE_URL = "https://auto.ria.com/uk/legkovie/?page={}"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36"
}

OUTPUT_JSON = "output.json"
OUTPUT_CSV = "output.csv"

def get_html(url):
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        return response
    except requests.RequestException as e:
        print(f"Помилка під час запиту: {e}")
        return None

def parse_page(html):
    soup = BeautifulSoup(html, "html.parser")
    listings = soup.select("section.ticket-item")
    print(f"🔎 Знайдено {len(listings)} оголошень на сторінці")
    cars = []

    for listing in listings:
        try:
            title = listing.select_one("span.blue.bold").text.strip()
            price = listing.select_one("span.bold.green.size22").text.strip()
            link = listing.select_one("a.photo-185x120")["href"]

            img_tag = listing.select_one("a.photo-185x120 img")
            img_url = img_tag["src"] if img_tag else ""

            generation_block = listing.select_one("div.generation")
            generation_spans = generation_block.find_all("span") if generation_block else []
            generation = generation_spans[0].text.strip() if len(generation_spans) > 0 else ""
            engine = generation_spans[-1].text.strip() if len(generation_spans) > 1 else ""

            transmission = "—"
            mileage = "—"
            location = "—"

            for li in listing.select("li.item-char"):
                if li.find("i", title="Тип коробки передач"):
                    transmission = li.get_text(strip=True)
                if li.find("i", title="Пробіг"):
                    mileage = li.get_text(strip=True)
                if "view-location" in li.get("class", []) and "js-location" in li.get("class", []):
                    location = li.get_text(separator=" ", strip=True)

            cars.append({
                "Title": title,
                "Price (USD)": price,
                "Link": link,
                "Image": img_url,
                "Generation": generation,
                "Engine": engine,
                "Transmission": transmission,
                "Mileage": mileage,
                "Location": location
            })
        except Exception as e:
            print(f"⚠️ Помилка парсингу оголошення: {e}")
            continue

    return cars


def save_to_json(data, filename):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def save_to_csv(data, filename):
    if not data:
        print("⚠️ Немає даних для збереження у CSV.")
        return
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys(), delimiter=";")
        writer.writeheader()
        writer.writerows(data)


def run_parser():
    try:
        num_pages = int(input("Введи кількість сторінок для парсингу: "))
    except ValueError:
        print("❌ Помилка: введено не число")
        return

    all_cars = []

    for page in range(1, num_pages + 1):
        print(f"📄 Обробка сторінки {page}...")
        url = BASE_URL.format(page)
        html = get_html(url)
        if not html:
            print(f"Пропускаємо сторінку {page} через помилку")
            continue

        cars = parse_page(html.text)
        all_cars.extend(cars)
        time.sleep(1)

    save_to_json(all_cars, OUTPUT_JSON)
    save_to_csv(all_cars, OUTPUT_CSV)

    print(f"\n✅ Зібрано {len(all_cars)} авто")
    print(f"📄 CSV збережено: {os.path.abspath(OUTPUT_CSV)}")
    print(f"📄 JSON збережено: {os.path.abspath(OUTPUT_JSON)}")

if __name__ == "__main__":
    run_parser()


