# Tangency Portfolio — Optimised System
## Files
| File | Purpose |
|------|---------|
| `strategy_optimized.py` | Core ML engine (10 vulnerability fixes) |
| `app_streamlit.py` | Interactive Streamlit web app |
| `dashboard.html` | Standalone browser dashboard (no install needed) |

## 10 Vulnerabilities Fixed

| # | Bug | Fix |
|---|-----|-----|
| 1 | **Look-ahead bias** in target: `Future_Return` was shifted forward *after* training split | Strictly compute target before split; last `PREDICTION_WINDOW` rows excluded |
| 2 | **Data leakage** in `RobustScaler` was fit on full dataset | Scaler now fit on **train only**, transform applied to test |
| 3 | **Stop-loss retroactive**: applied after all returns computed | Sequential day-by-day stop application |
| 4 | **Drawdown denominator bug**: `(cum_spy - running_max_spy) / cum_spy.cummax()` | Fixed to `/running_max_spy` consistently |
| 5 | **Hardcoded 252** trading days per year everywhere | Uses `len(returns)` for accurate annualisation |
| 6 | **Ill-conditioned covariance matrix**: standard sample cov can be singular | Ledoit-Wolf shrinkage estimator added |
| 7 | **Regime quantile NaN**: `rolling(252).quantile()` on short early data → all NaN | Added `min_periods=63` guard |
| 8 | **Transaction cost one-leg only**: `0.001` per trade was one-way | Two-leg round-trip: `0.0005 × 2 per position change` |
| 9 | **No random seed** on GBM model | `random_state=42` added to all stochastic estimators |
| 10 | **Division by zero** in metrics: `ann_vol = 0` → `Sharpe = NaN` | All denominators guarded with `if vol else 0` |

## Run Streamlit App
```bash
pip install streamlit yfinance ta scikit-learn scipy plotly pandas numpy
streamlit run app_streamlit.py
```
Opens at http://localhost:8501

## Use HTML Dashboard
Simply open `dashboard.html` in any browser — no installation needed.
It uses synthetic realistic data to demonstrate all charts interactively.

## Disclaimer
For research and educational purposes only. Not financial advice.
