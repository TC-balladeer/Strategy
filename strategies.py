"""
Strategies Module
Contains trading strategies, ML models, and signal generation
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, r2_score
import talib
# from py_vollib.black_scholes import black_scholes
# from py_vollib.black_scholes.greeks import analytical
import logging
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TradingStrategy:
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.random_state = RANDOM_STATE

    def create_features(self, data):
        """Create technical indicators and features for ML models"""
        features = pd.DataFrame(index=data.index)

        # Price-based features
        features['returns'] = data['Close'].pct_change()
        features['log_returns'] = np.log(data['Close'] / data['Close'].shift(1))

        # Moving averages
        features['SMA_20'] = talib.SMA(data['Close'], timeperiod=20)
        features['SMA_50'] = talib.SMA(data['Close'], timeperiod=50)
        features['EMA_20'] = talib.EMA(data['Close'], timeperiod=20)

        # Momentum indicators
        features['RSI'] = talib.RSI(data['Close'], timeperiod=14)
        features['MACD'], features['MACD_signal'], features['MACD_hist'] = talib.MACD(data['Close'])

        # Volatility
        features['ATR'] = talib.ATR(data['High'], data['Low'], data['Close'], timeperiod=14)
        features['BB_upper'], features['BB_middle'], features['BB_lower'] = talib.BBANDS(data['Close'])

        # Volume indicators
        if 'Volume' in data.columns:
            features['OBV'] = talib.OBV(data['Close'], data['Volume'])
            features['AD'] = talib.AD(data['High'], data['Low'], data['Close'], data['Volume'])

        # Lag features
        for lag in [1, 2, 3, 5, 10]:
            features[f'returns_lag_{lag}'] = features['returns'].shift(lag)
            features[f'log_returns_lag_{lag}'] = features['log_returns'].shift(lag)

        # Target: future returns (1-day ahead)
        features['target'] = features['returns'].shift(-1)

        # Drop NaN values
        features = features.dropna()

        return features

    def train_ml_model(self, symbol, data):
        """Train ML model for return prediction"""
        features = self.create_features(data)

        # Prepare data
        feature_cols = [col for col in features.columns if col != 'target']
        X = features[feature_cols]
        y = features['target']

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=TEST_SIZE, random_state=self.random_state, shuffle=False
        )

        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        # Train ensemble model
        rf_model = RandomForestRegressor(n_estimators=100, random_state=self.random_state)
        gb_model = GradientBoostingRegressor(n_estimators=100, random_state=self.random_state)

        rf_model.fit(X_train_scaled, y_train)
        gb_model.fit(X_train_scaled, y_train)

        # Ensemble predictions
        rf_pred = rf_model.predict(X_test_scaled)
        gb_pred = gb_model.predict(X_test_scaled)
        ensemble_pred = (rf_pred + gb_pred) / 2

        # Evaluate
        mse = mean_squared_error(y_test, ensemble_pred)
        r2 = r2_score(y_test, ensemble_pred)

        logger.info(f"{symbol} Model - MSE: {mse:.6f}, R2: {r2:.4f}")

        # Store models and scaler
        self.models[symbol] = {'rf': rf_model, 'gb': gb_model}
        self.scalers[symbol] = scaler

        return rf_model, gb_model, scaler

    def generate_signals(self, symbol, data):
        """Generate trading signals using trained models"""
        if symbol not in self.models:
            logger.warning(f"No trained model for {symbol}")
            return pd.Series(0, index=data.index)

        features = self.create_features(data)
        feature_cols = [col for col in features.columns if col != 'target']
        X = features[feature_cols]

        # Scale features
        X_scaled = self.scalers[symbol].transform(X)

        # Get predictions
        rf_pred = self.models[symbol]['rf'].predict(X_scaled)
        gb_pred = self.models[symbol]['gb'].predict(X_scaled)
        pred_returns = (rf_pred + gb_pred) / 2

        # Generate signals based on predicted returns
        signals = pd.Series(0, index=features.index)
        signals[pred_returns > 0.001] = 1  # Buy signal
        signals[pred_returns < -0.001] = -1  # Sell signal

        return signals

    def calculate_options_greeks(self, S, K, T, r, sigma, option_type='c'):
        """Calculate Black-Scholes Greeks for options"""
        # Placeholder - py_vollib has compatibility issues with Python 3.13
        # TODO: Implement options Greeks calculation or use alternative library
        logger.warning("Options Greeks calculation not implemented due to library compatibility")
        return {
            'price': None,
            'delta': None,
            'gamma': None,
            'theta': None,
            'vega': None,
            'rho': None
        }

class MomentumStrategy(TradingStrategy):
    """Simple momentum-based strategy"""
    def generate_signals(self, symbol, data):
        # Calculate momentum (12-month - 1-month returns)
        momentum = data['Close'].pct_change(252) - data['Close'].pct_change(21)
        signals = pd.Series(0, index=data.index)
        signals[momentum > 0.1] = 1
        signals[momentum < -0.1] = -1
        return signals

class MeanReversionStrategy(TradingStrategy):
    """Mean reversion strategy using RSI"""
    def generate_signals(self, symbol, data):
        rsi = talib.RSI(data['Close'], timeperiod=14)
        signals = pd.Series(0, index=data.index)
        signals[rsi < 30] = 1  # Oversold - buy
        signals[rsi > 70] = -1  # Overbought - sell
        return signals

# Example usage
if __name__ == "__main__":
    from data_pipeline import DataPipeline

    # Load data
    pipeline = DataPipeline()
    data = pipeline.download_equity_data(['AAPL'], start_date='2020-01-01', end_date='2023-12-31')

    if 'AAPL' in data:
        # Train ML model
        strategy = TradingStrategy()
        strategy.train_ml_model('AAPL', data['AAPL'])

        # Generate signals
        signals = strategy.generate_signals('AAPL', data['AAPL'])
        print(f"Generated {len(signals)} signals for AAPL")
        print(signals.value_counts())

        # Test Greeks calculation
        greeks = strategy.calculate_options_greeks(S=150, K=155, T=0.25, r=0.02, sigma=0.2)
        if greeks:
            print("Sample option Greeks:", greeks)