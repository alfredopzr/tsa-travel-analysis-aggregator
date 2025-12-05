#!/bin/bash
# Quick Start Guide for TSA Prediction Analysis

echo "========================================"
echo "TSA Prediction Analysis - Quick Start"
echo "========================================"
echo ""

# Check if dependencies are installed
echo "Checking dependencies..."
python3 -c "import pandas, numpy, requests, sklearn" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing dependencies..."
    pip install --break-system-packages -r requirements.txt
fi

echo ""
echo "========================================"
echo "1. BACKTEST MODEL (Validate accuracy)"
echo "========================================"
echo ""
echo "Command:"
echo "  python tsa_analyzer.py backtest --start 2023-06-01 --end 2024-10-31"
echo ""
read -p "Run this command? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    python tsa_analyzer.py backtest --start 2023-06-01 --end 2024-10-31
fi

echo ""
echo "========================================"
echo "2. ANALYZE POLYMARKET PREDICTION"
echo "========================================"
echo ""
echo "Example: Thanksgiving Day travel prediction"
echo ""
echo "Command:"
echo "  python tsa_analyzer.py predict \\"
echo "    --date 2024-11-28 \\"
echo "    --threshold 3100000 \\"
echo "    --odds 0.65 \\"
echo "    --question 'Will there be >3.1M TSA travelers on Nov 28?'"
echo ""
read -p "Run this example? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    python tsa_analyzer.py predict \
        --date 2024-11-28 \
        --threshold 3100000 \
        --odds 0.65 \
        --question "Will there be >3.1M TSA travelers on Nov 28?"
fi

echo ""
echo "========================================"
echo "3. OPTIMIZE MODEL WEIGHTS"
echo "========================================"
echo ""
echo "This runs 100 iterations to find best weights (takes ~30 seconds)"
echo ""
echo "Command:"
echo "  python tsa_analyzer.py backtest --start 2023-01-01 --end 2024-10-31 --optimize"
echo ""
read -p "Run optimization? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    python tsa_analyzer.py backtest --start 2023-01-01 --end 2024-10-31 --optimize
fi

echo ""
echo "========================================"
echo "QUICK REFERENCE"
echo "========================================"
echo ""
echo "Predict for a specific date:"
echo "  python tsa_analyzer.py predict --date YYYY-MM-DD --threshold NUM --odds 0.XX"
echo ""
echo "Backtest model:"
echo "  python tsa_analyzer.py backtest --start YYYY-MM-DD --end YYYY-MM-DD"
echo ""
echo "Optimize weights:"
echo "  python tsa_analyzer.py backtest --start YYYY-MM-DD --end YYYY-MM-DD --optimize"
echo ""
echo "See README.md for full documentation"
echo ""
