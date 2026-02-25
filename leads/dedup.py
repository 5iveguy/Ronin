def deduplicate(leads):
    seen = set()
    clean = []

    for lead in leads:
        key = (
            lead.get("name"),
            lead.get("phone"),
            lead.get("address")
        )

        if key not in seen:
            seen.add(key)
            clean.append(lead)

    return clean
