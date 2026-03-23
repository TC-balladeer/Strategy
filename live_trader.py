"""
Live Trading Module
Handles broker connections and live order execution
"""

# import alpaca_py as alpaca
# from alpaca_py import REST, TimeFrame
import ccxt
import logging
from datetime import datetime, timedelta
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LiveTrader:
    def __init__(self, paper_trading=True):
        self.paper_trading = paper_trading
        self.alpaca_api = None
        self.crypto_exchange = None
        self.initialize_connections()

    def initialize_connections(self):
        """Initialize broker connections"""
        logger.warning("Alpaca trading configured but alpaca-py library not installed. Install with: pip install alpaca-py")
        logger.info(f"Paper trading mode: {self.paper_trading}")
        logger.info(f"API Key configured: {'Yes' if BROKERS['stocks']['api_key'] != 'YOUR_ALPACA_API_KEY' else 'No'}")

        # Placeholder for when alpaca-py is installed
        self.alpaca_api = None
        self.crypto_exchange = None

    def get_account_info(self):
        """Get account information"""
        if not self.alpaca_api:
            return None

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
            return None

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
        if not self.alpaca_api:
            logger.error("Alpaca API not initialized")
            return None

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

            logger.info(f"Order placed: {side} {quantity} {symbol} at {order_type}")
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