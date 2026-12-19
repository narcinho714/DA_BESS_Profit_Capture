# Value of a Forecast: GB Day-Ahead Power Price Forecasting and Battery Dispatch

**How much value can a forecast-driven battery schedule capture in the Great Britain (GB) day-ahead market, and how robust is that value across market scenarios, forecast errors and operating costs?**

The project forecasts GB day-ahead prices, turns the forecasts into a battery charge/discharge schedule, and compares the result with a simple benchmark and a perfect-foresight upper bound.

## At a glance

**Answer.** Dispatching a 20 MW / 20 MWh battery on a day-ahead price forecast earned **£33.84 per MW per day** over 542 out-of-sample days (31 May 2024 to 29 Mar 2026), against **£22.19** for a fixed-hours rule and **£37.71** with perfect foresight. The forecast captured **75% of the gap**.

![Battery revenue by schedule](reports/m3_ladder.png)

**Five findings**
1. **Using fundamentals is what pays.** Moving from copying yesterday's prices (34% captured) to a model that uses the demand, wind and solar forecasts (ridge, 73%) is worth about £6/MW/day.
2. **Better accuracy did not mean more money.** LightGBM cut the typical price error by about 30% against ridge but added at most about 3 points of value captured. A battery needs the hours ranked correctly, not prices predicted precisely.
3. **The remaining gap is lost on ordinary days, not extreme ones.** On days with a price spike or negative prices the forecast captures 83% of the gap; on flat days 72%. Ordinary days account for 82% of what is still missed.
4. **A windier market is better for the battery.** In an illustrative scenario with 15% more wind, prices fall but daily spreads widen, and battery revenue rises about 6%.

Every input is restricted to what was published before the 09:50 gate closure on the day before delivery, and an automated test checks it on every row.

> **Disclaimer.** Historical simulation for research and learning.

---

## 1. Summary

| | |
|---|---|
| **Market** | GB day-ahead wholesale electricity market (N2EX hourly auction). |
| **Price unit** | GBP/MWh |
| **Resolution** | Hourly |
| **Forecast model** | Three LightGBM variants against naive and ridge baselines |
| **Scenarios** | Bearish, central and bullish, made by changing fundamentals |
| **Asset (hypothetical)** | 20 MW / 20 MWh (1-hour) battery, 85% round-trip efficiency, SoC window 10-90%, 1 cycle per day, £5/MWh degradation cost. Illustrative, editable in `config/config.yaml`. |
| **Decision layer** | Linear-programme dispatch |
| **Analysis window** | Prices and M1: 1 Jan 2023 onwards (1,416 complete delivery days). Forecasting: **2 Jan 2023 to 29 Mar 2026 (907 days)**, the days on which every leak-safe input exists (section 5.2). The 2021-22 energy crisis is excluded from the headline and kept as a sensitivity. |
| **Information cut-off** | 09:50 GMT on the day before delivery (N2EX gate closure). No feature uses anything published later; checked by an automated test. |
| **Benchmarks** | Fixed-hour schedule (charge 04:00, discharge 18:00 local time, every day), forecast-driven schedule, perfect foresight |
| **Final outputs** | Reproducible pipeline (`python -m src.run_all`), this write-up, results and charts in `reports/` |
| **Headline result (M3)** | Forecast-driven battery £33.84/MW/day vs benchmark £22.19 and perfect foresight £37.71: **75% of the gap captured** 542 test days (31 May 2024 to 29 Mar 2026) |
| **M1 result (ceiling)** | Perfect foresight £38.00/MW/day vs fixed-hour benchmark £22.36/MW/day, so a forecast can capture at most about £15.6/MW/day above the benchmark |

---

## 2. Requirements

**Software**
- Python **3.13** 

**Data.** Six public NESO files (Prices, demand forecast, embedded wind and solar forecasts, transmission wind forecast), downloaded by hand (no API key). Names, sources, retrieval dates and handling rules are in `DATA.md`; the files are not committed. See section 11 for where to save them.

**Accounts and keys:** none needed.

---

## 4. Next steps

1. **Test on fresh data.** All models were scored on the same 542 days. The next step is a later period that no model has seen, once leak-safe transmission wind forecasts are available for it. LightGBM v4 (section 8.6) would be evaluated there.
2. **Weather from 2024.** Add archived weather forecasts (Open-Meteo, fixed two-day lead) and test whether they add value beyond the published demand, wind and solar forecasts.
3. **Cut-off buffer.** Some forecasts arrive minutes before 09:50; re-run with a 30-minute safety buffer.
4. **Stronger rule-based benchmarks**, for example dispatching on a seven-day average price shape.
5. **Hourly demand profile** from the demand forecast's cardinal points, once their time basis is confirmed.
6. **Half-hourly resolution and intraday re-optimisation**, if a consistent, licensed history exists.

---

## 5. Data

### 5.1 Price file

**Source.** NESO data portal, dataset "Day-Ahead Power Exchange prices (Nord Pool)", data file "N2EX GB Day-Ahead Price". Retrieved 17 Nov 2026. Licence: NESO Open Data Licence v1.0. Full details in `DATA.md`.

| Check | Result |
|---|---|
| Rows | 45,217 hourly periods |
| First / last period | 2021-09-20 22:00 / 2026-11-17 22:00 |
| Missing, duplicate or gapped periods | None |
| Rows per calendar date | Exactly 24, including UK clock-change days |
| Complete GB delivery days | 1,883 |
| Negative-price hours | 591 |
| Price range | -54.17 to 2,000.05 |

**Timezone.** The loader treats the file as UTC and derives the GB delivery day in `Europe/London`.

**Regimes.** Average prices differ sharply: about £198-204/MWh in the 2021-22 energy crisis against £73-£113 from 2023 to 2026.

**Analysis window.** The headline results use delivery days from **1 January 2023** (`data_window.analysis_start` in the config), which gives **1,416 complete days**. The 2021-22 crisis inflates the ceiling (perfect-foresight mean £54.02/MW/day over the full 1,883 days versus £38.00 from 2023) and would distort every comparison, so it is reported as a sensitivity only.

### 5.2 Feature inputs

Every feature for delivery day D uses only information published at or before **09:50 UK time on D-1**. Full details and handling rules are in `DATA.md`.

| Input | Source | Usable days from 2023 | Notes |
|---|---|---|---|
| Demand forecast | NESO Historic Day Ahead Demand Forecasts | 1,386 | Latest issue before the cut-off; daily max, min and range |
| Embedded wind and solar forecast | NESO Embedded Solar and Wind Forecast archives 2023-26 | 1,413 | Hourly runs; latest before the cut-off; half-hours to hourly UTC |
| Transmission wind forecast | NESO Historic Day Ahead Wind Forecasts | 930 | One issue per day; about 30% are issued on or after the delivery day and dropped; **none usable after 29 Mar 2026** |
| Calendar | `holidays` package | All | Local hour, day of week, month, weekend, bank holidays |
| Lagged prices | Price file | All | 24 h, 168 h, previous day's mean; never from the delivery day itself |
| Weather | Not used in version 1 | - | See below |
| Gas | Not used in version 1 | - | No clean, licensed history found |

**Feature table:** `python -m src.features.build` writes `data/cache/features.parquet`: 21,766 hourly rows, **907 complete delivery days from 2 Jan 2023 to 29 Mar 2026**. A day is kept only if every source supplies every hour.

**Weather decision.** Version 1 has no raw weather features. The demand, wind and solar forecasts already carry the weather's effect on the power system, and no leak-safe weather forecast archive covering 2023 was found. Adding weather from 2024 onwards is listed as a next step (section 4).

**Sources reviewed and rejected.** Elexon's day-ahead wind and solar forecast (DGWS) is published at about 16:45 UTC on D-1, after gate closure. NESO's Demand Data Update is a rolling window with no publication times; it is used for sanity checks only.

---

## 6. Scope and assumptions

- **Price-taker:** the battery does not move the price.
- **Settlement:** scheduled volumes are assumed to clear at the actual day-ahead price. No order-book, partial-fill or route-to-market effects.
- **Information timing:** forecasts for delivery day D use only information published at or before the N2EX day-ahead gate closure, **09:50 UK time on D-1** (`gate_closure_local` in the config).
- **Delivery day:** the `Europe/London` calendar day, so some days have 23 or 25 hours.
- **Asset (illustrative, all set in `config/config.yaml`):**

| Parameter | Value |
|---|---|
| Power | 20 MW |
| Energy | 20 MWh (1-hour duration) |
| Round-trip efficiency | 85% (applied as the square root, about 92.2%, on each of charge and discharge) |
| State-of-charge window | 10-90% (2-18 MWh, so 16 MWh usable) |
| Start and end-of-day state of charge | 10% (2 MWh) |
| Cycles per day | 1 (daily discharge limited to 16 MWh of stored energy) |
| Degradation cost | £5 per MWh discharged |

- **One block each way:** with these settings the battery charges in one block and discharges in one block each day.
- **Excluded:** ancillary and balancing revenue, intraday, network charges and taxes.

---

## 7. Method

**Features.** Built only from information available at the cut-off (section 5.2). Each row stores the issue time of every forecast it uses, and `check_no_leakage` fails the build and the tests if any is later than the cut-off.

**Forecasting.** Naive (same hour yesterday or last week), ridge regression, and three LightGBM variants: v1 (base inputs), v2 (plus 12 day-shape inputs) and v3 (v2's inputs, trained on each hour's price relative to the day's average, with the day's level taken from v2). LightGBM settings are fixed in code and were not tuned on test days. Every variant tried is recorded in `VARIANT_LOG` (`src/forecast/run_m2.py`) and reported. Walk-forward validation only, with no random splits: the first model trains on the first 365 days of the feature table, forecasts the next 28, is refitted with those days added, and so on. `min_train_days` and `step_days` are in the config. Report MAE, RMSE and bias overall and by hour, plus **hour-pick scores**: how often the forecast picks each day's cheapest and dearest hour, and the **regret** (£/MWh lost, at actual prices, by using the forecast's pick instead of the best hour). Also by season, wind/solar/demand condition and price level, including negative-price and spike periods.

**Scenarios.** One trained model, re-run with a few documented changes to wind, solar and demand inputs. Adjustment sizes come from historical forecast errors or are clearly labelled as illustrative stresses.

**Battery dispatch.** For each delivery day, a linear programme maximising `Σ price × (discharge − charge) − degradation cost × throughput`, subject to power, energy and state-of-charge limits with efficiency, a cycle limit and an end-of-day state-of-charge target. The day ends at the same state of charge it started at. Solver: `scipy.optimize.linprog` (HiGHS).

**Benchmarks.**
- **Fixed-hour benchmark:** charges at 04:00 and discharges at 18:00 (Europe/London local time) every day, whatever the prices. The hours were chosen a priori as a plausible overnight low and evening peak, not fitted to the data. Because it ignores prices it is deliberately simple.
- **Forecast-driven schedule:** optimised on forecast prices, then paid at actual prices.
- **Perfect foresight:** the same optimiser given each day's actual prices. It picks different hours every day and may skip days where the spread does not cover the degradation cost. It is an unattainable upper bound, not a forecast.

**Headline model rule (fixed before any forecast-driven backtest).** The headline forecast-driven result uses the model with the lowest combined cheapest- and dearest-hour regret in the walk-forward validation. Every model's battery result is reported as well. The rule is set in advance so that the headline is not picked after seeing which model earned most.

**Metrics.** Net revenue per MW per day (net £ ÷ 20 MW, averaged over complete delivery days); value captured = (forecast-driven − benchmark) ÷ (perfect foresight − benchmark).

**Sensitivity.** Efficiency, degradation cost, cycle limits, added forecast noise and bias, seasons and volatility regimes, with and without the 2021-22 crisis period, and with the best days removed.

---

## 8. Results

Only numbers from reproducible runs appear here. Reproduce with `python -m src.backtest.run_m1` (section 11).

### 8.1 Perfect foresight vs benchmark (M1)

Window: 1 Jan 2023 onwards, 1,416 complete delivery days, 20 MW / 20 MWh battery. Net of the £5/MWh degradation cost, in £/MW/day unless stated.

| Metric | Perfect foresight | Fixed-hour benchmark (04:00 / 18:00) |
|---|---|---|
| Mean | **38.00** | **22.36** |
| Median | 28.44 | 15.34 |
| Total (£, whole fleet of 20 MW) | 1,076,291 | 633,268 |
| Profitable days | 99.93% | 89.12% |
| Worst day | 0.00 | -33.43 |
| Share of total from top 5% of days | 17% | 23% |

Perfect foresight is handed each day's actual prices, so it picks the best hours that day. The benchmark uses the same hours every day. The gap between them, about **£15.6/MW/day**, is the most a forecast-driven schedule can add over the benchmark. Value captured is the share of that gap a forecast closes. Checks that passed on every day: perfect foresight is never below the benchmark, the battery ends the day at its target state of charge, and there is one charge and one discharge block.

Outputs: `reports/m1_summary_from_2023-01-01.json` and `reports/m1_ceiling_from_2023-01-01.png`. Daily detail is written to `data/cache/` (git-ignored).

### 8.2 Forecast accuracy (M2)

Walk-forward validation: 20 folds, **542 test days (31 May 2024 to 29 Mar 2026)**, 13,007 hours, every model scored on the same hours. Errors are forecast minus actual, in £/MWh. A plain-English guide to these results is in `reports/M2_forecast_results_explained.pdf`.

| Metric | Naive 24h | Naive 168h | Ridge | LightGBM v1 | v2 | **v3 (headline)** |
|---|---|---|---|---|---|---|
| MAE | 17.83 | 22.28 | 14.74 | 10.81 | **10.29** | 10.36 |
| RMSE | 32.68 | 38.72 | 23.81 | 19.68 | 19.00 | **18.86** |
| Bias | +0.08 | +0.22 | -6.40 | -2.19 | -1.30 | -1.30 |
| Cheapest hour picked exactly | 18.5% | 17.0% | 31.0% | 31.5% | 32.7% | **33.6%** |
| Dearest hour picked exactly | 45.2% | 44.3% | **53.7%** | 50.9% | 53.0% | 51.3% |
| Cheapest-hour regret | 12.62 | 10.80 | 4.84 | 4.58 | 4.08 | **3.73** |
| Dearest-hour regret | 6.81 | 6.73 | 2.36 | 2.57 | **2.25** | 2.36 |
| **Combined regret** | 19.43 | 17.53 | 7.21 | 7.15 | 6.34 | **6.09** |

**Findings.** Using the demand, wind and solar forecasts is key: combined regret falls from £19.43 (copying yesterday) to £7.21 (ridge). LightGBM then cuts the typical error by a further quarter, but at first barely improves hour-picking (v1). Adding day-shape inputs (v2) and training on the shape of the day directly (v3) brings combined regret down to £6.09, mostly by picking better charging hours. The v2 and v3 gains are modest (about 11% and 4%) and were designed after the v1 results were seen.

**Where forecasts go wrong** (`reports/m2_error_analysis.csv`):
- **Price extremes, for every model.** Spike hours (£150 and above, 225 hours) are under-forecast by about £49-89 and negative-price hours (214) over-forecast by about £11-56. These are the most valuable hours for a battery.
- **Ridge's -£6.40 bias comes from ordinary hours, not spikes** (-£5.73 on normal hours), worst in spring and winter. A suspected cause, not yet tested: the linear model extrapolates the rising wind-capacity input.
- **Wind.** Copying yesterday is £15 too high on windy days and £8 too low on calm days. The learning models show no such lean. Windy hours and winter are still the hardest (v2 MAE about £13 vs £8 in summer).

**What LightGBM relies on** (`reports/m2_lgbm_importance.csv`, v2): recent prices about 59%, wind about 12%, demand about 9%. Only one of the 12 shape inputs (yesterday's maximum) is in the top 10.

**Variant log** (all reported; none dropped): naive 24h, naive 168h, ridge; LightGBM v1; v2 and v3 (added 6 Dec 2026 after the v1 results were seen).

Outputs: `reports/m2_baselines.json`, `reports/m2_error_analysis.csv`, `reports/m2_lgbm_importance.csv`, `reports/m2_mae_by_hour.csv`. Forecasts used by M3: `data/cache/m2_predictions.parquet` (git-ignored). Reproduce with `python -m src.forecast.run_m2` then `python -m src.forecast.error_analysis`.

### 8.3 Dispatch value and value captured (M3)

542 test days (31 May 2024 to 29 Mar 2026), 20 MW / 20 MWh battery, net of the £5/MWh degradation cost. Each forecast's prices go into the same optimiser; every schedule is paid at **actual** prices. Benchmark and perfect foresight are re-run on the same days, so they differ from the M1 figures (which cover 1,416 days).

![Battery revenue by schedule](reports/m3_ladder.png)

| Schedule | Mean £/MW/day | Median | Worst day | Loss days | Value captured |
|---|---|---|---|---|---|---|
| Benchmark (04:00 / 18:00) | 22.19 | 15.00 | -25.05 | 58 | 0% |
| Naive 24h | 27.43 | 18.55 | -47.16 | 38 | 34% |
| Naive 168h | 27.62 | 18.12 | -26.99 | 33 | 35% |
| Ridge | 33.47 | 23.26 | -10.62 | 7 | 73% |
| LightGBM v1 | 33.35 | 23.82 | -14.20 | 8 | 72% |
| LightGBM v2 | 33.91 | 24.57 | -6.97 | 5 | 76% |
| **LightGBM v3 (headline)** | **33.84** | **24.06** | **-6.87** | **4** | **75%** |
| Perfect foresight | 37.71 | 28.03 | 0.00 | 0 | 100% |

Value captured = (schedule - benchmark) / (perfect foresight - benchmark), computed on period totals. Ranges: block bootstrap with 7-day blocks, 2,000 draws.

**Findings**
1. **A forecast is worth about £11.65/MW/day over the fixed-hour rule** (+53%), and cuts losing days from 58 to 4.
2. **Using fundamentals is what pays; model sophistication barely does.** Ridge beats copying yesterday by £4.95-7.41/MW/day. LightGBM v3 beats ridge by -£0.08 to +£0.82: the range includes zero, so the gain is not established. v2 and v3 are tied (range -£0.25 to +£0.40).
3. **Better accuracy did not mean more money.** LightGBM cut the typical price error by about 30% against ridge (section 8.2) but added at most about 3 points of value captured. The battery needs the hours ranked correctly, not prices predicted precisely.
4. **The remaining gap is mostly on ordinary days, not extreme ones.** This contradicts the expectation stated after the M2 error analysis. On the 93 days with a spike (£150 and above) or a negative-price hour, v3 captures 83% of the gap; on the 449 ordinary days, 72%. Ordinary days account for 82% of v3's shortfall to perfect foresight. A likely reason: on extreme days the best hours stand out, so a forecast that under-calls the size of a spike still picks the right hour; on flat days, small errors reorder the hours.
5. **The headline rule did its job.** v2 earned £0.07/MW/day more than v3, well within noise. v3 remains the headline because the rule was fixed before the results were seen.

Outputs: `reports/m3_summary.json`, `reports/m3_monthly.csv`, `reports/m3_analysis.json`, `reports/m3_ladder.png`. Daily results: `data/cache/m3_daily.parquet` (git-ignored). Reproduce with `python -m src.backtest.run_m3` then `python -m src.backtest.m3_analysis`.

### 8.4 Scenario comparison

![Scenario price curves](reports/scenario_curves.png)

| | Bearish (wind +15%, demand -3%) | Central | Bullish (wind -15%, demand +3%) |
|---|---|---|---|
| Mean price (£/MWh) | 76.82 | 81.21 | 85.71 |
| Mean daily spread (£/MWh) | **62.60** | 60.39 | 58.42 |
| Negative-price hours | **181** | 109 | 51 |
| Battery revenue (£/MW/day) | **34.73** | 32.65 | 30.75 |
| Inputs capped at training range | 2.7% | 0% | 0.6% |

**Finding: the battery earns more in the windier, cheaper market.** Lower prices come with a wider daily spread and more negative-price hours, and the battery is paid on the spread, not the level: about +£2.08/MW/day (+6%) in the bearish case and -£1.90 (-6%) in the bullish case. The central scenario reproduces the headline forecasts exactly (checked by a test). Because recent prices are left unchanged, these shifts describe a one-day surprise rather than a sustained change in the market, and understate a lasting shift.

Outputs: `reports/scenarios.json`, `reports/scenario_curves.csv`, `reports/scenario_curves.png`. Reproduce with `python -m src.scenarios.market`.

### 8.5 Robustness

Does the headline (75% of the gap captured, £11.66/MW/day over the benchmark) survive changed assumptions? Same 542 test days, headline forecast (LightGBM v3), all settings fixed before running. Larger batteries get a matching benchmark (2-hour: charge 03:00-04:00, discharge 17:00-18:00; 2 cycles: charge 04:00 and 13:00, discharge 08:00 and 18:00), chosen a priori.

| Test | Setting | Benchmark | Forecast | Perfect | Forecast gain | Value captured |
|---|---|---|---|---|---|---|
| Central (M3) | £5/MWh, 20 MW / 20 MWh, 1 cycle | 22.19 | 33.84 | 37.71 | 11.66 | **75.1%** |
| Stronger benchmark | dispatch on yesterday's prices | 27.42 | 33.84 | 37.71 | 6.42 | **62.4%** |
| Degradation cost | £0/MWh | 25.87 | 37.53 | 41.40 | 11.66 | 75.1% |
| Degradation cost | £15/MWh | 14.81 | 26.48 | 30.41 | 11.67 | 74.8% |
| Battery | 2-hour (20 MW / 40 MWh) | 39.72 | 65.09 | 71.74 | 25.36 | **79.2%** |
| Battery | 2 cycles per day | 22.90 | 37.61 | 44.43 | 14.71 | **68.3%** |

All figures in £/MW/day.

**Findings**
1. **A forecast beats a sensible no-model rule, not just fixed hours.** Dispatching on yesterday's prices earns £27.42; the forecast adds £6.42/MW/day on top and captures 62% of the remaining gap.
2. **The operating-cost assumption does not matter.** From £0 to £15/MWh degradation, the forecast's gain stays at £11.66-11.67 and value captured at 75%: every schedule cycles fully on almost every day, so the cost falls on all of them alike.
3. **A longer battery more than doubles the forecast's value** (£25.36/MW/day, 79% captured): charging over more hours forgives a slightly wrong hour. **Two cycles a day is harder** (68%): the second cycle relies on the smaller morning and midday swings.

**How value falls as forecasts get worse.** The headline forecast's own errors are scaled up or down (0x is a perfect forecast, 2x is double the error):

![Value captured against forecast error](reports/robustness_error_curve.png)

Outputs: `reports/robustness.csv`, `reports/robustness_error_curve.png`. Reproduce with `python -m src.scenarios.robustness`.

### 8.6 What did not work

- **First benchmark was too weak.** The original fixed-hour benchmark (charge 02:00, discharge 16:00) earned only **£4.50/MW/day** over the same window. That is a benchmark that barely trades at useful times, and it would have made any forecast look better than it is
- **Single-hour regret was an imperfect guide to battery value.** v3 had lower combined regret than v2 but earned slightly less (a tie within noise). The battery charges over about two hours (it draws about 17.4 MWh at up to 20 MW), so the cheapest *pair* of hours matters, not only the cheapest single hour.
- **LightGBM v4 was designed but deliberately not run.** It would train like v3 with each training day's three cheapest and three dearest hours weighted three times, plus a two-hour "cheapest pair" regret score. It was conceived after the M3 battery results on the test days were seen, so running it on the same days would amount to choosing a model with hindsight. It is left for evaluation on a fresh period of data (section 4).
- **Block fragmentation with a 50% end-of-day state of charge.** An early battery setting allowed the optimiser to split charging and discharging into several blocks per day. Setting the start and end state of charge to 10% fixed it, and the change is covered by tests.

---

## 9. Limitations

- Simulation only: no execution, liquidity or market impact.
- Price-taker with assumed fills at the day-ahead price.
- Hourly resolution hides within-hour variation.
- The 20 MW / 20 MWh asset, efficiency, state-of-charge window and degradation cost are illustrative, and results depend on them.
- The headline window excludes the 2021-22 crisis, so it describes a calmer price regime.
- Archived forecasts may be more accurate than what was available in real time.
- Forecasts under-call price spikes and negative prices, the hours worth most to a battery (section 8.2).
- LightGBM v2 and v3 were designed after earlier test results were seen; all variants are reported.
- Differences between ridge and the LightGBM variants in battery value are within bootstrap noise (section 8.3).
- The benchmark is a single fixed-hour rule; a stronger rule-based schedule would narrow the value a forecast adds.
- **Not yet tested on fresh data.** All models were scored on the same 542 days. LightGBM v4 (section 8.6) and any further variant should be evaluated on a later period that no model has seen, once leak-safe wind forecasts are available for it.
- No raw weather or gas price features in version 1. Lagged prices carry the gas-driven price level.
- The forecasting period ends on 29 Mar 2026: after that, NESO's transmission wind forecasts are stamped on the delivery day and cannot be used. About 30% of earlier days are also dropped for late wind forecasts, so results cover 907 days, not the full price history.
- Some forecasts are issued only minutes before the 09:50 cut-off, which a real trader might not act on in time. A safety buffer is a planned sensitivity.
- Where a forecast's time zone was undocumented, the reading that can only drop days (never admit a late forecast) was used.
- Scenario assumptions are simplified stresses: illustrative input shifts with recent prices held fixed, so they describe a one-day surprise rather than a sustained market change.
- Results depend on the period, source and asset parameters.
- A good forecast is not proof of a durable trading edge.

---

```bash
git clone https://github.com/narcinho714/ggg.git
cd ggg
python -m venv .venv               # use Python 3.13; on Windows: py -3.13 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## 12. Testing and quality

- Timestamp handling, clock-change days (23 and 25 hours), contiguity and completeness.
- Truncated edge days are never mistaken for clock-change days.
- Data-dependent tests skip cleanly when the raw file is absent.
- Leakage test: no feature uses information published after the cut-off; the test also proves it catches a forecast stamped one minute late.
- Battery tests: state of charge within limits, no simultaneous charge and discharge, energy balance, a hand-calculated revenue case, 23- and 25-hour days, and perfect foresight never below the benchmark.
- Shape-model tests: the day-shape inputs and LightGBM v3 do not change when a test day's actual prices change.
- Walk-forward tests: every training day precedes every test day, each day is tested once, and regret matches a hand calculation.
- Scenario tests: the central scenario reproduces the headline forecasts exactly, and shifted inputs never leave the training range.
- M3 tests: a forecast equal to actual prices earns exactly perfect foresight, no schedule beats perfect foresight, and value captured is 0% and 100% at the end points.
- Fixed random seeds (LightGBM deterministic mode, seed 42; bootstrap seed 42), so every run gives identical numbers.
- `ruff` lint checks pass.
- Note: two price tests assert on the last date of the current CSV (2026-11-17). They will need updating when the file is refreshed.

---

## 14. Acknowledgements and data attribution

**Supported by National Energy SO Open Data.**

- Inspired by the open-source [EpexPredictor](https://github.com/b3nn0/EpexPredictor); this is an independent implementation with a different scope.
