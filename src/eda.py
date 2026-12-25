from pathlib import Path

from . import data

import pandas as pd
import plotly.colors
import plotly.graph_objects as go
import plotly.io as pio


# ----------------------------------------
# Plotly template 
# ----------------------------------------

BACKGROUND = "white"
TEXT_COLOR = "black"

# Zone color palletes
ZONE_PALETTE = plotly.colors.qualitative.Safe   # Setting color palette for the zones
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
