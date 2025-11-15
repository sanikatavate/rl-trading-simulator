"""
Data loader utilities for stock data
"""
import os
import pandas as pd
from pathlib import Path


class DataLoader:
    """Handles loading and managing stock data"""
    
    def __init__(self, data_dir='data'):
        self.data_dir = Path(data_dir)
        self.mock_dir = self.data_dir / 'mock'
        self.raw_dir = self.data_dir / 'raw'
        
        # Create directories if they don't exist
        self.mock_dir.mkdir(parents=True, exist_ok=True)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
    
    def list_available_data(self):
        """
        List all available stock data files
        
        Returns:
            dict: {stock: [dates]}
        """
        available = {}
        
        # Check both mock and raw directories
        for directory in [self.mock_dir, self.raw_dir]:
            if not directory.exists():
                continue
                
            for file in directory.glob('*.csv'):
                # Expected format: SYMBOL_DATE_1min.csv (e.g., AAPL_2025-01-02_1min.csv)
                parts = file.stem.split('_')
                if len(parts) >= 2:
                    symbol = parts[0]
                    date = parts[1]
                    
                    if symbol not in available:
                        available[symbol] = []
                    if date not in available[symbol]:
                        available[symbol].append(date)
        
        # Sort dates for each symbol
        for symbol in available:
            available[symbol].sort()
        
        return available
    
    def load_data(self, symbol, date):
        """
        Load stock data for a specific symbol and date
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            date: Date string (e.g., '2025-01-02')
        
        Returns:
            pd.DataFrame with columns: timestamp, open, high, low, close, volume
        """
        # Try raw directory first, then mock
        filename = f"{symbol}_{date}_1min.csv"
        
        for directory in [self.raw_dir, self.mock_dir]:
            filepath = directory / filename
            if filepath.exists():
                df = pd.read_csv(filepath)
                
                # Ensure required columns exist
                required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
                if not all(col in df.columns for col in required_cols):
                    raise ValueError(f"Missing required columns in {filepath}")
                
                # Convert timestamp to datetime
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                
                return df
        
        raise FileNotFoundError(f"Data not found for {symbol} on {date}")
    
    @staticmethod
    def generate_mock_data(symbol, date, num_candles=390, base_price=150.0):
        """
        Generate realistic mock OHLCV data for testing
        
        Args:
            symbol: Stock symbol
            date: Date string
            num_candles: Number of 1-minute candles (390 = full trading day)
            base_price: Starting price
        
        Returns:
            pd.DataFrame with mock data
        """
        import numpy as np
        from datetime import datetime, timedelta
        
        # Parse date and create timestamps (9:30 AM to 4:00 PM)
        start_time = pd.to_datetime(f"{date} 09:30:00")
        timestamps = [start_time + timedelta(minutes=i) for i in range(num_candles)]
        
        # Generate realistic price movement
        np.random.seed(hash(symbol + date) % 2**32)
        
        data = []
        current_price = base_price
        
        for ts in timestamps:
            # Random walk with mean reversion
            change_pct = np.random.randn() * 0.002  # 0.2% std dev
            current_price *= (1 + change_pct)
            
            # Generate OHLC
            volatility = current_price * 0.001
            open_price = current_price + np.random.randn() * volatility
            close_price = current_price + np.random.randn() * volatility
            high_price = max(open_price, close_price) + abs(np.random.randn()) * volatility
            low_price = min(open_price, close_price) - abs(np.random.randn()) * volatility
            
            # Volume (higher at open/close)
            hour = ts.hour
            base_volume = 1000
            if hour == 9 or hour == 15:
                volume_multiplier = 2.0
            else:
                volume_multiplier = 1.0
            volume = int(base_volume * volume_multiplier * (1 + np.random.rand()))
            
            data.append({
                'timestamp': ts,
                'open': round(open_price, 2),
                'high': round(high_price, 2),
                'low': round(low_price, 2),
                'close': round(close_price, 2),
                'volume': volume
            })
        
        return pd.DataFrame(data)