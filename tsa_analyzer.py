#!/usr/bin/env python3
"""
Main CLI for TSA Prediction Analysis
"""

import argparse
import pandas as pd
from datetime import datetime, timedelta
from tabulate import tabulate
import sys

from data_collection import (
    TSADataCollector, 
    WeatherCollector, 
    GoogleTrendsCollector,
    GasPriceCollector,
    collect_all_data
)
from prediction_model import TSAPredictionModel
import config


def format_number(num):
    """Format large numbers with commas"""
    return f"{int(num):,}"


def analyze_polymarket_prediction(market_question, threshold, target_date, current_odds):
    """
    Analyze a Polymarket prediction question
    
    Args:
        market_question: String describing the market
        threshold: Passenger threshold for the bet (e.g., 3.1 million)
        target_date: Date to predict
        current_odds: Current Polymarket odds (0-1)
    """
    print(f"\n{'='*70}")
    print(f"POLYMARKET ANALYSIS: {market_question}")
    print(f"{'='*70}\n")
    
    print(f"Target Date: {target_date.strftime('%Y-%m-%d (%A)')}")
    print(f"Threshold: {format_number(threshold)} passengers")
    print(f"Current Polymarket Odds: {current_odds:.1%}")
    print(f"\n{'-'*70}\n")
    
    # Collect data
    print("Loading historical data...")
    data = collect_all_data()
    
    # Initialize model
    model = TSAPredictionModel()
    model.load_data(data['tsa'], data['gas'])
    
    # Get weather impact (optional)
    weather_impact = 0
    if config.OPENWEATHER_API_KEY:
        print("Fetching weather forecast...")
        weather_collector = WeatherCollector()
        weather_impact = weather_collector.get_aggregate_weather_impact(target_date)
        print(f"Weather Impact Score: {weather_impact:.2f} (0=clear, 1=severe)")
    
    # Get Google Trends (optional)
    trends_score = 0.5
    if config.GOOGLE_TRENDS_ENABLED:
        print("Fetching Google Trends...")
        trends_collector = GoogleTrendsCollector()
        trends_score = trends_collector.get_travel_interest(
            target_date - timedelta(days=14),
            target_date
        )
        print(f"Google Trends Score: {trends_score:.2f} (0.5=baseline)")
    
    print(f"\n{'-'*70}\n")
    
    # Make prediction
    result = model.predict(target_date, weather_impact, trends_score)
    
    if not result:
        print("ERROR: Unable to make prediction")
        return
    
    prediction = result['prediction']
    components = result['components']
    
    # Display prediction
    print("PREDICTION BREAKDOWN:")
    print(f"  Historical Average:  {format_number(components['historical_avg'])} passengers")
    print(f"  YoY Growth Factor:   {components['yoy_factor']:.3f}")
    print(f"  Weather Factor:      {components['weather_factor']:.3f}")
    print(f"  Trends Factor:       {components['trends_factor']:.3f}")
    print(f"  Gas Price Factor:    {components['gas_factor']:.3f}")
    print(f"\n  FINAL PREDICTION:    {format_number(prediction)} passengers")
    print(f"\n{'-'*70}\n")
    
    # Probability calculation
    diff_from_threshold = prediction - threshold
    pct_diff = (diff_from_threshold / threshold) * 100
    
    # Simple probability estimate based on historical variance
    # In production, you'd calculate this from historical prediction errors
    std_dev = 150_000  # Approximate standard deviation
    
    # Z-score
    from scipy import stats
    z_score = diff_from_threshold / std_dev
    model_probability = stats.norm.cdf(z_score)
    
    print("ANALYSIS:")
    print(f"  Prediction vs Threshold: {format_number(abs(diff_from_threshold))} passengers")
    if diff_from_threshold > 0:
        print(f"  Direction: {pct_diff:+.1f}% ABOVE threshold")
    else:
        print(f"  Direction: {pct_diff:+.1f}% BELOW threshold")
    
    print(f"\n  Model Probability (>{format_number(threshold)}): {model_probability:.1%}")
    print(f"  Polymarket Odds: {current_odds:.1%}")
    
    # Edge calculation
    edge = model_probability - current_odds
    print(f"\n  EDGE: {edge:+.1%}")
    
    if abs(edge) > 0.10:
        if edge > 0:
            print(f"  ⚠️  Strong BUY signal (model much higher than market)")
        else:
            print(f"  ⚠️  Strong SELL signal (model much lower than market)")
    elif abs(edge) > 0.05:
        if edge > 0:
            print(f"  → Moderate BUY signal")
        else:
            print(f"  → Moderate SELL signal")
    else:
        print(f"  ✓ Market fairly priced")
    
    print(f"\n{'='*70}\n")


def backtest_model(start_date, end_date, optimize=False):
    """Run backtesting on the model"""
    print(f"\n{'='*70}")
    print("MODEL BACKTESTING")
    print(f"{'='*70}\n")
    
    # Collect data
    print("Loading historical data...")
    data = collect_all_data()
    
    # Initialize model
    model = TSAPredictionModel()
    model.load_data(data['tsa'], data['gas'])
    
    if optimize:
        print("\nOptimizing model weights...\n")
        model.optimize_weights(start_date, end_date, iterations=100)
    
    # Run backtest
    results = model.backtest(start_date, end_date)
    
    if not results:
        print("ERROR: Backtesting failed")
        return
    
    metrics = results['metrics']
    
    print(f"\nBacktest Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    print(f"Sample Size: {len(results['results'])} days")
    print(f"\n{'-'*70}\n")
    
    print("MODEL PERFORMANCE:")
    print(f"  Mean Absolute Error:  {format_number(metrics['mae'])} passengers")
    print(f"  Root Mean Squared Error: {format_number(metrics['rmse'])} passengers")
    print(f"  Mean Absolute % Error: {metrics['mape']:.2f}%")
    print(f"\n  Accuracy within 5%:  {metrics['within_5pct']:.1f}% of predictions")
    print(f"  Accuracy within 10%: {metrics['within_10pct']:.1f}% of predictions")
    
    print(f"\n{'-'*70}\n")
    
    print("FEATURE WEIGHTS:")
    for feature, weight in results['weights'].items():
        print(f"  {feature:20s}: {weight:.3f}")
    
    # Show sample predictions
    print(f"\n{'-'*70}\n")
    print("SAMPLE PREDICTIONS (last 10 days):")
    sample = results['results'].tail(10)
    
    table_data = []
    for _, row in sample.iterrows():
        table_data.append([
            row['date'].strftime('%Y-%m-%d (%a)'),
            format_number(row['actual']),
            format_number(row['predicted']),
            format_number(row['error']),
            f"{row['pct_error']:+.2f}%"
        ])
    
    print(tabulate(
        table_data,
        headers=['Date', 'Actual', 'Predicted', 'Error', '% Error'],
        tablefmt='simple'
    ))
    
    print(f"\n{'='*70}\n")


def main():
    parser = argparse.ArgumentParser(
        description='TSA Prediction Analysis for Polymarket',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze a Polymarket question
  python tsa_analyzer.py predict --date 2024-11-28 --threshold 3100000 --odds 0.65
  
  # Run backtesting
  python tsa_analyzer.py backtest --start 2023-01-01 --end 2024-11-01
  
  # Optimize weights and backtest
  python tsa_analyzer.py backtest --start 2023-01-01 --end 2024-11-01 --optimize
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Predict command
    predict_parser = subparsers.add_parser('predict', help='Analyze a prediction')
    predict_parser.add_argument('--date', required=True, help='Target date (YYYY-MM-DD)')
    predict_parser.add_argument('--threshold', type=float, required=True, 
                                help='Passenger threshold (e.g., 3100000)')
    predict_parser.add_argument('--odds', type=float, required=True,
                                help='Current Polymarket odds (0-1, e.g., 0.65)')
    predict_parser.add_argument('--question', default='Custom prediction',
                                help='Market question description')
    
    # Backtest command
    backtest_parser = subparsers.add_parser('backtest', help='Backtest the model')
    backtest_parser.add_argument('--start', required=True, 
                                 help='Start date (YYYY-MM-DD)')
    backtest_parser.add_argument('--end', required=True,
                                 help='End date (YYYY-MM-DD)')
    backtest_parser.add_argument('--optimize', action='store_true',
                                 help='Optimize model weights')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    try:
        if args.command == 'predict':
            target_date = pd.to_datetime(args.date)
            analyze_polymarket_prediction(
                args.question,
                args.threshold,
                target_date,
                args.odds
            )
        
        elif args.command == 'backtest':
            start_date = pd.to_datetime(args.start)
            end_date = pd.to_datetime(args.end)
            backtest_model(start_date, end_date, args.optimize)
    
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
