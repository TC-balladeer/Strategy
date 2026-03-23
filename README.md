# Multi-Asset Quantitative Trading System
## Chasing Alpha Across Stocks, Bitcoin & Options

A comprehensive quantitative trading system designed to generate alpha by outperforming buy-and-hold strategies across multiple asset classes including equities, cryptocurrencies, and options.

## 🚀 Features

- **Multi-Asset Support**: Stocks, Bitcoin, Ethereum, and options
- **ML-Driven Signals**: Ensemble models (Random Forest + Gradient Boosting) for return prediction
- **Advanced Strategies**: Momentum, Mean Reversion, and custom ML strategies
- **Comprehensive Backtesting**: Transaction costs, slippage, walk-forward analysis
- **Risk Management**: VaR, CVaR, drawdown limits, position sizing
- **Live Trading**: Alpaca integration for stocks/options, crypto exchange support
- **Interactive Dashboard**: Real-time monitoring and control via Streamlit
- **Performance Analytics**: Detailed metrics vs. benchmarks (SPY)

## 📁 Project Structure

| File | Purpose |
|------|---------|
| `main.py` | Main entry point and command-line interface |
| `config.py` | Configuration settings (assets, brokers, risk parameters) |
| `data_pipeline.py` | Data ingestion from yfinance, CCXT (crypto), and options APIs |
| `strategies.py` | ML models, signal generation, and options Greeks calculation |
| `backtester.py` | Historical simulation engine with performance metrics |
| `risk_manager.py` | Risk controls, VaR/CVaR, stress testing |
| `live_trader.py` | Broker integration for live trading |
| `dashboard.py` | Streamlit-based monitoring interface |
| `requirements.txt` | Python dependencies |

## 🛠️ Installation

1. **Clone/Download** the project files

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure API Keys** (for live trading):
   - Edit `config.py` with your Alpaca API credentials
   - For crypto trading, configure exchange API keys

## 🚀 Usage

### Quick Start - Backtesting
```bash
python main.py --mode backtest
```

### Launch Interactive Dashboard
```bash
python main.py --mode dashboard
# or simply:
streamlit run dashboard.py
```

### Download Market Data
```bash
python main.py --mode download-data
```

### Live Trading Demo (Paper Trading)
```bash
python main.py --mode live-demo
```

## 📊 Key Components

### Data Pipeline
- **Equities**: yfinance for historical stock data
- **Crypto**: CCXT library with Binance API
- **Options**: Black-Scholes Greeks calculation
- **Features**: 30+ technical indicators, momentum, volatility, volume

### ML Strategies
- **Ensemble Model**: Random Forest + Gradient Boosting for return prediction
- **Signal Generation**: Buy/Sell/Hold based on predicted returns
- **Options Integration**: Delta, Gamma, Theta, Vega, Rho calculations

### Risk Management
- **Position Sizing**: Volatility-adjusted Kelly criterion
- **Risk Limits**: Max drawdown, concentration limits
- **Stress Testing**: Market crash, sector drops, crypto dumps scenarios

### Live Trading
- **Alpaca Integration**: Stocks and options trading
- **Paper Trading**: Risk-free testing with real-time data
- **Order Management**: Market/limit orders, position monitoring

## 📈 Performance Metrics

The system tracks comprehensive risk-adjusted metrics:
- Total/Annual Returns
- Sharpe/Sortino Ratios
- Maximum Drawdown
- Win Rate & Profit Factor
- Value at Risk (VaR/CVaR)
- Alpha vs. SPY benchmark
- Beta and Information Ratio

## 🎯 Strategy Goals

- **Beat Buy-and-Hold**: Generate positive alpha across all asset classes
- **Risk Control**: Maintain drawdowns below 20%
- **Diversification**: Multi-asset exposure reduces correlation risk
- **Scalability**: Handle portfolio from $10K to $10M+

## ⚠️ Risk Disclaimer

This system is for **research and educational purposes only**. Not financial advice. Trading involves substantial risk of loss. Always:

- Start with paper trading
- Use small position sizes initially
- Implement proper risk management
- Consult financial professionals
- Never invest money you cannot afford to lose

## 🔧 Configuration

Edit `config.py` to customize:
- Asset universe (add/remove stocks/crypto)
- Risk parameters (max drawdown, position sizes)
- Broker settings (API keys for live trading)
- Strategy parameters (lookback windows, thresholds)

## 📝 Development Roadmap

- [ ] Options trading integration
- [ ] Multi-timeframe analysis
- [ ] Alternative data sources
- [ ] Portfolio optimization (Black-Litterman)
- [ ] Machine learning model improvements
- [ ] Cloud deployment
- [ ] Real-time alerts

## 🤝 Contributing

Feel free to submit issues, feature requests, or pull requests to improve the system.

## 📄 License

MIT License - see LICENSE file for details.
