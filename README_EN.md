# BTC Price vs Sharpe Regime Plot

This project uses Python to plot Bitcoin historical price and Sharpe Ratio, with color-coded regimes for different risk/momentum conditions.

## Example Output

### Main (2-panel) figure

![Main Figure](docs/main_plot.png)

### Recent 1Y zoom figure

![Recent 1Y Figure](docs/recent_plot.png)

## Features

- Top panel: `BTC Price + Sharpe` overlay (dual y-axis)
- Bottom panel: `BTC Price` colored by Sharpe regime, with background shading
- Extra second window: zoomed BTC price chart for the most recent 1 year (same logic)
- Different Sharpe thresholds before and after `2024-01-01`

## Plain-English Sharpe Explanation

- Bitcoin Sharpe means: "How much return you get on average for each unit of volatility risk you take." Higher is usually better risk-adjusted performance.
- 👉 When Sharpe is very low, it often means "you took a lot of volatility but got little return" - this condition tends to appear near market bottoms.

## Why split Sharpe thresholds by date (2024-01-01)?

This split is a modeling assumption for practical strategy needs, not a claim that market rules changed forever.

Reasoning:

1. After US spot Bitcoin ETF approval on **2024-01-10**, institutional/traditional capital could enter more efficiently, making market participation more Wall Street-driven.
2. When participant structure changes, one fixed Sharpe threshold set may no longer behave the same way because volatility and trend dynamics can shift.
3. So this project uses two threshold regimes:
   - Before `2024-01-01`: high `> 2.5`, low `< -1`
   - On/after `2024-01-01`: high `> 2.0`, low `< -0.75`

These are tunable strategy parameters, not universal truths. You can adjust them based on your own research.

## Environment

- Python 3.10+

## Install

```bash
pip install -r requirements.txt
```

## Run

```bash
python3 plot_btc_sharpe.py
```

Optional arguments:

```bash
python3 plot_btc_sharpe.py --symbol BTC-USD --window 365 --rf 0.0
```

- `--symbol`: Yahoo Finance ticker (default: `BTC-USD`)
- `--window`: Rolling Sharpe window in days (default: `365`)
- `--rf`: Annual risk-free rate as decimal (default: `0.0`)

Generate README images (no GUI window):

```bash
MPLBACKEND=Agg python3 plot_btc_sharpe.py --no-show --save-main docs/main_plot.png --save-recent docs/recent_plot.png
```

## Project Structure

```text
.
├── README.md
├── README_EN.md
├── requirements.txt
└── plot_btc_sharpe.py
```
