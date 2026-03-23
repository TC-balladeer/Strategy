"""
Data Pipeline Module
Handles data ingestion and preprocessing for equities, crypto, and options
"""

import pandas as pd
import numpy as np
import yfinance as yf
import ccxt
from datetime import datetime, timedelta
import logging
from config import *

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataPipeline:
    def __init__(self):
        self.crypto_exchange = ccxt.binance()  # Using Binance for crypto data
        self.cache = {}  # Simple in-memory cache

    def download_equity_data(self, symbols, start_date=None, end_date=None, frequency='1d'):
        """Download historical equity data using yfinance"""
        if start_date is None:
            start_date = START_DATE
        if end_date is None:
            end_date = END_DATE

        data = {}
        for symbol in symbols:
            try:
                logger.info(f"Downloading {symbol} data...")
                ticker = yf.Ticker(symbol)
                df = ticker.history(start=start_date, end=end_date, interval=frequency)
                if not df.empty:
                    df = self._preprocess_equity_data(df)
                    data[symbol] = df
                    logger.info(f"Downloaded {len(df)} rows for {symbol}")
                else:
                    logger.warning(f"No data found for {symbol}")
            except Exception as e:
                logger.error(f"Error downloading {symbol}: {e}")

        return data

    def download_crypto_data(self, symbols, start_date=None, end_date=None, frequency='1d'):
        """Download historical crypto data using ccxt"""
        if start_date is None:
            start_date = START_DATE
        if end_date is None:
            end_date = END_DATE

        data = {}
        since = int(pd.Timestamp(start_date).timestamp() * 1000)

        for symbol in symbols:
            try:
                logger.info(f"Downloading {symbol} crypto data...")
                # Convert frequency to ccxt timeframe
                timeframe = self._convert_frequency(frequency)

                ohlcv = self.crypto_exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=since, limit=1000)
                if ohlcv:
                    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                    df.set_index('timestamp', inplace=True)
                    df = df[df.index <= end_date]
                    df = self._preprocess_crypto_data(df)
                    data[symbol] = df
                    logger.info(f"Downloaded {len(df)} rows for {symbol}")
                else:
                    logger.warning(f"No data found for {symbol}")
            except Exception as e:
                logger.error(f"Error downloading {symbol}: {e}")

        return data

    def download_options_data(self, underlying, start_date=None, end_date=None):
        """Download options data for underlying asset"""
        # Placeholder - implement options data download
        # Could use CBOE API or yfinance options
        logger.info(f"Options data download for {underlying} not yet implemented")
        return {}

    def _preprocess_equity_data(self, df):
        """Preprocess equity data"""
        # Ensure OHLCV columns
        required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
        if not all(col in df.columns for col in required_cols):
            raise ValueError("Missing required OHLCV columns")

        # Calculate returns
        df['returns'] = df['Close'].pct_change()

        # Calculate log returns
        df['log_returns'] = np.log(df['Close'] / df['Close'].shift(1))

        # Forward fill missing values (for dividends/splits)
        df = df.ffill()

        return df

    def _preprocess_crypto_data(self, df):
        """Preprocess crypto data"""
        # Rename columns to match equity format
        df = df.rename(columns={
            'open': 'Open',
            'high': 'High',
            'low': 'Low',
            'close': 'Close',
            'volume': 'Volume'
        })

        # Calculate returns
        df['returns'] = df['Close'].pct_change()
        df['log_returns'] = np.log(df['Close'] / df['Close'].shift(1))

        return df

    def _convert_frequency(self, frequency):
        """Convert frequency string to ccxt timeframe"""
        freq_map = {
            '1m': '1m',
            '5m': '5m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '4h': '4h',
            '1d': '1d',
            '1w': '1w',
            '1M': '1M'
        }
        return freq_map.get(frequency, '1d')

    def get_combined_data(self, equities=None, crypto=None, options=None, start_date=None, end_date=None):
        """Get combined dataset for all asset classes"""
        if equities is None:
            equities = EQUITIES
        if crypto is None:
            crypto = CRYPTO

        combined_data = {}

        # Download equity data
        if equities:
            equity_data = self.download_equity_data(equities, start_date, end_date)
            combined_data.update(equity_data)

        # Download crypto data
        if crypto:
            crypto_data = self.download_crypto_data(crypto, start_date, end_date)
            combined_data.update(crypto_data)

        # Download options data
        if options:
            for underlying in options:
                options_data = self.download_options_data(underlying, start_date, end_date)
                combined_data.update(options_data)

        return combined_data

# Example usage
if __name__ == "__main__":
    pipeline = DataPipeline()
    data = pipeline.get_combined_data()
    print(f"Downloaded data for {len(data)} assets")
    for symbol, df in data.items():
        print(f"{symbol}: {len(df)} rows, from {df.index.min()} to {df.index.max()}")