import pandas as pd

from pathlib import Path

# ----------------------------------------
# EIA-930 data
# ----------------------------------------

# Data range
STARTING_YEAR = 2019
CURRENT_YEAR = 2026

# Setting data directory layout 
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT/"data"/"raw"
CLEAN_DIR = ROOT/"data"/"cleaned"

# EIA data formattings
EIA_TIME_FORMAT = "%m/%d/%Y %I:%M:%S %p" # i.e. 1/13/2026 12:00:00 AM
AUTHORITY_TZ = {
    "PJM"  : "America/New_York",
    "ERCO" : "America/Chicago",
    "CISO" : "America/Los_Angeles",
}
EIA_COLUMNS = {
    "Balancing Authority"       : "authority",
    "Sub-Region"                : "zone",
    "UTC Time at End of Hour"   : "end_utc",
    "Demand (MW)"               : "mw",
}

def read_raw_eia_csv(
    raw_data_dir: Path=RAW_DIR,
    csv_glob: str="EIA930_SUBREGION_*.csv",
    year_range: list[int]=None,
    authority: str="PJM"
) -> pd.DataFrame:
    """
    Load raw EIA-930 subregion CSVs for one balancing authority
    """
    # Discover stored data files
    files = sorted(raw_data_dir.glob(csv_glob))
    if year_range is not None:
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
    df = df.copy()

    # Relabeling time since EIA labels hours by their END, so shift back to hour-beginning (in UTC)
    end = pd.to_datetime(df["end_utc"], format=EIA_TIME_FORMAT, utc=True)
    df["datetime_utc"] = end - pd.Timedelta(hours=1)

    # Keep the later occurrence of the overlaps
    len_before = len(df)
    df = df.drop_duplicates(["datetime_utc", "zone"], keep="last")
    if len(df) < len_before:
        print(f"Dropped {len_before - len(df)} duplicate rows")

    # Filtering negative megaWatts usage (impossible to have physically)
    df["mw_nonpositive"] = df["mw"] <= 0
    df.loc[df["mw_nonpositive"], "mw"] = float("nan")

    # Keep only usable columns and sort by zone
    df = df[["authority", "datetime_utc", "zone", "mw", "mw_nonpositive", "source_file"]]
    return df.sort_values(["zone", "datetime_utc"]).reset_index(drop=True)


def build_zone_hourly(df: pd.DataFrame, preliminary_days: int=90):
    """
    Put every zone on a complete hourly grid
    """
    # Enumerating all (zone, hour) pairs 
    zn_hr_index = pd.MultiIndex.from_product(
        [sorted(df["zone"].unique()), pd.date_range(df["datetime_utc"].min(), df["datetime_utc"].max(), freq="h"),],
        names = ["zone", "datetime_utc"]
    )

    z = df.set_index(["zone", "datetime_utc"]).reindex(zn_hr_index).reset_index()

    # Extra pre-cautious filtering
    z["hour_missing"] = z["source_file"].isna() # Missing data could be introduced under the re-indexing
    z["mw_nonpositive"] = z["mw_nonpositive"].fillna(False).astype(bool)

    # Convert to local time
    z["datetime_local"] = z["datetime_utc"].dt.tz_convert(AUTHORITY_TZ[z["authority"][0]])

    # Preliminary cutoffs
    if preliminary_days is not None:
        cutoff = z["datetime_utc"].max() - pd.Timedelta(days=preliminary_days)
        z["preliminary"] = z["datetime_utc"] > cutoff
    
    # Stores the `zone` as a category
    z["zone"] = z["zone"].astype("category")

    return z.sort_values(["zone", "datetime_utc"]).reset_index(drop=True)


def report(z: pd.DataFrame) -> pd.DataFrame:
    """
    Print quick integrity checks, returns the per-zone, per-year table
    """
    start, end = z["datetime_utc"].min(), z["datetime_utc"].max()
    print(f"Range: {start} -> {end}")
    print(f"Zones ({z['zone'].nunique()}): {', '.join(map(str, z['zone'].cat.categories))}")

    # Counting gaps per zone and year
    year = z["datetime_utc"].dt.year.rename("year")
    per = z.groupby(["zone", year], observed=True).agg(
        hours=("datetime_utc", "size"),
        missing_hours=("hour_missing", "sum"),
        missing_mw=("mw", lambda s: s.isna().sum()),
        nonpositive=("mw_nonpositive", "sum"),
    )

    # Gaps are usually authority-wide, so summarize by year (worst zone)
    print("\nPer year (worst zone):")
    print(per.groupby("year").max().to_string())

    # Call out zones whose gaps differ from the rest of the authority
    typical = per.groupby("year")["missing_mw"].transform("median")
    odd = per[per["missing_mw"] != typical]
    if not odd.empty:
        print("\nZone-years with gaps that differ from the median zone:")
        print(odd.to_string())
    print(f"\nPreliminary rows: {z['preliminary'].sum():,}")

    return per

def write_processed_data_to_parquet(df: pd.DataFrame, name: str, out_dir: Path=CLEAN_DIR, verbose: bool=False):
    """
    Dump processed data frames to a Parquet file
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir/name
    df.to_parquet(path, index=False)
    if verbose:
        print(f"Wrote {len(df)} rows to {path}")


# ----------------------------------------
# Census''s counties data
# ----------------------------------------
CENPOP_DATA_URL = "https://www2.census.gov/geo/docs/reference/cenpop2020/county/CenPop2020_Mean_CO.txt"

def get_census_counties_data_parquet(out_path: Path=RAW_DIR/"census_counties_data.parquet", verbose: bool=False):
    # Download counties census data into a dataframe
    df = pd.read_csv(CENPOP_DATA_URL, dtype={"STATEFP": str, "COUNTYFP": str}, encoding="utf-8-sig")

    # Renaming the columns for usage
    df["fips"] = df["STATEFP"] + df["COUNTYFP"]
    df = df.rename(columns={
            "COUNAME": "county", 
            "STNAME": "state", 
            "POPULATION": "population",
            "LATITUDE": "lat", 
            "LONGITUDE": "lon",
        }
    )

    # Saving the dataframe
    df.to_parquet(path=out_path)
    if verbose:
        print(f"Counties data saved to {out_path}")


