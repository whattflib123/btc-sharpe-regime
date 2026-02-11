#!/usr/bin/env python3
"""
Plot Bitcoin historical price and rolling Sharpe ratio.

Usage:
  1) Install dependencies:
     pip install yfinance pandas numpy matplotlib
  2) Run:
     python plot_btc_sharpe.py

Defaults:
  - Symbol: BTC-USD
  - Interval: 1 day
  - Rolling window: 365 days
  - Risk-free rate (annual): 0.0
  - Annualization factor: 365 (crypto trades every day)
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D


def _ensure_series(data: pd.Series | pd.DataFrame, name: str) -> pd.Series:
    if isinstance(data, pd.Series):
        return data
    if isinstance(data, pd.DataFrame) and data.shape[1] == 1:
        return data.iloc[:, 0]
    raise ValueError(f"{name} must be a pandas Series or a single-column DataFrame.")


def fetch_price_history(symbol: str) -> pd.DataFrame:
    cache_dir = os.path.join(tempfile.gettempdir(), "yfinance_tz_cache")
    os.makedirs(cache_dir, exist_ok=True)
    yf.set_tz_cache_location(cache_dir)

    data = yf.download(symbol, period="max", interval="1d", auto_adjust=True, progress=False)
    if data.empty:
        raise ValueError(f"No data returned for symbol: {symbol}")
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    if "Close" not in data.columns:
        raise ValueError("Downloaded data does not contain 'Close' column.")
    return data


def compute_rolling_sharpe(
    close: pd.Series,
    window: int = 365,
    risk_free_rate_annual: float = 0.0,
    annualization_factor: int = 365,
) -> pd.Series:
    close = _ensure_series(close, "close")
    daily_returns = close.pct_change()
    rf_daily = risk_free_rate_annual / annualization_factor
    excess_returns = daily_returns - rf_daily

    rolling_mean = excess_returns.rolling(window=window).mean()
    rolling_std = excess_returns.rolling(window=window).std()
    sharpe = np.sqrt(annualization_factor) * (rolling_mean / rolling_std)
    return sharpe


def _build_price_segments(
    df: pd.DataFrame, sharpe: pd.Series
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[str], dict[str, str], pd.Series, pd.Series]:
    close = _ensure_series(df["Close"], "df['Close']")
    sharpe = _ensure_series(sharpe, "sharpe")

    cutoff = pd.Timestamp("2024-01-01")
    sharpe_aligned = sharpe.reindex(df.index)
    index_ts = pd.to_datetime(df.index)
    is_post_2024 = index_ts >= cutoff

    regime = pd.Series("neutral", index=df.index)
    regime[(~is_post_2024) & (sharpe_aligned < -1.0)] = "low"
    regime[(~is_post_2024) & (sharpe_aligned > 2.5)] = "high"
    regime[is_post_2024 & (sharpe_aligned < -0.75)] = "low"
    regime[is_post_2024 & (sharpe_aligned > 2.0)] = "high"

    x = mdates.date2num(df.index.to_pydatetime())
    y = close.to_numpy(dtype=float)
    points = np.array([x, y]).T.reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)

    color_map = {
        "low": "#2e8b57",
        "neutral": "#1f77b4",
        "high": "#f2c230",
    }
    segment_colors = regime.iloc[:-1].map(color_map).to_list()
    return x, y, segments, segment_colors, color_map, sharpe, regime


def _shade_regime_background(
    ax: plt.Axes, index: pd.Index, regime: pd.Series, regime_name: str, facecolor: str, alpha: float
) -> None:
    mask = (regime == regime_name).to_numpy()
    if mask.size == 0 or not mask.any():
        return
    starts = np.where(mask & ~np.r_[False, mask[:-1]])[0]
    ends = np.where(mask & ~np.r_[mask[1:], False])[0]
    last_idx = len(index) - 1
    for start, end in zip(starts, ends):
        span_end = min(end + 1, last_idx)
        ax.axvspan(index[start], index[span_end], facecolor=facecolor, alpha=alpha, zorder=0)


def _plot_price_regime_panel(
    ax: plt.Axes, df: pd.DataFrame, sharpe: pd.Series, symbol: str, title: str, legend_loc: str = "upper left"
) -> None:
    x, y, segments, segment_colors, color_map, _, regime = _build_price_segments(df=df, sharpe=sharpe)
    _shade_regime_background(ax, df.index, regime, "low", facecolor="#b8e3b8", alpha=0.52)
    _shade_regime_background(ax, df.index, regime, "high", facecolor="#f7e6a1", alpha=0.52)

    price_lc = LineCollection(segments, colors=segment_colors, linewidth=1.6, zorder=3)
    ax.add_collection(price_lc)
    ax.set_xlim(x.min(), x.max())
    ax.set_ylim(np.nanmin(y), np.nanmax(y))
    ax.set_title(title, pad=12)
    ax.set_xlabel("Date")
    ax.set_ylabel("Price (USD)")
    ax.grid(alpha=0.25)
    ax.legend(
        handles=[
            Line2D([0], [0], color=color_map["neutral"], lw=1.8, label=f"{symbol} Price (Neutral)"),
            Line2D([0], [0], color=color_map["low"], lw=1.8, label=f"{symbol} Price (Low: < -1 pre-2024 / < -0.75 post-2024)"),
            Line2D([0], [0], color=color_map["high"], lw=1.8, label=f"{symbol} Price (High: > 2.5 pre-2024 / > 2.0 post-2024)"),
        ],
        loc=legend_loc,
    )


def build_plot(
    df: pd.DataFrame,
    sharpe: pd.Series,
    symbol: str,
    window: int,
    show: bool = True,
    save_main_path: str | None = None,
    save_recent_path: str | None = None,
) -> None:
    fig, (ax_price, ax_price_only) = plt.subplots(2, 1, figsize=(14, 11), sharex=True)
    ax_sharpe = ax_price.twinx()

    x, y, segments, segment_colors, color_map, sharpe, regime = _build_price_segments(df=df, sharpe=sharpe)

    ax_sharpe.plot(sharpe.index, sharpe, color="#d62728", linewidth=1.0, label=f"{window}D Rolling Sharpe", zorder=2)

    price_lc = LineCollection(segments, colors=segment_colors, linewidth=1.5, zorder=4)
    ax_price.add_collection(price_lc)

    ax_price.set_xlim(x.min(), x.max())
    ax_price.set_ylim(np.nanmin(y), np.nanmax(y))

    y_min, y_max = ax_sharpe.get_ylim()
    if y_min < -1:
        ax_sharpe.axhspan(y_min, -1, facecolor="#b8e3b8", alpha=0.38, zorder=0)
    if y_max > 2.5:
        ax_sharpe.axhspan(2.5, y_max, facecolor="#f0b6ad", alpha=0.38, zorder=0)

    ax_price.set_title(f"{symbol} Historical Price vs Rolling Sharpe Ratio ({window}D)", pad=12)
    ax_price.set_xlabel("Date")
    ax_price.set_ylabel("Price (USD)", color="#1f77b4")
    ax_sharpe.set_ylabel("Sharpe Ratio", color="#d62728")
    ax_price.grid(alpha=0.25)

    price_legend = ax_price.legend(
        handles=[
            Line2D([0], [0], color=color_map["neutral"], lw=1.6, label=f"{symbol} Price (Neutral)"),
            Line2D([0], [0], color=color_map["low"], lw=1.6, label=f"{symbol} Price (Low: < -1 pre-2024 / < -0.75 post-2024)"),
            Line2D([0], [0], color=color_map["high"], lw=1.6, label=f"{symbol} Price (High: > 2.5 pre-2024 / > 2.0 post-2024)"),
        ],
        loc="upper left",
    )
    sharpe_legend = ax_sharpe.legend(loc="upper right")
    ax_price.add_artist(price_legend)
    ax_sharpe.add_artist(sharpe_legend)
    _plot_price_regime_panel(
        ax=ax_price_only,
        df=df,
        sharpe=sharpe,
        symbol=symbol,
        title=f"{symbol} Historical Price (Color by Sharpe Regime)",
    )
    fig.tight_layout()
    if save_main_path:
        os.makedirs(os.path.dirname(save_main_path) or ".", exist_ok=True)
        fig.savefig(save_main_path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()
    else:
        plt.close(fig)

    one_year_start = df.index.max() - pd.Timedelta(days=365)
    mask = pd.to_datetime(df.index) >= one_year_start
    df_recent = df.loc[mask]
    sharpe_recent = sharpe.loc[mask]
    if len(df_recent) < 2:
        df_recent = df
        sharpe_recent = sharpe

    fig_recent, ax_recent = plt.subplots(figsize=(14, 6))
    _plot_price_regime_panel(
        ax=ax_recent,
        df=df_recent,
        sharpe=sharpe_recent,
        symbol=symbol,
        title=f"{symbol} Recent 1Y Price (Zoomed, Color by Sharpe Regime)",
    )
    fig_recent.tight_layout()
    if save_recent_path:
        os.makedirs(os.path.dirname(save_recent_path) or ".", exist_ok=True)
        fig_recent.savefig(save_recent_path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()
    else:
        plt.close(fig_recent)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plot BTC historical price and rolling Sharpe ratio.")
    parser.add_argument("--symbol", default="BTC-USD", help="Yahoo Finance ticker symbol, default: BTC-USD")
    parser.add_argument("--window", type=int, default=365, help="Rolling window length in days, default: 365")
    parser.add_argument(
        "--rf",
        type=float,
        default=0.0,
        help="Annual risk-free rate as decimal (e.g., 0.02 for 2%%), default: 0.0",
    )
    parser.add_argument("--save-main", default=None, help="Path to save the main (2-panel) figure as PNG.")
    parser.add_argument("--save-recent", default=None, help="Path to save the recent 1Y figure as PNG.")
    parser.add_argument("--no-show", action="store_true", help="Do not open plot windows (useful for CI/headless).")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.window < 2:
        print("Error: --window must be >= 2", file=sys.stderr)
        return 1

    df = fetch_price_history(args.symbol)
    sharpe = compute_rolling_sharpe(
        close=df["Close"],
        window=args.window,
        risk_free_rate_annual=args.rf,
        annualization_factor=365,
    )
    build_plot(
        df=df,
        sharpe=sharpe,
        symbol=args.symbol,
        window=args.window,
        show=not args.no_show,
        save_main_path=args.save_main,
        save_recent_path=args.save_recent,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
