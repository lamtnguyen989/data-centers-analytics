import pandas as pd

from pathlib import Path

# Setting data directory layout 
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT/"data"/"raw"
CLEAN_DIR = ROOT/"data"/"cleaned"

# PJM data formattings
PJM_TIME_FORMAT = "%m/%d/%Y %I:%M:%S %p" # i.e. 1/13/2026 12:00:00 AM
EASTERN_TZ = "America/New_York"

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

def sum_up_hourly_zone(areas: pd.DataFrame) -> pd.DataFrame:
    """
    Sum(marize) load areas into zones
    """
    areas = areas.assign(mw_missing=areas["mw"].isna())
    z = areas.groupby(["zone", "datetime_utc"], as_index=False).agg(
        mw = ("mw", "sum"),
        n_load_areas = ("load_area", "nunique"),
        any_mw_missing = ("mw_missing", "any"),
        all_verified = ("is_verified", "all"),
        verified_share = ("is_verified", "mean")
    )

    # Replaces malformed load area with NaN values
    z.loc[z["any_mw_missing"], "mw"] = float("nan")
    z = z.drop(columns="any_mw_missing")
    
    # Convert a local (eastern) time
    z["datetime_local"] = z["datetime_utc"].dt.tz_convert(EASTERN_TZ)

    # Revision preliminary cutoff
    cutoff = z["datetime_utc"].max() - pd.Timedelta(days=90)
    z["preliminary"] = z["datetime_utc"] > cutoff

    # Stores the `zone` as a category
    z["zone"] = z["zone"].astype("category")

    return z.sort_values(["zone", "datetime_utc"]).reset_index(drop=True)

def report(z: pd.DataFrame) -> None:
    """
    Print quick integrity checks.
    """
    start, end = z["datetime_utc"].min(), z["datetime_utc"].max()
    expected = len(pd.date_range(start, end, freq="h"))
    print(f"Range: {start} -> {end}  ({expected:,} hours)")
    print(f"Zones: {', '.join(map(str, z['zone'].cat.categories))}")

    per_zone = z.groupby("zone", observed=True).agg(
        hours=("datetime_utc", "size"),
        missing_mw=("mw", lambda s: s.isna().sum()),
        min_areas=("n_load_areas", "min"),
        max_areas=("n_load_areas", "max"),
        unverified_hours=("all_verified", lambda s: (~s).sum()),
    )
    per_zone["missing_hours"] = expected - per_zone["hours"]
    issues = per_zone[
        (per_zone["missing_hours"] > 0)
        | (per_zone["missing_mw"] > 0)
        | (per_zone["min_areas"] != per_zone["max_areas"])
    ]
    if issues.empty:
        print("No missing hours, missing MW, or load-area count changes.")
    else:
        print("Zones needing attention:")
        print(issues.to_string())

    # Do the zones add up to the RTO total?
    zones_only = z[z["zone"] != "RTO"].groupby("datetime_utc")["mw"].sum()
    rto = z[z["zone"] == "RTO"].set_index("datetime_utc")["mw"]
    gap_pct = ((zones_only - rto) / rto * 100).dropna()
    print(f"Sum of zones vs RTO: median gap {gap_pct.median():.3f}%, "
          f"max abs gap {gap_pct.abs().max():.3f}%")
    print(f"Preliminary rows (last 90 days): {z['preliminary'].sum():,}")


if __name__ == "__main__":
    # Just make then clean data directory
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    # Process raw dataset
    areas = read_raw_pjm_csv()
    areas = clean_pjm_frame(areas.copy())
    zones = sum_up_hourly_zone(areas)
    report(zones)

    # Dump the processed frames as Parquet
    areas.to_parquet(CLEAN_DIR/"load_area_hourly.parquet", index=False)
    areas.to_parquet(CLEAN_DIR/"load_zones_hourly.parquet", index=False)

    print(f"Wrote {len(areas):,} load-area rows and {len(zones):,} zone rows to {CLEAN_DIR}")
