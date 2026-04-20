import requests
from bs4 import BeautifulSoup
import json
import time
import os

def scrape_geoguessr_by_category():
    base_url = "https://www.geometas.com/metas/categories/"
    # Correct slugs based on the website structure
    categories = [
        "bollards", "buildings", "cars", "chevrons", "coverage", 
        "driving_direction", "flora", "google_car", "guardrails", 
        "language", "license_plate", "milestone_markers", "other", 
        "poles", "sign_posts", "street_markings", "street_name", "street_sign"
    ]
    
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    
    # Create directory for separate JSON storage
    output_dir = "geoguessr_data"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    for cat in categories:
        print(f"Scraping category: {cat}...")
        url = f"{base_url}{cat}/"
        response = requests.get(url, headers=headers)
        
        if response.status_code != 200:
            print(f"Skipping {cat}: Error {response.status_code}")
            continue

        soup = BeautifulSoup(response.text, 'html.parser')
        containers = soup.find_all('div', class_='py-6 -mx-4 px-4 sm:-mx-8 sm:px-8')
        
        category_data = []
        for item in containers:
            desc_div = item.find('div', class_='my-3 md:my-auto')
            country_span = item.find('span', class_='bg-stone-300')
            
            if desc_div and country_span:
                category_data.append({
                    "country": country_span.get_text(strip=True),
                    "description": desc_div.get_text(strip=True)
                })

        # Save individual file
        file_path = os.path.join(output_dir, f"{cat}.json")
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(category_data, f, indent=4, ensure_ascii=False)
            
        print(f"Saved {len(category_data)} items to {file_path}")
        time.sleep(1) 

scrape_geoguessr_by_category()