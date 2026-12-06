"""form_controller.py - turns typed form text into an AFRM assessment.

Contains NO GUI code, so it can be unit tested without opening a window.
Two layers: parse_number() rejects text that is not a plain number,
then validator.validate_flight() applies the range and structure checks.
"""
import re

import assessor
import config
import criteria
import fuel_calc
import validator

# (key in the flight dictionary, label shown to the user)
FIELDS = [
    ("distance_km", "Distance (km)"),
    ("alternate_km", "Alternate distance (km)"),
    ("tas_kph", "True airspeed (km/h)"),
    ("wind_kph", "Headwind (km/h, negative = tailwind)"),
    ("burn_rate_kgph", "Cruise burn rate (kg/h)"),
    ("fuel_onboard_kg", "Fuel on board (kg)"),
]

# Plain decimal numbers only: rejects "nan", "inf", "1e3", "1_000" and "12,5".
PLAIN_NUMBER = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)")


def parse_number(text):
    """Return (number, None) on success or (None, problem description)."""
    text = text.strip()
    if text == "":
        return None, "is required"
    if not PLAIN_NUMBER.fullmatch(text):
        return None, "must be a plain number such as 1200 or 12.5"
    return float(text), None


def assess_form(texts):
    """texts maps each field key to the string typed by the user.

    Returns (result, errors). Exactly one of the two is None.
    """
    flight = {"flight_id": "MANUAL", "origin": "-", "destination": "-",
              "fuel_capacity_kg": config.FUEL_CAPACITY_KG}
    errors = []
    for key, label in FIELDS:
        value, problem = parse_number(texts.get(key, ""))
        if problem:
            errors.append(f"{label} {problem}")
        else:
            flight[key] = value
    if errors:
        return None, errors

    errors = validator.validate_flight(flight)
    if errors:
        return None, errors

    calc = fuel_calc.calculate(flight)
    req = criteria.required_fuel(flight, calc)
    return assessor.assess(flight, calc, req), None
