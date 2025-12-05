# TSA Prediction Examples

## Real Polymarket Scenarios

### Example 1: Thanksgiving Week Analysis

**Market Question**: "Will there be >3.1 million TSA travelers on November 28, 2024?"
**Current Odds**: 65%
**Target Date**: Thursday, November 28, 2024 (Thanksgiving Day)

```bash
python tsa_analyzer.py predict \
  --date 2024-11-28 \
  --threshold 3100000 \
  --odds 0.65 \
  --question "Will there be >3.1M TSA travelers on Nov 28?"
```

**Expected Output**:
- Historical average for Thanksgiving Thursday
- YoY growth factor (typically 1.03-1.08 for 2024)
- Weather impact (if forecasts available)
- Final prediction with edge calculation

**Decision Framework**:
- Edge > 15%: Strong opportunity (market significantly mispriced)
- Edge 10-15%: Moderate opportunity
- Edge < 10%: Wait for better odds or skip

---

### Example 2: Sunday Post-Thanksgiving

**Market Question**: "Will there be >2.9 million TSA travelers on December 1, 2024?"
**Current Odds**: 70%
**Target Date**: Sunday, December 1, 2024 (Return travel day)

```bash
python tsa_analyzer.py predict \
  --date 2024-12-01 \
  --threshold 2900000 \
  --odds 0.70 \
  --question "Will there be >2.9M TSA travelers on Dec 1?"
```

**Key Factors**:
- Sundays typically highest volume day of week
- Post-Thanksgiving return surge
- Weather could be critical (early winter storms)

---

### Example 3: Weekly Aggregate Prediction

**Market Question**: "Will there be >16 million TSA passengers November 23-30?"
**Current Odds**: 58%
**Strategy**: Predict each day individually, sum predictions

```bash
# Predict each day in the week
for day in 23 24 25 26 27 28 29 30; do
  python tsa_analyzer.py predict \
    --date 2024-11-${day} \
    --threshold 2000000 \
    --odds 0.50
done

# Manually sum the predictions
# Compare total to 16M threshold
```

---

## Backtesting Strategies

### Strategy 1: Validate Historical Accuracy

Test on last Thanksgiving (2023) to see how model performs:

```bash
python tsa_analyzer.py backtest \
  --start 2023-11-19 \
  --end 2023-12-03
```

Expected metrics:
- MAPE < 10% for good performance
- Check specific holiday predictions

### Strategy 2: Seasonal Validation

Test on summer travel season (high volume, stable weather):

```bash
python tsa_analyzer.py backtest \
  --start 2024-06-01 \
  --end 2024-08-31
```

### Strategy 3: Full Year with Optimization

Get optimized weights for entire dataset:

```bash
python tsa_analyzer.py backtest \
  --start 2023-01-01 \
  --end 2024-10-31 \
  --optimize
```

This will show which features matter most for predictions.

---

## Interpreting Results

### Edge Analysis

**Strong BUY Signal** (Model >> Market):
```
Model Probability: 75%
Polymarket Odds: 45%
EDGE: +30%
```
→ Model thinks event much more likely than market prices

**Strong SELL Signal** (Model << Market):
```
Model Probability: 35%
Polymarket Odds: 70%
EDGE: -35%
```
→ Market is overconfident, model sees lower probability

**Fair Pricing**:
```
Model Probability: 62%
Polymarket Odds: 60%
EDGE: +2%
```
→ Market is reasonably priced, no clear edge

### Component Analysis

Pay attention to individual factors:

1. **Historical Average**: Base expectation (most weight)
2. **YoY Factor**: Growth trends
   - 1.05+ = Strong growth year
   - 0.95-1.05 = Normal growth
   - <0.95 = Declining travel
3. **Weather Factor**: Critical for specific days
   - 1.0 = Clear weather, no impact
   - 0.90-0.95 = Moderate weather impact
   - <0.85 = Severe weather, significant reduction
4. **Gas Factor**: Economic indicator
   - >1.02 = High gas prices → more flying
   - 0.98-1.02 = Neutral
   - <0.98 = Low gas prices → more driving

---

## Advanced Usage

### Custom Weight Configuration

Edit `config.py` to change feature importance:

```python
INITIAL_WEIGHTS = {
    "historical_avg": 0.60,      # Increase base weight
    "yoy_growth": 0.20,           # Reduce growth weight
    "weather_impact": 0.15,       # Keep weather
    "google_trends": 0.03,        # Reduce trends (noisy)
    "gas_prices": 0.02            # Reduce gas (weak signal)
}
```

Then re-run backtests to validate new weights.

### Multiple Threshold Analysis

Test multiple thresholds for same date:

```bash
# Conservative threshold
python tsa_analyzer.py predict --date 2024-11-28 --threshold 2800000 --odds 0.85

# Middle threshold
python tsa_analyzer.py predict --date 2024-11-28 --threshold 3100000 --odds 0.65

# Aggressive threshold
python tsa_analyzer.py predict --date 2024-11-28 --threshold 3300000 --odds 0.40
```

Helps identify where market pricing breaks down.

---

## Common Patterns

### Holiday Travel Patterns

**Thanksgiving Week** (Late November):
- Wednesday before: 2nd highest day (~2.8M)
- Thanksgiving Day: Moderate (~2.0-2.3M, less travel)
- Friday after: Low (~1.5-1.8M, people stay put)
- Sunday after: HIGHEST day (~3.0-3.2M, return travel)

**Christmas/New Year** (Late December):
- Dec 20-23: Peak departure (~2.7-2.9M/day)
- Dec 24-25: Lower (~1.5-2.0M)
- Dec 26-30: High return travel (~2.5-2.8M)

**Summer Peak** (July-August):
- Consistent high volume (2.5-2.8M weekdays)
- Fridays/Sundays spike to 2.8-3.0M

### Weather Impact Scenarios

**Scenario 1**: Clear weather nationwide
- Weather factor: 1.00
- No adjustment needed
- Use base prediction

**Scenario 2**: Snow in Chicago/Denver only
- Weather factor: 0.95-0.97
- Moderate impact (these are major hubs)
- Expect 3-5% reduction

**Scenario 3**: Major northeast storm
- Weather factor: 0.85-0.90
- Significant impact (JFK, EWR, BOS all affected)
- Expect 10-15% reduction

---

## Tips for Better Predictions

1. **Check recent trends**: Run backtest on last 30 days to see current model accuracy

2. **Weather timing matters**: 
   - Check forecasts 5 days before prediction date
   - Morning departures affected most by overnight weather

3. **Day of week is critical**:
   - Sunday > Friday > Monday > Thursday > Saturday > Tuesday ≈ Wednesday

4. **Holiday position matters**:
   - When holiday falls affects travel distribution
   - Early week holiday → more Friday travel
   - Late week holiday → more Sunday travel

5. **Verify with recent actuals**:
   - Compare last week's predictions to actuals
   - Adjust confidence based on recent performance

6. **External events**:
   - Check for airline strikes, major disruptions
   - Model doesn't account for these (manual adjustment needed)

---

## Real-World Example Workflow

### Weekly Polymarket Strategy

**Monday**: Review upcoming week's markets
```bash
# Check next 7 days
for day in {0..6}; do
  date=$(date -d "+$day days" +%Y-%m-%d)
  python tsa_analyzer.py predict --date $date --threshold 2500000 --odds 0.60
done
```

**Tuesday**: Run backtests on recent data
```bash
# Validate model still working
python tsa_analyzer.py backtest --start $(date -d "-30 days" +%Y-%m-%d) --end $(date -d "yesterday" +%Y-%m-%d)
```

**Wednesday-Friday**: Update weather forecasts, recalculate
```bash
# Recalculate with fresh weather data
python tsa_analyzer.py predict --date 2024-11-28 --threshold 3100000 --odds 0.65
```

**Weekend**: Review results, adjust weights if needed
```bash
# Optimize if performance degraded
python tsa_analyzer.py backtest --start 2024-10-01 --end 2024-11-26 --optimize
```

---

## Troubleshooting

### "Prediction is None"
- Not enough historical data for that date
- Date too far in past (before 2019)
- Check data collection worked

### "Weather impact is 0"
- No OpenWeather API key configured
- Network issues with weather API
- Predictions still work (assumes clear weather)

### "Google Trends failed"
- pytrends can be flaky
- Disable in config.py (GOOGLE_TRENDS_ENABLED = False)
- Minimal impact on accuracy

### "High MAPE in backtest"
- Sample data is simulated (replace with real TSA data)
- Wrong date range (avoid 2020 pandemic period)
- Need weight optimization
