"""
Risk Management Module
Implements position sizing, drawdown limits, and risk controls
"""

import pandas as pd
import numpy as np
from scipy.stats import norm
import logging
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RiskManager:
    def __init__(self, max_drawdown=MAX_DRAWDOWN, var_confidence=VAR_CONFIDENCE):
        self.max_drawdown = max_drawdown
        self.var_confidence = var_confidence
        self.portfolio_history = []
        self.current_drawdown = 0

    def check_risk_limits(self, portfolio_value, positions, prices):
        """Check if current portfolio violates risk limits"""
        violations = []

        # Check drawdown limit
        if self.portfolio_history:
            peak = max([h['value'] for h in self.portfolio_history])
            current_drawdown = (portfolio_value - peak) / peak
            if current_drawdown < -self.max_drawdown:
                violations.append(f"Drawdown limit exceeded: {current_drawdown:.2%}")

        # Check position concentration
        total_value = portfolio_value
        for symbol, quantity in positions.items():
            if symbol in prices:
                position_value = abs(quantity * prices[symbol])
                concentration = position_value / total_value
                if concentration > MAX_POSITION_SIZE:
                    violations.append(f"Position concentration exceeded for {symbol}: {concentration:.2%}")

        return violations

    def calculate_position_size(self, portfolio_value, volatility, conviction=1.0):
        """Calculate optimal position size using Kelly criterion approximation"""
        # Simplified position sizing: volatility-adjusted
        base_size = portfolio_value * MAX_POSITION_SIZE
        vol_adjustment = min(1.0, 0.02 / volatility)  # Scale down for high volatility
        position_size = base_size * vol_adjustment * conviction

        return position_size

    def calculate_var(self, returns, confidence=VAR_CONFIDENCE):
        """Calculate Value at Risk"""
        if len(returns) < 30:
            return 0

        # Historical VaR
        var = np.percentile(returns, (1 - confidence) * 100)
        return var

    def calculate_cvar(self, returns, confidence=CVAR_CONFIDENCE):
        """Calculate Conditional Value at Risk (Expected Shortfall)"""
        if len(returns) < 30:
            return 0

        var = self.calculate_var(returns, confidence)
        cvar = returns[returns <= var].mean()
        return cvar

    def stress_test_portfolio(self, portfolio_value, positions, prices, scenarios):
        """Run stress tests on portfolio"""
        results = {}

        for scenario_name, shock in scenarios.items():
            stressed_value = portfolio_value
            for symbol, quantity in positions.items():
                if symbol in prices:
                    shocked_price = prices[symbol] * (1 + shock.get(symbol, 0))
                    stressed_value += quantity * (shocked_price - prices[symbol])

            loss = (stressed_value - portfolio_value) / portfolio_value
            results[scenario_name] = loss

        return results

    def update_portfolio_history(self, portfolio_value, date):
        """Update portfolio history for drawdown tracking"""
        self.portfolio_history.append({
            'date': date,
            'value': portfolio_value
        })

        # Keep only last 1000 entries to prevent memory issues
        if len(self.portfolio_history) > 1000:
            self.portfolio_history = self.portfolio_history[-1000:]

    def get_risk_report(self, portfolio_value, positions, prices, returns_history):
        """Generate comprehensive risk report"""
        report = {
            'current_portfolio_value': portfolio_value,
            'current_positions': positions.copy(),
            'position_values': {}
        }

        # Position values
        for symbol, quantity in positions.items():
            if symbol in prices:
                value = quantity * prices[symbol]
                weight = value / portfolio_value
                report['position_values'][symbol] = {
                    'quantity': quantity,
                    'price': prices[symbol],
                    'value': value,
                    'weight': weight
                }

        # Risk metrics
        if returns_history is not None and len(returns_history) > 0:
            report['volatility'] = returns_history.std() * np.sqrt(252)
            report['var_95'] = self.calculate_var(returns_history, 0.95)
            report['cvar_95'] = self.calculate_cvar(returns_history, 0.95)

            # Sharpe ratio
            excess_returns = returns_history - RISK_FREE_RATE/252
            report['sharpe_ratio'] = excess_returns.mean() / excess_returns.std() * np.sqrt(252)

        # Drawdown
        if self.portfolio_history:
            values = [h['value'] for h in self.portfolio_history]
            peak = max(values)
            current_drawdown = (portfolio_value - peak) / peak
            report['current_drawdown'] = current_drawdown
            report['max_drawdown'] = min([(v - peak) / peak for v in values])

        # Risk limit violations
        violations = self.check_risk_limits(portfolio_value, positions, prices)
        report['risk_violations'] = violations

        return report

# Example stress test scenarios
STRESS_SCENARIOS = {
    'market_crash': {'AAPL': -0.2, 'MSFT': -0.18, 'SPY': -0.15},
    'tech_sector_drop': {'AAPL': -0.3, 'MSFT': -0.25, 'GOOGL': -0.28, 'NVDA': -0.35},
    'crypto_dump': {'BTC/USDT': -0.4, 'ETH/USDT': -0.35},
    'interest_rate_hike': {'AAPL': -0.05, 'MSFT': -0.03, 'SPY': -0.02}
}

if __name__ == "__main__":
    # Example usage
    risk_manager = RiskManager()

    # Sample portfolio
    portfolio_value = 100000
    positions = {'AAPL': 100, 'MSFT': 50}
    prices = {'AAPL': 150, 'MSFT': 300}

    # Sample returns history
    returns = np.random.normal(0.001, 0.02, 252)

    # Generate risk report
    report = risk_manager.get_risk_report(portfolio_value, positions, prices, returns)

    print("Risk Report:")
    for key, value in report.items():
        if isinstance(value, dict):
            print(f"{key}:")
            for subkey, subvalue in value.items():
                print(f"  {subkey}: {subvalue}")
        else:
            print(f"{key}: {value}")

    # Stress test
    stress_results = risk_manager.stress_test_portfolio(portfolio_value, positions, prices, STRESS_SCENARIOS)
    print("\nStress Test Results:")
    for scenario, loss in stress_results.items():
        print(f"{scenario}: {loss:.2%} loss")