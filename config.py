"""
Configuration settings for the Multi-Asset Quantitative Trading System
"""

import os

# Asset universe
EQUITIES = ['AAPL', 'MSFT', 'GOOGL', 'NVDA', 'TSLA', 'AMZN']
CRYPTO = []  # Temporarily disabled due to API issues
OPTIONS_UNDERLYINGS = ['AAPL', 'SPY']  # For options trading

# Data settings
START_DATE = '2018-01-01'
END_DATE = '2024-12-31'
DATA_FREQUENCY = '1d'  # Daily data

# Broker settings
BROKERS = {
    'stocks': {
        'provider': 'alpaca',
        'api_key': os.getenv('ALPACA_API_KEY', ''),
        'api_secret': os.getenv('ALPACA_API_SECRET', ''),
        'base_url': 'https://paper-api.alpaca.markets'  # Paper trading
    },
    'crypto': {
        'provider': 'coinbase',
        'api_key': os.getenv('COINBASE_API_KEY', ''),
        'api_secret': os.getenv('COINBASE_API_SECRET', '')
    }
}

# Strategy settings
INITIAL_CAPITAL = 100000  # USD
RISK_FREE_RATE = 0.02
MAX_POSITION_SIZE = 0.1  # Max 10% of portfolio per position
TRANSACTION_COSTS = {
    'equity': 0.0005,  # 0.05% per trade
    'crypto': 0.001,   # 0.1% per trade
    'options': 0.01    # 1% per contract
}

# Risk management
MAX_DRAWDOWN = 0.2  # 20% max drawdown
VAR_CONFIDENCE = 0.95
CVAR_CONFIDENCE = 0.95

# ML settings
RANDOM_STATE = 42
TEST_SIZE = 0.2
VALIDATION_SIZE = 0.1

# Backtesting settings
REBALANCE_FREQUENCY = 'daily'  # or 'weekly', 'monthly'
WALK_FORWARD_WINDOW = 252  # 1 year lookback for walk-forward testing