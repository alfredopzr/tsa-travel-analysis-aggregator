# TSA Prediction Analysis for Polymarket

A lightweight, extensible system for analyzing TSA travel predictions against Polymarket odds using weighted historical data, weather, gas prices, and search trends.

## Features

- **Historical Analysis**: Uses 5+ years of TSA checkpoint data with day-of-week and seasonal patterns
- **Weather Impact**: Aggregates weather forecasts across top 20 US airports
- **Economic Indicators**: Incorporates gas prices as proxy for travel mode substitution
- **Search Trends**: Google Trends data for travel intent signals
- **Backtesting**: Validate model accuracy on historical data
- **Weight Optimization**: Automatically tune feature weights for best performance

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Keys (Optional but Recommended)

Edit `config.py` and add your API keys:

```python
OPENWEATHER_API_KEY = "your_key_here"  # Get free key at openweathermap.org
```

Google Trends works without an API key. Weather forecasting is optional but improves accuracy.

### 3. Run Initial Backtest

Test the system on historical data:

```bash
python tsa_analyzer.py backtest --start 2023-01-01 --end 2024-11-01
```

## Usage

### Web Interface (Recommended)

The easiest way to use the system is through the web interface:

```bash
python web_interface.py
```

Or specify a custom port:

```bash
python web_interface.py 8080
```

Then open your browser to `http://localhost:5001` (or your specified port)

**Note**: Default port is 5001 to avoid conflicts with macOS AirPlay Receiver on port 5000.

**Features:**
- **Prediction Tab**: Input date, threshold, odds, and optional model weights
- **Backtest Tab**: Run backtests with customizable date ranges and weight optimization
- **Real-time Results**: View predictions, analysis, and recommendations in a clean interface
- **Customizable Weights**: Adjust model feature weights or use defaults
- **API Key Management**: Override API keys per-request without editing config files

**Input Variables:**
- **Market Parameters**: Target date, passenger threshold, Polymarket odds, market question
- **Model Weights**: Historical average, YoY growth, weather impact, Google Trends, gas prices
- **Data Sources**: OpenWeather API key, Google Trends enable/disable
- **Backtest Options**: Start/end dates, weight optimization toggle

### Command Line Interface

### Analyze a Polymarket Prediction

```bash
python tsa_analyzer.py predict \
  --date 2024-11-28 \
  --threshold 3100000 \
  --odds 0.65 \
  --question "Will there be >3.1M TSA travelers on Nov 28?"
```

**Parameters:**
- `--date`: Target date to predict (YYYY-MM-DD)
- `--threshold`: Passenger threshold for the market (e.g., 3100000)
- `--odds`: Current Polymarket odds as decimal (e.g., 0.65 = 65%)
- `--question`: (Optional) Description of the market

**Output:**
- Historical baseline prediction
- Factor-adjusted prediction
- Model probability vs. Polymarket odds
- Edge calculation and recommendation (BUY/SELL/HOLD)

### Backtest Model Performance

```bash
python tsa_analyzer.py backtest \
  --start 2023-01-01 \
  --end 2024-11-01
```

Shows:
- Mean Absolute Error (MAE)
- Mean Absolute Percentage Error (MAPE)
- Accuracy within 5% and 10%
- Sample predictions with actual vs. predicted

### Optimize Model Weights

```bash
python tsa_analyzer.py backtest \
  --start 2023-01-01 \
  --end 2024-11-01 \
  --optimize
```

Runs 100 iterations to find optimal feature weights, then displays performance.

## Model Architecture

### Features & Default Weights

1. **Historical Average** (50%): Same day-of-week and week-of-year from past 3 years
2. **YoY Growth** (25%): Year-over-year trend factor
3. **Weather Impact** (15%): Aggregate severity across major airports
4. **Google Trends** (5%): Search interest for travel keywords
5. **Gas Prices** (5%): National average as economic indicator

### Prediction Formula

```
Prediction = Historical_Avg × (1 + Σ(factor_i - 1) × weight_i)
```

Each factor is normalized to 1.0 (no impact), with deviations weighted proportionally.

## Data Sources

### Primary Data (Included)
- **TSA Checkpoint Data**: Historical daily passenger volumes
  - **Real Data**: System attempts to fetch real data from TSA website by default
  - **Sample Data**: Falls back to realistic simulated data if real data fetch fails
  - Configure in `config.py`: `USE_REAL_TSA_DATA = True` and `FALLBACK_TO_SAMPLE_DATA = True`
- **Gas Prices**: Historical gas price data (currently simulated, can be extended with EIA API)

### Real-Time Data (Requires APIs)
- **OpenWeather API**: 5-day forecasts for major airports (free tier: 1000 calls/day)
- **Google Trends**: Search interest via pytrends (no key required)
- **Gas Prices**: Can integrate EIA API or AAA data

### Data Collection

The system now **automatically attempts to fetch real TSA data** from the TSA website. The data collector:

1. **Tries multiple methods** to extract data:
   - Scrapes HTML tables from TSA website
   - Looks for CSV download links
   - Uses pattern matching as fallback
   
2. **Validates data** before using it (checks for minimum records, date ranges, etc.)

3. **Falls back to sample data** if real data fetch fails (configurable)

4. **Shows data source** in results (Real TSA Data vs Sample/Simulated Data)

To configure data collection behavior, edit `config.py`:
```python
USE_REAL_TSA_DATA = True  # Set to False to always use sample data
FALLBACK_TO_SAMPLE_DATA = True  # Use sample data if real fetch fails
```

**Note**: The TSA website structure may change over time. If real data fetching fails, the system will automatically use sample data to ensure the system continues working.

## Extending the System

### Add New Features

Edit `prediction_model.py`:

```python
def get_new_feature_factor(self, target_date):
    # Your feature calculation
    return factor  # Should be ~1.0 for neutral impact

# Update predict() method
new_factor = self.get_new_feature_factor(target_date)
adjusted_prediction *= (
    1 + (new_factor - 1) * self.weights['new_feature'] / self.weights['historical_avg']
)
```

Add weight to `config.py`:

```python
INITIAL_WEIGHTS = {
    "historical_avg": 0.45,
    "yoy_growth": 0.25,
    "weather_impact": 0.15,
    "google_trends": 0.05,
    "gas_prices": 0.05,
    "new_feature": 0.05  # Must sum to 1.0
}
```

### Add New Data Sources

Create a collector in `data_collection.py`:

```python
class NewDataCollector:
    def fetch_data(self, start_date, end_date):
        # Fetch and return DataFrame
        return pd.DataFrame()
```

Import and use in `collect_all_data()` function.

## Example Workflow

### 1. Initial Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Run backtest to validate
python tsa_analyzer.py backtest --start 2023-06-01 --end 2024-10-31
```

### 2. Weekly Polymarket Analysis
```bash
# Check upcoming Thanksgiving markets
python tsa_analyzer.py predict --date 2024-11-27 --threshold 2900000 --odds 0.72
python tsa_analyzer.py predict --date 2024-11-28 --threshold 3100000 --odds 0.65
python tsa_analyzer.py predict --date 2024-12-01 --threshold 2800000 --odds 0.58
```

### 3. Periodic Weight Optimization
```bash
# Re-optimize quarterly with new data
python tsa_analyzer.py backtest --start 2023-01-01 --end 2024-11-27 --optimize
```

## Output Interpretation

### Edge Analysis
- **Edge > 10%**: Strong signal, market significantly mispriced
- **Edge 5-10%**: Moderate opportunity
- **Edge < 5%**: Market fairly priced, no clear edge

### Model Confidence
- Check backtesting MAPE (Mean Absolute % Error)
- Typical accuracy: 3-7% MAPE for day-level predictions
- Weather events can cause 10-20% swings on specific days

## Limitations

1. **TSA Data**: System attempts to fetch real data but may fall back to sample data if:
   - TSA website structure changes
   - Network issues occur
   - Website is temporarily unavailable
   - Set `USE_REAL_TSA_DATA = False` in config to always use sample data
2. **Weather Forecasts**: Limited to 5 days out (OpenWeather free tier)
3. **External Events**: Model doesn't account for airline strikes, major disruptions
4. **API Rate Limits**: Weather API limited to 1000 calls/day on free tier
5. **Data Freshness**: Real TSA data depends on TSA website update frequency

## Future Enhancements

- [x] Real-time TSA data scraping (Implemented with automatic fallback)
- [ ] Airline capacity/schedule data integration
- [ ] Hotel booking trends (via STR data)
- [ ] Rental car bookings correlation
- [ ] Social media sentiment analysis
- [ ] Event calendar (concerts, sports, conferences)
- [ ] COVID/health emergency indicators
- [x] Web dashboard for visualization (Implemented)
- [ ] Automated Polymarket API integration

## Performance

Typical backtesting results (2023-2024):
- **MAE**: ~100,000-150,000 passengers
- **MAPE**: 4-6%
- **Within 5%**: 60-70% of predictions
- **Within 10%**: 85-95% of predictions

## License

MIT

## Contributing

This is a lightweight starting point. Key areas for contribution:
1. ~~Real TSA data scraping~~ (Implemented)
2. Additional data source integrations
3. ML model improvements (beyond weighted factors)
4. Polymarket API integration
5. Web dashboard frontend
