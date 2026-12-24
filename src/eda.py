from pathlib import Path

from . import data

import pandas as pd
import plotly.colors
import plotly.graph_objects as go
import plotly.io as pio

DATA_FILE_PATH = data.CLEAN_DIR/"load_zones_hourly.parquet"

# ----------------------------------------
# Plotly template 
# ----------------------------------------

BACKGROUND = "white"
TEXT_COLOR = "black"

# Zone color palletes
ZONE_PALETTE = plotly.colors.Safe   # Setting color palette for the zones
ZONE_COLORS = {
    "DOM"   : ZONE_PALETTE[0],
    "AEP"   : ZONE_PALETTE[1],
    "AP"    : ZONE_PALETTE[2],
    "AE"    : ZONE_PALETTE[3],
    "PN"    : ZONE_PALETTE[4],
    "RECO"  : ZONE_PALETTE[5],
}

def eda_template() -> go.layout.Template:
    """
    Shared graph objects template for eda
    """
    pass

# ----------------------------------------
# Data loading business
# ----------------------------------------
def load_zones_data(path: Path=DATA_FILE_PATH, exclude_preliminary: bool=False) -> pd.DataFrame:
    """
    Loading zones parquet data file
    """
    df = pd.read_parquet(path)

    # Excluding RTO and preliminary days if requested
    df = df[df["zone"] != "RTO"].copy()
    df["zone"] = df["zone"].astype(str)
    if exclude_preliminary:
        df = df[~df["preliminary"]]

    # Getting time from the dataset
    local = df["datetime_local"].dt.tz_localize()
    df["date"] = local.dt.normalize()
    df["year"] = local.dt.year
    df["month"] = local.dt.month
    df["hour"] = local.dt.hour

    return df

# ----------------------------------------
# Plots
# ----------------------------------------
def plot_daily_load():
    """
    Plotting daily energy usage figures to prod the trends over time
    """
    pass

def plot_load_floor():
    """
    Plotting load floor
    """
    pass
