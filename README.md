# Value of a Forecast: GB Day-Ahead Power Price Forecasting and Battery Dispatch

**How much value can a forecast-driven battery schedule capture in the Great Britain (GB) day-ahead market, and how robust is that value across market scenarios, forecast errors and operating costs?**

The project forecasts GB day-ahead prices, turns the forecasts into a battery charge/discharge schedule, and compares the result with a simple benchmark and a perfect-foresight upper bound.

## At a glance

**Answer.** Dispatching a 20 MW / 20 MWh battery on a day-ahead price forecast earned **£33.84 per MW per day** over 542 out-of-sample days (31 May 2024 to 29 Mar 2026), against **£22.19** for a fixed-hours rule and **£37.71** with perfect foresight. The forecast captured **75% of the gap**.

![Battery revenue by schedule](reports/m3_ladder.png)

**Findings**
1. **Forecast pays.** Moving from copying yesterday's prices (34% captured) to a model that uses the demand, wind and solar forecasts (ridge, 73%) is worth about £6/MW/day.
2. **Better accuracy did not mean more money.** LightGBM cut the typical price error by about 30% against ridge but added at most about 3 points of value captured. A battery needs the hours ranked correctly, not prices predicted precisely.
3. **The remaining gap is lost on ordinary days, not extreme ones.** On days with a price spike or negative prices the forecast captures 83% of the gap; on flat days 72%. Ordinary days account for 82% of what is still missed.
4. **A windier market is better for the battery.** In an illustrative scenario with 15% more wind, prices fall but daily spreads widen, and battery revenue rises about 6%. In line with the findings across 'extreme' days, where it's easier for the forecast to identify high and low prices, but struggles with a congregated market with narrow spreads between highs and lows.

Every input is restricted to what was published before the 09:50 gate closure on the day before delivery, and an automated test checks it on every row.

---

**Software**
- Python **3.13** 

**Data.** Six public NESO files (Prices, demand forecast, embedded wind and solar forecasts, transmission wind forecast), downloaded by hand (no API key). Names, sources, retrieval dates and handling rules are in `DATA.md`; the files are not committed. See section 11 for where to save them.

---

- Inspired by the open-source [EpexPredictor](https://github.com/b3nn0/EpexPredictor); this is an independent implementation with a different scope.
