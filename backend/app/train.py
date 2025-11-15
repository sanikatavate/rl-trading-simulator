"""
Training script for PPO agent
Trains on mock data and saves checkpoint
"""
import os
import sys
from pathlib import Path
import pandas as pd

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.app.envs.trading_env import TradingEnv
from backend.app.agents.ppo_agent import PPOAgent
from backend.app.data_loader import DataLoader


def train_ppo_agent(
    data_dir='data',
    models_dir='models',
    total_timesteps=50000,
    save_freq=10000
):
    """
    Train PPO agent on available mock data
    
    Args:
        data_dir: Directory containing data
        models_dir: Directory to save models
        total_timesteps: Total training timesteps
        save_freq: Save checkpoint every N steps
    """
    print("=" * 60)
    print("PPO Agent Training Script")
    print("=" * 60)
    
    # Setup paths
    base_dir = Path(__file__).parent.parent.parent
    data_path = base_dir / data_dir
    models_path = base_dir / models_dir
    models_path.mkdir(parents=True, exist_ok=True)
    
    # Initialize data loader
    data_loader = DataLoader(data_dir=str(data_path))
    
    # Get available data
    available_data = data_loader.list_available_data()
    
    if not available_data:
        print("\nNo training data found. Generating mock data...")
        # Generate mock data for training
        symbols = ['AAPL', 'TSLA', 'AMZN', 'SPY']
        dates = ['2025-01-02', '2025-01-03', '2025-01-06']
        
        for symbol in symbols:
            for date in dates:
                print(f"Generating mock data for {symbol} on {date}")
                df = DataLoader.generate_mock_data(
                    symbol=symbol,
                    date=date,
                    num_candles=390
                )
                filename = f"{symbol}_{date}_1min.csv"
                filepath = data_loader.mock_dir / filename
                df.to_csv(filepath, index=False)
        
        # Reload available data
        available_data = data_loader.list_available_data()
    
    print(f"\nAvailable data: {available_data}")
    
    # Load training data (use first available stock and date)
    symbol = list(available_data.keys())[0]
    date = available_data[symbol][0]
    
    print(f"\nTraining on {symbol} - {date}")
    df = data_loader.load_data(symbol, date)
    print(f"Loaded {len(df)} candles")
    
    # Create environment
    print("\nCreating trading environment...")
    env = TradingEnv(df, initial_cash=10000.0, lookback=30)
    
    # Create PPO model
    print("Creating PPO model...")
    model = PPOAgent.create_model(
        env=env,
        learning_rate=3e-4,
        n_steps=2048
    )
    
    # Train
    print(f"\nTraining for {total_timesteps} timesteps...")
    print("This may take a few minutes...\n")
    
    try:
        model.learn(
            total_timesteps=total_timesteps,
            progress_bar=True
        )
        
        # Save final model
        model_path = models_path / "ppo_trading.zip"
        model.save(str(model_path))
        print(f"\n✓ Model saved to {model_path}")
        
        # Test the trained model
        print("\nTesting trained model...")
        obs = env.reset()
        done = False
        total_reward = 0
        
        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, done, info = env.step(action)
            total_reward += reward
        
        final_value = info['portfolio_value']
        initial_value = env.initial_cash
        return_pct = (final_value / initial_value - 1) * 100
        
        print(f"\nTest Results:")
        print(f"  Initial Portfolio: ${initial_value:.2f}")
        print(f"  Final Portfolio: ${final_value:.2f}")
        print(f"  Return: {return_pct:.2f}%")
        print(f"  Total Reward: {total_reward:.2f}")
        print(f"  Total Trades: {info['total_trades']}")
        
        print("\n" + "=" * 60)
        print("Training completed successfully!")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n\nTraining interrupted by user")
        # Save checkpoint
        checkpoint_path = models_path / "ppo_trading_checkpoint.zip"
        model.save(str(checkpoint_path))
        print(f"Checkpoint saved to {checkpoint_path}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Train PPO trading agent')
    parser.add_argument('--timesteps', type=int, default=50000,
                        help='Total training timesteps (default: 50000)')
    parser.add_argument('--data-dir', type=str, default='data',
                        help='Data directory (default: data)')
    parser.add_argument('--models-dir', type=str, default='models',
                        help='Models directory (default: models)')
    
    args = parser.parse_args()
    
    train_ppo_agent(
        data_dir=args.data_dir,
        models_dir=args.models_dir,
        total_timesteps=args.timesteps
    )