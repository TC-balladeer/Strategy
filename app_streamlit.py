"""
TANGENCY PORTFOLIO — STREAMLIT DASHBOARD
=========================================
Run with:  streamlit run app_streamlit.py

Requirements (install once):
    pip install streamlit yfinance ta scikit-learn scipy plotly pandas numpy
"""

import warnings
warnings.filterwarnings("ignore")

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

# ── import optimised engine (same directory) ──────────────────────────────────
from strategy_optimized import (
    download_data,
    StockTradingStrategy,
    get_tangency_portfolio,
    shrink_cov,
    calculate_enhanced_metrics,
    PORTFOLIO_TICKERS,
    RISK_FREE_RATE,
)

# ──────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ──────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Tangency Portfolio Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .main .block-container { padding-top: 1rem; padding-bottom: 1rem; }
    .metric-card {
        background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
        border-radius: 12px; padding: 1rem; text-align: center;
        border: 1px solid rgba(255,255,255,0.1);
    }
    .metric-label { color: #9ca3af; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 1px; }
    .metric-value { color: #f1f5f9; font-size: 1.6rem; font-weight: 700; }
    .positive { color: #34d399 !important; }
    .negative { color: #f87171 !important; }
    .stSelectbox label, .stMultiSelect label { color: #e2e8f0 !important; }
    h1,h2,h3 { color: #f1f5f9 !important; }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────────────
# SIDEBAR — CONTROLS
# ──────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ Controls")
    st.markdown("---")

    start_date = st.date_input("Start Date", value=datetime(2016, 1, 1))
    tech_stocks = PORTFOLIO_TICKERS["Tech"]
    selected_stocks = st.multiselect(
        "Tech Stocks", options=tech_stocks, default=tech_stocks[:6]
    )
    min_sharpe = st.slider("Min Sharpe Filter", 0.0, 1.5, 0.1, 0.05)
    rfr_pct    = st.slider("Risk-Free Rate (%)", 0.0, 6.0, 2.0, 0.25)
    rfr        = rfr_pct / 100

    run_btn = st.button("🚀 Run Analysis", use_container_width=True, type="primary")
    st.markdown("---")
    st.caption("Optimised strategy engine v2.0\n\n10 vulnerability fixes applied")

# ──────────────────────────────────────────────────────────────────────────────
# INITIALIZE SESSION STATE
# ──────────────────────────────────────────────────────────────────────────────
if "portfolio_results" not in st.session_state:
    st.session_state.update({
        "portfolio_results": {},
        "all_returns": pd.DataFrame(),
        "returns_df": pd.DataFrame(),
        "good_stocks": [],
        "weights_s": pd.Series(dtype=float),
        "tang_returns": pd.Series(dtype=float),
        "spy_returns": pd.Series(dtype=float),
        "tang_metrics": {},
        "bench_metrics": {},
        "sim": np.array([]),
        "avg_fi": pd.DataFrame(),
        "data": None,
    })

# ──────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600, show_spinner="Downloading market data …")
def load_data(start_str: str) -> pd.DataFrame:
    return download_data(start=start_str)

if run_btn or "portfolio_results" not in st.session_state:
    if len(selected_stocks) < 2:
        st.warning("Please select at least 2 stocks.")
        st.stop()

    data = load_data(str(start_date))

    progress = st.progress(0, text="Running strategies …")
    portfolio_results  = {}
    all_returns        = pd.DataFrame()
    all_fi             = []

    for i, ticker in enumerate(selected_stocks):
        progress.progress((i + 1) / len(selected_stocks), text=f"Processing {ticker} …")
        try:
            s = StockTradingStrategy(ticker, data)
            s.prepare_features()
            s.detect_regime()
            s.train_model()
            s.generate_signals()
            s.calculate_metrics()
            portfolio_results[ticker] = s
            if s.returns_series is not None:
                all_returns[ticker] = s.returns_series
            if s.feature_importance is not None:
                fi = s.feature_importance.copy()
                fi["ticker"] = ticker
                all_fi.append(fi)
        except Exception as e:
            st.warning(f"{ticker}: {e}")

    progress.empty()

    good_stocks = [
        t for t, s in portfolio_results.items()
        if s.metrics and float(s.metrics["Sharpe"]) > min_sharpe
    ]
    if len(good_stocks) < 2:
        st.error("Not enough stocks pass the Sharpe filter. Lower the threshold.")
        st.stop()

    returns_df   = all_returns[good_stocks].dropna()
    mean_returns = returns_df.mean() * 252
    cov_matrix   = shrink_cov(returns_df)

    weights = get_tangency_portfolio(mean_returns.values, cov_matrix, rfr)
    weights_s = pd.Series(weights, index=good_stocks)

    tang_returns = (returns_df * weights_s).sum(axis=1)

    spy_returns = data["Close"]["SPY"].pct_change()
    spy_returns = spy_returns.reindex(tang_returns.index).dropna()
    tang_aligned = tang_returns.reindex(spy_returns.index).dropna()

    tang_metrics  = calculate_enhanced_metrics(tang_aligned, spy_returns, rfr)
    bench_metrics = calculate_enhanced_metrics(spy_returns, rfr=rfr)

    # Monte Carlo
    rng = np.random.default_rng(42)
    sim = np.array([
        (1 + rng.choice(tang_aligned.dropna(), size=252, replace=True)).prod() - 1
        for _ in range(2000)
    ])

    # Feature importance aggregated
    avg_fi = (
        pd.concat(all_fi).groupby("feature")["importance"].mean()
        .sort_values(ascending=False).head(15).reset_index()
        if all_fi else pd.DataFrame()
    )

    # Store in session
    st.session_state.update({
        "portfolio_results": portfolio_results,
        "all_returns": all_returns,
        "returns_df": returns_df,
        "good_stocks": good_stocks,
        "weights_s": weights_s,
        "tang_returns": tang_aligned,
        "spy_returns": spy_returns,
        "tang_metrics": tang_metrics,
        "bench_metrics": bench_metrics,
        "sim": sim,
        "avg_fi": avg_fi,
        "data": data,
    })

# Retrieve from state (now safe - defaults are initialized)
pr          = st.session_state["portfolio_results"]
returns_df  = st.session_state["returns_df"]
good_stocks = st.session_state["good_stocks"]
weights_s   = st.session_state["weights_s"]
tang_ret    = st.session_state["tang_returns"]
spy_ret     = st.session_state["spy_returns"]
tang_m      = st.session_state["tang_metrics"]
bench_m     = st.session_state["bench_metrics"]
sim         = st.session_state["sim"]
avg_fi      = st.session_state["avg_fi"]

# Only show dashboard if analysis has been run
if len(good_stocks) == 0:
    st.info("👈 Configure settings in the sidebar and click **🚀 Run Analysis** to get started.")
else:
    # ──────────────────────────────────────────────────────────────────────────────
    # KPI ROW
    # ──────────────────────────────────────────────────────────────────────────────
    KPIS = ["Annual Return", "Sharpe", "Max DD", "Win Rate", "Alpha", "Beta"]
    cols = st.columns(len(KPIS))
    for col, k in zip(cols, KPIS):
        val = tang_m.get(k, "—")
        try:
            num = float(val.replace("%","").replace(",",""))
            css = "positive" if num > 0 else "negative"
        except:
            css = ""
        col.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">{k}</div>
            <div class="metric-value {css}">{val}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ──────────────────────────────────────────────────────────────────────────────
    # TABS
    # ──────────────────────────────────────────────────────────────────────────────
    tabs = st.tabs(["📈 Returns", "🛡 Risk", "⚖️ Weights", "🔬 ML Features", "🎲 Monte Carlo", "📋 Metrics Table"])

    # ── TAB 1: Returns ────────────────────────────────────────────────────────────
    with tabs[0]:
        cum_tang = (1 + tang_ret).cumprod()
        cum_spy  = (1 + spy_ret).cumprod()

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=cum_tang.index, y=cum_tang, name="Tangency Portfolio",
                                 line=dict(color="#34d399", width=2.5)))
        fig.add_trace(go.Scatter(x=cum_spy.index, y=cum_spy, name="S&P 500",
                                 line=dict(color="#60a5fa", width=1.8, dash="dot")))
        fig.add_vrect(x0="2020-02-15", x1="2020-04-30", fillcolor="red", opacity=0.1,
                      annotation_text="COVID", annotation_position="top left")
        fig.add_vrect(x0="2022-01-01", x1="2022-10-31", fillcolor="orange", opacity=0.1,
                      annotation_text="Bear 2022", annotation_position="top left")
        fig.update_layout(title="Cumulative Returns (log scale)", yaxis_type="log",
                          template="plotly_dark", height=460,
                          legend=dict(x=0.01, y=0.99))
        st.plotly_chart(fig, use_container_width=True)

        # Drawdown
        dd = (cum_tang - cum_tang.cummax()) / cum_tang.cummax()
        dd_spy = (cum_spy - cum_spy.cummax()) / cum_spy.cummax()
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=dd.index, y=dd * 100, fill="tozeroy",
                                  name="Portfolio DD", line_color="#f87171"))
        fig2.add_trace(go.Scatter(x=dd_spy.index, y=dd_spy * 100,
                                  name="SPY DD", line=dict(color="#60a5fa", dash="dot")))
        fig2.update_layout(title="Drawdown (%)", template="plotly_dark", height=300)
        st.plotly_chart(fig2, use_container_width=True)

    # ── TAB 2: Risk ───────────────────────────────────────────────────────────────
    with tabs[1]:
        col1, col2 = st.columns(2)

        with col1:
            roll_sharpe = tang_ret.rolling(126).apply(
                lambda x: (x.mean() * 252) / (x.std() * np.sqrt(252)) if x.std() else 0
            )
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=roll_sharpe.index, y=roll_sharpe,
                                     fill="tozeroy", line_color="#a78bfa"))
            fig.add_hline(y=1, line_dash="dash", line_color="white", opacity=0.4)
            fig.update_layout(title="Rolling 6-Month Sharpe", template="plotly_dark", height=320)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            roll_vol = tang_ret.rolling(63).std() * np.sqrt(252) * 100
            roll_vol_spy = spy_ret.rolling(63).std() * np.sqrt(252) * 100
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=roll_vol.index, y=roll_vol,
                                     name="Portfolio", line_color="#34d399"))
            fig.add_trace(go.Scatter(x=roll_vol_spy.index, y=roll_vol_spy,
                                     name="SPY", line=dict(color="#60a5fa", dash="dot")))
            fig.update_layout(title="Rolling 3-Month Volatility (%)", template="plotly_dark", height=320)
            st.plotly_chart(fig, use_container_width=True)

        # Return distribution
        fig = go.Figure()
        fig.add_trace(go.Histogram(x=tang_ret * 100, nbinsx=60,
                                   name="Portfolio", marker_color="#34d399", opacity=0.7))
        fig.add_trace(go.Histogram(x=spy_ret * 100, nbinsx=60,
                                   name="SPY", marker_color="#60a5fa", opacity=0.6))
        fig.add_vline(x=0, line_color="white", line_dash="dash")
        fig.update_layout(title="Daily Return Distribution", barmode="overlay",
                          template="plotly_dark", height=350)
        st.plotly_chart(fig, use_container_width=True)

    # ── TAB 3: Weights ────────────────────────────────────────────────────────────
    with tabs[2]:
        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(names=weights_s.index, values=weights_s.values * 100,
                         title="Tangency Portfolio Weights",
                         color_discrete_sequence=px.colors.sequential.Viridis)
            fig.update_layout(template="plotly_dark", height=400)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            wdf = pd.DataFrame({
                "Stock": weights_s.index,
                "Weight (%)": (weights_s.values * 100).round(2),
                "Ann. Return (%)": (returns_df.mean() * 252 * 100).round(2),
            }).sort_values("Weight (%)", ascending=False)
            st.dataframe(wdf, use_container_width=True, hide_index=True)

        # Correlation heatmap
        corr = returns_df.corr()
        fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                        zmin=-1, zmax=1, title="Asset Correlation Matrix")
        fig.update_layout(template="plotly_dark", height=420)
        st.plotly_chart(fig, use_container_width=True)

    # ── TAB 4: ML Features ────────────────────────────────────────────────────────
    with tabs[3]:
        if not avg_fi.empty:
            fig = px.bar(avg_fi, x="importance", y="feature", orientation="h",
                         title="Top 15 Feature Importances (avg across stocks)",
                         color="importance", color_continuous_scale="Greens")
            fig.update_layout(template="plotly_dark", height=500, yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No feature importance data available.")

        # AAPL model prob
        if "AAPL" in pr and pr["AAPL"].results is not None:
            ar = pr["AAPL"].results
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=ar.index, y=ar["Model_Prob"],
                                     name="Model Prob", line_color="#fbbf24"))
            fig.add_trace(go.Scatter(x=ar.index, y=ar["Threshold"],
                                     name="Threshold", line=dict(color="#f87171", dash="dash")))
            fig.update_layout(title="AAPL — Model Probability vs Threshold",
                              template="plotly_dark", height=320)
            st.plotly_chart(fig, use_container_width=True)

    # ── TAB 5: Monte Carlo ────────────────────────────────────────────────────────
    with tabs[4]:
        col1, col2 = st.columns(2)
        with col1:
            fig = go.Figure()
            fig.add_trace(go.Histogram(x=sim * 100, nbinsx=60,
                                       marker_color="#a78bfa", opacity=0.8))
            fig.add_vline(x=0, line_color="white", line_dash="dash")
            fig.add_vline(x=sim.mean() * 100, line_color="#f87171",
                          line_dash="dot", annotation_text="Mean")
            fig.add_vline(x=np.percentile(sim, 5) * 100, line_color="orange",
                          line_dash="dot", annotation_text="5% VaR")
            fig.update_layout(title="Monte Carlo Distribution (2,000 sims, 1-yr)",
                              template="plotly_dark", height=380)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            rng2 = np.random.default_rng(99)
            fig = go.Figure()
            for _ in range(60):
                path = (1 + rng2.choice(tang_ret.dropna(), size=252, replace=True)).cumprod()
                fig.add_trace(go.Scatter(y=path, mode="lines", showlegend=False,
                                         line=dict(width=0.6, color="rgba(167,139,250,0.25)")))
            mean_path = [(1 + sim.mean()) ** (i / 252) for i in range(252)]
            fig.add_trace(go.Scatter(y=mean_path, name="Mean", line=dict(color="#f87171", width=2)))
            fig.update_layout(title="60 Simulated Paths", template="plotly_dark", height=380)
            st.plotly_chart(fig, use_container_width=True)

        mc_kpis = {
            "Mean Return": f"{sim.mean():.2%}",
            "Median Return": f"{np.median(sim):.2%}",
            "95% CI Low": f"{np.percentile(sim, 2.5):.2%}",
            "95% CI High": f"{np.percentile(sim, 97.5):.2%}",
            "P(Loss)": f"{(sim < 0).mean():.2%}",
            "P(>10%)": f"{(sim > 0.10).mean():.2%}",
        }
        cols = st.columns(len(mc_kpis))
        for col, (k, v) in zip(cols, mc_kpis.items()):
            col.metric(k, v)

    # ── TAB 6: Metrics Table ──────────────────────────────────────────────────────
    with tabs[5]:
        rows = []
        for m in tang_m:
            rows.append({"Metric": m, "Portfolio": tang_m[m], "S&P 500": bench_m.get(m, "—")})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        st.markdown("### Individual Stock Metrics")
        stock_rows = []
        for t in good_stocks:
            m = pr[t].metrics or {}
            m["Ticker"] = t
            m["Weight"] = f"{weights_s[t]:.2%}"
            stock_rows.append(m)
        st.dataframe(pd.DataFrame(stock_rows).set_index("Ticker"), use_container_width=True)

    st.markdown("---")
    st.caption("Tangency Portfolio Dashboard | Optimised Strategy Engine v2.0 | For research purposes only.")
