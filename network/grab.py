import os
import requests
from core.event import RoninEvent


CACHE_DIR = "storage/cache"


def grab(url):
    os.makedirs(CACHE_DIR, exist_ok=True)

    event = RoninEvent()
    event.subject_type = "url"
    event.subject_id = url
    event.source_url = url

    response = requests.get(url, timeout=10)

    filename = url.split("/")[-1] or "downloaded_file"
    path = os.path.join(CACHE_DIR, filename)

    with open(path, "wb") as f:
        f.write(response.content)

    event.file_path = path
    event.file_size = len(response.content)

    return event
