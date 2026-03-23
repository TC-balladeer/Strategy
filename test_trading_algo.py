"""
Test the unified trading algorithm with live trading scenarios
"""

import sys
sys.path.insert(0, '/Users/tahac/Downloads/files')

from trading_algo import AggressiveTradingAlgo
import numpy as np
from datetime import datetime, timedelta

def test_trading_scenario():
    """Test the trading algorithm with a realistic scenario"""
    
    print("\n" + "="*70)
    print("🚀 TRADING ALGO LIVE TEST - AGGRESSIVE LEVERAGE SYSTEM")
    print("="*70 + "\n")
    
    # Initialize algorithm
    algo = AggressiveTradingAlgo(initial_capital=100000, max_leverage=100)
    
    # Create realistic price data with trend
    symbols = ['AAPL', 'MSFT', 'NVDA']
    price_history = {}
    indicators_history = {}
    
    for symbol in symbols:
        np.random.seed(hash(symbol) % 2**32)  # Consistent seed per symbol
        
        # Generate trending price data
        prices = [150]
        for _ in range(50):
            # Uptrend with volatility
            trend = 1.002  # Slight uptrend
            volatility = np.random.normal(1, 0.015)
            prices.append(prices[-1] * trend * volatility)
        
        price_history[symbol] = prices
        
        # Generate mock indicators (trending up)
        indicators = []
        for i, price in enumerate(prices):
            rsi = 40 + (i / len(prices)) * 30  # RSI trending from 40 to 70
            indicators.append({
                'RSI': min(rsi, 75),
                'MACD': 0.1 * (i / len(prices)),
                'SMA_20': np.mean(prices[max(0, i-20):i+1]),
                'SMA_50': np.mean(prices[max(0, i-50):i+1]),
                'ML_Score': 0.4 + 0.5 * (i / len(prices))  # Increasing confidence
            })
        
        indicators_history[symbol] = indicators
    
    # Run backtest
    print("📊 Running aggressive trading backtest...")
    print(f"   Initial Capital: ${algo.initial_capital:,.0f}")
    print(f"   Max Leverage: {algo.max_leverage}x")
    print(f"   Assets: {', '.join(symbols)}")
    print(f"   Data Points: 50 bars per symbol\n")
    
    # Simulate trading with increasing prices = BUY signals
    for i in range(1, 50):
        timestamp = datetime.now() - timedelta(days=50-i)
        
        for symbol in symbols:
            current_price = price_history[symbol][i]
            previous_price = price_history[symbol][i-1]
            
            # Simple buy signal: price going up
            price_change = (current_price - previous_price) / previous_price
            
            # Enter position when price is rising and we don't have a position
            if symbol not in algo.positions and price_change > 0.001:
                confidence = min(0.95, 0.5 + price_change * 100)  # Higher confidence for bigger moves
                algo.enter_position(symbol, 1, confidence, current_price, timestamp)
            
            # Manage open positions
            if symbol in algo.positions:
                algo.positions[symbol]['current_price'] = current_price
                algo.manage_position(symbol, current_price, timestamp)
        
        algo.update_portfolio_value()
    
    # Print summary
    metrics = algo.get_metrics()
    
    print("\n" + "="*70)
    print("📈 TRADING RESULTS")
    print("="*70)
    print(f"Initial Capital:    ${algo.initial_capital:,.0f}")
    print(f"Final Portfolio:    ${metrics['portfolio_value']:,.0f}")
    print(f"Total P&L:          ${metrics['total_pnl']:,.0f}")
    print(f"Return:             {metrics['pnl_percentage']:+.2f}%")
    print(f"Cash Available:     ${metrics['cash']:,.0f}")
    print(f"Open Positions:     {metrics['positions']}")
    print(f"Total Trades:       {metrics['total_trades']}")
    print(f"  - Buy Trades:     {metrics['buy_trades']}")
    print(f"  - Sell Trades:    {metrics['sell_trades']}")
    print(f"Win Rate:           {metrics['win_rate']:.2f}%")
    
    if metrics['open_positions']:
        print(f"Open Assets:        {', '.join(metrics['open_positions'])}")
    
    print("="*70)
    
    # Print trade log
    if algo.trades:
        print("\n📋 TRADE LOG (Sample):\n")
        for trade in algo.trades[:15]:
            leverage_str = f" | {trade.get('leverage', 1):.1f}x" if 'leverage' in trade else ""
            print(f"  {trade['action']:4} {trade['symbol']:6} @ ${trade['price']:7.2f} "
                  f"({trade.get('shares', 0):3} shares){leverage_str}")
    
    print("\n✅ Test Complete!\n")
    return metrics


if __name__ == "__main__":
    metrics = test_trading_scenario()
