"""
Main Entry Point for Multi-Asset Quantitative Trading System
"""

import argparse
import logging
from datetime import datetime

# Import modules
from data_pipeline import DataPipeline
from strategies import TradingStrategy
from backtester import Backtester
from risk_manager import RiskManager
from live_trader import LiveTrader
from dashboard import main as run_dashboard

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def run_backtest_workflow():
    """Run complete backtesting workflow"""
    logger.info("Starting backtesting workflow...")

    # Initialize components
    pipeline = DataPipeline()
    strategy = TradingStrategy()
    backtester = Backtester()
    risk_manager = RiskManager()

    # Load data
    logger.info("Loading market data...")
    data = pipeline.get_combined_data()

    if not data:
        logger.error("No data loaded. Check your internet connection and API keys.")
        return

    # Generate signals
    logger.info("Generating trading signals...")
    signals = {}
    for symbol, df in data.items():
        try:
            strategy.train_ml_model(symbol, df)
            signals[symbol] = strategy.generate_signals(symbol, df)
            logger.info(f"Generated signals for {symbol}")
        except Exception as e:
            logger.error(f"Error processing {symbol}: {e}")

    # Run backtest
    logger.info("Running backtest...")
    results = backtester.run_backtest(signals, data, "ML_Ensemble_Strategy")

    # Display results
    metrics = results['metrics']
    logger.info("=== BACKTEST RESULTS ===")
    logger.info(f"Total Return: {metrics['total_return']:.2%}")
    logger.info(f"Annual Return: {metrics['annual_return']:.2%}")
    logger.info(f"Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
    logger.info(f"Max Drawdown: {metrics['max_drawdown']:.2%}")
    logger.info(f"Win Rate: {metrics['win_rate']:.2%}")
    logger.info(f"Total Trades: {metrics['total_trades']}")
    logger.info(f"Final Portfolio Value: ${metrics['final_portfolio_value']:.2f}")

    if metrics.get('alpha_vs_spy') is not None:
        logger.info(f"Alpha vs SPY: {metrics['alpha_vs_spy']:.2%}")

    return results

def run_live_trading_demo():
    """Run live trading demo (paper trading)"""
    logger.info("Starting live trading demo...")

    trader = LiveTrader(paper_trading=True)

    # Get account info
    account = trader.get_account_info()
    if account:
        logger.info(f"Account Equity: ${account['equity']:.2f}")
        logger.info(f"Cash: ${account['cash']:.2f}")
        logger.info(f"Buying Power: ${account['buying_power']:.2f}")
    else:
        logger.warning("Could not retrieve account info. Check API credentials.")

    # Get positions
    positions = trader.get_positions()
    if positions:
        logger.info("Current Positions:")
        for symbol, pos in positions.items():
            logger.info(f"  {symbol}: {pos['quantity']} @ ${pos['avg_price']:.2f}")
    else:
        logger.info("No open positions")

    logger.info("Live trading demo completed. Add real API keys to config.py for actual trading.")

def run_data_download():
    """Download and cache market data"""
    logger.info("Downloading market data...")

    pipeline = DataPipeline()
    data = pipeline.get_combined_data()

    logger.info(f"Downloaded data for {len(data)} assets:")
    for symbol, df in data.items():
        logger.info(f"  {symbol}: {len(df)} rows from {df.index.min()} to {df.index.max()}")

    return data

def main():
    parser = argparse.ArgumentParser(description='Multi-Asset Quantitative Trading System')
    parser.add_argument('--mode', choices=['backtest', 'live-demo', 'download-data', 'dashboard'],
                       default='dashboard', help='Operation mode')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    logger.info(f"Starting Quant Trading System in {args.mode} mode")

    if args.mode == 'backtest':
        run_backtest_workflow()
    elif args.mode == 'live-demo':
        run_live_trading_demo()
    elif args.mode == 'download-data':
        run_data_download()
    elif args.mode == 'dashboard':
        logger.info("Launching dashboard...")
        # For proper Streamlit launching, we need to run it as a module
        import subprocess
        import sys
        subprocess.run([sys.executable, "-m", "streamlit", "run", "dashboard.py"])

if __name__ == "__main__":
    main()