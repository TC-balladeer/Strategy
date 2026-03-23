"""
Advanced Trading Strategies
Implements aggressive leverage trading, auto-sell, and autonomous decision making
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import talib
import logging
from datetime import datetime
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AggressiveTradingStrategy:
    """
    Aggressive strategy with dynamic leverage, auto-sell, and autonomous decision making
    """
    def __init__(self, base_leverage=1.0, max_leverage=100.0):
        self.models = {}
        self.scalers = {}
        self.random_state = RANDOM_STATE
        self.base_leverage = base_leverage
        self.max_leverage = max_leverage
        self.trade_history = []
        self.open_positions = {}  # symbol -> {entry_price, entry_time, target_profit, etc}

    def calculate_confidence_score(self, predicted_return, historical_std, model_certainty):
        """
        Calculate strategy confidence on a 0-1 scale
        Higher confidence = more aggressive leverage
        """
        # Normalize predicted return relative to volatility
        return_zscore = np.abs(predicted_return) / (historical_std + 1e-6)
        
        # Combine multiple factors
        confidence = min(1.0, (
            return_zscore / 3.0 * 0.4 +  # Return signal strength (40% weight)
            model_certainty * 0.4 +  # Model confidence (40% weight)
            np.clip(model_certainty, 0, 1) * 0.2  # Momentum factor (20% weight)
        ))
        
        return np.clip(confidence, 0, 1)

    def calculate_dynamic_leverage(self, confidence_score):
        """
        Calculate leverage based on confidence score
        Confidence 0.5 = 1x, Confidence 0.95 = 100x
        """
        # Exponential leverage scaling
        leverage = self.base_leverage + (self.max_leverage - self.base_leverage) * (confidence_score ** 2)
        return np.clip(leverage, self.base_leverage, self.max_leverage)

    def train_ml_model(self, symbol, data):
        """Train ML model for return prediction with confidence metrics"""
        features = self._create_advanced_features(data)

        # Prepare data
        feature_cols = [col for col in features.columns if col != 'target']
        X = features[feature_cols]
        y = features['target']

        if len(X) < 100:
            logger.warning(f"Not enough data for {symbol}: {len(X)} rows")
            return None

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=TEST_SIZE, random_state=self.random_state, shuffle=False
        )

        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        # Train ensemble with better hyperparameters
        rf_model = RandomForestRegressor(
            n_estimators=150,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=self.random_state,
            n_jobs=-1
        )
        
        gb_model = GradientBoostingRegressor(
            n_estimators=150,
            learning_rate=0.05,
            max_depth=5,
            min_samples_split=5,
            subsample=0.8,
            random_state=self.random_state
        )

        rf_model.fit(X_train_scaled, y_train)
        gb_model.fit(X_train_scaled, y_train)

        # Get predictions with confidence
        rf_pred = rf_model.predict(X_test_scaled)
        gb_pred = gb_model.predict(X_test_scaled)
        ensemble_pred = (rf_pred + gb_pred) / 2

        # Calculate prediction uncertainty
        rf_std = np.std(np.abs(rf_model.predict(X_train_scaled) - y_train))
        gb_std = np.std(np.abs(gb_model.predict(X_train_scaled) - y_train))
        ensemble_std = (rf_std + gb_std) / 2

        # Store models
        self.models[symbol] = {
            'rf': rf_model,
            'gb': gb_model,
            'std': ensemble_std,
            'train_predictions': ensemble_pred
        }
        self.scalers[symbol] = scaler

        logger.info(f"{symbol} trained - Uncertainty: {ensemble_std:.6f}")

        return rf_model, gb_model, scaler

    def _create_advanced_features(self, data):
        """Create comprehensive features for ML model"""
        features = pd.DataFrame(index=data.index)

        # Price-based features
        features['returns'] = data['Close'].pct_change()
        features['log_returns'] = np.log(data['Close'] / data['Close'].shift(1))

        # Moving averages (trend)
        features['SMA_20'] = talib.SMA(data['Close'], timeperiod=20)
        features['SMA_50'] = talib.SMA(data['Close'], timeperiod=50)
        features['SMA_200'] = talib.SMA(data['Close'], timeperiod=200)
        features['EMA_12'] = talib.EMA(data['Close'], timeperiod=12)
        features['EMA_26'] = talib.EMA(data['Close'], timeperiod=26)

        # Momentum indicators
        features['RSI_14'] = talib.RSI(data['Close'], timeperiod=14)
        features['RSI_7'] = talib.RSI(data['Close'], timeperiod=7)
        features['MACD'], features['MACD_signal'], features['MACD_hist'] = talib.MACD(data['Close'])

        # Volatility
        features['ATR_14'] = talib.ATR(data['High'], data['Low'], data['Close'], timeperiod=14)
        bb_upper, bb_middle, bb_lower = talib.BBANDS(data['Close'], timeperiod=20)
        features['BB_upper'] = bb_upper
        features['BB_lower'] = bb_lower
        features['BB_width'] = bb_upper - bb_lower

        # Volume indicators
        if 'Volume' in data.columns:
            features['OBV'] = talib.OBV(data['Close'], data['Volume'])
            features['AD'] = talib.AD(data['High'], data['Low'], data['Close'], data['Volume'])

        # Volatility calculation
        features['volatility'] = features['returns'].rolling(20).std()

        # Price patterns
        features['high_low_ratio'] = data['High'] / data['Low']
        features['close_open_ratio'] = data['Close'] / data['Open']

        # Lag features (important for prediction)
        for lag in [1, 2, 3, 5, 10]:
            features[f'returns_lag_{lag}'] = features['returns'].shift(lag)

        # Target: future returns (1-day ahead)
        features['target'] = features['returns'].shift(-1)

        # Drop NaN values
        features = features.dropna()

        return features

    def generate_signals(self, symbol, data, confidence_threshold=0.1):
        """
        Generate trading signals with leverage and confidence
        Returns: signal (1=buy, -1=sell, 0=hold)
        """
        if symbol not in self.models:
            logger.warning(f"No trained model for {symbol}")
            return pd.Series(0, index=data.index), pd.Series(1, index=data.index)

        features = self._create_advanced_features(data)
        feature_cols = [col for col in features.columns if col != 'target']
        X = features[feature_cols]

        if len(X) == 0:
            return pd.Series(0, index=data.index), pd.Series(1, index=data.index)

        # Scale features
        X_scaled = self.scalers[symbol].transform(X)

        # Get predictions
        rf_pred = self.models[symbol]['rf'].predict(X_scaled)
        gb_pred = self.models[symbol]['gb'].predict(X_scaled)
        pred_returns = (rf_pred + gb_pred) / 2

        # Calculate model confidence
        model_std = self.models[symbol]['std']
        historical_vol = np.std(np.diff(data['Close'].values) / data['Close'].values[:-1])

        # Initialize signal and leverage arrays
        signals = pd.Series(0.0, index=features.index)
        leverage = pd.Series(1.0, index=features.index)

        for i in range(len(features)):
            # Get technical indicators from the current bar
            rsi = features['RSI_14'].iloc[i] if 'RSI_14' in features.columns else 50
            macd = features['MACD'].iloc[i] if 'MACD' in features.columns else 0
            sma_20 = features['SMA_20'].iloc[i] if 'SMA_20' in features.columns else data['Close'].iloc[i]
            sma_50 = features['SMA_50'].iloc[i] if 'SMA_50' in features.columns else data['Close'].iloc[i]
            price = data['Close'].iloc[i]

            # Calculate confidence based on ML prediction and technicals
            predicted_ret = pred_returns[i]
            confidence = np.clip(np.abs(predicted_ret) / (historical_vol + 1e-6) * 0.3 + 0.3, 0, 1)

            # BUY Signal: Price above SMA20, RSI < 70, MACD positive, prediction positive
            if (price > sma_20 > sma_50 and rsi < 70 and macd > 0 and predicted_ret > -0.005):
                signals.iloc[i] = 1
                leverage.iloc[i] = self.calculate_dynamic_leverage(confidence)
            # SELL Signal: Price below SMA20, RSI > 30, MACD negative, prediction negative
            elif (price < sma_20 < sma_50 and rsi > 30 and macd < 0 and predicted_ret < 0.005):
                signals.iloc[i] = -1
                leverage.iloc[i] = self.calculate_dynamic_leverage(confidence)
            else:
                signals.iloc[i] = 0
                leverage.iloc[i] = 1.0

        return signals, leverage

    def execute_autonomous_trades(self, symbol, signals, leverage, price_data, portfolio_state):
        """
        Execute trades autonomously based on model signals
        Can buy different symbols based on profitability
        """
        trades = []

        for date in price_data.index:
            if date not in signals.index or date not in leverage.index:
                continue

            signal = signals[date]
            lev = leverage[date]
            price = price_data.loc[date] if date in price_data.index else None

            if price is None:
                continue

            # Check if position exists
            in_position = symbol in portfolio_state.get('positions', {})
            position_qty = portfolio_state['positions'].get(symbol, 0)

            # Auto-sell check
            if in_position and position_qty > 0:
                entry_price = self.open_positions.get(symbol, {}).get('entry_price', price)
                pnl_pct = (price - entry_price) / entry_price
                
                # Profit taking targets
                if pnl_pct >= 0.05:  # 5% profit - take partial
                    trade = self._create_auto_sell_trade(symbol, date, price, position_qty * 0.5, 'PROFIT_TAKE')
                    trades.append(trade)
                    
                elif pnl_pct >= 0.20:  # 20% profit - sell 75%
                    trade = self._create_auto_sell_trade(symbol, date, price, position_qty * 0.75, 'STRONG_PROFIT')
                    trades.append(trade)
                    
                elif pnl_pct >= 0.50:  # 50%+ profit - exit full position
                    trade = self._create_auto_sell_trade(symbol, date, price, position_qty, 'FULL_EXIT')
                    trades.append(trade)
                    
                elif pnl_pct <= -0.10:  # 10% loss - stop loss
                    trade = self._create_auto_sell_trade(symbol, date, price, position_qty, 'STOP_LOSS')
                    trades.append(trade)

            # Entry signal
            elif signal > 0.3:  # Strong confidence buy signal
                position_size = portfolio_state['cash'] * lev / price
                trade = self._create_entry_trade(symbol, date, price, position_size, signal, lev, 'BUY')
                trades.append(trade)
                
                # Track position
                self.open_positions[symbol] = {
                    'entry_price': price,
                    'entry_time': date,
                    'quantity': position_size,
                    'leverage': lev
                }

            # Exit signal
            elif signal < -0.3 and in_position:  # Strong confidence sell signal
                trade = self._create_auto_sell_trade(symbol, date, price, position_qty, 'SIGNAL_EXIT')
                trades.append(trade)

        return trades

    def _create_entry_trade(self, symbol, date, price, quantity, confidence, leverage, action):
        """Create entry trade record"""
        return {
            'date': date,
            'symbol': symbol,
            'action': action,
            'quantity': quantity,
            'price': price,
            'value': quantity * price,
            'confidence': confidence,
            'leverage': leverage,
            'type': 'ENTRY'
        }

    def _create_auto_sell_trade(self, symbol, date, price, quantity, reason):
        """Create auto-sell trade record"""
        return {
            'date': date,
            'symbol': symbol,
            'action': 'SELL',
            'quantity': quantity,
            'price': price,
            'value': quantity * price,
            'reason': reason,
            'type': 'EXIT'
        }

# Strategy variants
class ScalpingStrategy(AggressiveTradingStrategy):
    """Short-term scalping with very high leverage"""
    def __init__(self):
        super().__init__(base_leverage=1.0, max_leverage=100.0)

class SwingStrategy(AggressiveTradingStrategy):
    """Medium-term swing trading with moderate leverage"""
    def __init__(self):
        super().__init__(base_leverage=1.0, max_leverage=10.0)

class PositionalStrategy(AggressiveTradingStrategy):
    """Long-term positional trading with lower leverage"""
    def __init__(self):
        super().__init__(base_leverage=1.0, max_leverage=3.0)