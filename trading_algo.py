"""
TRADING ALGO - Unified Quantitative Trading System
Simple consolidated trading algorithm combining all project components
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AggressiveTradingAlgo:
    """
    Unified Aggressive Trading Algorithm
    - Dynamic leverage (1x-100x based on confidence)
    - Auto-sell profit-taking (5%, 20%, 50% targets)
    - Stop-loss at -10%
    - ML-powered signal generation
    - Real-time risk management
    """
    
    def __init__(self, initial_capital=100000, max_leverage=100):
        """Initialize trading algorithm"""
        self.initial_capital = initial_capital
        self.max_leverage = max_leverage
        self.portfolio_value = initial_capital
        self.cash = initial_capital
        self.positions = {}
        self.trades = []
        self.trade_id = 0
        
        # Risk parameters
        self.max_position_size = 0.1  # 10% max per position
        self.stop_loss = -0.10  # -10% stop loss
        self.profit_targets = [0.05, 0.20, 0.50]  # 5%, 20%, 50%
        
        logger.info(f"🚀 Trading Algo Initialized - Capital: ${initial_capital:,.0f}, Max Leverage: {max_leverage}x")
    
    def calculate_confidence_score(self, price_data, indicators):
        """
        Calculate ML confidence score (0-1)
        Formula: 40% signal strength + 40% model certainty + 20% momentum
        """
        if price_data is None or len(price_data) < 20:
            return 0.5  # Default neutral
        
        try:
            # Signal strength (RSI-based)
            rsi = indicators.get('RSI', 50)
            signal_strength = abs(rsi - 50) / 50  # 0-1 range
            
            # Model certainty (mock ML prediction)
            model_certainty = indicators.get('ML_Score', 0.5)
            
            # Momentum (price trend)
            returns = np.diff(price_data[-20:]) / price_data[-21:-1]
            momentum_strength = abs(np.mean(returns))
            
            # Combined confidence
            confidence = (0.4 * signal_strength + 
                         0.4 * model_certainty + 
                         0.2 * momentum_strength)
            
            return np.clip(confidence, 0, 1)
        except:
            return 0.5
    
    def calculate_dynamic_leverage(self, confidence):
        """
        Dynamic leverage scaling based on confidence
        0.30 confidence → 1x
        0.50 confidence → 5x
        0.70 confidence → 20x
        0.95 confidence → 100x
        """
        if confidence < 0.30:
            return 1.0
        
        # Exponential scaling
        leverage = 1 + (self.max_leverage - 1) * ((confidence ** 2))
        return np.clip(leverage, 1, self.max_leverage)
    
    def calculate_position_size(self, symbol, confidence, current_price, available_capital):
        """
        Calculate position size with leverage
        Uses risk allocation: size = (available_capital * confidence) / current_price * leverage
        """
        leverage = self.calculate_dynamic_leverage(confidence)
        
        # Base risk allocation - higher confidence = larger position
        risk_allocation = min(confidence, self.max_position_size)
        
        # Position size with leverage
        position_value = available_capital * risk_allocation * leverage
        shares = position_value / current_price
        
        return int(shares), leverage
    
    def generate_trading_signal(self, symbol, price_data, indicators):
        """
        Generate trading signal: -1 (SELL), 0 (HOLD), 1 (BUY)
        Based on technical indicators
        """
        if price_data is None or len(price_data) < 2:
            return 0, 0.5
        
        try:
            # Get indicators
            rsi = indicators.get('RSI', 50)
            macd = indicators.get('MACD', 0)
            sma_20 = indicators.get('SMA_20', price_data[-1])
            sma_50 = indicators.get('SMA_50', price_data[-1])
            current_price = price_data[-1]
            
            # Signal logic
            signal = 0
            confidence = 0.5
            
            # BUY signals
            if current_price > sma_20 > sma_50 and rsi < 70 and macd > 0:
                signal = 1
                confidence = min(0.95, (rsi / 70) * 0.5 + 0.5)  # Higher RSI = higher confidence
            
            # SELL signals
            elif current_price < sma_20 < sma_50 and rsi > 30 and macd < 0:
                signal = -1
                confidence = min(0.95, ((100 - rsi) / 70) * 0.5 + 0.5)
            
            # HOLD
            else:
                signal = 0
                confidence = 0.5
            
            return signal, confidence
        
        except Exception as e:
            logger.warning(f"Signal generation error for {symbol}: {e}")
            return 0, 0.5
    
    def enter_position(self, symbol, signal, confidence, price, timestamp):
        """Enter a trading position"""
        if signal == 0 or confidence < 0.30:
            return None
        
        available_capital = self.cash * 0.9  # Keep 10% buffer
        shares, leverage = self.calculate_position_size(symbol, confidence, price, available_capital)
        
        if shares <= 0 or price * shares > self.cash:
            return None
        
        # Record position
        position = {
            'symbol': symbol,
            'entry_price': price,
            'shares': shares,
            'leverage': leverage,
            'confidence': confidence,
            'entry_time': timestamp,
            'entry_value': price * shares,
            'status': 'OPEN'
        }
        
        self.positions[symbol] = position
        self.cash -= position['entry_value']
        
        self.trade_id += 1
        trade_log = {
            'trade_id': self.trade_id,
            'timestamp': timestamp,
            'action': 'BUY',
            'symbol': symbol,
            'shares': shares,
            'price': price,
            'leverage': leverage,
            'confidence': confidence,
            'portfolio_value': self.portfolio_value
        }
        self.trades.append(trade_log)
        
        logger.info(f"📈 BUY {symbol} | {shares} shares @ ${price:.2f} | {leverage:.1f}x leverage | {confidence:.2%} confidence")
        return trade_log
    
    def manage_position(self, symbol, current_price, timestamp):
        """Auto-manage open position (auto-sell, stop-loss)"""
        if symbol not in self.positions:
            return None
        
        position = self.positions[symbol]
        entry_price = position['entry_price']
        shares = position['shares']
        
        # Calculate P&L
        pnl = current_price - entry_price
        pnl_pct = pnl / entry_price
        
        # Check profit targets
        for target in self.profit_targets:
            if pnl_pct >= target:
                exit_shares = int(shares * (1 - (self.profit_targets.index(target) + 1) / 3))
                if exit_shares > 0:
                    self._exit_partial(symbol, exit_shares, current_price, timestamp, f"PROFIT_{int(target*100)}%")
                    return
        
        # Check stop loss
        if pnl_pct <= self.stop_loss:
            self._exit_position(symbol, shares, current_price, timestamp, "STOP_LOSS")
            return
    
    def _exit_partial(self, symbol, exit_shares, price, timestamp, reason):
        """Partially exit position"""
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        position['shares'] -= exit_shares
        
        exit_value = exit_shares * price
        self.cash += exit_value
        
        self.trade_id += 1
        trade_log = {
            'trade_id': self.trade_id,
            'timestamp': timestamp,
            'action': 'SELL',
            'symbol': symbol,
            'shares': exit_shares,
            'price': price,
            'reason': reason,
            'portfolio_value': self.portfolio_value
        }
        self.trades.append(trade_log)
        
        logger.info(f"📉 SELL {symbol} | {exit_shares} shares @ ${price:.2f} | Reason: {reason}")
        
        if position['shares'] == 0:
            del self.positions[symbol]
    
    def _exit_position(self, symbol, shares, price, timestamp, reason):
        """Fully exit position"""
        self._exit_partial(symbol, shares, price, timestamp, reason)
    
    def update_portfolio_value(self):
        """Update total portfolio value"""
        stock_value = sum(pos['shares'] * pos.get('current_price', pos['entry_price']) 
                         for pos in self.positions.values())
        self.portfolio_value = self.cash + stock_value
        return self.portfolio_value
    
    def get_metrics(self):
        """Calculate performance metrics"""
        total_trades = len(self.trades)
        buy_trades = sum(1 for t in self.trades if t['action'] == 'BUY')
        sell_trades = sum(1 for t in self.trades if t['action'] == 'SELL')
        
        # P&L calculation
        total_pnl = self.portfolio_value - self.initial_capital
        pnl_pct = (total_pnl / self.initial_capital) * 100
        
        # Win rate
        winning_trades = sum(1 for t in self.trades 
                            if t['action'] == 'SELL' and 
                            t.get('portfolio_value', 0) > self.initial_capital)
        win_rate = (winning_trades / sell_trades * 100) if sell_trades > 0 else 0
        
        return {
            'portfolio_value': self.portfolio_value,
            'total_pnl': total_pnl,
            'pnl_percentage': pnl_pct,
            'cash': self.cash,
            'positions': len(self.positions),
            'total_trades': total_trades,
            'buy_trades': buy_trades,
            'sell_trades': sell_trades,
            'win_rate': win_rate,
            'open_positions': list(self.positions.keys())
        }
    
    def run_backtest(self, price_history, indicators_history, start_date=None, end_date=None):
        """
        Simple backtest on historical data
        price_history: dict of {symbol: [prices]}
        indicators_history: dict of {symbol: [{indicator_name: value, ...}, ...]}
        """
        logger.info("🧪 BACKTEST STARTED")
        
        if not price_history or not indicators_history:
            logger.error("No price or indicator data provided")
            return self.get_metrics()
        
        symbols = list(price_history.keys())
        max_len = max(len(prices) for prices in price_history.values())
        
        for i in range(1, min(max_len, 100)):  # Limit to 100 bars for demo
            timestamp = datetime.now() - timedelta(days=max_len - i)
            
            for symbol in symbols:
                if i >= len(price_history[symbol]):
                    continue
                
                current_price = price_history[symbol][i]
                price_data = price_history[symbol][:i+1]
                indicators = indicators_history[symbol][i] if i < len(indicators_history[symbol]) else {}
                
                # Generate signal
                signal, confidence = self.generate_trading_signal(symbol, price_data, indicators)
                
                # Enter position
                if symbol not in self.positions and signal == 1:
                    self.enter_position(symbol, signal, confidence, current_price, timestamp)
                
                # Manage existing positions
                if symbol in self.positions:
                    self.positions[symbol]['current_price'] = current_price
                    self.manage_position(symbol, current_price, timestamp)
            
            self.update_portfolio_value()
        
        metrics = self.get_metrics()
        logger.info(f"✅ BACKTEST COMPLETE | Portfolio: ${metrics['portfolio_value']:,.0f} | P&L: {metrics['pnl_percentage']:.2f}%")
        
        return metrics
    
    def summary(self):
        """Print summary of trading algorithm"""
        metrics = self.get_metrics()
        
        print("\n" + "="*60)
        print("🤖 TRADING ALGO SUMMARY")
        print("="*60)
        print(f"Initial Capital:      ${self.initial_capital:,.0f}")
        print(f"Current Portfolio:    ${metrics['portfolio_value']:,.0f}")
        print(f"Total P&L:            ${metrics['total_pnl']:,.0f} ({metrics['pnl_percentage']:.2f}%)")
        print(f"Available Cash:       ${metrics['cash']:,.0f}")
        print(f"Open Positions:       {metrics['positions']}")
        print(f"Total Trades:         {metrics['total_trades']}")
        print(f"  Buy Trades:         {metrics['buy_trades']}")
        print(f"  Sell Trades:        {metrics['sell_trades']}")
        print(f"Win Rate:             {metrics['win_rate']:.2f}%")
        print(f"Open Assets:          {', '.join(metrics['open_positions']) if metrics['open_positions'] else 'None'}")
        print("="*60 + "\n")
        
        return metrics


# Simple demo usage
if __name__ == "__main__":
    # Create algorithm instance
    algo = AggressiveTradingAlgo(initial_capital=100000, max_leverage=100)
    
    # Demo data
    symbols = ['AAPL', 'MSFT', 'GOOGL']
    
    # Mock price history
    price_history = {}
    indicators_history = {}
    
    for symbol in symbols:
        # Generate random price data (trending up)
        prices = [150]
        for _ in range(100):
            prices.append(prices[-1] * (1 + np.random.normal(0.001, 0.02)))
        price_history[symbol] = prices
        
        # Mock indicators
        indicators = []
        for price in prices:
            indicators.append({
                'RSI': np.random.uniform(30, 70),
                'MACD': np.random.normal(0, 0.1),
                'SMA_20': price * 0.98,
                'SMA_50': price * 0.95,
                'ML_Score': np.random.uniform(0.3, 0.95)
            })
        indicators_history[symbol] = indicators
    
    # Run backtest
    metrics = algo.run_backtest(price_history, indicators_history)
    
    # Print summary
    algo.summary()
    
    # Print recent trades
    print("📋 RECENT TRADES:")
    for trade in algo.trades[-5:]:
        print(f"  {trade['action']} {trade['symbol']:6} @ ${trade['price']:.2f} ({trade.get('shares', 'N/A')} shares)")
