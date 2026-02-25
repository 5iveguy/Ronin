import re
import requests

EMAIL_REGEX = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-z]{2,}"


def extract_email(url):
    try:
        r = requests.get(url, timeout=5)
        emails = re.findall(EMAIL_REGEX, r.text)

        if emails:
            return emails[0]

    except Exception:
        pass

    return None


def enrich(leads):

    for lead in leads:
        website = lead.get("website")

        if website:
            lead["email"] = extract_email(website)
        else:
            lead["email"] = None

    return leads
