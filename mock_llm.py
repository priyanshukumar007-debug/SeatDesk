import json
import re

CITIES = [
    "Bengaluru",
    "Hyderabad",
    "Chennai",
    "Mumbai",
    "Pune",
    "Goa"
]


def mock_parse_trip_request(text):
    text = text.strip()
    lower = text.lower()

    result = {
        "origin": None,
        "destination": None,
        "max_fare_inr": None,
        "bus_type": None
    }

    if not text:
        return ""

    found_cities = []

    for city in CITIES:
        match = re.search(
            r"\b" + re.escape(city.lower()) + r"\b",
            lower
        )
        if match:
            found_cities.append((match.start(), city))

    found_cities.sort(key=lambda item: item[0])
    if not found_cities:
       return ""

    if len(found_cities) >= 2:
        result["origin"] = found_cities[0][1]
        result["destination"] = found_cities[1][1]

    elif len(found_cities) == 1:
        city = found_cities[0][1]

        if re.search(
            r"\b(to|towards)\s+" + re.escape(city.lower()),
            lower
        ):
            result["destination"] = city

        elif re.search(
            r"\b(from|leaving|departing)\s+" + re.escape(city.lower()),
            lower
        ):
            result["origin"] = city

    if re.search(r"\bnon[\s-]?ac\b", lower):
        result["bus_type"] = "Non-AC Seater"

    elif re.search(r"\bac[\s-]?sleeper\b", lower):
        result["bus_type"] = "AC Sleeper"

    elif re.search(r"\bac[\s-]?seater\b", lower):
        result["bus_type"] = "AC Seater"

    fare_match = re.search(
        r"(?:under|below|within|less than|upto|up to)"
        r"\s*(?:inr|rs\.?|₹)?\s*([\d,]+)",
        lower
    )

    if fare_match:
        result["max_fare_inr"] = int(
            fare_match.group(1).replace(",", "")
        )

    if all(value is None for value in result.values()):
        return ""

    return json.dumps(result)