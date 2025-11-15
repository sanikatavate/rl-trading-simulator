# Backend - RL Trading Simulator

FastAPI-based backend for the RL Trading Simulator.

## Components

### Core Files

- **`app/main.py`**: FastAPI application with REST and WebSocket endpoints
- **`app/simulator.py`**: Real-time trading simulation with WebSocket streaming
- **`app/train.py`**: PPO agent training script
- **`app/data_loader.py`**: Data loading and management utilities

### Environment & Agent

- **`app/envs/trading_env.py`**: Custom Gym environment for trading
- **`app/agents/ppo_agent.py`**: PPO agent wrapper with fallback policy

### Utilities

- **`generate_mock_data.py`**: Standalone script to generate test data

## API Endpoints

### REST Endpoints

#### GET `/`
Root endpoint with API information.

#### GET `/api/data`
Returns available stocks and dates.

**Response:**
```json
{
  "success": true,
  "data": {
    "AAPL": ["2025-01-02", "2025-01-03"],
    "TSLA": ["2025-01-02", "2025-01-03"]
  }
}
```

#### GET `/api/generate-mock/{symbol}/{date}`
Generates mock data for specified stock and date.

**Parameters:**
- `symbol`: Stock symbol (e.g., AAPL)
- `date`: Date in YYYY-MM-DD format
- `num_candles`: Number of candles (default: 390)

**Response:**
```json
{
  "success": true,
  "message": "Generated 390 candles for AAPL on 2025-01-02",
  "filepath": "/path/to/file.csv"
}
```

#### GET `/health`
Health check endpoint.

### WebSocket Endpoints

#### WS `/ws/simulate/{symbol}/{date}?speed={seconds}`
Real-time trading simulation stream.

**Parameters:**
- `symbol`: Stock symbol
- `date`: Date in YYYY-MM-DD format
- `speed`: Seconds between candles (0.1 - 2.0)

**Message Types:**

1. **Initial Data**
```json
{
  "type": "initial",
  "data": [...],
  "total_candles": 390
}
```

2. **Update**
```json
{
  "type": "update",
  "timestamp": "2025-01-02T09:31:00",
  "open": 180.90,
  "high": 181.50,
  "low": 180.80,
  "close": 181.30,
  "volume": 1180,
  "action": 1,
  "reward": 0.32,
  "cumulative_reward": 5.60,
  "portfolio": {...},
  "step": 61,
  "total_trades": 1
}
```

3. **Complete**
```json
{
  "type": "complete",
  "final_portfolio_value": 10150.50,
  "total_return": 1.505,
  "total_trades": 25
}
```

4. **Error**
```json
{
  "type": "error",
  "message": "Error description"
}
```

## Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Generate Mock Data
```bash
python generate_mock_data.py
```

### Train PPO Agent
```bash
python -m app.train --timesteps 50000
```

Options:
- `--timesteps`: Total training timesteps (default: 50000)
- `--data-dir`: Data directory (default: data)
- `--models-dir`: Models directory (default: models)

### Run Server
```bash
# Development mode with auto-reload
uvicorn app.main:app --reload --port 8000

# Production mode
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## Configuration

### Environment Variables

Create a `.env` file:
```
DATA_DIR=../data
MODELS_DIR=../models
LOG_LEVEL=info
```

### Trading Environment

Edit `app/envs/trading_env.py`:
```python
env = TradingEnv(
    df,
    initial_cash=10000.0,      # Starting capital
    lookback=30,                # Observation window
    transaction_cost=0.0002     # 0.02% fee
)
```

### PPO Hyperparameters

Edit `app/agents/ppo_agent.py`:
```python
model = PPO(
    "MlpPolicy",
    env,
    learning_rate=3e-4,    # Learning rate
    n_steps=2048,          # Steps per update
    batch_size=64,         # Batch size
    gamma=0.99,            # Discount factor
    clip_range=0.2         # PPO clip range
)
```

## Development

### Running Tests
```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run tests
pytest tests/
```

### Code Structure
```
app/
├── main.py              # FastAPI app
├── simulator.py         # Simulation logic
├── train.py            # Training script
├── data_loader.py      # Data utilities
├── envs/
│   └── trading_env.py  # Gym environment
└── agents/
    └── ppo_agent.py    # PPO wrapper
```

### Adding New Indicators

Edit `app/envs/trading_env.py`:
```python
def _compute_indicators(self):
    # Add your indicator
    self.df['my_indicator'] = calculate_my_indicator(self.df)
```

Update observation space:
```python
def _get_observation(self):
    # Include in observation
    my_ind = row['my_indicator']
    obs = np.concatenate([..., [my_ind]])
```

## Deployment

### Docker
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t rl-trading-backend .
docker run -p 8000:8000 rl-trading-backend
```

### Production Checklist
- [ ] Set proper CORS origins
- [ ] Use environment variables for config
- [ ] Enable HTTPS
- [ ] Set up logging
- [ ] Configure rate limiting
- [ ] Use production ASGI server (Gunicorn + Uvicorn)

## Troubleshooting

### Issue: Training fails with CUDA error
**Solution**: Use CPU-only torch
```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

### Issue: WebSocket disconnects randomly
**Solution**: Increase timeout in uvicorn
```bash
uvicorn app.main:app --timeout-keep-alive 300
```

### Issue: Out of memory during training
**Solution**: Reduce batch size and n_steps
```python
model = PPO(..., n_steps=1024, batch_size=32)
```

## Performance Tips

1. **Use CPU for small models**: PPO MLP trains fast on CPU
2. **Cache model loading**: Load model once at startup
3. **Optimize data loading**: Use pandas efficiently
4. **WebSocket buffering**: Batch messages if needed
5. **Async processing**: Use FastAPI's async features

## Contributing

When adding features:
1. Follow existing code structure
2. Add type hints
3. Include docstrings
4. Update this README
5. Test thoroughly

## License

MIT