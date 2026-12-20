# Multi-Asset Quantitative Trading Research

A Python research prototype exploring data ingestion, machine-learning signals, historical simulation, portfolio risk and a Streamlit monitoring interface. It is not a verified profitable strategy or a production trading system.

## Repository map

| File | Role |
|---|---|
| `data_pipeline.py` | Historical equity/crypto ingestion and technical inputs |
| `strategies.py`, `advanced_strategies.py` | Research signal and strategy definitions |
| `backtester.py` | Historical simulation and performance metrics |
| `risk_manager.py` | Prototype risk and stress calculations |
| `bloomberg_dashboard.py` | Streamlit research dashboard |
| `trading_algo.py`, `trading_monitor.py` | Experimental trading and monitoring components |
| `live_trader.py` | Optional legacy paper/mock broker adapter |
| `test_trading_algo.py` | Existing simulation test script |
| `config.py` | Research parameters and environment-driven credentials |

## Reproduce locally

Python 3.11 in a virtual environment is a reasonable starting point; dependencies include TA-Lib, which may need platform-specific setup. Network access is required for market downloads. Dependency compatibility and the end-to-end backtest have not been revalidated in this cleanup.

```bash
python -m venv .venv
# Activate the environment (Windows: .venv\Scripts\Activate.ps1)
python -m pip install -r requirements.txt
python main.py --mode backtest
python -m pytest test_trading_algo.py
```

The optional dashboard is available through `streamlit run bloomberg_dashboard.py`. Do not start any continuous-trading controls while reviewing the dashboard. The legacy broker integration is not required for backtest review, and paper credentials must be loaded locally through environment variables. See [credential setup](ALPACA_SETUP.md).

## Research scope and limitations

- Historical public-market observations may be incomplete or revised; cryptocurrencies are currently disabled in the default configuration.
- Metrics and risk limits are simulation outputs, not promises of returns. Validate time ordering, leakage, executions, fees, trading constraints and benchmark comparability independently.
- Options, paper-broker compatibility, cloud deployment, and automated execution are experimental or unvalidated; no live deployment is claimed.
- The default CLI entry point uses backtesting, not dashboard/trading controls.
- Prior status and deployment notes are retained as historical artifacts, not current validation.

**Security:** Earlier committed brokerage credentials have been removed from the current source, not from Git history. Revoke/rotate them at the provider before further use. Do not commit any replacements.

## License

MIT; see [LICENSE](LICENSE).
