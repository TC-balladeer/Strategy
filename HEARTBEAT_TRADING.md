# 💓 Continuous Heartbeat Trading System

## Overview

The **Continuous Trading Monitor** is an autonomous trading engine that executes trades on a regular heartbeat schedule - like a pulse. Instead of manual one-off trades, this system continuously monitors markets, generates signals, and executes trades 24/7 (or during market hours).

## How It Works

### Heartbeat Cycle (Default: Every 60 seconds)

Each heartbeat executes:

1. **📊 Market Data Update** - Fetches latest prices for all symbols
2. **🧠 Signal Generation** - ML models analyze technical indicators
3. **💰 Trade Execution** - Places BUY/SELL orders based on signals
4. **⚠️ Risk Check** - Validates drawdown and position limits
5. **📈 Metrics Logging** - Tracks portfolio performance

```
🚀 Start → 📊 Data → 🧠 Signals → 💰 Execute → ⚠️ Risk → 📈 Log → Wait 60s → 🚀 Repeat
```

## Quick Start

### 1. Launch Dashboard

Run the dashboard launcher:
```bash
python run_dashboard.py
```

Or directly use Streamlit:
```bash
streamlit run bloomberg_dashboard.py
```

Dashboard opens at: **http://localhost:8501**

### 2. Configure Trading

In the **⚙️ Configuration** sidebar:
- Select assets to trade (AAPL, MSFT, TSLA, etc.)
- Set risk parameters (max drawdown, leverage)
- Configure data range (historical days for ML training)

### 3. Start Continuous Trading

In the **⚙️ Configuration** sidebar, find **💓 Continuous Trading**:

- Click **▶️ START HEARTBEAT** to begin
- Monitor shows active heartbeats
- Click **⏹️ STOP HEARTBEAT** to pause

### 4. Monitor in Real-Time

Go to **🚀 Live Trading Terminal** tab to see:

- **💓 Continuous Trading Monitor** - Current heartbeats and status
- **💰 Account Status** - Portfolio equity, cash, buying power
- **📋 Heartbeat Execution Log** with two views:
  - **Executed Trades** - All trades placed by heartbeat
  - **Live Events** - Real-time market updates, signal changes, risk alerts

## Configuration

### Heartbeat Interval

Default is 60 seconds. To change in code:

```python
from trading_monitor import TradingMonitor

monitor = TradingMonitor(
    symbols=['AAPL', 'MSFT', 'GOOGL'],
    interval_seconds=30,  # Every 30 seconds instead of 60
    paper_trading=True    # Use paper trading mode
)
monitor.start()
```

### Trading Symbols

Edit in `config.py`:
```python
EQUITIES = ['AAPL', 'MSFT', 'GOOGL', 'NVDA', 'TSLA', 'AMZN']
```

Or pass to TradingMonitor:
```python
monitor = TradingMonitor(symbols=['AAPL', 'TSLA', 'SPY'])
```

### Risk Parameters

In `config.py`:
```python
INITIAL_CAPITAL = 100000      # Starting capital
MAX_DRAWDOWN = 0.2            # 20% max drawdown
MAX_POSITION_SIZE = 0.1       # 10% per position
```

## Understanding Heartbeat Events

### Market Update
```
📊 Market updated: 6 symbols | 14:32:15
```
Fresh price data fetched for all assets

### Signal Update
```
📈 Signals: 2 BUY, 1 SELL | 14:32:45
```
ML models generated signals; ready to trade

### Trade Executed
```
💰 2 trade(s) executed | 14:33:00
✓ BUY 10 AAPL @ $150.25
✓ SELL 5 MSFT @ $380.50
```
Orders placed based on signals

### Risk Alert
```
⚠️ Risk alert: drawdown | 14:35:00
```
Portfolio exceeded risk limit (no new trades)

### Error
```
❌ Error: Signal generation failed for AAPL | 14:36:00
```
Check logs for details; heartbeat continues for other symbols

## Trade Execution Log

**Executed Trades** table shows:
- `timestamp` - Exact time of trade
- `symbol` - Stock symbol (AAPL, MSFT, etc.)
- `action` - BUY or SELL
- `quantity` - Number of shares
- `price` - Execution price
- `value` - Total trade value
- `order_id` - Broker order ID (if available)

## Account Status

**Using Paper Trading:**
- `Portfolio Equity` - Total account value
- `Available Cash` - Uninvested capital
- `Buying Power` - Margin purchasing power

All in "paper trading" mode (simulated, no real money).

## Manual Orders vs Continuous Trading

### Manual Orders
- Click "Submit Order" under "Execute Manual Order"
- Executes immediately
- One-time trade

### Continuous Trading
- Click ▶️ START HEARTBEAT
- Repeats every 60 seconds
- Autonomous execution
- Integrated risk management

## Monitoring Continuously

### Key Metrics to Watch

1. **Heartbeat Count** - Should increase every 60 seconds
2. **Total Trades** - Should grow as signals are generated
3. **Signal Distribution** - Healthy balance of BUY/SELL/HOLD
4. **Risk Alerts** - Should be minimal if risk parameters set correctly
5. **Account Equity** - Track profit/loss growth

### Best Practices

✅ **DO:**
- Monitor P&L daily
- Check risk alerts immediately
- Review executed trades
- Adjust parameters based on results
- Use paper trading first

❌ **DON'T:**
- Leave system running on extreme leverage
- Ignore drawdown warnings
- Trade illiquid stocks
- Forget to set stop-losses
- Skip risk management setup

## Troubleshooting

### Heartbeat Not Starting
1. Check if alpaca-py is installed: `pip install alpaca-py`
2. Verify API credentials in `config.py`
3. Check logs for error messages

### No Trades Executing
1. Check "Signal Update" events - are signals being generated?
2. Verify account has sufficient buying power
3. Check risk limits haven't been exceeded
4. Ensure symbols have sufficient market data

### Alpaca Connection Failed
1. Verify API key & secret in `config.py`
2. Check paper trading endpoint is correct
3. Ensure internet connection is active
4. Try manual order submission to test connection

## API Reference

### TradingMonitor Class

```python
from trading_monitor import TradingMonitor, get_monitor

# Create monitor instance
monitor = TradingMonitor(
    symbols=['AAPL', 'MSFT'],
    interval_seconds=60,
    paper_trading=True
)

# Control
monitor.start()           # Begin heartbeat
monitor.stop()            # Stop heartbeat

# Query
status = monitor.get_status()        # Get monitor state
trades = monitor.get_trade_log()     # Get executed trades (DataFrame)
events = monitor.get_events()        # Get recent events (list)

# Get global instance
monitor = get_monitor()
```

### Status Dictionary

```python
{
    'is_running': True,                    # Monitor active?
    'heartbeats': 42,                      # Cycles completed
    'last_heartbeat': datetime(...),       # Time of last cycle
    'symbols': ['AAPL', 'MSFT', ...],     # Monitored assets
    'interval_seconds': 60,                # Cycle frequency
    'total_trades': 128,                   # Trades executed
    'latest_signals': {'AAPL': 1, ...}    # Current signals (1=BUY, -1=SELL, 0=HOLD)
    'paper_trading': True                  # Mode
}
```

## Performance Tips

1. **Reduce Heartbeat Interval** (30s instead of 60s) - More trading opportunities
2. **Increase Historical Data** - Better ML model training
3. **Optimize Risk Parameters** - Balance growth with safety
4. **Use Few Symbols** - Focus on high-quality assets
5. **Monitor Slippage** - Watch execution prices vs market

## Next Steps

- [ ] Monitor first heartbeat cycle for signals
- [ ] Review executed trades in execution log
- [ ] Check account equity growth
- [ ] Adjust risk parameters if needed
- [ ] Run for 1-2 weeks in paper trading
- [ ] Analyze backtest results
- [ ] Move to live trading when confident

---

**💓 Your autonomous trading heartbeat is now ready!**
