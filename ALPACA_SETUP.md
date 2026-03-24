# 🚀 Alpaca Live Trading Setup Guide

## ✅ Quick Start

Your Alpaca account is already configured in the system! Here's how to activate live trading:

### Step 1: Install Dependencies

Run the setup script (handles all packages automatically):

```bash
python setup.py
```

Or manually install alpaca-py:

```bash
python -m pip install alpaca-py
```

### Step 2: Verify Your API Credentials

Your API credentials are stored in `config.py`:

```python
BROKERS = {
    'stocks': {
        'provider': 'alpaca',
        'api_key': 'PKL4E6NC3R6SBAJN5EQX5VEKX2',      # ← Your API key
        'api_secret': '5bRxFB327VL9SmQvf4eDdhLsQVua99cZvFDus9ne3HLX',  # ← Your secret
        'base_url': 'https://paper-api.alpaca.markets'  # Paper trading (safe!)
    }
}
```

✅ **Your credentials are already configured!**

### Step 3: Launch the Dashboard

```bash
python run_dashboard.py
```

Dashboard opens at: **http://localhost:8501**

### Step 4: Start Continuous Trading

In the sidebar under **💓 Continuous Trading**:
1. Click **▶️ START HEARTBEAT**
2. Go to **🚀 Live Trading Terminal** tab
3. Watch trades execute in real-time!

## 🔐 Security Notes

### Paper Trading (SAFE - Demo Account)
- ✅ No real money is used
- ✅ All trades are simulated
- ✅ Perfect for testing strategies
- ✅ Currently enabled in config.py

```python
'base_url': 'https://paper-api.alpaca.markets'  # ← Paper trading
```

### Live Trading (REAL MONEY)
- ⚠️ Only enable after thorough testing
- ⚠️ Change endpoint to: `'https://api.alpaca.markets'`
- ⚠️ Start with small position sizes
- ⚠️ Always monitor account closely

## 📊 Connection Status

### Real Alpaca Connection

When `alpaca-py` is installed, you'll see:

```
✅ CONNECTED to Alpaca API
   Endpoint: https://paper-api.alpaca.markets
   Mode: Paper trading
   API Key: PKL4E6NC3R6SBAJN5EQX5VEKX2
```

This means the system is:
- ✅ Connected to Alpaca servers
- ✅ Authenticating with your API credentials
- ✅ Pulling live account data
- ✅ Executing real paper trades

### Mock Mode (Fallback)

If `alpaca-py` is not installed:

```
⚠️  alpaca-py not installed - running in MOCK MODE
   📋 Orders are simulated
   💰 Account data is synthetic
   📈 Results are for testing only
```

## 🎯 Key Features When Live

### Account Monitoring
- **Portfolio Equity** - Current account value
- **Available Cash** - Uninvested capital  
- **Buying Power** - Available for trades
- **Open Positions** - Active trades

### Automated Trading
- **Heartbeat cycle** refreshes every 60 seconds
- **Market data** pulled from live feeds
- **Signals generated** by ML models
- **Trades executed** automatically

### Risk Management
- Portfolio equity tracked continuously
- Drawdown limits enforced
- Maximum position sizes respected
- Risk alerts when limits approached

## 🔧 Troubleshooting

### "alpaca_py could not be resolved" in VS Code

This is just IntelliSense - the system still works!

Solutions:
1. Run: `python setup.py` (installs alpaca-py)
2. Restart VS Code
3. IntelliSense should update

### "Cannot connect to Alpaca"

Checklist:
- [ ] Is `alpaca-py` installed? (`python setup.py`)
- [ ] Are API credentials in `config.py`?
- [ ] Is internet connection active?
- [ ] Check logs for specific error

### "No trades executing"

Check:
- [ ] Is the heartbeat running? (Count should increase)
- [ ] Are signals being generated? (Check events log)
- [ ] Account has buying power? (Should be $400k+ in paper)
- [ ] Risk limits not exceeded?

### Paper Trading Not Working

Ensure config.py has:
```python
'base_url': 'https://paper-api.alpaca.markets'
```

## 📈 Expected Behavior

### First 60 Seconds (First Heartbeat)
```
💓 Heartbeat #1
  📊 Market data loaded: 6 symbols
  🧠 Signals generated: 2 BUY, 1 SELL, 3 HOLD
  💰 Orders placed: 3 trades
  ✅ Risk check: OK
  📈 Portfolio: $100,450 (Return: +0.45%)
```

### Real-Time Updates
- Heartbeat count increases every minute
- Signal distribution shown in execution log
- Trades appear in the table as they execute
- Account equity updates reflect trades
- Risk alerts if limits exceeded

## 🎓 Understanding the Connection

### Data Flow

```
1. Your Alpaca Account (Paper Trading)
         ↓
2. Alpaca API Servers
         ↓ (uses PKL4E6NC3R6SBAJN5EQX5VEKX2)
3. LiveTrader Module
         ↓
4. TradingMonitor (Heartbeat)
         ↓
5. Bloomberg Dashboard
         ↓
6. You See Results ✅
```

### What Alpaca Provides

- **Account Data**: Equity, cash, positions, buying power
- **Live Prices**: Real-time market data
- **Order Execution**: Place and manage orders
- **Trade History**: Historical records of all trades
- **Risk Tools**: Pattern day trader limits, rules

## 🚀 Advanced Configuration

### Change Heartbeat Interval

Edit `config.py` or set in dashboard:
```python
# More frequent trading (dangerous!)
monitor = TradingMonitor(interval_seconds=30)  # Every 30 seconds

# Less frequent trading (safer)
monitor = TradingMonitor(interval_seconds=300)  # Every 5 minutes
```

### Change Trading Symbols

In `config.py`:
```python
EQUITIES = ['AAPL', 'MSFT', 'GOOGL', 'NVDA', 'TSLA', 'AMZN']
```

Edit to your preferred symbols.

### Adjust Position Sizes

In `config.py`:
```python
MAX_POSITION_SIZE = 0.1  # 10% per position (default)
# Reduce for safety: 0.05  (5%)
# Increase for aggression: 0.2  (20%)
```

### Adjust Risk Limits

In `config.py`:
```python
MAX_DRAWDOWN = 0.2  # 20% max loss (default)
# Conservative: 0.1  (10%)
# Aggressive: 0.3  (30%)
```

## ✔️ Checklist

- [ ] `alpaca-py` installed via `setup.py`
- [ ] API credentials in `config.py` (already done!)
- [ ] Dashboard launched with `python run_dashboard.py`
- [ ] "START HEARTBEAT" clicked in sidebar
- [ ] Watch first execution in Live Trading Terminal
- [ ] Monitor for 5-10 minutes to verify everything works
- [ ] Review risk settings comfort level
- [ ] Document initial results

## 📞 Support

If you encounter issues:

1. **Check logs** - Look at console output
2. **Try mock mode** - Verify system works without Alpaca
3. **Verify credentials** - Ensure API key is correct
4. **Test endpoint** - Confirm paper-api.alpaca.markets is reachable
5. **Restart dashboard** - Stop and run `python run_dashboard.py` again

## 🎯 Next Steps

1. ✅ Run `python setup.py`
2. ✅ Run `python run_dashboard.py`
3. ✅ Click "START HEARTBEAT"
4. ✅ Monitor first execution
5. ✅ Adjust parameters based on results
6. ✅ Let it trade for 1+ weeks
7. ✅ Review performance
8. ✅ Consider live trading if confident

---

**Your Alpaca account is ready to trade! 🚀**
