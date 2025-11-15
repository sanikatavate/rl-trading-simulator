"""
Real-time trading simulator with WebSocket streaming
"""
import asyncio
import json
from typing import Optional
import numpy as np
from fastapi import WebSocket

from backend.app.envs.trading_env import TradingEnv
from backend.app.agents.ppo_agent import PPOAgent

from backend.app.data_loader import DataLoader


class TradingSimulator:
    """
    Streams trading simulation data over WebSocket
    """
    
    def __init__(self, data_loader: DataLoader):
        self.data_loader = data_loader
        self.active_simulations = {}
    
    async def run_simulation(
        self,
        websocket: WebSocket,
        symbol: str,
        date: str,
        speed: float = 0.5,
        model_path: Optional[str] = None
    ):
        """
        Run a complete trading simulation and stream results
        
        Args:
            websocket: FastAPI WebSocket connection
            symbol: Stock symbol
            date: Date string
            speed: Seconds between candles
            model_path: Path to trained PPO model (optional)
        """
        try:
            # Load data
            df = self.data_loader.load_data(symbol, date)
            print(f"Loaded {len(df)} candles for {symbol} on {date}")
            
            # Create environment
            env = TradingEnv(df, initial_cash=10000.0, lookback=30)
            
            # Create agent
            agent = PPOAgent(model_path=model_path, env=env)
            
            # Reset environment
            obs = env.reset()
            done = False
            
            cumulative_reward = 0.0
            step_count = 0
            
            # Send initial candles (first 60 for chart pre-fill)
            initial_window = min(60, len(df))
            initial_data = []
            
            for i in range(initial_window):
                row = df.iloc[i]
                initial_data.append({
                    'timestamp': row['timestamp'].isoformat(),
                    'open': float(row['open']),
                    'high': float(row['high']),
                    'low': float(row['low']),
                    'close': float(row['close']),
                    'volume': int(row['volume'])
                })
            
            # Send initial data packet
            await websocket.send_json({
                'type': 'initial',
                'data': initial_data,
                'total_candles': len(df)
            })
            
            # Skip to where we left off
            for _ in range(initial_window - env.lookback):
                action, _ = agent.predict(obs)
                obs, reward, done, info = env.step(action)
                cumulative_reward += reward
                step_count += 1
                
                if done:
                    break
            
            # Main simulation loop
            while not done:
                # Get action from agent
                action, _ = agent.predict(obs, deterministic=True)
                
                # Execute action in environment
                obs, reward, done, info = env.step(action)
                cumulative_reward += reward
                step_count += 1
                
                # Get current candle data
                current_idx = env.current_step
                if current_idx < len(df):
                    row = df.iloc[current_idx]
                    
                    # Calculate unrealized P/L
                    unrealized_pl = info['portfolio_value'] - env.initial_cash
                    
                    # Prepare message
                    message = {
                        'type': 'update',
                        'timestamp': row['timestamp'].isoformat(),
                        'open': float(row['open']),
                        'high': float(row['high']),
                        'low': float(row['low']),
                        'close': float(row['close']),
                        'volume': int(row['volume']),
                        'action': int(action),
                        'reward': float(reward),
                        'cumulative_reward': float(cumulative_reward),
                        'portfolio': {
                            'cash': float(info['cash']),
                            'holdings': int(info['holdings']),
                            'portfolio_value': float(info['portfolio_value']),
                            'unrealized_pl': float(unrealized_pl)
                        },
                        'step': step_count,
                        'total_trades': int(info['total_trades'])
                    }
                    
                    # Send message
                    await websocket.send_json(message)
                    
                    # Wait based on speed parameter
                    await asyncio.sleep(speed)
            
            # Send completion message
            await websocket.send_json({
                'type': 'complete',
                'final_portfolio_value': float(env.portfolio_value),
                'total_return': float((env.portfolio_value / env.initial_cash - 1) * 100),
                'total_trades': int(env.total_trades),
                'cumulative_reward': float(cumulative_reward)
            })
            
        except Exception as e:
            error_msg = {
                'type': 'error',
                'message': str(e)
            }
            await websocket.send_json(error_msg)
            print(f"Simulation error: {e}")


async def handle_websocket_connection(
    websocket: WebSocket,
    symbol: str,
    date: str,
    speed: float,
    data_loader: DataLoader,
    model_path: Optional[str] = None
):
    """
    Handle a WebSocket connection for simulation
    
    Args:
        websocket: WebSocket connection
        symbol: Stock symbol
        date: Date string
        speed: Simulation speed in seconds
        data_loader: DataLoader instance
        model_path: Optional path to model
    """
    await websocket.accept()
    
    simulator = TradingSimulator(data_loader)
    
    try:
        await simulator.run_simulation(
            websocket=websocket,
            symbol=symbol,
            date=date,
            speed=speed,
            model_path=model_path
        )
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        try:
            await websocket.close()
        except:
            pass