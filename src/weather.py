"""
Open-Meteo weather data
"""

import requests
import pandas as pd
from pathlib import Path

from . import data

OPEN_METEO_ARCHIVE_ENDPOINT = "https://archive-api.open-meteo.com/v1/archive"
WEATHER_VARS = ["temperature_2m", "dew_point_2m", "relative_humidity_2m", "shortwave_radiation", "wind_speed_10m", "precipitation", "snowfall"]

# TODO: Figure out do I want counties or city/town for the weather analysis

def download_zone_weather():
    pass