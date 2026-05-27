import os
import requests
import json

token = os.environ["NOTION_TOKEN"]
data_source_id = os.environ.get("NOTION_DATA_SOURCE_ID") or os.environ["NOTION_DATABASE_ID"]

url = f"https://api.notion.com/v1/data_sources/{data_source_id}"
headers = {
    "Authorization": f"Bearer {token}",
    "Notion-Version": "2026-03-11",
    "Content-Type": "application/json",
}

resp = requests.get(url, headers=headers)
resp.raise_for_status()

data = resp.json()
print(json.dumps(data.get("properties", {}), indent=2))
