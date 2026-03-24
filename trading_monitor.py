"""
Continuous Trading Monitor
Autonomous heartbeat-like trading engine that runs continuously
"""

import threading
import time
import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
from queue import Queue
import json

from data_pipeline import DataPipeline
from advanced_strategies import AggressiveTradingStrategy
from live_trader import LiveTrader
from risk_manager import RiskManager
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TradingMonitor:
    """Continuous trading monitor with heartbeat execution"""
    
    def __init__(self, symbols=None, interval_seconds=60, paper_trading=True):
        """
        Initialize trading monitor
        
        Args:
            symbols: List of symbols to trade (default: EQUITIES from config)
            interval_seconds: Heartbeat interval in seconds (default: 60)
            paper_trading: Use paper trading (default: True)
        """
        self.symbols = symbols or EQUITIES
        self.interval_seconds = interval_seconds
        self.paper_trading = paper_trading
        
        # Initialize components
        self.pipeline = DataPipeline()
        self.strategy = AggressiveTradingStrategy()
        self.trader = LiveTrader(paper_trading=paper_trading)
        self.risk_manager = RiskManager()
        
        # Trading state
        self.is_running = False
        self.thread = None
        self.trades_log = []
        self.heartbeats = 0
        self.last_heartbeat = None
        
        # Event queue for dashboard communication
        self.event_queue = Queue()
        
        # Market data cache
        self.market_data = {}
        self.signals = {}
        
        logger.info(f"TradingMonitor initialized for {len(self.symbols)} symbols")
        logger.info(f"Heartbeat interval: {self.interval_seconds}s, Paper trading: {self.paper_trading}")

    def start(self):
        """Start the continuous trading monitor"""
        if self.is_running:
            logger.warning("Trading monitor already running")
            return
        
        self.is_running = True
        self.thread = threading.Thread(target=self._trading_loop, daemon=True)
        self.thread.start()
        logger.info("🚀 Trading monitor started")

    def stop(self):
        """Stop the continuous trading monitor"""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("⏹️ Trading monitor stopped")

    def _trading_loop(self):
        """Main continuous trading loop (heartbeat)"""
        while self.is_running:
            try:
                self._heartbeat()
                time.sleep(self.interval_seconds)
            except Exception as e:
                logger.error(f"Error in trading loop: {e}")
                self.event_queue.put({
                    'type': 'error',
                    'message': str(e),
                    'timestamp': datetime.now()
                })

    def _heartbeat(self):
        """Execute one trading heartbeat"""
        self.heartbeats += 1
        self.last_heartbeat = datetime.now()
        
        logger.info(f"💓 Heartbeat #{self.heartbeats} at {self.last_heartbeat.strftime('%H:%M:%S')}")
        
        # Step 1: Update market data
        self._update_market_data()
        
        # Step 2: Generate signals
        self._generate_signals()
        
        # Step 3: Execute trades
        self._execute_trades()
        
        # Step 4: Check risk limits
        self._check_risk_limits()
        
        # Step 5: Log metrics
        self._log_metrics()

    def _update_market_data(self):
        """Fetch latest market data"""
        try:
            # Get recent data for each symbol (last 30 days)
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            
            data = self.pipeline.download_equity_data(
                self.symbols,
                start_date=start_date,
                end_date=end_date
            )
            
            self.market_data = data
            logger.info(f"✓ Updated market data for {len(data)} symbols")
            
            self.event_queue.put({
                'type': 'market_update',
                'symbols': list(data.keys()),
                'timestamp': datetime.now()
            })
        except Exception as e:
            logger.error(f"Error updating market data: {e}")

    def _generate_signals(self):
        """Generate trading signals for all symbols"""
        try:
            self.signals = {}
            confidence_scores = {}
            
            for symbol, data in self.market_data.items():
                if len(data) < 20:  # Need minimum data
                    continue
                
                try:
                    # Train model
                    self.strategy.train_ml_model(symbol, data)
                    
                    # Generate signals
                    sig, lev = self.strategy.generate_signals(symbol, data)
                    
                    # Store latest signal
                    if len(sig) > 0:
                        latest_signal = sig.iloc[-1]
                        self.signals[symbol] = latest_signal
                        confidence_scores[symbol] = np.abs(lev.iloc[-1])
                        
                        signal_name = {1: 'BUY', -1: 'SELL', 0: 'HOLD'}.get(latest_signal, 'UNKNOWN')
                        logger.info(f"  {symbol}: {signal_name} (confidence: {confidence_scores[symbol]:.2f}x)")
                except Exception as e:
                    logger.warning(f"Error generating signal for {symbol}: {e}")
            
            buy_count = sum(1 for s in self.signals.values() if s == 1)
            sell_count = sum(1 for s in self.signals.values() if s == -1)
            hold_count = sum(1 for s in self.signals.values() if s == 0)
            
            logger.info(f"📊 Signal summary: {buy_count} BUY, {sell_count} SELL, {hold_count} HOLD")
            
            self.event_queue.put({
                'type': 'signal_update',
                'signals': dict(self.signals),
                'buy_count': buy_count,
                'sell_count': sell_count,
                'timestamp': datetime.now()
            })
        except Exception as e:
            logger.error(f"Error generating signals: {e}")

    def _execute_trades(self):
        """Execute trades based on signals"""
        try:
            trades_executed = []
            
            for symbol, signal in self.signals.items():
                if signal == 0:  # HOLD
                    continue
                
                if symbol not in self.market_data:
                    continue
                
                try:
                    latest_price = self.market_data[symbol]['Close'].iloc[-1]
                    
                    # Calculate position size (dynamic based on confidence)
                    position_value = INITIAL_CAPITAL * MAX_POSITION_SIZE
                    quantity = int(position_value / latest_price)
                    
                    if quantity <= 0:
                        continue
                    
                    # Determine action
                    action = 'BUY' if signal == 1 else 'SELL'
                    side = 'buy' if signal == 1 else 'sell'
                    
                    # Execute trade
                    order = self.trader.place_order(
                        symbol=symbol,
                        quantity=quantity,
                        side=side,
                        order_type='market',
                        time_in_force='day'
                    )
                    
                    if order:
                        trade_info = {
                            'timestamp': datetime.now(),
                            'symbol': symbol,
                            'action': action,
                            'quantity': quantity,
                            'price': latest_price,
                            'value': quantity * latest_price,
                            'order_id': getattr(order, 'id', 'N/A')
                        }
                        trades_executed.append(trade_info)
                        self.trades_log.append(trade_info)
                        
                        logger.info(f"  ✓ {action} {quantity} {symbol} @ ${latest_price:.2f}")
                except Exception as e:
                    logger.warning(f"Error executing trade for {symbol}: {e}")
            
            if trades_executed:
                logger.info(f"💰 Executed {len(trades_executed)} trades")
                self.event_queue.put({
                    'type': 'trade_executed',
                    'trades': trades_executed,
                    'count': len(trades_executed),
                    'timestamp': datetime.now()
                })
        except Exception as e:
            logger.error(f"Error executing trades: {e}")

    def _check_risk_limits(self):
        """Check and enforce risk management limits"""
        try:
            account = self.trader.get_account_info()
            if not account:
                return
            
            equity = account.get('equity', 0)
            buying_power = account.get('buying_power', 0)
            
            # Check drawdown
            initial_capital = INITIAL_CAPITAL
            drawdown = (initial_capital - equity) / initial_capital if initial_capital > 0 else 0
            
            if drawdown > MAX_DRAWDOWN:
                logger.warning(f"⚠️ DRAWDOWN ALERT: {drawdown:.2%} exceeds limit {MAX_DRAWDOWN:.2%}")
                self.event_queue.put({
                    'type': 'risk_alert',
                    'risk_type': 'drawdown',
                    'value': drawdown,
                    'limit': MAX_DRAWDOWN,
                    'timestamp': datetime.now()
                })
            
            # Check buying power
            if buying_power <= 0:
                logger.error("🔴 CRITICAL: No buying power available!")
                self.event_queue.put({
                    'type': 'risk_alert',
                    'risk_type': 'buying_power',
                    'value': 0,
                    'timestamp': datetime.now()
                })
        except Exception as e:
            logger.error(f"Error checking risk limits: {e}")

    def _log_metrics(self):
        """Log performance metrics"""
        try:
            account = self.trader.get_account_info()
            if account:
                equity = account.get('equity', 0)
                cash = account.get('cash', 0)
                return_pct = ((equity - INITIAL_CAPITAL) / INITIAL_CAPITAL) * 100
                
                logger.info(f"📈 Portfolio: ${equity:.2f} (Return: {return_pct:+.2f}%) | Cash: ${cash:.2f}")
        except Exception as e:
            logger.debug(f"Error logging metrics: {e}")

    def get_status(self):
        """Get current monitor status"""
        return {
            'is_running': self.is_running,
            'heartbeats': self.heartbeats,
            'last_heartbeat': self.last_heartbeat,
            'symbols': self.symbols,
            'interval_seconds': self.interval_seconds,
            'total_trades': len(self.trades_log),
            'latest_signals': dict(self.signals),
            'paper_trading': self.paper_trading
        }

    def get_trade_log(self):
        """Get all executed trades"""
        return pd.DataFrame(self.trades_log) if self.trades_log else pd.DataFrame()

    def get_events(self, max_events=10):
        """Get recent events from queue (non-blocking)"""
        events = []
        while not self.event_queue.empty() and len(events) < max_events:
            try:
                events.append(self.event_queue.get_nowait())
            except:
                break
        return events


# Global monitor instance
_monitor = None


def get_monitor():
    """Get or create global trading monitor"""
    global _monitor
    if _monitor is None:
        _monitor = TradingMonitor(interval_seconds=60)
    return _monitor


if __name__ == "__main__":
    # Example usage
    monitor = TradingMonitor(symbols=['AAPL', 'MSFT', 'GOOGL'], interval_seconds=30)
    monitor.start()
    
    try:
        # Run for 5 minutes
        for i in range(10):
            time.sleep(30)
            status = monitor.get_status()
            print(f"\nStatus after {status['heartbeats']} heartbeats:")
            print(f"  Trades: {status['total_trades']}")
            print(f"  Last: {status['last_heartbeat']}")
    finally:
        monitor.stop()
