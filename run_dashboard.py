#!/usr/bin/env python
"""
Continuous Trading Dashboard Launcher
Starts the Bloomberg trading dashboard with automatic continuous trading
"""

import subprocess
import sys
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Launch the trading dashboard"""
    logger.info("=" * 60)
    logger.info("🚀 QUANTITATIVE TRADING SYSTEM - CONTINUOUS MODE")
    logger.info("=" * 60)
    logger.info("")
    logger.info("📊 Starting Bloomberg Trading Dashboard...")
    logger.info("🌐 Dashboard will be available at: http://localhost:8501")
    logger.info("")
    logger.info("💓 Heartbeat trading is controlled from the sidebar:")
    logger.info("   ► Click 'START HEARTBEAT' to begin continuous trading")
    logger.info("   ► Click 'STOP HEARTBEAT' to pause trading")
    logger.info("")
    logger.info("=" * 60)
    logger.info("")
    
    try:
        # Get the directory of this script
        script_dir = Path(__file__).parent.absolute()
        
        # Run Streamlit dashboard
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", 
             str(script_dir / "bloomberg_dashboard.py"),
             "--logger.level=info"],
            cwd=str(script_dir)
        )
    except KeyboardInterrupt:
        logger.info("\n⏹️  Dashboard stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Error starting dashboard: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
