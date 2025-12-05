#!/usr/bin/env python3
"""
Web interface for TSA Prediction Analysis
"""

from flask import Flask, render_template, request, jsonify
import pandas as pd
from datetime import datetime, timedelta
from scipy import stats
import sys

from data_collection import (
    WeatherCollector,
    GoogleTrendsCollector,
    collect_all_data
)
from prediction_model import TSAPredictionModel
import config

app = Flask(__name__)


def format_number(num):
    """Format large numbers with commas"""
    return f"{int(num):,}"


@app.route('/')
def index():
    """Main page with input forms"""
    return render_template('index.html', 
                          default_weights=config.INITIAL_WEIGHTS,
                          default_api_key=config.OPENWEATHER_API_KEY,
                          google_trends_enabled=config.GOOGLE_TRENDS_ENABLED)


@app.route('/api/predict', methods=['POST'])
def predict():
    """API endpoint for making predictions"""
    try:
        data = request.json
        
        # Extract parameters
        target_date_str = data.get('date')
        threshold = float(data.get('threshold', 0))
        current_odds = float(data.get('odds', 0))
        question = data.get('question', 'Custom prediction')
        
        # Optional: custom weights
        custom_weights = data.get('weights')
        if custom_weights:
            weights = {
                'historical_avg': float(custom_weights.get('historical_avg', 0.50)),
                'yoy_growth': float(custom_weights.get('yoy_growth', 0.25)),
                'weather_impact': float(custom_weights.get('weather_impact', 0.15)),
                'google_trends': float(custom_weights.get('google_trends', 0.05)),
                'gas_prices': float(custom_weights.get('gas_prices', 0.05))
            }
            # Normalize to sum to 1.0
            total = sum(weights.values())
            weights = {k: v/total for k, v in weights.items()}
        else:
            weights = config.INITIAL_WEIGHTS.copy()
        
        # Optional: API keys
        api_key = data.get('openweather_api_key') or config.OPENWEATHER_API_KEY
        google_trends_enabled = data.get('google_trends_enabled', config.GOOGLE_TRENDS_ENABLED)
        
        # Parse date
        target_date = pd.to_datetime(target_date_str)
        
        # Collect data
        data_dict = collect_all_data()
        is_real_data = data_dict.get('is_real_tsa_data', False)
        
        # Initialize model with custom weights
        model = TSAPredictionModel(weights=weights)
        model.load_data(data_dict['tsa'], data_dict['gas'])
        
        # Get weather impact (optional)
        weather_impact = 0
        weather_description = "Not available"
        if api_key:
            try:
                weather_collector = WeatherCollector(api_key=api_key)
                weather_impact = weather_collector.get_aggregate_weather_impact(target_date)
                weather_description = f"Weather Impact Score: {weather_impact:.2f} (0=clear, 1=severe)"
            except Exception as e:
                weather_description = f"Error fetching weather: {str(e)}"
        
        # Get Google Trends (optional)
        trends_score = 0.5
        trends_description = "Not available"
        if google_trends_enabled:
            try:
                trends_collector = GoogleTrendsCollector()
                trends_score = trends_collector.get_travel_interest(
                    target_date - timedelta(days=14),
                    target_date
                )
                trends_description = f"Google Trends Score: {trends_score:.2f} (0.5=baseline)"
            except Exception as e:
                trends_description = f"Error fetching trends: {str(e)}"
        
        # Make prediction
        result = model.predict(target_date, weather_impact, trends_score)
        
        if not result:
            return jsonify({'error': 'Unable to make prediction'}), 400
        
        prediction = result['prediction']
        components = result['components']
        
        # Probability calculation
        diff_from_threshold = prediction - threshold
        pct_diff = (diff_from_threshold / threshold) * 100
        
        # Simple probability estimate based on historical variance
        std_dev = 150_000  # Approximate standard deviation
        z_score = diff_from_threshold / std_dev
        model_probability = stats.norm.cdf(z_score)
        
        # Edge calculation
        edge = model_probability - current_odds
        
        # Recommendation
        if abs(edge) > 0.10:
            if edge > 0:
                recommendation = "Strong BUY signal (model much higher than market)"
                recommendation_type = "buy"
            else:
                recommendation = "Strong SELL signal (model much lower than market)"
                recommendation_type = "sell"
        elif abs(edge) > 0.05:
            if edge > 0:
                recommendation = "Moderate BUY signal"
                recommendation_type = "buy"
            else:
                recommendation = "Moderate SELL signal"
                recommendation_type = "sell"
        else:
            recommendation = "Market fairly priced"
            recommendation_type = "hold"
        
        return jsonify({
            'success': True,
            'target_date': target_date.strftime('%Y-%m-%d (%A)'),
            'threshold': format_number(threshold),
            'current_odds': f"{current_odds:.1%}",
            'question': question,
            'prediction': {
                'value': format_number(prediction),
                'raw': prediction
            },
            'components': {
                'historical_avg': format_number(components['historical_avg']),
                'yoy_factor': f"{components['yoy_factor']:.3f}",
                'weather_factor': f"{components['weather_factor']:.3f}",
                'trends_factor': f"{components['trends_factor']:.3f}",
                'gas_factor': f"{components['gas_factor']:.3f}"
            },
            'analysis': {
                'diff_from_threshold': format_number(abs(diff_from_threshold)),
                'pct_diff': f"{pct_diff:+.1f}%",
                'direction': 'ABOVE' if diff_from_threshold > 0 else 'BELOW',
                'model_probability': f"{model_probability:.1%}",
                'edge': f"{edge:+.1%}",
                'recommendation': recommendation,
                'recommendation_type': recommendation_type
            },
            'data_sources': {
                'weather': weather_description,
                'trends': trends_description,
                'tsa_data_type': 'Real TSA Data' if is_real_data else 'Sample/Simulated Data'
            },
            'weights_used': weights,
            'is_real_tsa_data': is_real_data
        })
    
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/backtest', methods=['POST'])
def backtest():
    """API endpoint for backtesting"""
    try:
        data = request.json
        
        # Extract parameters
        start_date_str = data.get('start_date')
        end_date_str = data.get('end_date')
        optimize = data.get('optimize', False)
        
        # Optional: custom weights
        custom_weights = data.get('weights')
        if custom_weights:
            weights = {
                'historical_avg': float(custom_weights.get('historical_avg', 0.50)),
                'yoy_growth': float(custom_weights.get('yoy_growth', 0.25)),
                'weather_impact': float(custom_weights.get('weather_impact', 0.15)),
                'google_trends': float(custom_weights.get('google_trends', 0.05)),
                'gas_prices': float(custom_weights.get('gas_prices', 0.05))
            }
            # Normalize to sum to 1.0
            total = sum(weights.values())
            weights = {k: v/total for k, v in weights.items()}
        else:
            weights = config.INITIAL_WEIGHTS.copy()
        
        # Parse dates
        start_date = pd.to_datetime(start_date_str)
        end_date = pd.to_datetime(end_date_str)
        
        # Collect data
        data_dict = collect_all_data()
        is_real_data = data_dict.get('is_real_tsa_data', False)
        
        # Initialize model
        model = TSAPredictionModel(weights=weights)
        model.load_data(data_dict['tsa'], data_dict['gas'])
        
        if optimize:
            model.optimize_weights(start_date, end_date, iterations=100)
        
        # Run backtest
        results = model.backtest(start_date, end_date)
        
        if not results:
            return jsonify({'error': 'Backtesting failed'}), 400
        
        metrics = results['metrics']
        results_df = results['results']
        
        # Prepare sample predictions (last 10 days)
        sample = results_df.tail(10)
        sample_predictions = []
        for _, row in sample.iterrows():
            sample_predictions.append({
                'date': row['date'].strftime('%Y-%m-%d (%a)'),
                'actual': format_number(row['actual']),
                'predicted': format_number(row['predicted']),
                'error': format_number(row['error']),
                'pct_error': f"{row['pct_error']:+.2f}%"
            })
        
        return jsonify({
            'success': True,
            'period': {
                'start': start_date.strftime('%Y-%m-%d'),
                'end': end_date.strftime('%Y-%m-%d'),
                'sample_size': len(results_df)
            },
            'metrics': {
                'mae': format_number(metrics['mae']),
                'rmse': format_number(metrics['rmse']),
                'mape': f"{metrics['mape']:.2f}%",
                'within_5pct': f"{metrics['within_5pct']:.1f}%",
                'within_10pct': f"{metrics['within_10pct']:.1f}%"
            },
            'weights': {k: f"{v:.3f}" for k, v in results['weights'].items()},
            'sample_predictions': sample_predictions,
            'is_real_tsa_data': is_real_data,
            'tsa_data_type': 'Real TSA Data' if is_real_data else 'Sample/Simulated Data'
        })
    
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


if __name__ == '__main__':
    import os
    import sys
    
    # Get port from environment variable or command line argument, default to 5001
    port = int(os.environ.get('PORT', 5001))
    
    # Check for port argument from command line
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Invalid port number: {sys.argv[1]}. Using default port 5001.")
    
    print(f"\n{'='*70}")
    print(f"Starting TSA Prediction Analysis Web Interface")
    print(f"{'='*70}")
    print(f"Server running at: http://localhost:{port}")
    print(f"Press CTRL+C to stop the server")
    print(f"{'='*70}\n")
    
    app.run(debug=True, host='0.0.0.0', port=port)

