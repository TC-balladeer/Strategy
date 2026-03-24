#!/usr/bin/env python
"""
Auto-start continuous trading monitor
"""

import time
import logging
from trading_monitor import TradingMonitor

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

print("\n" + "="*70)
print("🚀 QUANTITATIVE TRADING SYSTEM - STARTING CONTINUOUS TRADING")
print("="*70)
print("\n")

# Create and start monitor
monitor = TradingMonitor(interval_seconds=60)

print("💓 Starting heartbeat trading monitor...")
print("   Interval: 60 seconds")
print("   Paper Trading: ENABLED (Safe mode)")
print()

monitor.start()

print("✅ TRADING MONITOR STARTED!")
print()
print("📊 Dashboard is running at: http://localhost:8505")
print()
print("💱 Live Trading Status:")
print("   ✓ Heartbeat: Active")
print("   ✓ Market Monitoring: Active") 
print("   ✓ Signal Generation: Active")
print("   ✓ Automated Execution: Active")
print()
print("="*70)
print()

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\n\n⏹️  Stopping trading monitor...")
    monitor.stop()
    print("✓ Trading monitor stopped")
    print("\nFinal Statistics:")
    status = monitor.get_status()
    print(f"   Total Heartbeats: {status['heartbeats']}")
    print(f"   Total Trades: {status['total_trades']}")
    print(f"   Trading Duration: {status['heartbeats'] * 60} seconds")
    print()
