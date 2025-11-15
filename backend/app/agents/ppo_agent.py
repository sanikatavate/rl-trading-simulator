"""
PPO Agent wrapper for trading
Handles model loading and fallback to random policy
"""
import os
import numpy as np
from stable_baselines3 import PPO
from backend.app.envs.trading_env import TradingEnv


class PPOAgent:
    """
    Wrapper for PPO agent with fallback to random policy
    """
    
    def __init__(self, model_path=None, env=None):
        """
        Initialize agent with optional pre-trained model
        
        Args:
            model_path: Path to saved PPO model (.zip)
            env: Trading environment (needed for random policy)
        """
        self.env = env
        self.model = None
        self.use_random = False
        
        if model_path and os.path.exists(model_path):
            try:
                print(f"Loading PPO model from {model_path}")
                self.model = PPO.load(model_path)
                self.use_random = False
            except Exception as e:
                print(f"Failed to load model: {e}. Using random policy.")
                self.use_random = True
        else:
            print("No model found. Using random policy.")
            self.use_random = True
    
    def predict(self, observation, deterministic=True):
        """
        Predict action given observation
        
        Args:
            observation: Current state observation
            deterministic: Whether to use deterministic policy
        
        Returns:
            action, state (state is None for our use case)
        """
        if self.use_random:
            # Random policy: HOLD 60%, BUY 20%, SELL 20%
            action = np.random.choice([0, 1, 2], p=[0.6, 0.2, 0.2])
            return action, None
        else:
            action, _ = self.model.predict(observation, deterministic=deterministic)
            return int(action), None
    
    @staticmethod
    def create_model(env, learning_rate=3e-4, n_steps=2048):
        """
        Create a new PPO model
        
        Args:
            env: Trading environment
            learning_rate: Learning rate for optimizer
            n_steps: Number of steps to run for each environment per update
        
        Returns:
            PPO model instance
        """
        model = PPO(
            "MlpPolicy",
            env,
            learning_rate=learning_rate,
            n_steps=n_steps,
            batch_size=64,
            n_epochs=10,
            gamma=0.99,
            gae_lambda=0.95,
            clip_range=0.2,
            clip_range_vf=None,
            ent_coef=0.01,
            vf_coef=0.5,
            max_grad_norm=0.5,
            policy_kwargs=dict(net_arch=[256, 128]),
            verbose=1
        )
        return model