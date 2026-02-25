import requests
import csv
import os

API_KEY = os.getenv("AIzaSyCVLh8rkvRvr2uT_Okiy_6hd7_q57ThDRY")

URL = "https://places.googleapis.com/v1/places:searchText"


def fetch_leads(industry, city):
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": API_KEY,
        "X-Goog-FieldMask":
            "places.displayName,"
            "places.formattedAddress,"
            "places.nationalPhoneNumber"
    }

    body = {
        "textQuery": f"{industry} {city}"
    }

    response = requests.post(URL, headers=headers, json=body)

    if response.status_code != 200:
        print(f"[!] API Error: {response.status_code}")
        return []

    data = response.json()
    results = []

    for place in data.get("places", []):
        results.append({
            "name": place.get("displayName", {}).get("text", ""),
            "address": place.get("formattedAddress", ""),
            "phone": place.get("nationalPhoneNumber", "")
        })

    return results


def save_csv(leads):
    file_exists = os.path.isfile("leads.csv")

    with open("leads.csv", "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["name", "address", "phone"]
        )

        if not file_exists:
            writer.writeheader()

        writer.writerows(leads)


def run(industry, cities):

    all_leads = []

    for city in cities:
        print(f"[+] Searching {industry} in {city}...")

        leads = fetch_leads(industry, city)

        if len(leads) < 5:
            print(f"[!] Low leads in {city}, rotating...")
            continue

        print(f"✅ Found {len(leads)} leads")
        all_leads.extend(leads)

    if not all_leads:
        print("[!] No leads collected.")
        return

    save_csv(all_leads)
    print(f"✅ Saved {len(all_leads)} leads to leads.csv")
