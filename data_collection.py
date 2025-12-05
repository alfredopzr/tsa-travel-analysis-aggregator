"""
Data collection module for TSA prediction system
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime, timedelta
import json
import time
import re
from pytrends.request import TrendReq
import config


class TSADataCollector:
    """Collect TSA checkpoint data"""
    
    def __init__(self):
        self.base_url = config.TSA_DATA_URL
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    def fetch_historical_data(self):
        """
        Scrape TSA historical checkpoint data from their website
        Returns DataFrame with dates and passenger counts
        """
        print("Attempting to fetch real TSA data from website...")
        
        try:
            # Try fetching from TSA website
            response = requests.get(self.base_url, headers=self.headers, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            data = []
            
            # Method 1: Look for tables
            tables = soup.find_all('table')
            if tables:
                print(f"Found {len(tables)} table(s) on TSA website")
                for table in tables:
                    rows = table.find_all('tr')
                    if len(rows) > 1:  # Has header + data
                        for row in rows[1:]:  # Skip header
                            cols = row.find_all(['td', 'th'])
                            if len(cols) >= 2:
                                date_str = cols[0].get_text(strip=True)
                                count_str = cols[1].get_text(strip=True).replace(',', '').replace('$', '')
                                
                                # Try to parse date and count
                                try:
                                    # Try various date formats
                                    date = pd.to_datetime(date_str, errors='coerce')
                                    if pd.isna(date):
                                        # Try alternative formats
                                        for fmt in ['%m/%d/%Y', '%Y-%m-%d', '%B %d, %Y', '%b %d, %Y']:
                                            try:
                                                date = pd.to_datetime(date_str, format=fmt)
                                                break
                                            except:
                                                continue
                                    
                                    if pd.isna(date):
                                        continue
                                    
                                    # Parse passenger count
                                    count = int(count_str)
                                    if count > 0:  # Valid count
                                        data.append({'date': date, 'passengers': count})
                                except (ValueError, AttributeError) as e:
                                    continue
            
            # Method 2: Look for CSV download links
            if not data:
                print("No table data found, looking for CSV download links...")
                csv_links = soup.find_all('a', href=True)
                for link in csv_links:
                    href = link.get('href', '')
                    if 'csv' in href.lower() or 'download' in href.lower() or 'passenger' in href.lower():
                        csv_url = href if href.startswith('http') else f"{self.base_url.rstrip('/')}/{href.lstrip('/')}"
                        print(f"Found potential CSV link: {csv_url}")
                        try:
                            csv_data = self._fetch_csv_data(csv_url)
                            if not csv_data.empty:
                                data = csv_data.to_dict('records')
                                break
                        except Exception as e:
                            print(f"Could not fetch CSV from {csv_url}: {e}")
                            continue
            
            # Method 3: Look for data in divs or other structures
            if not data:
                print("Trying alternative parsing methods...")
                # Look for date and number patterns in the page
                import re
                text = soup.get_text()
                # Pattern: dates followed by numbers (potential passenger counts)
                date_pattern = r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
                matches = re.finditer(date_pattern, text)
                for match in matches:
                    # Try to find nearby numbers that could be passenger counts
                    start = max(0, match.start() - 50)
                    end = min(len(text), match.end() + 50)
                    context = text[start:end]
                    numbers = re.findall(r'\d{1,3}(?:,\d{3})*', context)
                    if numbers:
                        try:
                            date = pd.to_datetime(match.group(1), errors='coerce')
                            if not pd.isna(date):
                                # Find the largest number in context (likely passenger count)
                                for num_str in numbers:
                                    num = int(num_str.replace(',', ''))
                                    if 1_000_000 <= num <= 5_000_000:  # Reasonable range for daily TSA passengers
                                        data.append({'date': date, 'passengers': num})
                                        break
                        except:
                            continue
            
            if data:
                df = pd.DataFrame(data)
                # Remove duplicates and sort
                df = df.drop_duplicates(subset=['date'])
                df = df.sort_values('date')
                df = df.reset_index(drop=True)
                
                # Validate data
                if len(df) > 0:
                    print(f"Successfully fetched {len(df)} records of real TSA data")
                    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
                    return df
                else:
                    print("Warning: Fetched data but no valid records found")
                    return pd.DataFrame()
            else:
                print("Warning: Could not extract data from TSA website")
                return pd.DataFrame()
        
        except requests.exceptions.RequestException as e:
            print(f"Network error fetching TSA data: {e}")
            return pd.DataFrame()
        except Exception as e:
            print(f"Error fetching TSA data: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()
    
    def _fetch_csv_data(self, csv_url):
        """Fetch and parse CSV data from URL"""
        try:
            response = requests.get(csv_url, headers=self.headers, timeout=15)
            response.raise_for_status()
            
            # Try to read CSV
            from io import StringIO
            csv_content = StringIO(response.text)
            df = pd.read_csv(csv_content)
            
            # Look for date and passenger columns
            date_col = None
            passenger_col = None
            
            for col in df.columns:
                col_lower = col.lower()
                if 'date' in col_lower:
                    date_col = col
                elif 'passenger' in col_lower or 'count' in col_lower or 'volume' in col_lower:
                    passenger_col = col
            
            if date_col and passenger_col:
                df['date'] = pd.to_datetime(df[date_col], errors='coerce')
                df['passengers'] = pd.to_numeric(df[passenger_col], errors='coerce')
                df = df[['date', 'passengers']].dropna()
                return df
            
            return pd.DataFrame()
        except Exception as e:
            print(f"Error fetching CSV: {e}")
            return pd.DataFrame()
    
    def get_sample_historical_data(self):
        """
        Generate sample historical data for testing
        Real implementation should fetch from TSA website or stored CSV
        """
        dates = pd.date_range(start='2019-01-01', end='2024-11-27', freq='D')
        
        # Simulate TSA passenger volumes with realistic patterns
        base = 2_000_000
        data = []
        
        for date in dates:
            # Day of week effect
            dow_effect = 1.0
            if date.dayofweek == 4:  # Friday
                dow_effect = 1.15
            elif date.dayofweek == 6:  # Sunday
                dow_effect = 1.20
            elif date.dayofweek == 1:  # Tuesday
                dow_effect = 0.85
            elif date.dayofweek == 2:  # Wednesday
                dow_effect = 0.85
            
            # Holiday effects (simplified)
            if date.month == 11 and 20 <= date.day <= 30:  # Thanksgiving week
                dow_effect *= 1.4
            elif date.month == 12 and 20 <= date.day <= 31:  # Christmas
                dow_effect *= 1.35
            elif date.month == 7 and date.day == 4:  # July 4
                dow_effect *= 1.25
            
            # Year-over-year growth (except 2020 pandemic)
            year_factor = 1.0
            if date.year == 2020:
                year_factor = 0.4  # Pandemic drop
            elif date.year == 2021:
                year_factor = 0.7
            elif date.year == 2022:
                year_factor = 0.95
            elif date.year == 2023:
                year_factor = 1.05
            elif date.year == 2024:
                year_factor = 1.08
            
            passengers = int(base * dow_effect * year_factor)
            data.append({'date': date, 'passengers': passengers})
        
        return pd.DataFrame(data)


class WeatherCollector:
    """Collect weather forecasts for major airports"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or config.OPENWEATHER_API_KEY
        self.base_url = "http://api.openweathermap.org/data/2.5/forecast"
    
    def get_weather_forecast(self, lat, lon, days=5):
        """
        Get weather forecast for specific coordinates
        Returns dict with weather conditions
        """
        if not self.api_key:
            return {"severity_score": 0, "description": "No API key"}
        
        try:
            params = {
                'lat': lat,
                'lon': lon,
                'appid': self.api_key,
                'units': 'imperial'
            }
            
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # Analyze forecast for severe weather
            severity_score = 0
            conditions = []
            
            for forecast in data.get('list', [])[:days * 8]:  # 8 forecasts per day
                weather = forecast['weather'][0]
                main = weather['main'].lower()
                
                if 'snow' in main or 'blizzard' in main:
                    severity_score += 3
                    conditions.append('snow')
                elif 'rain' in main or 'storm' in main:
                    severity_score += 1
                    conditions.append('rain')
                elif 'fog' in main or 'mist' in main:
                    severity_score += 0.5
                    conditions.append('fog')
            
            return {
                'severity_score': min(severity_score / 10, 1.0),  # Normalize to 0-1
                'conditions': list(set(conditions)),
                'description': ', '.join(set(conditions)) if conditions else 'clear'
            }
        
        except Exception as e:
            print(f"Error fetching weather: {e}")
            return {"severity_score": 0, "description": "Error"}
    
    def get_aggregate_weather_impact(self, target_date):
        """
        Get weighted weather impact across all major airports
        Returns float 0-1 (0 = no impact, 1 = severe impact)
        """
        total_impact = 0
        
        for airport, coords in config.AIRPORT_COORDS.items():
            weight = config.MAJOR_AIRPORTS.get(airport, {}).get('weight', 0.05)
            weather = self.get_weather_forecast(coords[0], coords[1])
            total_impact += weather['severity_score'] * weight
            
            # Add small delay to respect API rate limits
            time.sleep(0.1)
        
        return total_impact


class GoogleTrendsCollector:
    """Collect Google Trends data for travel-related searches"""
    
    def __init__(self):
        self.pytrends = TrendReq(hl='en-US', tz=360) if config.GOOGLE_TRENDS_ENABLED else None
    
    def get_travel_interest(self, start_date, end_date):
        """
        Get Google Trends interest for travel-related keywords
        Returns normalized interest score 0-1
        """
        if not self.pytrends:
            return 0.5
        
        try:
            keywords = ['flights', 'tsa wait times', 'airport']
            
            # Build timeframe string
            timeframe = f"{start_date.strftime('%Y-%m-%d')} {end_date.strftime('%Y-%m-%d')}"
            
            self.pytrends.build_payload(keywords, timeframe=timeframe, geo='US')
            trends_data = self.pytrends.interest_over_time()
            
            if trends_data.empty:
                return 0.5
            
            # Average the interest across keywords and normalize
            avg_interest = trends_data[keywords].mean(axis=1).mean()
            return avg_interest / 100.0  # Normalize to 0-1
        
        except Exception as e:
            print(f"Error fetching Google Trends: {e}")
            return 0.5


class GasPriceCollector:
    """Collect gas price data"""
    
    def get_current_gas_price(self):
        """
        Get current national average gas price
        Returns price per gallon or None
        """
        try:
            # In production, you'd fetch from EIA API or scrape AAA website
            # For now, return a sample value
            # Real implementation: https://www.eia.gov/opendata/
            return 3.25  # Sample current price
        
        except Exception as e:
            print(f"Error fetching gas prices: {e}")
            return None
    
    def get_historical_gas_prices(self):
        """
        Get historical gas price data
        Returns DataFrame with dates and prices
        """
        # Sample historical data - in production, fetch from EIA
        dates = pd.date_range(start='2019-01-01', end='2024-11-27', freq='W')
        
        # Simulate gas prices with realistic trends
        base_price = 2.50
        prices = []
        
        for date in dates:
            # Add some variation
            if date.year == 2020:
                price = base_price * 0.8  # Pandemic drop
            elif date.year == 2022:
                price = base_price * 1.6  # Post-pandemic spike
            elif date.year == 2023:
                price = base_price * 1.3
            else:
                price = base_price * 1.1
            
            prices.append({'date': date, 'gas_price': price})
        
        return pd.DataFrame(prices)


def collect_all_data(use_real_data=None, fallback_to_sample=None):
    """
    Main function to collect all data sources
    Returns dict with all collected data
    
    Args:
        use_real_data: If True, attempt to fetch real TSA data first (defaults to config.USE_REAL_TSA_DATA)
        fallback_to_sample: If True, use sample data if real data fetch fails (defaults to config.FALLBACK_TO_SAMPLE_DATA)
    """
    # Use config defaults if not specified
    if use_real_data is None:
        use_real_data = config.USE_REAL_TSA_DATA
    if fallback_to_sample is None:
        fallback_to_sample = config.FALLBACK_TO_SAMPLE_DATA
    
    print("Collecting TSA historical data...")
    tsa_collector = TSADataCollector()
    tsa_data = pd.DataFrame()
    is_real_data = False
    
    if use_real_data:
        tsa_data = tsa_collector.fetch_historical_data()
        
        # Validate fetched data
        if tsa_data.empty or len(tsa_data) < 10:
            print("Warning: Real TSA data fetch returned insufficient data")
            if fallback_to_sample:
                print("Falling back to sample data...")
                tsa_data = tsa_collector.get_sample_historical_data()
                is_real_data = False
            else:
                raise ValueError("Could not fetch real TSA data and fallback is disabled")
        else:
            print(f"✓ Successfully using real TSA data: {len(tsa_data)} records")
            print(f"  Date range: {tsa_data['date'].min().strftime('%Y-%m-%d')} to {tsa_data['date'].max().strftime('%Y-%m-%d')}")
            is_real_data = True
    else:
        print("Using sample TSA data (use_real_data=False in config)")
        tsa_data = tsa_collector.get_sample_historical_data()
        is_real_data = False
    
    print("Collecting gas price data...")
    gas_collector = GasPriceCollector()
    gas_data = gas_collector.get_historical_gas_prices()
    
    print("Data collection complete.")
    
    return {
        'tsa': tsa_data,
        'gas': gas_data,
        'is_real_tsa_data': is_real_data
    }


if __name__ == "__main__":
    data = collect_all_data()
    print(f"\nTSA data shape: {data['tsa'].shape}")
    print(f"Gas data shape: {data['gas'].shape}")
    print("\nSample TSA data:")
    print(data['tsa'].tail())
