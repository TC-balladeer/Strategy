"""
Backtesting Module
Simulates trading strategies and calculates performance metrics
"""

import pandas as pd
import numpy as np
from datetime import datetime
import logging
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Backtester:
    def __init__(self, initial_capital=INITIAL_CAPITAL, transaction_costs=TRANSACTION_COSTS):
        self.initial_capital = initial_capital
        self.transaction_costs = transaction_costs
        self.portfolio_value = initial_capital
        self.positions = {}  # symbol -> quantity
        self.cash = initial_capital
        self.trades = []
        self.portfolio_history = []

    def run_backtest(self, signals_dict, price_data_dict, strategy_name="ML_Strategy"):
        """Run backtest with signals and price data"""
        # Get common date range
        all_dates = set()
        for data in price_data_dict.values():
            all_dates.update(data.index)
        common_dates = sorted(list(all_dates))

        logger.info(f"Running backtest from {common_dates[0]} to {common_dates[-1]}")

        # Initialize
        self._reset()

        for date in common_dates:
            self._process_date(date, signals_dict, price_data_dict)

        # Calculate final metrics
        metrics = self.calculate_metrics(price_data_dict, strategy_name)

        return {
            'portfolio_history': pd.DataFrame(self.portfolio_history),
            'trades': pd.DataFrame(self.trades),
            'metrics': metrics
        }

    def _reset(self):
        """Reset portfolio state"""
        self.portfolio_value = self.initial_capital
        self.positions = {}
        self.cash = self.initial_capital
        self.trades = []
        self.portfolio_history = []

    def _process_date(self, date, signals_dict, price_data_dict):
        """Process one trading day"""
        # Record portfolio value at open
        portfolio_value = self.cash
        for symbol, quantity in self.positions.items():
            if symbol in price_data_dict and date in price_data_dict[symbol].index:
                price = price_data_dict[symbol].loc[date, 'Open']
                portfolio_value += quantity * price

        self.portfolio_history.append({
            'date': date,
            'portfolio_value': portfolio_value,
            'cash': self.cash,
            'positions': self.positions.copy()
        })

        # Execute trades based on signals
        for symbol, signals in signals_dict.items():
            if date in signals.index:
                signal = signals.loc[date]
                if symbol in price_data_dict and date in price_data_dict[symbol].index:
                    price = price_data_dict[symbol].loc[date, 'Open']
                    self._execute_trade(symbol, signal, price, date)

    def _execute_trade(self, symbol, signal, price, date):
        """Execute trade based on signal"""
        # Determine asset class for transaction costs
        if symbol in CRYPTO:
            cost_rate = self.transaction_costs['crypto']
        elif '/' in symbol:  # Options format
            cost_rate = self.transaction_costs['options']
        else:
            cost_rate = self.transaction_costs['equity']

        # Calculate position size (fixed percentage of portfolio)
        position_value = self.portfolio_value * MAX_POSITION_SIZE

        if signal == 1:  # Buy
            if self.cash >= position_value:
                quantity = position_value / price
                cost = position_value * cost_rate
                self.cash -= (position_value + cost)
                self.positions[symbol] = self.positions.get(symbol, 0) + quantity

                self.trades.append({
                    'date': date,
                    'symbol': symbol,
                    'action': 'BUY',
                    'quantity': quantity,
                    'price': price,
                    'value': position_value,
                    'cost': cost
                })

        elif signal == -1:  # Sell
            if symbol in self.positions and self.positions[symbol] > 0:
                quantity = self.positions[symbol]
                value = quantity * price
                cost = value * cost_rate
                proceeds = value - cost

                self.cash += proceeds
                self.positions[symbol] = 0

                self.trades.append({
                    'date': date,
                    'symbol': symbol,
                    'action': 'SELL',
                    'quantity': quantity,
                    'price': price,
                    'value': value,
                    'cost': cost
                })

    def calculate_metrics(self, price_data_dict, strategy_name):
        """Calculate comprehensive performance metrics"""
        if not self.portfolio_history:
            return {}

        history = pd.DataFrame(self.portfolio_history)
        history.set_index('date', inplace=True)
        history['returns'] = history['portfolio_value'].pct_change()

        # Basic metrics
        total_return = (history['portfolio_value'].iloc[-1] - self.initial_capital) / self.initial_capital
        annual_return = (1 + total_return) ** (252 / len(history)) - 1
        volatility = history['returns'].std() * np.sqrt(252)

        # Sharpe ratio
        excess_returns = history['returns'] - RISK_FREE_RATE/252
        sharpe_ratio = excess_returns.mean() / excess_returns.std() * np.sqrt(252)

        # Maximum drawdown
        cumulative = (1 + history['returns']).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()

        # Win rate
        winning_trades = len([t for t in self.trades if t['action'] == 'SELL' and t['value'] > t['price'] * t['quantity']])
        total_trades = len([t for t in self.trades if t['action'] == 'SELL'])
        win_rate = winning_trades / total_trades if total_trades > 0 else 0

        # Benchmark comparison (buy and hold SPY)
        if 'SPY' in price_data_dict:
            spy_data = price_data_dict['SPY']
            spy_returns = spy_data['Close'].pct_change()
            spy_cumulative = (1 + spy_returns).cumprod()
            spy_total_return = (spy_cumulative.iloc[-1] - 1)
            spy_annual_return = (1 + spy_total_return) ** (252 / len(spy_returns)) - 1
            alpha = annual_return - spy_annual_return
        else:
            alpha = None

        # Risk metrics
        var_95 = np.percentile(history['returns'].dropna(), 5)
        cvar_95 = history['returns'][history['returns'] <= var_95].mean()

        return {
            'strategy_name': strategy_name,
            'total_return': total_return,
            'annual_return': annual_return,
            'volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'alpha_vs_spy': alpha,
            'var_95': var_95,
            'cvar_95': cvar_95,
            'total_trades': len(self.trades),
            'final_portfolio_value': history['portfolio_value'].iloc[-1]
        }

# Example usage
if __name__ == "__main__":
    from data_pipeline import DataPipeline
    from strategies import TradingStrategy

    # Load data
    pipeline = DataPipeline()
    data = pipeline.download_equity_data(['AAPL', 'SPY'], start_date='2020-01-01', end_date='2023-12-31')

    # Train strategy and generate signals
    strategy = TradingStrategy()
    strategy.train_ml_model('AAPL', data['AAPL'])
    signals = strategy.generate_signals('AAPL', data['AAPL'])

    signals_dict = {'AAPL': signals}

    # Run backtest
    backtester = Backtester()
    results = backtester.run_backtest(signals_dict, data)

    print("Backtest Results:")
    for key, value in results['metrics'].items():
        print(f"{key}: {value:.4f}" if isinstance(value, (int, float)) else f"{key}: {value}")

    print(f"\nTotal trades: {len(results['trades'])}")
    print(f"Portfolio value: ${results['metrics']['final_portfolio_value']:.2f}")