"""
Bloomberg-Style Professional Trading Dashboard
Advanced UI with real-time analytics, heat maps, and trading execution
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import logging

from data_pipeline import DataPipeline
from advanced_strategies import AggressiveTradingStrategy, ScalpingStrategy, SwingStrategy
from backtester import Backtester
from risk_manager import RiskManager, STRESS_SCENARIOS
from live_trader import LiveTrader
from trading_monitor import get_monitor
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bloomberg-style color scheme
COLORS = {
    'primary': '#000033',      # Dark blue
    'secondary': '#003366',    # Bloomberg blue
    'accent': '#FF6B35',       # Orange accent
    'success': '#00AA44',      # Green
    'danger': '#DD3333',       # Red
    'neutral': '#666666',      # Gray
    'bg': '#F5F5F5'           # Light gray
}

class BloombergTradingDashboard:
    def __init__(self):
        # Initialize components
        self.pipeline = DataPipeline()
        self.strategy = AggressiveTradingStrategy()
        self.backtester = Backtester()
        self.risk_manager = RiskManager()
        self.trader = LiveTrader(paper_trading=True)

        # Session state initialization
        if 'data' not in st.session_state:
            st.session_state.data = {}
        if 'signals' not in st.session_state:
            st.session_state.signals = {}
        if 'leverage' not in st.session_state:
            st.session_state.leverage = {}
        if 'backtest_results' not in st.session_state:
            st.session_state.backtest_results = None
        if 'trades_executed' not in st.session_state:
            st.session_state.trades_executed = []
        if 'trading_monitor_active' not in st.session_state:
            st.session_state.trading_monitor_active = False

    def run(self):
        """Main dashboard interface"""
        # Custom CSS for Bloomberg style
        self._apply_bloomberg_styling()

        # Header
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            st.title("📈 QUANTITATIVE TRADING TERMINAL")
        with col2:
            st.metric("Status", "🟢 LIVE")
        with col3:
            st.metric("Time", datetime.now().strftime("%H:%M:%S"))

        st.divider()

        # Sidebar controls
        with st.sidebar:
            self._sidebar_controls()

        # Main content tabs
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "🎯 Market Overview",
            "📊 Strategy Analysis",
            "💰 Portfolio",
            "🚀 Live Trading",
            "⚠️ Risk Dashboard",
            "📋 Execution Log"
        ])

        with tab1:
            self._market_overview_tab()

        with tab2:
            self._strategy_analysis_tab()

        with tab3:
            self._portfolio_tab()

        with tab4:
            self._live_trading_tab()

        with tab5:
            self._risk_dashboard_tab()

        with tab6:
            self._execution_log_tab()

    def _apply_bloomberg_styling(self):
        """Apply Bloomberg-style CSS"""
        st.markdown("""
        <style>
        /* Main theme */
        .main {
            background-color: #f0f2f6;
        }
        
        /* Sidebar */
        [data-testid="stSidebar"] {
            background-color: #000033;
        }
        
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
            color: #ffffff;
        }
        
        /* Text styling */
        h1, h2, h3 {
            color: #000033;
            font-family: 'Courier New', monospace;
        }
        
        /* Metrics */
        [data-testid="metric-container"] {
            background-color: white;
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 16px;
        }
        
        /* Buttons */
        .stButton > button {
            background-color: #FF6B35;
            color: white;
        }
        
        /* Cards */
        .stSelectbox, .stMultiSelect {
            background-color: white;
        }
        
        /* Divider */
        hr {
            background-color: #000033;
        }
        </style>
        """, unsafe_allow_html=True)

    def _sidebar_controls(self):
        """Sidebar controls"""
        st.header("⚙️ Configuration")

        # Strategy selection
        strategy_type = st.selectbox(
            "Strategy Type",
            ["Scalping", "Swing Trading", "Positional"]
        )

        # Asset selection
        st.subheader("Assets")
        equities = st.multiselect("Equities", EQUITIES, default=['AAPL', 'MSFT', 'TSLA'])

        # Risk settings
        st.subheader("Risk Parameters")
        max_drawdown = st.slider("Max Drawdown %", 5, 50, 20) / 100
        leverage = st.slider("Max Leverage", 1, 100, 10)

        # Time range
        st.subheader("Data Range")
        days_back = st.slider("Historical Days", 30, 1000, 252)
        start_date = datetime.now() - timedelta(days=days_back)
        end_date = datetime.now()

        # Store in session
        st.session_state.strategy_type = strategy_type
        st.session_state.selected_equities = equities
        st.session_state.max_drawdown = max_drawdown
        st.session_state.max_leverage = leverage
        st.session_state.start_date = start_date
        st.session_state.end_date = end_date

        # Action buttons
        st.divider()
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔄 Load Data", key="load_data"):
                self._load_data()

        with col2:
            if st.button("🎯 Generate Signals", key="gen_signals"):
                self._generate_signals()

        col3, col4 = st.columns(2)
        
        with col3:
            if st.button("🏃 Run Backtest", key="backtest"):
                self._run_backtest()

        with col4:
            if st.button("🚀 Execute Live", key="exec_live"):
                self._execute_live_trades()

        # Continuous Trading Controls
        st.divider()
        st.subheader("💓 Continuous Trading")
        
        col_hb1, col_hb2 = st.columns(2)
        
        monitor = get_monitor()
        
        with col_hb1:
            if st.button("▶️ START HEARTBEAT", key="start_monitor"):
                monitor.start()
                st.session_state.trading_monitor_active = True
                st.success("✓ Continuous trading started!")
        
        with col_hb2:
            if st.button("⏹️ STOP HEARTBEAT", key="stop_monitor"):
                monitor.stop()
                st.session_state.trading_monitor_active = False
                st.info("Trading monitor stopped")
        
        # Monitor status
        if st.session_state.trading_monitor_active:
            status = monitor.get_status()
            st.metric("💓 Heartbeats", status['heartbeats'])
            if status['last_heartbeat']:
                st.caption(f"Last: {status['last_heartbeat'].strftime('%H:%M:%S')}")

    def _load_data(self):
        """Load market data"""
        with st.spinner("📥 Loading market data..."):
            equities = st.session_state.get('selected_equities', ['AAPL'])
            start_date = st.session_state.get('start_date', datetime(2018, 1, 1))
            end_date = st.session_state.get('end_date', datetime.now())

            data = self.pipeline.download_equity_data(
                equities,
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d')
            )

            st.session_state.data = data
            st.success(f"✅ Loaded {len(data)} assets")

    def _generate_signals(self):
        """Generate trading signals"""
        if not st.session_state.data:
            st.error("❌ Load data first")
            return

        with st.spinner("🧠 Generating signals with ML models..."):
            signals = {}
            leverage_dict = {}

            for symbol, data in st.session_state.data.items():
                try:
                    self.strategy.train_ml_model(symbol, data)
                    sig, lev = self.strategy.generate_signals(symbol, data)
                    signals[symbol] = sig
                    leverage_dict[symbol] = lev
                except Exception as e:
                    st.warning(f"⚠️ Error processing {symbol}: {e}")

            st.session_state.signals = signals
            st.session_state.leverage = leverage_dict
            st.success(f"✅ Generated signals for {len(signals)} assets")

    def _run_backtest(self):
        """Run backtesting"""
        if not st.session_state.signals or not st.session_state.data:
            st.error("❌ Generate signals and load data first")
            return

        with st.spinner("⏱️ Running backtest simulation..."):
            results = self.backtester.run_backtest(
                st.session_state.signals,
                st.session_state.data,
                st.session_state.get('strategy_type', 'Aggressive')
            )

            st.session_state.backtest_results = results
            st.success("✅ Backtest completed")

    def _execute_live_trades(self):
        """Execute live paper trades"""
        if not st.session_state.signals:
            st.error("❌ Generate signals first")
            return

        with st.spinner("💱 Executing live trades..."):
            trades_executed = []
            
            for symbol, signals in st.session_state.signals.items():
                latest_signal = signals.iloc[-1] if len(signals) > 0 else 0
                
                if latest_signal != 0:
                    # Get latest price
                    if symbol in st.session_state.data:
                        latest_price = st.session_state.data[symbol]['Close'].iloc[-1]
                        
                        # Execute trade
                        side = 'buy' if latest_signal > 0 else 'sell'
                        qty = int(abs(latest_signal) * 10)  # Scale signal to quantity
                        
                        trade = self.trader.place_order(symbol, qty, side)
                        if trade:
                            trades_executed.append({
                                'symbol': symbol,
                                'side': side,
                                'quantity': qty,
                                'price': latest_price,
                                'time': datetime.now()
                            })

            st.session_state.trades_executed.extend(trades_executed)
            
            if trades_executed:
                st.success(f"✅ Executed {len(trades_executed)} trades")
                for trade in trades_executed:
                    st.write(f"  {trade['side'].upper()} {trade['quantity']} {trade['symbol']} @ ${trade['price']:.2f}")
            else:
                st.info("ℹ️ No signals to execute")

    def _market_overview_tab(self):
        """Market overview with heat map"""
        st.header("Market Overview")

        if not st.session_state.data:
            st.info("Load data to see market overview")
            return

        # Heat map of returns
        returns_data = []
        symbols = []
        
        for symbol, data in st.session_state.data.items():
            total_return = (data['Close'].iloc[-1] / data['Close'].iloc[0] - 1) * 100
            ytd_return = (data['Close'].iloc[-1] / data['Close'].iloc[-252] - 1) * 100 if len(data) > 252 else 0
            returns_data.append([total_return, ytd_return])
            symbols.append(symbol)

        # Display metrics grid
        cols = st.columns(len(symbols))
        for i, symbol in enumerate(symbols):
            with cols[i]:
                if len(returns_data) > i:
                    ret = returns_data[i][0]
                    color = "🟢" if ret > 0 else "🔴"
                    st.metric(symbol, f"{ret:.2f}%", delta=f"""{ret:.2f}%""")

        st.divider()

        # Price charts
        st.subheader("Price Action")
        for symbol in list(st.session_state.data.keys())[:4]:  # Show first 4
            data = st.session_state.data[symbol]

            fig = go.Figure()
            fig.add_trace(go.Scatter(x=data.index, y=data['Close'], mode='lines', 
                                     name=f'{symbol} Close', line=dict(color=COLORS['secondary'])))
            fig.add_trace(go.Scatter(x=data.index, y=data['Close'].rolling(50).mean(), 
                                     mode='lines', name=f'{symbol} SMA50', 
                                     line=dict(color=COLORS['accent'], dash='dash')))
            
            fig.update_layout(
                title=f"{symbol} Price Chart",
                xaxis_title="Date",
                yaxis_title="Price ($)",
                hovermode='x unified',
                template="plotly_white",
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)

    def _strategy_analysis_tab(self):
        """Strategy analysis with ML insights"""
        st.header("Strategy Analysis")

        if not st.session_state.signals:
            st.info("Generate signals to see strategy analysis")
            return

        # Signal distribution
        col1, col2 = st.columns(2)
        with col1:
            signal_counts = {}
            for symbol, sig in st.session_state.signals.items():
                buys = (sig > 0).sum()
                sells = (sig < 0).sum()
                holds = (sig == 0).sum()
                signal_counts[symbol] = {'Buy': buys, 'Sell': sells, 'Hold': holds}

            df_signals = pd.DataFrame(signal_counts).T
            fig = px.bar(df_signals, barmode='group', title="Signal Distribution")
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Confidence heatmap
            confidence = []
            for symbol, lev in st.session_state.leverage.items():
                avg_lev = lev.mean() if len(lev) > 0 else 1
                confidence.append(avg_lev)

            fig = go.Figure(data=go.Heatmap(
                z=[confidence],
                x=list(st.session_state.leverage.keys()),
                colorscale='RdYlGn',
                text=[[f"{x:.1f}x" for x in confidence]],
                texttemplate="%{text}",
                showscale=True
            ))
            fig.update_layout(title="Confidence-Based Leverage", yaxis_title="")
            st.plotly_chart(fig, use_container_width=True)

        # Detailed signal analysis
        st.subheader("Detailed Signal Metrics")
        for symbol, signals in list(st.session_state.signals.items())[:3]:
            with st.expander(f"📊 {symbol} Analysis"):
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Buy Signals", (signals > 0).sum())
                with col2:
                    st.metric("Sell Signals", (signals < 0).sum())
                with col3:
                    st.metric("Hold Periods", (signals == 0).sum())
                with col4:
                    non_hold_signals = signals[signals != 0]
                    signal_strength = np.mean(np.abs(non_hold_signals)) if len(non_hold_signals) > 0 else 0
                    st.metric("Signal Strength", f"{signal_strength:.2f}")

    def _portfolio_tab(self):
        """Portfolio analysis"""
        st.header("📊 Portfolio Analytics")

        if not st.session_state.backtest_results:
            st.info("Run backtest to see portfolio analysis")
            return

        results = st.session_state.backtest_results
        metrics = results['metrics']

        # Key metrics display
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Return", f"{metrics['total_return']:.2%}", 
                     delta=f"{metrics['total_return'] - 0.1:.2%}")
        
        with col2:
            st.metric("Sharpe Ratio", f"{metrics['sharpe_ratio']:.2f}",
                     delta=f"+{metrics['sharpe_ratio'] - 1:.2f}")
        
        with col3:
            st.metric("Max Drawdown", f"{metrics['max_drawdown']:.2%}",
                     delta=f"{metrics['max_drawdown']:.2%}", delta_color="inverse")
        
        with col4:
            st.metric("Win Rate", f"{metrics['win_rate']:.2%}",
                     delta=f"+{metrics['win_rate'] - 0.5:.2%}")

        st.divider()

        # Portfolio value chart
        history = results['portfolio_history']
        if not history.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=history['date'],
                y=history['portfolio_value'],
                fill='tozeroy',
                name='Portfolio Value',
                line=dict(color=COLORS['secondary']),
                fillcolor='rgba(0, 51, 102, 0.1)'
            ))
            
            fig.update_layout(
                title="Portfolio Value Over Time",
                xaxis_title="Date",
                yaxis_title="Value ($)",
                template="plotly_white",
                hovermode='x unified'
            )
            st.plotly_chart(fig, use_container_width=True)

        # Drawdown chart
        if not history.empty:
            returns = history['portfolio_value'].pct_change()
            cumulative = (1 + returns).cumprod()
            running_max = cumulative.expanding().max()
            drawdown = (cumulative - running_max) / running_max

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=history['date'],
                y=drawdown,
                fill='tozeroy',
                name='Drawdown',
                line=dict(color=COLORS['danger']),
                fillcolor='rgba(221, 51, 51, 0.1)'
            ))
            
            fig.update_layout(
                title="Historical Drawdown",
                xaxis_title="Date",
                yaxis_title="Drawdown",
                template="plotly_white"
            )
            st.plotly_chart(fig, use_container_width=True)

    def _live_trading_tab(self):
        """Live trading execution"""
        st.header("🚀 Live Trading Terminal")

        monitor = get_monitor()
        status = monitor.get_status()
        
        # Trading monitor status
        st.subheader("💓 Continuous Trading Monitor")
        
        if status['is_running']:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Status", "🟢 RUNNING")
            with col2:
                st.metric("Heartbeats", status['heartbeats'])
            with col3:
                st.metric("Total Trades", status['total_trades'])
            with col4:
                if status['last_heartbeat']:
                    elapsed = (datetime.now() - status['last_heartbeat']).total_seconds()
                    st.metric("Last Heartbeat", f"{int(elapsed)}s ago")
        else:
            st.info("💤 Continuous trading monitor is not running. Click 'START HEARTBEAT' in the sidebar.")

        st.divider()

        # Account status
        st.subheader("💰 Account Status")
        account = self.trader.get_account_info()
        
        col1, col2, col3 = st.columns(3)
        if account:
            with col1:
                st.metric("Portfolio Equity", f"${account['equity']:.2f}", 
                         border=True)
            with col2:
                st.metric("Available Cash", f"${account['cash']:.2f}",
                         border=True)
            with col3:
                st.metric("Buying Power", f"${account['buying_power']:.2f}",
                         border=True)
        else:
            from live_trader import ALPACA_AVAILABLE
            if not ALPACA_AVAILABLE:
                st.warning("⚠️ **alpaca-py not installed** - Alpaca trading disabled. Install with: `pip install alpaca-py`")
            else:
                st.warning("⚠️ Cannot connect to Alpaca. Verify API credentials in config.py")

        st.divider()

        # Current positions
        positions = self.trader.get_positions()
        if positions:
            st.subheader("Open Positions")
            pos_df = pd.DataFrame.from_dict(positions, orient='index')
            st.dataframe(pos_df, use_container_width=True)
        else:
            st.info("No open positions")

        st.divider()

        # Trading Monitor Execution Log
        st.subheader("📋 Heartbeat Execution Log")
        
        tab_trades, tab_events = st.tabs(["Executed Trades", "Live Events"])
        
        with tab_trades:
            # Trades from monitor
            monitor_trades = monitor.get_trade_log()
            if not monitor_trades.empty:
                st.dataframe(monitor_trades, use_container_width=True)
                st.caption(f"Total trades executed: {len(monitor_trades)}")
            else:
                st.info("No trades executed yet")
        
        with tab_events:
            # Live events from monitor
            events = monitor.get_events(max_events=20)
            if events:
                for event in reversed(events):  # Most recent first
                    timestamp = event.get('timestamp', datetime.now())
                    event_type = event.get('type', 'unknown')
                    
                    if event_type == 'market_update':
                        st.info(f"📊 Market updated: {len(event.get('symbols', []))} symbols | {timestamp.strftime('%H:%M:%S')}")
                    elif event_type == 'signal_update':
                        signals = event.get('signals', {})
                        buy = event.get('buy_count', 0)
                        sell = event.get('sell_count', 0)
                        st.success(f"📈 Signals: {buy} BUY, {sell} SELL | {timestamp.strftime('%H:%M:%S')}")
                    elif event_type == 'trade_executed':
                        count = event.get('count', 0)
                        st.success(f"💰 {count} trade(s) executed | {timestamp.strftime('%H:%M:%S')}")
                    elif event_type == 'risk_alert':
                        st.warning(f"⚠️ Risk alert: {event.get('risk_type', 'unknown')} | {timestamp.strftime('%H:%M:%S')}")
                    elif event_type == 'error':
                        st.error(f"❌ Error: {event.get('message', '')} | {timestamp.strftime('%H:%M:%S')}")
            else:
                st.info("No events yet")

        st.divider()

        # Manual trade execution
        st.subheader("Execute Manual Order")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            symbol = st.text_input("Symbol", "AAPL")
        with col2:
            quantity = st.number_input("Quantity", 1, 1000, 10)
        with col3:
            side = st.selectbox("Side", ["buy", "sell"])

        if st.button("📤 Submit Order", key="submit_order"):
            with st.spinner("Submitting order..."):
                order = self.trader.place_order(symbol, int(quantity), side)
                if order:
                    st.success(f"✅ Order submitted: {side.upper()} {quantity} {symbol}")
                    # Log the trade
                    trade_info = {
                        'timestamp': datetime.now(),
                        'symbol': symbol,
                        'action': side.upper(),
                        'quantity': quantity,
                        'status': 'submitted'
                    }
                    st.session_state.trades_executed.append(trade_info)
                else:
                    st.error("❌ Order failed")

    def _risk_dashboard_tab(self):
        """Risk management dashboard"""
        st.header("⚠️ Risk Dashboard")

        if not st.session_state.backtest_results:
            st.info("Run backtest to see risk metrics")
            return

        results = st.session_state.backtest_results
        history = results['portfolio_history']
        returns = history['portfolio_value'].pct_change().dropna()

        # Risk metrics
        col1, col2, col3, col4 = st.columns(4)
        
        var_95 = self.risk_manager.calculate_var(returns)
        cvar_95 = self.risk_manager.calculate_cvar(returns)
        volatility = returns.std() * np.sqrt(252)
        
        with col1:
            st.metric("VaR (95%)", f"{var_95:.2%}", border=True)
        with col2:
            st.metric("CVaR (95%)", f"{cvar_95:.2%}", border=True)
        with col3:
            st.metric("Annual Volatility", f"{volatility:.2%}", border=True)
        with col4:
            st.metric("Sortino Ratio", f"{returns.mean() / returns[returns < 0].std() * np.sqrt(252):.2f}", border=True)

        st.divider()

        # Returns distribution
        fig = px.histogram(returns, nbins=50, title="Return Distribution",
                          labels={'value': 'Daily Returns'},
                          color_discrete_sequence=[COLORS['secondary']])
        st.plotly_chart(fig, use_container_width=True)

        st.divider()

        # Stress test scenarios
        st.subheader("Stress Test Results")
        account = self.trader.get_account_info()
        if account:
            positions = self.trader.get_positions()
            prices = {sym: pos['current_price'] for sym, pos in positions.items()} if positions else {}

            stress = self.risk_manager.stress_test_portfolio(
                account['equity'],
                {sym: pos['quantity'] for sym, pos in positions.items()} if positions else {},
                prices,
                STRESS_SCENARIOS
            )

            stress_df = pd.DataFrame(list(stress.items()), columns=['Scenario', 'Loss'])
            stress_df['Loss'] = stress_df['Loss'].apply(lambda x: f"{x:.2%}")

            fig = px.bar(stress_df, x='Scenario', y='Loss', title="Portfolio Stress Test",
                        color_discrete_sequence=[COLORS['danger']])
            st.plotly_chart(fig, use_container_width=True)

    def _execution_log_tab(self):
        """Execution log and trading history"""
        st.header("📋 Trade Execution Log")

        if st.session_state.backtest_results:
            trades = st.session_state.backtest_results['trades']
            
            if not trades.empty:
                # Filter options
                col1, col2 = st.columns(2)
                with col1:
                    action_filter = st.selectbox("Filter by Action", ["All", "BUY", "SELL"])
                with col2:
                    min_trades = st.number_input("Show Last N Trades", 5, 1000, 20)

                # Apply filters
                filtered_trades = trades.copy()
                if action_filter != "All":
                    filtered_trades = filtered_trades[filtered_trades['action'] == action_filter]

                filtered_trades = filtered_trades.tail(min_trades)

                # Display trades table
                st.dataframe(filtered_trades, use_container_width=True)

                # Trade statistics
                st.subheader("Trade Statistics")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Total Trades", len(trades))
                with col2:
                    st.metric("Buy Orders", (trades['action'] == 'BUY').sum())
                with col3:
                    st.metric("Sell Orders", (trades['action'] == 'SELL').sum())
            else:
                st.info("No trades executed yet")
        else:
            st.info("Run backtest to see trade execution log")

def main():
    # Page config
    st.set_page_config(
        page_title="Quantitative Trading Terminal",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    dashboard = BloombergTradingDashboard()
    dashboard.run()

if __name__ == "__main__":
    main()