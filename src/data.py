import pandas as pd

from pathlib import Path

# Setting data directory layout 
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT/"data"/"raw"
CLEAN_DIR = ROOT/"data"/"cleaned"

# EIA data formattings
EIA_TIME_FORMAT = "%m/%d/%Y %I:%M:%S %p" # i.e. 1/13/2026 12:00:00 AM
EASTERN_TZ = "America/New_York"
EIA_COLUMNS = {
    "Balancing Authority"       : "authority",
    "Sub-Region"                : "zone",
    "UTC Time at End of Hour"   : "end_utc",
    "Demand (MW)"               : "mw",
}

def read_raw_eia_csv(
    raw_data_dir: Path=RAW_DIR,
    csv_glob: str="EIA_SUBREGION_*.csv",
    year_range: list[int]=None,
    authority: str="PJM"
) -> pd.DataFrame:
    """
    Load raw EIA-930 subregion CSVs
    """
    # Discover stored data files
    files = sorted(raw_data_dir.glob(csv_glob))
    if years is not None:
        pass    # TODO: Process the years range ig
    if not files:
        raise FileNotFoundError(f"No files matching {csv_glob} in {raw_data_dir}")

    # Reading data into frames
    frames = []
    for f in files:
        df = pd.read_csv(
            f, 
            usecols=list(EIA_COLUMNS),
            dtype={
                "Balancing Authority"       : "string",
                "Sub-Region"                : "string",
                "UTC Time at End of Hour"   : "string",
            },
            thousands=",",
        ).rename(columns=EIA_COLUMNS)
        
        # Filtering by `Balancing Authority` and marked its source
        df = df[df["authority"] == authority]
        df["source_file"] = f.name
        frames.append(df)

    # Return the concatenated frame
    return pd.concat(frames, ignore_index=True)


def clean_eia_frame(df: pd.DataFrame) -> pd.DataFrame:
    """
    Parse and clean data frame
    """
    pass
