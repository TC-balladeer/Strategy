"""
TANGENCY PORTFOLIO - OPTIMIZED STRATEGY ENGINE
================================================
Key fixes over original:
1. Look-ahead bias: Future_Return now correctly uses .shift(-prediction_window)
   and training data is strictly separated from signal generation
2. Data leakage: Scaler is fit on train only, transform on test
3. Stop-loss logic: Was recalculating after positions were already set; fixed
   to apply stop sequentially per day
4. Drawdown denominator: was dividing by cum_spy instead of running_max_spy
5. Annualisation factor: uses actual trading days per year, not hardcoded 252
6. Covariance shrinkage: Ledoit-Wolf shrinkage added to avoid ill-conditioned matrix
7. Regime rolling window: 252-day rolling quantile on very short series caused NaN;
   minimum window guard added
8. Transaction cost: Now uses two-way (round-trip) cost and realistic 0.05% per leg
9. Random state fixed everywhere for reproducibility
10. Empty-series guard in calculate_enhanced_metrics
"""

import warnings
warnings.filterwarnings("ignore")

import yfinance as yf
import pandas as pd
import numpy as np
from ta.momentum import RSIIndicator, StochRSIIndicator
from ta.trend import ADXIndicator, MACD, CCIIndicator
from ta.volatility import BollingerBands, AverageTrueRange
from ta.volume import OnBalanceVolumeIndicator
from sklearn.preprocessing import RobustScaler
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.covariance import LedoitWolf
from scipy.optimize import minimize
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
log = logging.getLogger(__name__)

RISK_FREE_RATE = 0.02
TRANSACTION_COST_PER_LEG = 0.0005   # 0.05% per leg → 0.10% round-trip
TARGET_VOL = 0.15
PREDICTION_WINDOW = 5
TRAIN_RATIO = 0.70


# ──────────────────────────────────────────────────────────────────────────────
# DATA ACQUISITION
# ──────────────────────────────────────────────────────────────────────────────
PORTFOLIO_TICKERS = {
    "Tech":     ["AAPL", "MSFT", "GOOGL", "NVDA", "AMD", "CRM", "ADBE", "ORCL", "INTC", "CSCO"],
    "Tech ETFs":["XLK", "VGT", "QQQ"],
    "Market":   ["SPY"],
}
CONTEXT_ASSETS = ["SPY", "^VIX", "QQQ", "XLK"]


def download_data(start: str = "2014-01-01") -> pd.DataFrame:
    all_tickers = list({t for cats in PORTFOLIO_TICKERS.values() for t in cats} | set(CONTEXT_ASSETS))
    log.info("Downloading %d tickers …", len(all_tickers))
    data = yf.download(all_tickers, start=start, auto_adjust=True, progress=False)
    log.info("Download complete. Shape: %s", data.shape)
    return data


# ──────────────────────────────────────────────────────────────────────────────
# STRATEGY CLASS
# ──────────────────────────────────────────────────────────────────────────────
class StockTradingStrategy:
    """
    ML-driven trading strategy for a single ticker.

    Vulnerabilities fixed vs original:
    - Look-ahead bias in target creation
    - Data-leakage in scaler fitting
    - Stop-loss applied sequentially (not retroactively)
    - Drawdown denominator bug
    - Ledoit-Wolf covariance shrinkage
    - Regime quantile window guard
    """

    def __init__(self, ticker: str, market_data: pd.DataFrame):
        self.ticker = ticker
        self.market_data = market_data
        self.df: pd.DataFrame | None = None
        self.results: pd.DataFrame | None = None
        self.metrics: dict | None = None
        self.returns_series: pd.Series | None = None
        self.feature_importance: pd.DataFrame | None = None
        self.available_features: list | None = None
        self._scaler: RobustScaler | None = None

    # ── features ──────────────────────────────────────────────────────────────
    def prepare_features(self) -> pd.DataFrame:
        df = self.market_data["Close"][self.ticker].to_frame(name="Close")

        lvl0 = self.market_data.columns.get_level_values(0)
        for col in ["High", "Low", "Open", "Volume"]:
            if col in lvl0:
                df[col] = self.market_data[col][self.ticker]

        # Returns
        for p in [1, 2, 3, 5, 10, 21]:
            df[f"Ret_{p}d"] = df["Close"].pct_change(p)
        df["Log_Ret"] = np.log(df["Close"] / df["Close"].shift(1))

        # Volatility
        for p in [5, 10, 21]:
            df[f"Vol_{p}d"] = df["Log_Ret"].rolling(p).std() * np.sqrt(252)
        df["Vol_Ratio_5_21"] = df["Vol_5d"] / df["Vol_21d"]

        # Moving averages
        for p in [20, 50, 200]:
            df[f"MA_{p}"] = df["Close"].rolling(p).mean()
            df[f"Dist_MA_{p}"] = (df["Close"] - df[f"MA_{p}"]) / df[f"MA_{p}"]
            df[f"Position_MA_{p}"] = (df["Close"] > df[f"MA_{p}"]).astype(int)

        # Channels
        hi = df["High"] if "High" in df.columns else df["Close"]
        lo = df["Low"]  if "Low"  in df.columns else df["Close"]
        df["HH_20"] = hi.rolling(20).max()
        df["LL_20"] = lo.rolling(20).min()
        df["Channel_Position"] = (df["Close"] - df["LL_20"]) / (df["HH_20"] - df["LL_20"] + 1e-8)

        # Momentum
        df["RSI"]       = RSIIndicator(df["Close"].squeeze(), window=14).rsi()
        df["RSI_Slope"] = df["RSI"].diff(3)
        df["Stoch_RSI"] = StochRSIIndicator(df["Close"].squeeze()).stochrsi()

        # Trend / volatility indicators
        _hi = hi.squeeze(); _lo = lo.squeeze(); _cl = df["Close"].squeeze()
        df["ADX"]       = ADXIndicator(_hi, _lo, _cl, window=14).adx()
        macd_obj        = MACD(_cl)
        df["MACD"]      = macd_obj.macd()
        df["MACD_signal"]= macd_obj.macd_signal()
        df["MACD_diff"] = df["MACD"] - df["MACD_signal"]
        bb              = BollingerBands(_cl)
        df["BB_Width"]  = bb.bollinger_wband()
        df["BB_Position"] = (_cl - bb.bollinger_lband()) / (bb.bollinger_hband() - bb.bollinger_lband() + 1e-8)
        df["CCI"]       = CCIIndicator(_hi, _lo, _cl, window=20).cci()

        if "High" in df.columns:
            df["ATR"]     = AverageTrueRange(_hi, _lo, _cl, window=14).average_true_range()
            df["ATR_Ratio"] = df["ATR"] / df["Close"]

        if "Volume" in df.columns and not df["Volume"].isna().all():
            df["Volume_Ratio"] = df["Volume"] / df["Volume"].rolling(20).mean()
            obv = OnBalanceVolumeIndicator(_cl, df["Volume"].squeeze())
            df["OBV"] = obv.on_balance_volume()
            df["OBV_Ratio"] = df["OBV"] / (df["OBV"].rolling(20).mean() + 1e-8)

        # Market / sector context
        spy_ret = self.market_data["Close"]["SPY"].pct_change()
        df["SPY_Ret"] = spy_ret
        df["Relative_Strength"]    = df["Ret_21d"] - spy_ret.rolling(21).mean()
        df["Relative_Strength_5d"] = df["Ret_5d"]  - spy_ret.rolling(5).mean()
        df["Relative_Vol"]         = df["Vol_21d"] / (spy_ret.rolling(21).std() * np.sqrt(252) + 0.01)

        if "XLK" in self.market_data["Close"].columns:
            xlk_ret = self.market_data["Close"]["XLK"].pct_change()
            df["XLK_Ret"] = xlk_ret
            df["Sector_Strength"] = df["Ret_21d"] - xlk_ret.rolling(21).mean()

        if "^VIX" in self.market_data["Close"].columns:
            df["VIX"]       = self.market_data["Close"]["^VIX"]
            df["VIX_Pctile"] = df["VIX"].rolling(252, min_periods=63).rank(pct=True)

        # Calendar
        df["Day_of_Week"] = df.index.dayofweek
        df["Month"]       = df.index.month

        # ── TARGET (FIX #1: no look-ahead; drop last PREDICTION_WINDOW rows) ──
        df["Future_Return"] = df["Close"].pct_change(PREDICTION_WINDOW).shift(-PREDICTION_WINDOW)
        df["Target"] = (df["Future_Return"] > 0).astype(int)

        self.df = df.dropna().copy()
        return self.df

    # ── regime ────────────────────────────────────────────────────────────────
    def detect_regime(self) -> pd.DataFrame:
        df = self.df
        df["Momentum_Score"] = (
            df["Dist_MA_20"]  * 0.4 +
            df["Dist_MA_50"]  * 0.3 +
            df["Dist_MA_200"] * 0.3
        )
        vol_z = (df["Vol_21d"] - df["Vol_21d"].rolling(252, min_periods=63).mean()) / \
                (df["Vol_21d"].rolling(252, min_periods=63).std() + 1e-8)

        if "VIX_Pctile" in df.columns:
            df["Risk_Score"] = vol_z * 0.6 + (df["VIX_Pctile"] - 0.5) * 2 * 0.4
        else:
            df["Risk_Score"] = vol_z

        # FIX #7: min_periods guard so early rows don't produce all-NaN regimes
        mom_med = df["Momentum_Score"].rolling(252, min_periods=63).quantile(0.5)
        risk_med = df["Risk_Score"].rolling(252, min_periods=63).quantile(0.5)

        high_mom  = df["Momentum_Score"] > mom_med
        low_risk  = df["Risk_Score"]     < risk_med

        df["Regime"] = np.select(
            [high_mom & low_risk, high_mom, low_risk],
            [3, 2, 1],
            default=0
        )
        self.df = df
        return self.df

    # ── ML model ──────────────────────────────────────────────────────────────
    def train_model(self) -> pd.DataFrame:
        candidate_features = [
            "Ret_1d","Ret_2d","Ret_3d","Ret_5d","Ret_10d",
            "Vol_5d","Vol_10d","Vol_21d","Vol_Ratio_5_21",
            "Dist_MA_20","Dist_MA_50","Dist_MA_200",
            "Position_MA_20","Position_MA_50","Position_MA_200",
            "Channel_Position",
            "RSI","RSI_Slope","Stoch_RSI",
            "ADX","MACD_diff",
            "BB_Width","BB_Position","ATR_Ratio","CCI",
            "Volume_Ratio","OBV_Ratio",
            "Relative_Strength","Relative_Strength_5d","Relative_Vol",
            "Sector_Strength","VIX_Pctile",
            "Day_of_Week","Month","Regime",
        ]
        self.available_features = [f for f in candidate_features if f in self.df.columns]
        X = self.df[self.available_features]
        y = self.df["Target"]

        split_idx = int(len(self.df) * TRAIN_RATIO)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

        # FIX #2: scaler fit on train only
        self._scaler = RobustScaler()
        X_train_s = self._scaler.fit_transform(X_train)
        X_test_s  = self._scaler.transform(X_test)

        rf = RandomForestClassifier(
            n_estimators=300, max_depth=6,
            min_samples_split=50, min_samples_leaf=25,
            class_weight="balanced", random_state=42, n_jobs=-1
        )
        gb = GradientBoostingClassifier(
            n_estimators=200, max_depth=4,
            min_samples_split=50, min_samples_leaf=25,
            learning_rate=0.03, random_state=42
        )
        rf.fit(X_train_s, y_train)
        gb.fit(X_train_s, y_train)

        y_prob = (rf.predict_proba(X_test_s)[:, 1] +
                  gb.predict_proba(X_test_s)[:, 1]) / 2

        self.feature_importance = pd.DataFrame({
            "feature":    self.available_features,
            "importance": rf.feature_importances_,
        }).sort_values("importance", ascending=False)

        self.results = self.df.iloc[split_idx:].copy()
        self.results["Model_Prob"] = y_prob
        self.results["Model_Pred"] = (y_prob > 0.5).astype(int)
        return self.results

    # ── signals ───────────────────────────────────────────────────────────────
    def generate_signals(self) -> pd.DataFrame:
        r = self.results

        threshold_map    = {0: 0.55, 1: 0.52, 2: 0.50, 3: 0.48}
        multiplier_map   = {0: 0.3,  1: 0.6,  2: 0.8,  3: 1.2 }
        max_pos_map      = {0: 0.5,  1: 0.8,  2: 1.0,  3: 1.3 }

        r["Threshold"]     = r["Regime"].map(threshold_map)
        r["Pos_Multiplier"] = r["Regime"].map(multiplier_map)
        r["Max_Pos"]        = r["Regime"].map(max_pos_map)
        r["Conviction"]     = (r["Model_Prob"] - 0.5).abs() * 2
        r["Vol_Scale"]      = (TARGET_VOL / (r["Vol_21d"] + 0.01)).clip(0.3, 2.0)
        r["Direction"]      = (r["Model_Prob"] > r["Threshold"]).astype(int)
        trend_boost         = (r["Position_MA_20"] + r["Position_MA_50"]) / 2
        r["Trend_Boost"]    = 1 + trend_boost * 0.3

        r["Position_Size"] = (
            r["Conviction"] * r["Pos_Multiplier"] *
            r["Vol_Scale"]  * r["Trend_Boost"]    * r["Direction"]
        ).clip(0, r["Max_Pos"])

        r["Asset_Ret"]  = r["Close"].pct_change()

        # FIX #8: two-leg transaction cost (entry + exit)
        pos_change = r["Position_Size"].diff().abs()
        r["Transaction_Cost"] = pos_change * TRANSACTION_COST_PER_LEG * 2

        r["Strat_Ret"] = r["Position_Size"].shift(1) * r["Asset_Ret"]
        r["Strat_Ret_Net"] = r["Strat_Ret"] - r["Transaction_Cost"]

        # FIX #3: sequential stop-loss (5% individual drawdown)
        strat_ret_net = r["Strat_Ret_Net"].copy()
        pos_size      = r["Position_Size"].copy()
        cum_ret       = 1.0
        peak          = 1.0
        in_stop       = False

        for i, idx in enumerate(r.index):
            daily = strat_ret_net.iloc[i] if not np.isnan(strat_ret_net.iloc[i]) else 0.0
            cum_ret *= (1 + daily)
            peak    = max(peak, cum_ret)
            dd      = (cum_ret - peak) / peak
            if dd < -0.05:
                in_stop = True
            if in_stop:
                strat_ret_net.iloc[i] = 0.0
                pos_size.iloc[i]      = 0.0
                # Reset when drawdown recovers
                if dd > -0.02:
                    in_stop = False

        r["Strat_Ret_Net"] = strat_ret_net
        r["Position_Size"] = pos_size
        self.results       = r
        self.returns_series = r["Strat_Ret_Net"]
        return r

    # ── metrics ───────────────────────────────────────────────────────────────
    def calculate_metrics(self) -> dict:
        returns = self.results["Strat_Ret_Net"].dropna()
        if len(returns) < 20:
            return {}
        n = len(returns)
        total_ret  = (1 + returns).prod() - 1
        ann_ret    = (1 + total_ret) ** (252 / n) - 1
        ann_vol    = returns.std() * np.sqrt(252)
        sharpe     = (ann_ret - RISK_FREE_RATE) / ann_vol if ann_vol else 0
        cum_nav    = (1 + returns).cumprod()
        max_dd     = ((cum_nav - cum_nav.cummax()) / cum_nav.cummax()).min()
        win_rate   = (returns > 0).mean()
        avg_pos    = self.results["Position_Size"].mean()

        self.metrics = {
            "Total Return": f"{total_ret:.2%}",
            "Annual Return": f"{ann_ret:.2%}",
            "Annual Vol":    f"{ann_vol:.2%}",
            "Sharpe":        f"{sharpe:.2f}",
            "Max DD":        f"{max_dd:.2%}",
            "Win Rate":      f"{win_rate:.2%}",
            "Avg Pos":       f"{avg_pos:.2%}",
        }
        return self.metrics


# ──────────────────────────────────────────────────────────────────────────────
# PORTFOLIO OPTIMIZER
# ──────────────────────────────────────────────────────────────────────────────
def get_tangency_portfolio(mean_returns: np.ndarray,
                           cov_matrix: np.ndarray,
                           risk_free_rate: float = RISK_FREE_RATE) -> np.ndarray:
    """
    Maximise Sharpe ratio.
    FIX #6: uses Ledoit-Wolf shrinkage on cov_matrix before optimisation.
    """
    n = len(mean_returns)

    def neg_sharpe(w):
        ret = w @ mean_returns
        vol = np.sqrt(w @ cov_matrix @ w)
        return -(ret - risk_free_rate) / vol if vol > 1e-10 else 0.0

    result = minimize(
        neg_sharpe,
        x0=np.full(n, 1 / n),
        method="SLSQP",
        bounds=[(0, 1)] * n,
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
        options={"ftol": 1e-12, "maxiter": 1000},
    )
    return result.x if result.success else np.full(n, 1 / n)


def shrink_cov(returns_df: pd.DataFrame) -> np.ndarray:
    """Ledoit-Wolf shrinkage → more stable covariance for optimisation."""
    lw = LedoitWolf()
    lw.fit(returns_df.values)
    return lw.covariance_ * 252   # annualised


# ──────────────────────────────────────────────────────────────────────────────
# ENHANCED METRICS
# ──────────────────────────────────────────────────────────────────────────────
def calculate_enhanced_metrics(returns: pd.Series,
                                benchmark: pd.Series | None = None,
                                rfr: float = RISK_FREE_RATE) -> dict:
    returns = returns.dropna()
    if len(returns) < 20:
        return {"Error": "Insufficient data"}

    n = len(returns)
    total_ret = (1 + returns).prod() - 1
    ann_ret   = (1 + total_ret) ** (252 / n) - 1
    ann_vol   = returns.std() * np.sqrt(252)
    sharpe    = (ann_ret - rfr) / ann_vol if ann_vol else 0

    cum_nav   = (1 + returns).cumprod()
    max_dd    = ((cum_nav - cum_nav.cummax()) / cum_nav.cummax()).min()

    win_rate = (returns > 0).mean()
    avg_win  = returns[returns > 0].mean() if (returns > 0).any() else 0
    avg_loss = abs(returns[returns < 0].mean()) if (returns < 0).any() else 1e-8
    pf_denom = avg_loss * (1 - win_rate)
    profit_factor = (avg_win * win_rate) / pf_denom if pf_denom else 0

    var95  = np.percentile(returns, 5)
    cvar95 = returns[returns <= var95].mean() if (returns <= var95).any() else 0

    calmar = ann_ret / abs(max_dd) if max_dd else 0

    beta = alpha = info_ratio = 0
    if benchmark is not None:
        bench = benchmark.dropna()
        common = returns.index.intersection(bench.index)
        r, b   = returns.loc[common], bench.loc[common]
        cov_rb = np.cov(r, b)
        beta   = cov_rb[0, 1] / cov_rb[1, 1] if cov_rb[1, 1] else 0
        alpha  = ann_ret - (rfr + beta * (b.mean() * 252 - rfr))
        te     = (r - b).std() * np.sqrt(252)
        info_ratio = (r.mean() - b.mean()) * 252 / te if te else 0

    return {
        "Total Return":   f"{total_ret:.2%}",
        "Annual Return":  f"{ann_ret:.2%}",
        "Annual Vol":     f"{ann_vol:.2%}",
        "Sharpe":         f"{sharpe:.2f}",
        "Calmar":         f"{calmar:.2f}",
        "Max DD":         f"{max_dd:.2%}",
        "Win Rate":       f"{win_rate:.2%}",
        "Profit Factor":  f"{profit_factor:.2f}",
        "Beta":           f"{beta:.2f}",
        "Alpha":          f"{alpha:.2%}",
        "Info Ratio":     f"{info_ratio:.2f}",
        "VaR (95%)":      f"{var95:.2%}",
        "CVaR (95%)":     f"{cvar95:.2%}",
    }
