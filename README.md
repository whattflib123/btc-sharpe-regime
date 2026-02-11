# BTC Price vs Sharpe Regime Plot

這個專案用 Python 畫出比特幣歷史價格與 Sharpe Ratio，並用顏色標示不同風險/動能區間。


## Example Output

### Main (2-panel) figure

![Main Figure](docs/main_plot.png)

### Recent 1Y zoom figure

![Recent 1Y Figure](docs/recent_plot.png)

## Features

- 上圖：`BTC 價格 + Sharpe` 疊圖（雙軸）
- 下圖：`BTC 價格`（依 Sharpe regime 上色，含背景色塊）
- 額外第二視窗：最近一年放大版 BTC 價格圖（沿用同一邏輯）
- 針對 `2024-01-01` 前後使用不同門檻

## 解釋說明
- 比特幣 Sharpe 就是「每承擔一份波動風險，平均換到多少報酬」，數字越高通常代表風險報酬表現越好。
- 👉 Sharpe 很低時，通常代表「價格已經跌到大家承擔了很多波動，但幾乎沒拿到報酬」——而這種狀態，往往只會出現在市場接近底部的時候。

## 為什麼sharpe的篩選條件要照日期分割 (2024-01-01)?

這個分割是需求層面的建模假設，不是宣稱「市場規律永久改變」。

觀點如下：

1. 美國現貨比特幣 ETF 在 **2024-01-10** 獲批後，機構與傳統資金的進出效率提升，資金結構更偏向華爾街主導。
2. 當市場參與者結構改變時，原本同一組 Sharpe 門檻可能不再同樣有效，因為波動與趨勢型態可能改變。
3. 因此本專案把 regime 門檻分為兩段：
   - `2024-01-01` 之前：高區 `> 2.5`、低區 `< -1`
   - `2024-01-01`（含）之後：高區 `> 2.0`、低區 `< -0.75`

這是可調的策略化參數，不是固定真理；可依你的研究結果再微調。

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

可選參數：

```bash
python3 plot_btc_sharpe.py --symbol BTC-USD --window 365 --rf 0.0
```

- `--symbol`: Yahoo Finance 代號（預設 `BTC-USD`）
- `--window`: 滾動 Sharpe 視窗天數（預設 `365`）
- `--rf`: 年化無風險利率（小數，預設 `0.0`）

產生 README 用圖片（無 GUI 視窗）：

```bash
MPLBACKEND=Agg python3 plot_btc_sharpe.py --no-show --save-main docs/main_plot.png --save-recent docs/recent_plot.png
```

## Project Structure

```text
.
├── README.md
├── requirements.txt
└── plot_btc_sharpe.py
```
