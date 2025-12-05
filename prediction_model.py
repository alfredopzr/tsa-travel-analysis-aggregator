"""
Prediction model with weighted features and backtesting
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.metrics import mean_absolute_error, mean_squared_error
import config


class TSAPredictionModel:
    """
    Weighted prediction model for TSA passenger volumes
    """
    
    def __init__(self, weights=None):
        self.weights = weights or config.INITIAL_WEIGHTS.copy()
        self.historical_data = None
        self.gas_data = None
    
    def load_data(self, tsa_df, gas_df):
        """Load historical data for predictions"""
        self.historical_data = tsa_df.copy()
        self.historical_data['date'] = pd.to_datetime(self.historical_data['date'])
        self.historical_data = self.historical_data.sort_values('date')
        
        self.gas_data = gas_df.copy()
        self.gas_data['date'] = pd.to_datetime(self.gas_data['date'])
    
    def get_historical_average(self, target_date, lookback_years=3):
        """
        Get historical average for same day-of-week and week-of-year
        """
        if self.historical_data is None:
            return None
        
        target_dow = target_date.dayofweek
        target_week = target_date.isocalendar()[1]
        
        # Find similar dates (same week of year, same day of week, within lookback period)
        mask = (
            (self.historical_data['date'].dt.dayofweek == target_dow) &
            (self.historical_data['date'].dt.isocalendar().week == target_week) &
            (self.historical_data['date'] < target_date) &
            (self.historical_data['date'] >= target_date - timedelta(days=365 * lookback_years))
        )
        
        similar_dates = self.historical_data[mask]
        
        if similar_dates.empty:
            # Fallback to same day of week average
            mask = (
                (self.historical_data['date'].dt.dayofweek == target_dow) &
                (self.historical_data['date'] < target_date)
            )
            similar_dates = self.historical_data[mask]
        
        if similar_dates.empty:
            return self.historical_data['passengers'].mean()
        
        return similar_dates['passengers'].mean()
    
    def get_yoy_growth_factor(self, target_date):
        """
        Calculate year-over-year growth trend
        """
        if self.historical_data is None:
            return 1.0
        
        # Get data from same period last year
        last_year = target_date - timedelta(days=365)
        window = timedelta(days=7)
        
        current_period_mask = (
            (self.historical_data['date'] >= target_date - window) &
            (self.historical_data['date'] < target_date)
        )
        
        last_year_mask = (
            (self.historical_data['date'] >= last_year - window) &
            (self.historical_data['date'] < last_year)
        )
        
        current_avg = self.historical_data[current_period_mask]['passengers'].mean()
        last_year_avg = self.historical_data[last_year_mask]['passengers'].mean()
        
        if pd.isna(current_avg) or pd.isna(last_year_avg) or last_year_avg == 0:
            return 1.03  # Default 3% growth
        
        growth_factor = current_avg / last_year_avg
        
        # Cap extreme values
        return max(0.8, min(1.3, growth_factor))
    
    def get_weather_factor(self, target_date, weather_impact=None):
        """
        Convert weather impact to passenger factor
        weather_impact: 0-1 severity score (0 = no impact, 1 = severe)
        """
        if weather_impact is None:
            weather_impact = 0  # Assume no impact if not provided
        
        # Severe weather reduces travel
        # 0 impact = 1.0 factor (no change)
        # 1 impact = 0.85 factor (15% reduction)
        return 1.0 - (weather_impact * 0.15)
    
    def get_trends_factor(self, trends_score=None):
        """
        Convert Google Trends score to passenger factor
        trends_score: 0-1 normalized interest (0.5 = baseline)
        """
        if trends_score is None:
            trends_score = 0.5  # Baseline
        
        # High search interest = more travel
        # 0.5 baseline = 1.0 factor
        # 1.0 high interest = 1.05 factor
        # 0.0 low interest = 0.95 factor
        return 0.95 + (trends_score * 0.10)
    
    def get_gas_price_factor(self, target_date):
        """
        Calculate gas price impact on air travel
        Higher gas prices → more air travel (people substitute)
        """
        if self.gas_data is None:
            return 1.0
        
        # Get gas price near target date
        closest_date = self.gas_data.iloc[(self.gas_data['date'] - target_date).abs().argsort()[:1]]
        
        if closest_date.empty:
            return 1.0
        
        current_price = closest_date['gas_price'].values[0]
        
        # Get baseline (average price)
        baseline_price = self.gas_data['gas_price'].mean()
        
        # For every $0.50 above baseline, add 2% to air travel
        price_diff = current_price - baseline_price
        factor = 1.0 + (price_diff / 0.50) * 0.02
        
        return max(0.95, min(1.10, factor))
    
    def predict(self, target_date, weather_impact=None, trends_score=None):
        """
        Make a prediction for target_date using weighted features
        
        Returns: dict with prediction and component breakdown
        """
        # Get each component
        historical_avg = self.get_historical_average(target_date)
        yoy_factor = self.get_yoy_growth_factor(target_date)
        weather_factor = self.get_weather_factor(target_date, weather_impact)
        trends_factor = self.get_trends_factor(trends_score)
        gas_factor = self.get_gas_price_factor(target_date)
        
        if historical_avg is None:
            return None
        
        # Apply weighted factors
        base_prediction = historical_avg
        
        # YoY growth adjustment
        adjusted_prediction = base_prediction * (
            1 + (yoy_factor - 1) * self.weights['yoy_growth'] / self.weights['historical_avg']
        )
        
        # Weather impact
        adjusted_prediction *= (
            1 + (weather_factor - 1) * self.weights['weather_impact'] / self.weights['historical_avg']
        )
        
        # Trends impact
        adjusted_prediction *= (
            1 + (trends_factor - 1) * self.weights['google_trends'] / self.weights['historical_avg']
        )
        
        # Gas price impact
        adjusted_prediction *= (
            1 + (gas_factor - 1) * self.weights['gas_prices'] / self.weights['historical_avg']
        )
        
        return {
            'prediction': int(adjusted_prediction),
            'components': {
                'historical_avg': int(historical_avg),
                'yoy_factor': yoy_factor,
                'weather_factor': weather_factor,
                'trends_factor': trends_factor,
                'gas_factor': gas_factor
            }
        }
    
    def backtest(self, start_date, end_date):
        """
        Backtest the model on historical data
        
        Returns: dict with metrics and detailed results
        """
        if self.historical_data is None:
            return None
        
        # Create test set
        test_mask = (
            (self.historical_data['date'] >= start_date) &
            (self.historical_data['date'] <= end_date)
        )
        test_data = self.historical_data[test_mask].copy()
        
        predictions = []
        actuals = []
        dates = []
        
        print(f"Backtesting from {start_date} to {end_date}...")
        
        for idx, row in test_data.iterrows():
            target_date = row['date']
            actual = row['passengers']
            
            # Make prediction (without weather/trends for simplicity in backtest)
            result = self.predict(target_date)
            
            if result is not None:
                predictions.append(result['prediction'])
                actuals.append(actual)
                dates.append(target_date)
        
        if not predictions:
            return None
        
        predictions = np.array(predictions)
        actuals = np.array(actuals)
        
        # Calculate metrics
        mae = mean_absolute_error(actuals, predictions)
        rmse = np.sqrt(mean_squared_error(actuals, predictions))
        mape = np.mean(np.abs((actuals - predictions) / actuals)) * 100
        
        # Calculate accuracy within thresholds
        within_5pct = np.sum(np.abs(predictions - actuals) / actuals <= 0.05) / len(actuals) * 100
        within_10pct = np.sum(np.abs(predictions - actuals) / actuals <= 0.10) / len(actuals) * 100
        
        results_df = pd.DataFrame({
            'date': dates,
            'actual': actuals,
            'predicted': predictions,
            'error': predictions - actuals,
            'pct_error': (predictions - actuals) / actuals * 100
        })
        
        return {
            'metrics': {
                'mae': mae,
                'rmse': rmse,
                'mape': mape,
                'within_5pct': within_5pct,
                'within_10pct': within_10pct
            },
            'results': results_df,
            'weights': self.weights
        }
    
    def optimize_weights(self, start_date, end_date, iterations=50):
        """
        Simple grid search to optimize feature weights
        """
        best_weights = self.weights.copy()
        best_mae = float('inf')
        
        print("Optimizing weights...")
        
        for i in range(iterations):
            # Random perturbation
            test_weights = {
                'historical_avg': np.random.uniform(0.3, 0.7),
                'yoy_growth': np.random.uniform(0.1, 0.4),
                'weather_impact': np.random.uniform(0.05, 0.25),
                'google_trends': np.random.uniform(0.0, 0.15),
                'gas_prices': np.random.uniform(0.0, 0.15)
            }
            
            # Normalize to sum to 1.0
            total = sum(test_weights.values())
            test_weights = {k: v/total for k, v in test_weights.items()}
            
            # Test these weights
            self.weights = test_weights
            result = self.backtest(start_date, end_date)
            
            if result and result['metrics']['mae'] < best_mae:
                best_mae = result['metrics']['mae']
                best_weights = test_weights.copy()
                print(f"  Iteration {i+1}: MAE = {best_mae:.0f}")
        
        self.weights = best_weights
        print(f"\nOptimized weights: {best_weights}")
        return best_weights


if __name__ == "__main__":
    from data_collection import collect_all_data
    
    # Collect data
    data = collect_all_data()
    
    # Initialize model
    model = TSAPredictionModel()
    model.load_data(data['tsa'], data['gas'])
    
    # Backtest
    backtest_start = pd.to_datetime('2023-01-01')
    backtest_end = pd.to_datetime('2024-11-01')
    
    results = model.backtest(backtest_start, backtest_end)
    
    if results:
        print("\nBacktest Results:")
        print(f"MAE: {results['metrics']['mae']:,.0f} passengers")
        print(f"RMSE: {results['metrics']['rmse']:,.0f} passengers")
        print(f"MAPE: {results['metrics']['mape']:.2f}%")
        print(f"Within 5%: {results['metrics']['within_5pct']:.1f}% of predictions")
        print(f"Within 10%: {results['metrics']['within_10pct']:.1f}% of predictions")
