# Currency Swap Valuation under Stochastic FX and Interest Rates

A proof-of-concept pricing project on a fixed-for-fixed USD/EUR currency swap, built using historical EUR/USD data, SQLite-based market data storage, Monte Carlo simulation, and stochastic short-rate scenarios.

## Project Summary

This repository studies how the quoted premium on a long-dated USD/EUR currency swap changes when exchange-rate volatility rises.

The project combines three parts:

- historical EUR/USD data cleaning and storage in SQLite
- cash-flow based valuation of a fixed-for-fixed currency swap
- Monte Carlo scenario analysis under stochastic FX and short-rate dynamics

The aim was to build a clean, defensible academic project with professional structure and reproducible outputs, without overstating model complexity.

---

## Key Highlights

- Processed and analyzed daily EUR/USD data from **2014-01-02 to 2023-11-30**
- Stored the time series in **SQLite** and benchmarked indexed retrieval
- Estimated annualized historical EUR/USD volatility at **7.89%**
- Built a **10-year fixed-for-fixed USD/EUR currency swap** valuation engine
- Simulated FX and rates jointly using:
  - Garman-Kohlhagen style FX dynamics
  - Vasicek short-rate models for USD and EUR
  - correlated shocks across rates and FX
- Compared:
  - contract-rate valuation
  - fair domestic fixed rate
  - a **tail-buffered quoted rate** for downside-risk-sensitive pricing

---

## Main Results

### Market Data Summary

| Metric | Value |
|---|---:|
| Start date | 2014-01-02 |
| End date | 2023-11-30 |
| Observations | 2,477 |
| Return observations | 2,476 |
| Spot min | 0.9616 |
| Spot max | 1.3927 |
| Spot mean | 1.1441 |
| Daily return mean | -0.000091 |
| Daily return standard deviation | 0.004972 |
| Annualized historical volatility | 7.8936% |

### SQLite Benchmark

| Metric | Value |
|---|---:|
| Repetitions | 300 |
| Avg. query time without index | 0.001974 sec |
| Avg. query time with index | 0.001866 sec |
| Indexed improvement | 5.51% |

### Base Valuation

At spot **1.0908 USD/EUR** and historical volatility **7.8936%**:

| Metric | Value |
|---|---:|
| Contract domestic fixed rate | 4.0000% |
| Contract PV mean (receiver) | -51,062 |
| Contract PV standard deviation | 2,193,556 |
| Contract PV 5th percentile | -3,993,550 |
| Fair domestic fixed rate | 4.0632% |
| Tail-buffered quoted rate | 4.2412% |
| Tail-buffer risk premium | 17.80 bps |

### Volatility Sensitivity

| FX Volatility | Fair Domestic Fixed Rate | Tail-Buffered Quoted Rate | Risk Premium |
|---:|---:|---:|---:|
| 5.8936% | 4.0564% | 4.1618% | 10.54 bps |
| 7.8936% | 4.0632% | 4.2095% | 14.63 bps |
| 10.8936% | 4.0729% | 4.2858% | 21.29 bps |

From the historical-volatility case to the **+3 vol-point shock**:

- quoted rate rises from **4.2095%** to **4.2858%**
- increase of **7.63 bps**
- relative increase of **1.81%**

## Interpretation

Two points stand out:

1. The **fair domestic fixed rate** moves only modestly as FX volatility increases.
2. The **quoted rate** rises more clearly once a downside-risk buffer is added.

That distinction is important. In this setup, pure expected-value pricing is only mildly volatility-sensitive. The more meaningful premium response appears when pricing is extended to reflect tail-risk exposure in simulated scenarios.

---

## Visual Outputs

### EUR/USD Spot Exchange Rate

![EUR/USD Spot Exchange Rate](outputs/figures/eurusd_spot_series.png)

The historical EUR/USD series spans a full decade and captures multiple market regimes, which makes it a reasonable basis for long-dated scenario analysis.

### Distribution of Daily Log Returns

![Distribution of Daily Log Returns](outputs/figures/eurusd_log_return_histogram.png)

The return distribution is centered near zero but shows visible tails, supporting the use of a volatility-aware simulation framework rather than a fully static valuation setup.

### Sample Simulated EUR/USD Path

![Sample Simulated EUR/USD Path](outputs/figures/sample_simulated_fx_path.png)

This is one sample Monte Carlo path over the 10-year horizon. It is included to illustrate the stochastic path generation used in the valuation engine.

### Fair Domestic Fixed Rate vs FX Volatility

![Fair Domestic Fixed Rate vs FX Volatility](outputs/figures/fair_rate_vs_volatility.png)

The fair rate increases only slightly as volatility rises, which is consistent with the largely linear structure of the underlying swap cash flows.

### Tail-Buffered Quoted Rate vs FX Volatility

![Risk-Adjusted Domestic Fixed Rate vs FX Volatility](outputs/figures/risk_adjusted_rate_vs_volatility.png)

This is the key pricing result of the project. As volatility rises, the quoted domestic fixed rate increases more visibly once downside-risk loading is incorporated.

### Premium Change vs FX Volatility

![Premium Change vs FX Volatility](outputs/figures/premium_change_pct_vs_volatility.png)

This plot summarizes the relative increase in quoted premium across the modeled volatility range.

---

## Methodology

### 1) Market Data

- Daily EUR/USD spot data was cleaned and standardized
- The processed series was stored in SQLite
- Daily log returns were used to estimate annualized historical volatility

### 2) Swap Structure

- fixed-for-fixed USD/EUR currency swap
- annual coupon payments
- 10-year maturity
- notionals aligned at spot so the initial exchange is approximately at par

### 3) Stochastic Scenario Model

- FX modeled using Garman-Kohlhagen style risk-neutral drift
- USD and EUR short rates modeled using Vasicek processes
- correlated shocks applied across domestic rate, foreign rate, and FX

### 4) Pricing Outputs

The project reports three distinct quantities:

- **Contract PV**: valuation under the chosen contractual fixed rate
- **Fair domestic fixed rate**: domestic fixed rate that sets expected receiver PV close to zero
- **Tail-buffered quoted rate**: a stylized quoted rate that adds a buffer for downside tail loss in the simulated PV distribution

This final quoted rate is intentionally a practical extension rather than a strict no-arbitrage output. It is included to study how premium-setting changes when volatility worsens downside risk.

---

## Repository Structure

```text
currency-swap-valuation/
├── data/
│   ├── raw/
│   ├── processed/
│   └── sql/
├── outputs/
│   ├── figures/
│   └── tables/
├── scripts/
│   ├── 01_download_fx_data.py
│   ├── 02_build_fx_database.py
│   ├── 03_benchmark_database.py
│   ├── 04_estimate_fx_volatility.py
│   ├── 05_run_base_valuation.py
│   ├── 06_run_vol_sensitivity.py
│   └── 07_make_plots.py
├── src/
│   ├── analytics.py
│   ├── config.py
│   ├── database.py
│   ├── gk_model.py
│   ├── market_data.py
│   ├── plots.py
│   ├── rates.py
│   ├── stochastic_model.py
│   ├── swap.py
│   └── valuation.py
├── tests/
├── README.md
└── requirements.txt
```

---

## How to Run

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the full pipeline from the repository root:

```bash
python scripts/01_download_fx_data.py
python scripts/02_build_fx_database.py
python scripts/03_benchmark_database.py
python scripts/04_estimate_fx_volatility.py
python scripts/05_run_base_valuation.py
python scripts/06_run_vol_sensitivity.py
python scripts/07_make_plots.py
```

Generated outputs are written to:

- `outputs/tables/`
- `outputs/figures/`

---

## Output Files

### Tables

- `outputs/tables/fx_data_summary.csv`
- `outputs/tables/database_benchmark.csv`
- `outputs/tables/base_valuation_summary.csv`
- `outputs/tables/vol_sensitivity_summary.csv`

### Figures

- `outputs/figures/eurusd_spot_series.png`
- `outputs/figures/eurusd_log_return_histogram.png`
- `outputs/figures/sample_simulated_fx_path.png`
- `outputs/figures/fair_rate_vs_volatility.png`
- `outputs/figures/risk_adjusted_rate_vs_volatility.png`
- `outputs/figures/premium_change_pct_vs_volatility.png`

---

## Scope and Limitations

This repository is a proof of concept, not a production pricing library.

It does not attempt to model:

- cross-currency basis dynamics
- multi-curve discounting
- collateral or CSA conventions
- calibration to market swap curves
- option-implied volatility surfaces
- XVA adjustments

The tail-buffered quoted rate is a stylized extension used for scenario-based premium analysis.

---

## Conclusion

This project shows that a clean Python-based workflow can be used to:

- organize and query historical FX data reproducibly
- value a long-dated currency swap through simulated cash-flow scenarios
- separate expected-value pricing from downside-risk-sensitive quoted pricing
- study how higher FX volatility affects quoted premium requirements

Overall, the results suggest that while the fair rate is only mildly sensitive to volatility, the quoted premium becomes more responsive once tail-risk considerations are explicitly incorporated.