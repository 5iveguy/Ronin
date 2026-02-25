import json
import os

STATE_FILE = "lead_state.json"


def load_state():
    if not os.path.exists(STATE_FILE):
        return {"city_index": 0}

    with open(STATE_FILE, "r") as f:
        return json.load(f)


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def next_city():
    from leads.cities import CITIES

    state = load_state()

    index = state["city_index"]
    city = CITIES[index]

    index = (index + 1) % len(CITIES)
    state["city_index"] = index

    save_state(state)

    return city
