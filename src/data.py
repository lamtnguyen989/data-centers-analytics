import pandas as pd

from pathlib import Path

# Setting data directory layout 
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT/"data"/"raw"
CLEAN_DIR = ROOT/"data"/"cleaned"

# PJM data formattings
PJM_TIME_FORMAT = "%m/%d/%Y %I:%M:%S %p" # i.e. 1/1/2026 12:00:00 AM

def read_raw_csv(raw_data_dir: Path=RAW_DIR, csv_regex_stub: str="hrl_load_metered_*.csv"):
    """
    Load raw CSVs data for processing
    """
    # Finding all CSV files
    files = sorted(raw_data_dir.glob(csv_regex_stub))
    if not files:
        raise FileNotFoundError(f"The CSV files with stub {csv_regex_stub} does not exists in {raw_data_dir}")
    
    # Appending the CSV frames
    frames = []
    for f in files:
        df = pd.read_csv(
            f, 
            usecols=["datetime_beginning_utc", "datetime_beginning_ept", "nerc_region", "mkt_region", "zone", "load_area", "mw", "is_verified"],
            dtype = {
                "zone"          : "string",
                "load_area"     : "string",
                "mw"            : "float64",
                "is_verified"   : "string",
            }
        )
        df["source_file"] = f.name
        frames.append(df)
    
    # Gluing data frames
    df = pd.concat(frames, ignore_index=True)

    return df
    
