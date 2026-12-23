import pandas as pd

from pathlib import Path

# Setting data directory layout 
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT/"data"/"raw"
CLEAN_DIR = ROOT/"data"/"cleaned"

# PJM data formattings
PJM_TIME_FORMAT = "%m/%d/%Y %I:%M:%S %p" # i.e. 1/1/2026 12:00:00 AM

def read_raw_pjm_csv(
    raw_data_dir: Path=RAW_DIR, 
    csv_regex_stub: str="hrl_load_metered_*.csv"
) -> pd.DataFrame:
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
    
def clean_pjm_frame(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleaning the frame for processing purposes
    """
    # Use UTC only to avoid duplicates and gaps
    df["datetime_utc"] = pd.to_datetime(df["datetime_beginning_utc"], format=PJM_TIME_FORMAT, utc=True)

    # Modifying `is_verified` column to just booleans
    df["is_verified"] = df["is_verified"].str.strip().str.lower().eq("true")

    # If files overlap, keep the row from the later entry
    len_before = len(df)
    df = df.drop_duplicates(["datetime_utc", "load_area"], keep="last")
    if len(df) < len_before:
        print(f"Dropped {len_before - len(df)} duplicate rows")
    
    # Keeping only usable columns
    df = df[["datetime_utc", "zone", "load_area", "mw", "is_verified", "source_file"]]

    # Sort the df by area and return
    return df.sort_values(["load_area", "datetime_utc"]).reset_index(drop=True)
