/**
 * RL Trading Simulator Frontend
 * Handles WebSocket connection, chart updates, and UI interactions
 */

// Configuration
const API_BASE = 'http://localhost:8000';
const WS_BASE = 'ws://localhost:8000';
const MAX_CHART_POINTS = 150;

// State management
let websocket = null;
let isConnected = false;
let isPaused = false;
let currentStock = null;
let currentDate = null;
let currentSpeed = 0.5;

// Chart data
let chartData = {
    timestamps: [],
    open: [],
    high: [],
    low: [],
    close: [],
    buyX: [],
    buyY: [],
    sellX: [],
    sellY: []
};

// DOM Elements
const stockSelect = document.getElementById('stock-select');
const dateSelect = document.getElementById('date-select');
const speedSlider = document.getElementById('speed-slider');
const speedValue = document.getElementById('speed-value');
const playBtn = document.getElementById('play-btn');
const pauseBtn = document.getElementById('pause-btn');
const resetBtn = document.getElementById('reset-btn');
const connectionStatus = document.getElementById('connection-status');
const actionLog = document.getElementById('action-log');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

/**
 * Initialize the application
 */
async function initializeApp() {
    console.log('Initializing RL Trading Simulator...');
    
    // Setup event listeners
    setupEventListeners();
    
    // Initialize chart
    initializeChart();
    
    // Load available data
    await loadAvailableData();
    
    console.log('Initialization complete!');
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    // Stock selector
    stockSelect.addEventListener('change', (e) => {
        currentStock = e.target.value;
        updateDateSelector();
    });
    
    // Speed slider
    speedSlider.addEventListener('input', (e) => {
        currentSpeed = parseFloat(e.target.value);
        speedValue.textContent = `${currentSpeed}s`;
    });
    
    // Control buttons
    playBtn.addEventListener('click', startSimulation);
    pauseBtn.addEventListener('click', pauseSimulation);
    resetBtn.addEventListener('click', resetSimulation);
}

/**
 * Initialize Plotly chart
 */
function initializeChart() {
    const candlestickTrace = {
        type: 'candlestick',
        x: [],
        open: [],
        high: [],
        low: [],
        close: [],
        name: 'Price',
        increasing: { line: { color: '#26a69a' } },
        decreasing: { line: { color: '#ef5350' } }
    };
    
    const buyTrace = {
        type: 'scatter',
        mode: 'markers',
        x: [],
        y: [],
        name: 'BUY',
        marker: {
            symbol: 'triangle-up',
            size: 12,
            color: '#28a745',
            line: { width: 1, color: '#1e7e34' }
        }
    };
    
    const sellTrace = {
        type: 'scatter',
        mode: 'markers',
        x: [],
        y: [],
        name: 'SELL',
        marker: {
            symbol: 'triangle-down',
            size: 12,
            color: '#dc3545',
            line: { width: 1, color: '#c82333' }
        }
    };
    
    const layout = {
        title: 'Live Trading Simulation',
        xaxis: {
            title: 'Time',
            rangeslider: { visible: false },
            type: 'date'
        },
        yaxis: {
            title: 'Price ($)'
        },
        showlegend: true,
        legend: {
            x: 0,
            y: 1
        },
        hovermode: 'x unified',
        plot_bgcolor: '#f8f9fa',
        paper_bgcolor: 'white'
    };
    
    const config = {
        responsive: true,
        displayModeBar: true,
        displaylogo: false
    };
    
    Plotly.newPlot('price-chart', [candlestickTrace, buyTrace, sellTrace], layout, config);
}

/**
 * Load available stocks and dates from API
 */
async function loadAvailableData() {
    try {
        const response = await fetch(`${API_BASE}/api/data`);
        const result = await response.json();
        
        if (result.success) {
            const data = result.data;
            
            // Check if data exists, if not generate mock data
            if (Object.keys(data).length === 0) {
                console.log('No data found, generating mock data...');
                await generateMockData();
                return loadAvailableData(); // Retry after generation
            }
            
            // Populate stock selector
            stockSelect.innerHTML = '<option value="">Select a stock</option>';
            Object.keys(data).forEach(stock => {
                const option = document.createElement('option');
                option.value = stock;
                option.textContent = stock;
                stockSelect.appendChild(option);
            });
            
            // Store data for date selection
            window.availableData = data;
            
            console.log('Available data loaded:', data);
        } else {
            console.error('Failed to load data:', result.error);
            addLogEntry('Failed to load available data', 'error');
        }
    } catch (error) {
        console.error('Error loading data:', error);
        addLogEntry('Error connecting to server', 'error');
    }
}

/**
 * Generate mock data if none exists
 */
async function generateMockData() {
    const stocks = ['AAPL', 'TSLA', 'AMZN', 'SPY'];
    const date = '2025-01-02';
    
    for (const stock of stocks) {
        try {
            const response = await fetch(`${API_BASE}/api/generate-mock/${stock}/${date}`);
            const result = await response.json();
            console.log(`Generated mock data for ${stock}:`, result);
        } catch (error) {
            console.error(`Error generating mock data for ${stock}:`, error);
        }
    }
}

/**
 * Update date selector based on selected stock
 */
function updateDateSelector() {
    if (!currentStock || !window.availableData) {
        dateSelect.innerHTML = '<option value="">Select stock first</option>';
        return;
    }
    
    const dates = window.availableData[currentStock] || [];
    dateSelect.innerHTML = '<option value="">Select a date</option>';
    
    dates.forEach(date => {
        const option = document.createElement('option');
        option.value = date;
        option.textContent = date;
        dateSelect.appendChild(option);
    });
}

/**
 * Start simulation
 */
async function startSimulation() {
    currentStock = stockSelect.value;
    currentDate = dateSelect.value;
    
    if (!currentStock || !currentDate) {
        alert('Please select both stock and date');
        return;
    }
    
    // Reset state
    resetChartData();
    clearActionLog();
    resetPortfolioUI();
    
    // Update UI
    playBtn.disabled = true;
    pauseBtn.disabled = false;
    stockSelect.disabled = true;
    dateSelect.disabled = true;
    
    // Connect WebSocket
    connectWebSocket();
}

/**
 * Connect to WebSocket
 */
function connectWebSocket() {
    const wsUrl = `${WS_BASE}/ws/simulate/${currentStock}/${currentDate}?speed=${currentSpeed}`;
    console.log('Connecting to:', wsUrl);
    
    websocket = new WebSocket(wsUrl);
    
    websocket.onopen = () => {
        console.log('WebSocket connected');
        isConnected = true;
        updateConnectionStatus(true);
    };
    
    websocket.onmessage = (event) => {
        const message = JSON.parse(event.data);
        handleWebSocketMessage(message);
    };
    
    websocket.onerror = (error) => {
        console.error('WebSocket error:', error);
        addLogEntry('Connection error', 'error');
    };
    
    websocket.onclose = () => {
        console.log('WebSocket disconnected');
        isConnected = false;
        updateConnectionStatus(false);
        playBtn.disabled = false;
        pauseBtn.disabled = true;
        stockSelect.disabled = false;
        dateSelect.disabled = false;
    };
}

/**
 * Handle WebSocket messages
 */
function handleWebSocketMessage(message) {
    switch (message.type) {
        case 'initial':
            handleInitialData(message);
            break;
        case 'update':
            handleUpdate(message);
            break;
        case 'complete':
            handleComplete(message);
            break;
        case 'error':
            handleError(message);
            break;
    }
}

/**
 * Handle initial data
 */
function handleInitialData(message) {
    console.log('Received initial data:', message.data.length, 'candles');
    
    // Load initial candles into chart
    message.data.forEach(candle => {
        chartData.timestamps.push(candle.timestamp);
        chartData.open.push(candle.open);
        chartData.high.push(candle.high);
        chartData.low.push(candle.low);
        chartData.close.push(candle.close);
    });
    
    updateChart();
}

/**
 * Handle simulation update
 */
function handleUpdate(message) {
    // Add candle data
    chartData.timestamps.push(message.timestamp);
    chartData.open.push(message.open);
    chartData.high.push(message.high);
    chartData.low.push(message.low);
    chartData.close.push(message.close);
    
    // Add action markers
    if (message.action === 1) { // BUY
        chartData.buyX.push(message.timestamp);
        chartData.buyY.push(message.low);
    } else if (message.action === 2) { // SELL
        chartData.sellX.push(message.timestamp);
        chartData.sellY.push(message.high);
    }
    
    // Keep only last MAX_CHART_POINTS
    if (chartData.timestamps.length > MAX_CHART_POINTS) {
        const excess = chartData.timestamps.length - MAX_CHART_POINTS;
        chartData.timestamps = chartData.timestamps.slice(excess);
        chartData.open = chartData.open.slice(excess);
        chartData.high = chartData.high.slice(excess);
        chartData.low = chartData.low.slice(excess);
        chartData.close = chartData.close.slice(excess);
    }
    
    // Update chart
    updateChart();
    
    // Update UI
    updatePortfolioUI(message);
    updateAgentUI(message);
    
    // Add to log
    const actionName = ['HOLD', 'BUY', 'SELL'][message.action];
    addLogEntry(`${actionName} @ $${message.close.toFixed(2)}`, actionName.toLowerCase());
}

/**
 * Handle simulation complete
 */
function handleComplete(message) {
    console.log('Simulation complete:', message);
    addLogEntry(`Simulation complete! Return: ${message.total_return.toFixed(2)}%`, 'complete');
    
    if (websocket) {
        websocket.close();
    }
}

/**
 * Handle error
 */
function handleError(message) {
    console.error('Simulation error:', message.message);
    addLogEntry(`Error: ${message.message}`, 'error');
}

/**
 * Update chart with current data
 */
function updateChart() {
    const update = {
        x: [chartData.timestamps, chartData.buyX, chartData.sellX],
        open: [chartData.open],
        high: [chartData.high],
        low: [chartData.low],
        close: [chartData.close],
        y: [[], chartData.buyY, chartData.sellY]
    };
    
    Plotly.update('price-chart', update, {}, [0, 1, 2]);
}

/**
 * Update portfolio UI
 */
function updatePortfolioUI(message) {
    document.getElementById('cash-value').textContent = `$${message.portfolio.cash.toFixed(2)}`;
    document.getElementById('holdings-value').textContent = message.portfolio.holdings;
    document.getElementById('portfolio-value').textContent = `$${message.portfolio.portfolio_value.toFixed(2)}`;
    
    const pl = message.portfolio.unrealized_pl;
    const plElement = document.getElementById('pl-value');
    plElement.textContent = `$${pl.toFixed(2)}`;
    plElement.style.color = pl >= 0 ? '#28a745' : '#dc3545';
    
    document.getElementById('trades-value').textContent = message.total_trades;
}

/**
 * Update agent UI
 */
function updateAgentUI(message) {
    document.getElementById('step-value').textContent = message.step;
    
    const actionName = ['HOLD', 'BUY', 'SELL'][message.action];
    const actionElement = document.getElementById('action-value');
    actionElement.textContent = actionName;
    actionElement.style.color = message.action === 1 ? '#28a745' : 
                                 message.action === 2 ? '#dc3545' : '#ffc107';
    
    const rewardElement = document.getElementById('reward-value');
    rewardElement.textContent = message.reward.toFixed(4);
    rewardElement.style.color = message.reward >= 0 ? '#28a745' : '#dc3545';
    
    document.getElementById('cumulative-reward').textContent = message.cumulative_reward.toFixed(2);
}

/**
 * Reset portfolio UI
 */
function resetPortfolioUI() {
    document.getElementById('cash-value').textContent = '$10,000.00';
    document.getElementById('holdings-value').textContent = '0';
    document.getElementById('portfolio-value').textContent = '$10,000.00';
    document.getElementById('pl-value').textContent = '$0.00';
    document.getElementById('trades-value').textContent = '0';
    
    document.getElementById('step-value').textContent = '0';
    document.getElementById('action-value').textContent = '-';
    document.getElementById('reward-value').textContent = '0.00';
    document.getElementById('cumulative-reward').textContent = '0.00';
}

/**
 * Pause simulation
 */
function pauseSimulation() {
    // Note: Pausing would require backend support
    // For now, we just close the connection
    if (websocket) {
        websocket.close();
    }
}

/**
 * Reset simulation
 */
function resetSimulation() {
    if (websocket) {
        websocket.close();
    }
    
    resetChartData();
    clearActionLog();
    resetPortfolioUI();
    updateChart();
    
    playBtn.disabled = false;
    pauseBtn.disabled = true;
    stockSelect.disabled = false;
    dateSelect.disabled = false;
}

/**
 * Reset chart data
 */
function resetChartData() {
    chartData = {
        timestamps: [],
        open: [],
        high: [],
        low: [],
        close: [],
        buyX: [],
        buyY: [],
        sellX: [],
        sellY: []
    };
}

/**
 * Update connection status
 */
function updateConnectionStatus(connected) {
    if (connected) {
        connectionStatus.textContent = '● Connected';
        connectionStatus.className = 'status-connected';
    } else {
        connectionStatus.textContent = '● Disconnected';
        connectionStatus.className = 'status-disconnected';
    }
}

/**
 * Add entry to action log
 */
function addLogEntry(message, type) {
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    
    const time = new Date().toLocaleTimeString();
    entry.innerHTML = `<span class="log-time">[${time}]</span> ${message}`;
    
    actionLog.insertBefore(entry, actionLog.firstChild);
    
    // Keep only last 50 entries
    while (actionLog.children.length > 50) {
        actionLog.removeChild(actionLog.lastChild);
    }
}

/**
 * Clear action log
 */
function clearActionLog() {
    actionLog.innerHTML = '';
}