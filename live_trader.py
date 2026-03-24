"""
Live Trading Module
Handles broker connections and live order execution
"""

import sys
import os
import logging
from datetime import datetime, timedelta
import numpy as np
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to import alpaca_py with fallback
ALPACA_AVAILABLE = False
REST = None

try:
    # First try standard import
    from alpaca_py import REST
    ALPACA_AVAILABLE = True
    logger.info("✓ alpaca_py imported successfully")
except ImportError:
    try:
        # Add user packages to path for alpaca-py on Windows
        user_packages = r"c:\users\tahac\appdata\local\packages\pythonsoftwarefoundation.python.3.13_qbz5n2kfra8p0\localcache\local-packages\python313\site-packages"
        if os.path.exists(user_packages) and user_packages not in sys.path:
            sys.path.insert(0, user_packages)
        from alpaca_py import REST
        ALPACA_AVAILABLE = True
        logger.info("✓ alpaca_py imported from user packages")
    except ImportError as e:
        logger.warning(f"⚠️ alpaca_py not available: {e}")
        logger.warning("Install with: python -m pip install alpaca-py")
        REST = None
        ALPACA_AVAILABLE = False

class LiveTrader:
    def __init__(self, paper_trading=True):
        self.paper_trading = paper_trading
        self.alpaca_api = None
        self.crypto_exchange = None
        self.initialize_connections()

    def initialize_connections(self):
        """Initialize broker connections"""
        if not ALPACA_AVAILABLE or REST is None:
            logger.warning("⚠️  alpaca-py not installed - running in MOCK MODE")
            logger.warning("   Run: python setup.py")
            logger.info("   Or: python -m pip install alpaca-py")
            self.alpaca_api = None
            self.is_mock = True
            self.mock_account = {
                'equity': 100000.0,
                'cash': 100000.0,
                'buying_power': 400000.0,
                'daytrade_count': 0
            }
            logger.info(f"Paper trading mode: {self.paper_trading} (MOCK)")
            return

        try:
            # Initialize Alpaca connection with credentials from config
            alpaca_config = BROKERS['stocks']
            
            if alpaca_config['api_key'] == 'YOUR_ALPACA_API_KEY':
                logger.error("❌ API credentials not configured!")
                logger.error("   Update config.py with your Alpaca API key and secret")
                self.alpaca_api = None
                self.is_mock = True
                return
            
            self.alpaca_api = REST(
                api_key=alpaca_config['api_key'],
                secret_key=alpaca_config['api_secret'],
                base_url=alpaca_config['base_url']
            )
            self.is_mock = False
            logger.info("✅ CONNECTED to Alpaca API")
            logger.info(f"   Endpoint: {alpaca_config['base_url']}")
            logger.info(f"   Mode: {'Paper trading' if self.paper_trading else 'LIVE trading'}")
            
        except Exception as e:
            logger.error(f"❌ Failed to connect to Alpaca: {e}")
            logger.warning("   Falling back to MOCK mode")
            self.alpaca_api = None
            self.is_mock = True
            self.mock_account = {
                'equity': 100000.0,
                'cash': 100000.0,
                'buying_power': 400000.0,
                'daytrade_count': 0
            }

        logger.info(f"Paper trading mode: {self.paper_trading}")

    def get_account_info(self):
        """Get account information"""
        # Handle mock mode
        if not self.alpaca_api or self.is_mock:
            return self.mock_account

        try:
            account = self.alpaca_api.get_account()
            return {
                'equity': float(account.equity),
                'cash': float(account.cash),
                'buying_power': float(account.buying_power),
                'daytrade_count': account.daytrade_count
            }
        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            return self.mock_account if self.is_mock else None

    def get_positions(self):
        """Get current positions"""
        if not self.alpaca_api:
            return {}

        try:
            positions = self.alpaca_api.get_all_positions()
            position_dict = {}
            for pos in positions:
                position_dict[pos.symbol] = {
                    'quantity': float(pos.qty),
                    'avg_price': float(pos.avg_entry_price),
                    'current_price': float(pos.current_price),
                    'unrealized_pl': float(pos.unrealized_pl),
                    'market_value': float(pos.market_value)
                }
            return position_dict
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return {}

    def place_order(self, symbol, quantity, side, order_type='market', time_in_force='day'):
        """Place an order"""
        # Handle mock mode
        if not self.alpaca_api or self.is_mock:
            mock_order = {
                'id': f'MOCK_{symbol}_{int(datetime.now().timestamp())}',
                'symbol': symbol,
                'qty': quantity,
                'side': side,
                'status': 'filled' if self.is_mock else 'submitted'
            }
            logger.info(f"📋 [MOCK] Order placed: {side.upper()} {quantity} {symbol} @ {order_type}")
            logger.info(f"   Order ID: {mock_order['id']}")
            return mock_order

        try:
            # Determine if it's a stock or option
            if '/' in symbol:  # Option symbol format
                # Options trading - more complex
                logger.warning("Options trading not fully implemented")
                return None

            order = self.alpaca_api.submit_order(
                symbol=symbol,
                qty=abs(quantity),
                side=side,
                type=order_type,
                time_in_force=time_in_force
            )

            logger.info(f"✅ Order placed on Alpaca: {side.upper()} {quantity} {symbol}")
            logger.info(f"   Order ID: {order.id}")
            return order

        except Exception as e:
            logger.error(f"Error placing order: {e}")
            return None

    def execute_signal(self, symbol, signal, position_size=None):
        """Execute trading signal"""
        if signal == 0:
            return None

        # Get current position
        positions = self.get_positions()
        current_qty = positions.get(symbol, {}).get('quantity', 0)

        # Determine order side and quantity
        if signal == 1:  # Buy
            if current_qty <= 0:  # No position or short
                side = 'buy'
                qty = position_size if position_size else 1
            else:
                return None  # Already long
        elif signal == -1:  # Sell
            if current_qty > 0:  # Have long position
                side = 'sell'
                qty = current_qty  # Close position
            else:
                return None  # No position to sell

        return self.place_order(symbol, qty, side)

    def get_real_time_price(self, symbol):
        """Get real-time price for symbol"""
        if not self.alpaca_api:
            return None

        try:
            # For stocks
            if '/' not in symbol:
                quote = self.alpaca_api.get_latest_quote(symbol)
                return float(quote.askprice)  # Use ask for buying, bid for selling
            else:
                # For crypto or options - implement separately
                return None
        except Exception as e:
            logger.error(f"Error getting real-time price for {symbol}: {e}")
            return None

    def cancel_order(self, order_id):
        """Cancel an order"""
        if not self.alpaca_api:
            return False

        try:
            self.alpaca_api.cancel_order(order_id)
            logger.info(f"Order {order_id} cancelled")
            return True
        except Exception as e:
            logger.error(f"Error cancelling order {order_id}: {e}")
            return False

    def get_order_status(self, order_id):
        """Get order status"""
        if not self.alpaca_api:
            return None

        try:
            order = self.alpaca_api.get_order(order_id)
            return {
                'status': order.status,
                'filled_qty': float(order.filled_qty),
                'filled_avg_price': float(order.filled_avg_price) if order.filled_avg_price else None
            }
        except Exception as e:
            logger.error(f"Error getting order status: {e}")
            return None

    def run_paper_trading_simulation(self, signals_dict, price_data_dict):
        """Run paper trading simulation (similar to backtest but with live prices)"""
        logger.info("Running paper trading simulation...")

        results = []
        for symbol, signals in signals_dict.items():
            for date, signal in signals.items():
                if signal != 0:
                    # Get historical price at that date
                    if symbol in price_data_dict and date in price_data_dict[symbol].index:
                        price = price_data_dict[symbol].loc[date, 'Close']
                        order = self.execute_signal(symbol, signal)
                        if order:
                            results.append({
                                'date': date,
                                'symbol': symbol,
                                'signal': signal,
                                'price': price,
                                'order_id': order.id if hasattr(order, 'id') else None
                            })

        return results

# Example usage
if __name__ == "__main__":
    trader = LiveTrader(paper_trading=True)

    # Get account info
    account = trader.get_account_info()
    if account:
        print("Account Info:")
        for key, value in account.items():
            print(f"  {key}: {value}")

    # Get positions
    positions = trader.get_positions()
    if positions:
        print("\nPositions:")
        for symbol, pos in positions.items():
            print(f"  {symbol}: {pos}")

    # Note: Actual trading requires valid API keys
    print("\nNote: Replace API keys in config.py with real credentials for live trading")
    print("This is currently set up for paper trading with Alpaca")