"""
Dashboard Module
Streamlit-based monitoring and control interface
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import logging

# Import our modules
from data_pipeline import DataPipeline
from strategies import TradingStrategy
from backtester import Backtester
from risk_manager import RiskManager
from live_trader import LiveTrader
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TradingDashboard:
    def __init__(self):
        self.pipeline = DataPipeline()
        self.strategy = TradingStrategy()
        self.backtester = Backtester()
        self.risk_manager = RiskManager()
        self.trader = LiveTrader(paper_trading=True)

        # Session state for caching
        if 'data' not in st.session_state:
            st.session_state.data = {}
        if 'signals' not in st.session_state:
            st.session_state.signals = {}
        if 'backtest_results' not in st.session_state:
            st.session_state.backtest_results = None

    def run(self):
        """Main dashboard interface"""
        st.title("🚀 Multi-Asset Quantitative Trading System")
        st.markdown("**Chasing Alpha Across Stocks, Crypto & Options**")

        # Sidebar controls
        self.sidebar_controls()

        # Main content tabs
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📊 Data & Signals",
            "📈 Backtesting",
            "⚠️ Risk Management",
            "🔴 Live Trading",
            "📋 Performance"
        ])

        with tab1:
            self.data_signals_tab()

        with tab2:
            self.backtesting_tab()

        with tab3:
            self.risk_management_tab()

        with tab4:
            self.live_trading_tab()

        with tab5:
            self.performance_tab()

    def sidebar_controls(self):
        """Sidebar with main controls"""
        st.sidebar.header("⚙️ Controls")

        # Date range
        col1, col2 = st.sidebar.columns(2)
        with col1:
            start_date = st.date_input("Start Date", datetime(2020, 1, 1))
        with col2:
            end_date = st.date_input("End Date", datetime.now())

        # Asset selection
        st.sidebar.subheader("Assets")
        equities = st.sidebar.multiselect("Equities", EQUITIES, default=['AAPL', 'MSFT'])
        crypto = st.sidebar.multiselect("Crypto", CRYPTO, default=['BTC/USDT'])

        # Strategy selection
        strategy_type = st.sidebar.selectbox("Strategy", ["ML Ensemble", "Momentum", "Mean Reversion"])

        # Update session state
        st.session_state.start_date = start_date
        st.session_state.end_date = end_date
        st.session_state.selected_equities = equities
        st.session_state.selected_crypto = crypto
        st.session_state.strategy_type = strategy_type

        # Action buttons
        if st.sidebar.button("🔄 Load Data"):
            self.load_data()

        if st.sidebar.button("🎯 Generate Signals"):
            self.generate_signals()

        if st.sidebar.button("🏃 Run Backtest"):
            self.run_backtest()

    def load_data(self):
        """Load market data"""
        with st.spinner("Loading data..."):
            equities = st.session_state.get('selected_equities', ['AAPL'])
            crypto = st.session_state.get('selected_crypto', ['BTC/USDT'])
            start_date = st.session_state.get('start_date', datetime(2020, 1, 1))
            end_date = st.session_state.get('end_date', datetime.now())

            data = self.pipeline.get_combined_data(
                equities=equities,
                crypto=crypto,
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d')
            )

            st.session_state.data = data
            st.success(f"Loaded data for {len(data)} assets")

    def generate_signals(self):
        """Generate trading signals"""
        if not st.session_state.data:
            st.error("Load data first")
            return

        with st.spinner("Generating signals..."):
            signals = {}
            strategy_type = st.session_state.get('strategy_type', 'ML Ensemble')

            for symbol, data in st.session_state.data.items():
                if strategy_type == "ML Ensemble":
                    # Train model and generate signals
                    self.strategy.train_ml_model(symbol, data)
                    signals[symbol] = self.strategy.generate_signals(symbol, data)
                elif strategy_type == "Momentum":
                    from strategies import MomentumStrategy
                    momentum_strategy = MomentumStrategy()
                    signals[symbol] = momentum_strategy.generate_signals(symbol, data)
                elif strategy_type == "Mean Reversion":
                    from strategies import MeanReversionStrategy
                    mr_strategy = MeanReversionStrategy()
                    signals[symbol] = mr_strategy.generate_signals(symbol, data)

            st.session_state.signals = signals
            st.success(f"Generated signals for {len(signals)} assets")

    def run_backtest(self):
        """Run backtesting"""
        if not st.session_state.signals or not st.session_state.data:
            st.error("Generate signals and load data first")
            return

        with st.spinner("Running backtest..."):
            results = self.backtester.run_backtest(
                st.session_state.signals,
                st.session_state.data,
                st.session_state.get('strategy_type', 'ML_Strategy')
            )

            st.session_state.backtest_results = results
            st.success("Backtest completed")

    def data_signals_tab(self):
        """Data and signals visualization"""
        st.header("Data & Signals")

        if st.session_state.data:
            # Asset selection for display
            selected_asset = st.selectbox("Select Asset", list(st.session_state.data.keys()))

            if selected_asset in st.session_state.data:
                data = st.session_state.data[selected_asset]

                # Price chart
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=data.index, y=data['Close'], mode='lines', name='Close Price'))
                fig.update_layout(title=f"{selected_asset} Price Chart", xaxis_title="Date", yaxis_title="Price")
                st.plotly_chart(fig)

                # Signals
                if st.session_state.signals and selected_asset in st.session_state.signals:
                    signals = st.session_state.signals[selected_asset]

                    # Signals chart
                    fig_signals = go.Figure()
                    fig_signals.add_trace(go.Scatter(x=data.index, y=data['Close'], mode='lines', name='Price'))

                    buy_signals = signals[signals == 1]
                    sell_signals = signals[signals == -1]

                    if not buy_signals.empty:
                        fig_signals.add_trace(go.Scatter(
                            x=buy_signals.index, y=data.loc[buy_signals.index, 'Close'],
                            mode='markers', marker=dict(color='green', size=10, symbol='triangle-up'),
                            name='Buy Signal'
                        ))

                    if not sell_signals.empty:
                        fig_signals.add_trace(go.Scatter(
                            x=sell_signals.index, y=data.loc[sell_signals.index, 'Close'],
                            mode='markers', marker=dict(color='red', size=10, symbol='triangle-down'),
                            name='Sell Signal'
                        ))

                    fig_signals.update_layout(title=f"{selected_asset} Signals")
                    st.plotly_chart(fig_signals)

                    # Signals summary
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Buy Signals", len(buy_signals))
                    with col2:
                        st.metric("Sell Signals", len(sell_signals))
                    with col3:
                        st.metric("Hold Periods", len(signals) - len(buy_signals) - len(sell_signals))
        else:
            st.info("Load data to see charts")

    def backtesting_tab(self):
        """Backtesting results"""
        st.header("Backtesting Results")

        if st.session_state.backtest_results:
            results = st.session_state.backtest_results

            # Metrics
            metrics = results['metrics']
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Total Return", f"{metrics['total_return']:.2%}")
                st.metric("Annual Return", f"{metrics['annual_return']:.2%}")

            with col2:
                st.metric("Sharpe Ratio", f"{metrics['sharpe_ratio']:.2f}")
                st.metric("Max Drawdown", f"{metrics['max_drawdown']:.2%}")

            with col3:
                st.metric("Win Rate", f"{metrics['win_rate']:.2%}")
                st.metric("VaR (95%)", f"{metrics['var_95']:.2%}")

            with col4:
                st.metric("Total Trades", metrics['total_trades'])
                st.metric("Final Value", f"${metrics['final_portfolio_value']:.0f}")

            # Portfolio value chart
            history = results['portfolio_history']
            if not history.empty:
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=history['date'], y=history['portfolio_value'],
                                       mode='lines', name='Portfolio Value'))
                fig.update_layout(title="Portfolio Value Over Time", xaxis_title="Date", yaxis_title="Value")
                st.plotly_chart(fig)

            # Trades table
            trades = results['trades']
            if not trades.empty:
                st.subheader("Recent Trades")
                st.dataframe(trades.tail(10))
        else:
            st.info("Run backtest to see results")

    def risk_management_tab(self):
        """Risk management dashboard"""
        st.header("Risk Management")

        if st.session_state.backtest_results:
            history = st.session_state.backtest_results['portfolio_history']
            returns = history['portfolio_value'].pct_change().dropna()

            # Risk metrics
            var_95 = self.risk_manager.calculate_var(returns)
            cvar_95 = self.risk_manager.calculate_cvar(returns)

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("VaR (95%)", f"{var_95:.2%}")
            with col2:
                st.metric("CVaR (95%)", f"{cvar_95:.2%}")
            with col3:
                st.metric("Current Drawdown", "0.00%")  # Would be calculated in live trading

            # Drawdown chart
            if not history.empty:
                portfolio_values = history['portfolio_value']
                cumulative = (1 + portfolio_values.pct_change()).cumprod()
                running_max = cumulative.expanding().max()
                drawdown = (cumulative - running_max) / running_max

                fig = go.Figure()
                fig.add_trace(go.Scatter(x=history['date'], y=drawdown, fill='tozeroy',
                                       mode='lines', name='Drawdown', line_color='red'))
                fig.update_layout(title="Portfolio Drawdown", xaxis_title="Date", yaxis_title="Drawdown")
                st.plotly_chart(fig)
        else:
            st.info("Run backtest to see risk metrics")

    def live_trading_tab(self):
        """Live trading interface"""
        st.header("Live Trading")

        # Account info
        account = self.trader.get_account_info()
        if account:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Equity", f"${account['equity']:.2f}")
            with col2:
                st.metric("Cash", f"${account['cash']:.2f}")
            with col3:
                st.metric("Buying Power", f"${account['buying_power']:.2f}")

            # Positions
            positions = self.trader.get_positions()
            if positions:
                st.subheader("Current Positions")
                pos_df = pd.DataFrame.from_dict(positions, orient='index')
                st.dataframe(pos_df)
        else:
            st.warning("Live trading requires valid API keys in config.py")
            st.info("Currently in paper trading mode")

        # Manual trading
        st.subheader("Manual Trading")
        col1, col2 = st.columns(2)
        with col1:
            symbol = st.text_input("Symbol", "AAPL")
            quantity = st.number_input("Quantity", min_value=1, value=1)
        with col2:
            side = st.selectbox("Side", ["buy", "sell"])
            if st.button("Place Order"):
                order = self.trader.place_order(symbol, quantity, side)
                if order:
                    st.success(f"Order placed: {order}")
                else:
                    st.error("Failed to place order")

    def performance_tab(self):
        """Performance analytics"""
        st.header("Performance Analytics")

        if st.session_state.backtest_results:
            results = st.session_state.backtest_results
            history = results['portfolio_history']

            # Returns distribution
            returns = history['portfolio_value'].pct_change().dropna()

            fig = px.histogram(returns, nbins=50, title="Returns Distribution")
            st.plotly_chart(fig)

            # Rolling Sharpe ratio
            rolling_sharpe = (returns.rolling(252).mean() / returns.rolling(252).std()) * np.sqrt(252)

            fig_sharpe = go.Figure()
            fig_sharpe.add_trace(go.Scatter(x=history['date'], y=rolling_sharpe, mode='lines', name='Rolling Sharpe'))
            fig_sharpe.update_layout(title="Rolling Sharpe Ratio (252-day)", xaxis_title="Date")
            st.plotly_chart(fig_sharpe)

            # Benchmark comparison
            st.subheader("Benchmark Comparison")
            if 'SPY' in st.session_state.data:
                spy_data = st.session_state.data['SPY']
                spy_cumulative = (1 + spy_data['Close'].pct_change()).cumprod()

                portfolio_cumulative = (history.set_index('date')['portfolio_value'] / INITIAL_CAPITAL)

                # Align dates
                common_dates = portfolio_cumulative.index.intersection(spy_data.index)
                portfolio_aligned = portfolio_cumulative.loc[common_dates]
                spy_aligned = spy_cumulative.loc[common_dates]

                fig_compare = go.Figure()
                fig_compare.add_trace(go.Scatter(x=common_dates, y=portfolio_aligned, mode='lines', name='Strategy'))
                fig_compare.add_trace(go.Scatter(x=common_dates, y=spy_aligned, mode='lines', name='SPY'))
                fig_compare.update_layout(title="Strategy vs SPY", xaxis_title="Date", yaxis_title="Cumulative Return")
                st.plotly_chart(fig_compare)
        else:
            st.info("Run backtest to see performance analytics")

def main():
    dashboard = TradingDashboard()
    dashboard.run()

if __name__ == "__main__":
    main()