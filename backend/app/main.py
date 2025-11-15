"""
FastAPI main application
REST endpoints and WebSocket server for trading simulation
"""
from fastapi import FastAPI, WebSocket, Query
from backend.app.data_loader import DataLoader
from backend.app.simulator import TradingSimulator, handle_websocket_connection
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import os

from backend.app.simulator import handle_websocket_connection

# Initialize FastAPI app
app = FastAPI(title="RL Trading Simulator API", version="1.0.0")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize data loader
BASE_DIR = Path(__file__).parent.parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"

data_loader = DataLoader(data_dir=str(DATA_DIR))


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "RL Trading Simulator API",
        "version": "1.0.0",
        "endpoints": {
            "available_data": "/api/data",
            "simulate": "/ws/simulate/{symbol}/{date}"
        }
    }


@app.get("/api/data")
async def get_available_data():
    """
    Get list of available stocks and dates
    
    Returns:
        dict: {symbol: [dates]}
    """
    try:
        available = data_loader.list_available_data()
        return {
            "success": True,
            "data": available
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.get("/api/generate-mock/{symbol}/{date}")
async def generate_mock_data(symbol: str, date: str, num_candles: int = 390):
    """
    Generate and save mock data for testing
    
    Args:
        symbol: Stock symbol
        date: Date string (YYYY-MM-DD)
        num_candles: Number of candles to generate
    
    Returns:
        Success status
    """
    try:
        # Base prices for different stocks
        base_prices = {
            'AAPL': 180.0,
            'TSLA': 250.0,
            'AMZN': 170.0,
            'SPY': 450.0
        }
        base_price = base_prices.get(symbol, 150.0)
        
        # Generate mock data
        df = DataLoader.generate_mock_data(
            symbol=symbol,
            date=date,
            num_candles=num_candles,
            base_price=base_price
        )
        
        # Save to mock directory
        filename = f"{symbol}_{date}_1min.csv"
        filepath = data_loader.mock_dir / filename
        df.to_csv(filepath, index=False)
        
        return {
            "success": True,
            "message": f"Generated {num_candles} candles for {symbol} on {date}",
            "filepath": str(filepath)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.websocket("/ws/simulate/{symbol}/{date}")
async def websocket_simulate(
    websocket: WebSocket,
    symbol: str,
    date: str,
    speed: float = Query(0.5, ge=0.1, le=2.0)
):
    """
    WebSocket endpoint for real-time trading simulation
    
    Args:
        symbol: Stock symbol (e.g., 'AAPL')
        date: Date string (e.g., '2025-01-02')
        speed: Seconds between candles (0.1 to 2.0)
    
    Message format:
        Initial: {type: 'initial', data: [...], total_candles: N}
        Update: {type: 'update', timestamp, ohlcv, action, reward, portfolio, step}
        Complete: {type: 'complete', final_portfolio_value, total_return}
        Error: {type: 'error', message}
    """
    # Check if trained model exists
    model_path = MODELS_DIR / "ppo_trading.zip"
    if not model_path.exists():
        model_path = None
        print("No trained model found, using random policy")
    else:
        print(f"Using trained model: {model_path}")
    
    await handle_websocket_connection(
        websocket=websocket,
        symbol=symbol,
        date=date,
        speed=speed,
        data_loader=data_loader,
        model_path=str(model_path) if model_path else None
    )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)