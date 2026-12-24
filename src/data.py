import pandas as pd

from pathlib import Path

# Setting data directory layout 
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT/"data"/"raw"
CLEAN_DIR = ROOT/"data"/"cleaned"

# EIA data formattings
EIA_TIME_FORMAT = "%m/%d/%Y %I:%M:%S %p" # i.e. 1/13/2026 12:00:00 AM
EASTERN_TZ = "America/New_York"

def read_raw_eia_csv():
    """
    """
    pass

def clean_eia_frame():
    """
    """
    pass
