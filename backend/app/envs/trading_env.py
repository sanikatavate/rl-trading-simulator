"""
Custom Trading Environment for Reinforcement Learning
Implements a gym-compatible environment for single-stock trading
"""
import gym
from gym import spaces
import numpy as np
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD
from backend.app.data_loader import DataLoader


class TradingEnv(gym.Env):
    """
    A trading environment for RL agents.
    
    Observation Space: Normalized OHLCV + indicators + position info
    Action Space: Discrete(3) - 0: HOLD, 1: BUY, 2: SELL
    """
    
    def __init__(self, df, initial_cash=10000.0, lookback=30, transaction_cost=0.0002):
        super(TradingEnv, self).__init__()
        
        self.df = df.reset_index(drop=True)
        self.initial_cash = initial_cash
        self.lookback = lookback
        self.transaction_cost = transaction_cost
        
        # Precompute indicators
        self._compute_indicators()
        
        # Action space: 0=HOLD, 1=BUY, 2=SELL
        self.action_space = spaces.Discrete(3)
        
        # Observation: (lookback * 5 OHLCV) + 4 indicators + 2 position info = lookback*5+6
        obs_dim = lookback * 5 + 6
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(obs_dim,), dtype=np.float32
        )
        
        # State variables
        self.current_step = 0
        self.cash = initial_cash
        self.holdings = 0  # 0 or 1 share
        self.portfolio_value = initial_cash
        self.last_portfolio_value = initial_cash
        self.total_trades = 0
        self.episode_reward = 0
        
    def _compute_indicators(self):
        """Compute technical indicators for the dataset"""
        close = self.df['close']
        
        # Moving averages
        self.df['ma5'] = close.rolling(window=5, min_periods=1).mean()
        self.df['ma20'] = close.rolling(window=20, min_periods=1).mean()
        
        # RSI
        rsi = RSIIndicator(close=close, window=14)
        self.df['rsi'] = rsi.rsi().fillna(50)
        
        # MACD
        macd = MACD(close=close)
        self.df['macd'] = macd.macd_diff().fillna(0)
        
    def reset(self):
        """Reset the environment to initial state"""
        self.current_step = self.lookback
        self.cash = self.initial_cash
        self.holdings = 0
        self.portfolio_value = self.initial_cash
        self.last_portfolio_value = self.initial_cash
        self.total_trades = 0
        self.episode_reward = 0
        
        return self._get_observation()
    
    def _get_observation(self):
        """
        Construct observation vector:
        - Last `lookback` candles (normalized OHLCV)
        - Current indicators (MA5, MA20, RSI, MACD)
        - Position info (holdings, cash ratio)
        """
        # Get last lookback candles
        start_idx = max(0, self.current_step - self.lookback)
        window = self.df.iloc[start_idx:self.current_step]
        
        # Normalize OHLCV by current close
        current_close = self.df.loc[self.current_step, 'close']
        ohlcv = window[['open', 'high', 'low', 'close', 'volume']].values
        
        # Normalize prices by current close
        ohlcv_norm = ohlcv.copy()
        ohlcv_norm[:, :4] = ohlcv_norm[:, :4] / (current_close + 1e-8)
        
        # Normalize volume by its mean
        vol_mean = ohlcv[:, 4].mean() + 1e-8
        ohlcv_norm[:, 4] = ohlcv_norm[:, 4] / vol_mean
        
        # Pad if necessary
        if len(ohlcv_norm) < self.lookback:
            padding = np.zeros((self.lookback - len(ohlcv_norm), 5))
            ohlcv_norm = np.vstack([padding, ohlcv_norm])
        
        # Flatten OHLCV
        ohlcv_flat = ohlcv_norm.flatten()
        
        # Current indicators (normalized)
        row = self.df.iloc[self.current_step]
        ma5_norm = row['ma5'] / (current_close + 1e-8)
        ma20_norm = row['ma20'] / (current_close + 1e-8)
        rsi_norm = row['rsi'] / 100.0  # RSI is 0-100
        macd_norm = np.clip(row['macd'] / 10.0, -1, 1)  # Clip MACD
        
        # Position info
        holdings_flag = float(self.holdings)
        cash_ratio = self.cash / self.initial_cash
        
        # Concatenate all
        obs = np.concatenate([
            ohlcv_flat,
            [ma5_norm, ma20_norm, rsi_norm, macd_norm, holdings_flag, cash_ratio]
        ]).astype(np.float32)
        
        return obs
    
    def step(self, action):
        """
        Execute one trading step
        
        Args:
            action: 0=HOLD, 1=BUY, 2=SELL
        
        Returns:
            observation, reward, done, info
        """
        current_price = self.df.loc[self.current_step, 'close']
        self.last_portfolio_value = self.portfolio_value
        
        # Execute action
        if action == 1:  # BUY
            if self.holdings == 0 and self.cash >= current_price:
                # Buy 1 share
                cost = current_price * (1 + self.transaction_cost)
                self.cash -= cost
                self.holdings = 1
                self.total_trades += 1
        
        elif action == 2:  # SELL
            if self.holdings == 1:
                # Sell 1 share
                proceeds = current_price * (1 - self.transaction_cost)
                self.cash += proceeds
                self.holdings = 0
                self.total_trades += 1
        
        # Move to next step
        self.current_step += 1
        done = self.current_step >= len(self.df) - 1
        
        # Calculate portfolio value
        if not done:
            next_price = self.df.loc[self.current_step, 'close']
        else:
            next_price = current_price
        
        self.portfolio_value = self.cash + self.holdings * next_price
        
        # Reward: change in portfolio value with small penalty for overtrading
        reward = (self.portfolio_value - self.last_portfolio_value) - 0.001
        self.episode_reward += reward
        
        # Get next observation
        obs = self._get_observation() if not done else np.zeros(self.observation_space.shape)
        
        info = {
            'portfolio_value': self.portfolio_value,
            'cash': self.cash,
            'holdings': self.holdings,
            'total_trades': self.total_trades,
            'current_price': next_price if not done else current_price
        }
        
        return obs, reward, done, info
    
    def render(self, mode='human'):
        """Print current state (optional)"""
        print(f"Step: {self.current_step}, Cash: ${self.cash:.2f}, "
              f"Holdings: {self.holdings}, Portfolio: ${self.portfolio_value:.2f}")