from pathlib import Path

from . import data

import pandas as pd
import math
import plotly.colors
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots


# ----------------------------------------
# Plotly template 
# ----------------------------------------

BACKGROUND = "white"
TEXT_COLOR = "black"
TEXT_SECONDARY = "dimgray"
GRID_COLOR = "gainsboro"
LINE_COLOR = plotly.colors.sequential.Blues[6]

SEQUENTIAL_COLOR="Blues"    # For colorings of order on a sequential scale


def eda_template() -> go.layout.Template:
    """
    Shared graph objects template for eda
    """
    template = go.layout.Template()
    template.layout = go.Layout(
        paper_bgcolor=BACKGROUND,
        plot_bgcolor=BACKGROUND,
        font=dict(family="Inter, Helvetica, Arial, sans-serif", size=13, color=TEXT_COLOR),
        title=dict(font=dict(size=17), x=0, xanchor="left"),
        xaxis=dict(showgrid=False, linecolor=GRID_COLOR, ticks="outside", tickcolor=GRID_COLOR,
                   tickfont=dict(color=TEXT_SECONDARY)),
        yaxis=dict(gridcolor=GRID_COLOR, gridwidth=1, zeroline=False, linecolor=GRID_COLOR,
                   tickfont=dict(color=TEXT_SECONDARY)),
        hovermode="x unified",
        hoverlabel=dict(bgcolor=BACKGROUND, font=dict(color=TEXT_COLOR)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        margin=dict(l=60, r=30, t=80, b=50),
    )
    template.data.scatter = [go.Scatter(line=dict(width=2))]
    return template

pio.templates["eda"] = eda_template()

def n_sequential_colors(n: int):
    """
    n colors from the sequential scale, light to dark
    """
    return plotly.colors.sample_colorscale(SEQUENTIAL_COLOR, [0.3 + 0.7 * i / max(n - 1, 1) for i in range(n)])

# ----------------------------------------
# Data loading business
# ----------------------------------------
def load_authority_zones_parquet(path, spike_ratio: float=3.0):
    """
    Load the parquet of balancing authority's zone and flag the spikes 
    """
    # Load the data
    df = pd.read_parquet(path)
    df["zone"] = df["zone"].astype(str)
    df = df.sort_values(["zone", "datetime_utc"])

    # Spikes
    weekly_median = df.groupby("zone")["mw"].transform(
        lambda s: s.rolling(168, center=True, min_periods=24).median()
    )
    ratio = df["mw"] / weekly_median
    df["mw_spike"] = (ratio > spike_ratio) | (ratio < 1/spike_ratio)
    df["mw_raw"] = df["mw"]
    df.loc[df["mw_spike"], "mw"] = float("nan")

    # Local times
    local = df["datetime_local"]
    df["date"] = local.dt.tz_localize(None).dt.normalize()
    df["month_start"] = df["date"].dt.to_period("M").dt.to_timestamp()
    df["year"] = local.dt.year
    df["month"] = local.dt.month
    df["hour"] = local.dt.hour

    return df.reset_index(drop=True)

def _cell(panel_idx: int, n_cols: int) -> dict:
    """
    (row, col) of the panel index
    """
    return dict(row = (panel_idx // n_cols)+ 1 , col = (panel_idx % n_cols)+1)

# ----------------------------------------
# Helpers
# ----------------------------------------
def _select_zones(df: pd.DataFrame, select_zones: list[str] | None) -> list[str]:
    """
    Default to every zones if no particular list of zones supplied
    """
    return sorted(df["zone"].unique()) if select_zones is None else select_zones

def _grid(
    zones: list[str], 
    n_cols: int, 
    x_title: str|None = None,
    y_title: str|None = None,
    shared_xaxes: bool|str = True,
    shared_yaxes: bool|str = False,
    row_height: int=150
) -> go.Figure:
    """
    Plotting zones grid layouts as 1 panel per zone
    """
    # Getting the basic figure layout
    n_rows = math.ceil(len(zones) / n_cols)
    fig = make_subplots(
        rows = n_rows,
        cols = n_cols,
        subplot_titles = zones,
        shared_xaxes = shared_xaxes,
        shared_yaxes = shared_yaxes,
        x_title=x_title,
        y_title=y_title,
        vertical_spacing = 0.45/n_rows,
        horizontal_spacing = 0.05
    )
    fig.update_annotations(font=dict(size=12), xanchor="left")

    # Aligning panel tiles (to the left)
    for i, annotation in enumerate(fig.layout.annotations[:len(zones)]):
        col = (i % n_cols) + 1
        left_edge = fig.get_subplot(1, col).xaxis.domain[0]
        annotation.x = left_edge

    fig.update_layout(height=row_height * n_rows + 140, hovermode="closest")

    return fig


# ----------------------------------------
# Plots
# ----------------------------------------

def plot_daily_load_with_rolling_average(
    df: pd.DataFrame, 
    zones_selections: (list[str] | None) = None,
    rolling_window: int = 30,
    cols: int = 4
) -> go.Figure:
    """
    Plotting average daily energy usage within rolling window mean
    """
    # Computing statstics for the zones
    zones = _select_zones(df, zones_selections)
    daily_mean_load = df[df["zone"].isin(zones)].groupby(["zone", "date"])["mw"]    \
                        .mean()                                                     \
                        .unstack("zone")
    rolling_means = daily_mean_load.rolling(rolling_window, center=True).mean()

    # Plotting
    fig = _grid(zones, cols, shared_yaxes=False, x_title="Date", y_title="Daily average load (MW)")
    for i, zone in enumerate(zones):
        fig.add_trace(
            go.Scatter(
                x=daily_mean_load.index, 
                y=daily_mean_load[zone], 
                mode="lines", 
                showlegend=False,
                line=dict(color=LINE_COLOR, width=1), 
                opacity=0.3,
                hovertemplate=f"{zone} %{{x|%b %d %Y}}: %{{y:,.0f}} MW<extra>daily</extra>"
            ), **_cell(i, cols)
        )
        fig.add_trace(
            go.Scatter(
                x=rolling_means.index, 
                y=rolling_means[zone], 
                mode="lines", 
                showlegend=False,
                line=dict(color=LINE_COLOR, width=2),
                hovertemplate=f"{zone} %{{x|%b %Y}}: %{{y:,.0f}} MW<extra>30-day</extra>")
            , **_cell(i, cols)
        )
    fig.update_layout(title=f"Daily average load on rolling {rolling_window}-days window")
    return fig

def plot_data_gaps(df: pd.DataFrame, zone_selections: list[str] | None=None) -> go.Figure:
    """
    Missing or spiked hours per zone and month
    """
    zones = _select_zones(df, zone_selections)
    sub = df[df["zone"].isin(zones)].assign(bad=lambda d: d["mw"].isna())
    grid = sub.pivot_table(index="zone", columns="month_start", values="bad", aggfunc="sum")
    grid = grid.loc[sorted(grid.index, reverse=True)]

    fig = go.Figure(
        go.Heatmap(
            z=grid.values, 
            x=grid.columns, 
            y=grid.index,
            colorscale=SEQUENTIAL_COLOR, 
            colorbar=dict(title="Hours", thickness=12, outlinewidth=0),
            xgap=1, 
            ygap=1,
            hovertemplate="%{y} · %{x|%b %Y}<br>%{z} hours missing or spiked<extra></extra>",
        )
    )
    fig.update_layout(
        title="Missing or spiked hours by zone and month",
        hovermode="closest", height=600, yaxis=dict(showgrid=False), xaxis=dict(showgrid=False),
    )

    return fig

def plot_load_floor(
    df: pd.DataFrame,
    zones_selections: list[str]|None = None,
    quantile: float=0.05,
    n_cols: int = 4,
) -> go.Figure:
    """
    Plotting load floor based on the q-th quantile of hour load
    """
    # Computing 
    zones = _select_zones(df, zones_selections)
    monthly_floor = df[df["zone"].isin(zones)].groupby(["zone", "month_start"])["mw"]    \
                        .quantile(quantile).unstack("zone")
    smooth = monthly_floor.rolling(12, center=True, min_periods=6).mean()

    # Plotting
    fig = _grid(zones, n_cols, shared_yaxes=False,
                x_title="Date",
                y_title = f"Load floor, {int(quantile * 100)}-th percentile (MW)"
    )
    for i, zone in enumerate(zones):
        # Monthly floor (light)
        fig.add_trace(
            go.Scatter(
                x=monthly_floor.index,
                y=monthly_floor[zone],
                mode="lines",
                showlegend=(i == 0),
                legendgroup="monthly",
                name="Monthly floor",
                line=dict(color=LINE_COLOR, width=1),
                opacity=0.5,
                hovertemplate=f"{zone} %{{x|%b %Y}}: %{{y:,.0f}} MW<extra>monthly</extra>"
            ), **_cell(i, n_cols)
        )
        # 12-month rolling mean (bold)
        fig.add_trace(
            go.Scatter(
                x=smooth.index,
                y=smooth[zone],
                mode="lines",
                showlegend=(i == 0),
                name="12-months rolling average",
                legendgroup="12-months rolling average",
                line=dict(color=LINE_COLOR, width=2),
                hovertemplate=f"{zone} %{{x|%b %Y}}: %{{y:,.0f}} MW<extra>12-months rolling average</extra>"
            ), **_cell(i, n_cols)
        )
        fig.update_layout(
            title=f"Monthly load floor ({int(quantile * 100)}-th percentile of hourly load)",
            legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="right", x=1),
        )

    return fig

def plot_hourly_profile(
    df: pd.DataFrame, 
    zone_selections: list[str] | None = None,
    n_cols: int = 4,
) -> go.Figure:
    """
    Plotting average load by (local) hour of day
    """
    # Computing zones profile
    zones = _select_zones(df, zone_selections)
    profile = df[df["zone"].isin(zones)].groupby(["zone", "year", "hour"])["mw"]  \
                            .mean()
    years_range = sorted(df["year"].unique())

    # Plotting
    colors = dict(zip(years_range, n_sequential_colors(len(years_range))))
    fig = _grid(zones, n_cols, shared_yaxes=False,
                x_title="Hour of the day",
                y_title="Average load (MW)")
    for i, zone in enumerate(zones):
        for year in years_range:
            y = profile.loc[(zone, year)]
            fig.add_trace(
                go.Scatter(
                    x=y.index, 
                    y=y.values, 
                    mode="lines", 
                    name=str(year),
                    legendgroup=str(year), 
                    showlegend=(i == 0),
                    line=dict(color=colors[year], width=1.5),
                    hovertemplate=f"{zone} {year}, %{{x}}:00 — %{{y:,.0f}} MW<extra></extra>"
                ), **_cell(i, n_cols)
            )
    fig.update_xaxes(dtick=6, range=[0, 23])
    fig.update_layout(
        title="Average load by hour of day (Eastern)",
    )
    return fig
