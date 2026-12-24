from pathlib import Path

import requests

from . import data

# EIA server metadata
BASE_URL = "https://www.eia.gov/electricity/gridmonitor/sixMonthFiles"
FILE_TEMPLATE = "EIA930_SUBREGION_{year}_{half}.csv"
HALVES = ("Jan_Jun", "Jul_Dec")

def download_data_files():
    """
    """
    pass