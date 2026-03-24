#!/usr/bin/env python
"""
Setup script to install dependencies without prompts
"""

import subprocess
import sys
import os

def main():
    print("=" * 60)
    print("QUANTITATIVE TRADING SYSTEM - SETUP")
    print("=" * 60)
    print()
    
    # List of required packages
    packages = [
        'alpaca-py>=0.43.0',
        'streamlit>=1.28.0',
        'pandas>=2.0.0',
        'numpy>=1.24.0',
        'scikit-learn>=1.3.0',
        'ta-lib>=0.4.0',
        'yfinance>=0.2.38',
        'plotly>=5.17.0',
        'python-dateutil>=2.8.0',
        'pytz>=2023.3'
    ]
    
    print("\n📦 Installing required packages...\n")
    
    for package in packages:
        print(f"  Installing {package}...")
        try:
            subprocess.run(
                [sys.executable, '-m', 'pip', 'install', '-q', '--upgrade', package],
                check=True,
                capture_output=False
            )
            print(f"  ✓ {package} installed")
        except subprocess.CalledProcessError as e:
            print(f"  ⚠️  Failed to install {package}: {e}")
            continue
    
    print("\n" + "=" * 60)
    print("✓ Setup complete!")
    print("=" * 60)
    print("\nTo start trading:")
    print("  1. Run: python run_dashboard.py")
    print("  2. Open: http://localhost:8501")
    print("  3. Click 'START HEARTBEAT' in sidebar")
    print()

if __name__ == "__main__":
    main()
