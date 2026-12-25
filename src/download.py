"""
Downloading EIA-930 dataset script.

EIA data source: https://www.eia.gov/electricity/gridmonitor/dashboard/electric_overview/ 
    These files are updated every 6 months

Usage: python -m src.download 
    Uhhh, since the paths are kinda coupled to the src/data.py file
"""

from pathlib import Path
from datetime import date
import sys
import requests

from . import data

# EIA data source metadata
BASE_URL = "https://www.eia.gov/electricity/gridmonitor/sixMonthFiles"
FILE_TEMPLATE = "EIA930_SUBREGION_{year}_{half}.csv"
HALVES = ("Jan_Jun", "Jul_Dec")
STARTING_POINT = (2019, HALVES[0])
CURRENT_YEAR = 2026
EXPECTED_HEADER = b'"Balancing Authority"'


def download_year_data(
    year: int, 
    half: str, 
    out_dir: Path=data.RAW_DIR,
    overwrite: bool=False,
    timeout: int=120
) -> Path:
    """
    Download 1 year of data files
    """
    # Setting the template
    name = FILE_TEMPLATE.format(year=year, half=half)
    dest = out_dir/name

    # Overwrite checking 
    if dest.exists() and not overwrite:
        print(f"Skipping {name} cuz it's exists!", file=sys.stderr)
        return dest

    # Requesting the data
    r = requests.get(f"{BASE_URL}/{name}", timeout=timeout)
    r.raise_for_status()

    # EIA answers missing files with 200 + an HTML page, so check the content itself
    if not r.content.startswith(EXPECTED_HEADER):
        raise ValueError(f"{name} header does not match EIA-930 expected header")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    print(f"Save data to {out_dir/name}, {len(r.content) / 1e6:.1f} MB", file=sys.stderr)

    return dest

def _available_halves(year: int) -> list[str]:
    """
    The full halves of `year` that EIA has published
    """
    today = date.today()
    current = (today.year, 0 if (today.month <= 6) else 1)
    start = (STARTING_POINT[0], HALVES.index(STARTING_POINT[1]))
    
    available_halves = []
    for i, half in enumerate(HALVES):
        if start <= (year, i) <= current:
            available_halves.append(half)
    return available_halves

def _is_in_progress(year: int, half: str) -> bool:
    """
    Checking if current period is still in progress
        Mainly to flag if the data is still being updated or not 
    """
    today = date.today()
    return year == today.year and HALVES.index(half) == (0 if (today.month <= 6) else 1)

def download_data(
    years: list[int],
    out_dir: Path=data.RAW_DIR,
    overwrite: bool=False,
    refresh_most_recent: bool=True,
    timeout: int=120
):
    """
    Download data for specified year range
    """
    for year in years:
        for half in _available_halves(year):
            refresh = overwrite or (refresh_most_recent and _is_in_progress(year, half))
            download_year_data(year, half, out_dir, overwrite=refresh)

if __name__ == "__main__":
    year_range = range(STARTING_POINT[0], CURRENT_YEAR+1)
    download_data(year_range, overwrite=True)
