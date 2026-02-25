CITY_EXPANSION = {
    "Los Angeles": [
        "Long Beach",
        "Anaheim",
        "Santa Ana",
        "Riverside",
        "San Bernardino",
        "Pasadena",
        "Glendale"
    ],
    "San Diego": [
        "Chula Vista",
        "Oceanside",
        "Escondido",
        "Carlsbad"
    ],
    "Houston": [
        "Pasadena TX",
        "Sugar Land",
        "Baytown"
    ]
}


def expand_city(city):
    """Return city + nearby expansion cities"""
    expanded = [city]

    if city in CITY_EXPANSION:
        expanded.extend(CITY_EXPANSION[city])

    return expanded
