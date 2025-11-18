#!/usr/bin/env python3
"""
Test script to verify Docker container functionality
"""
import sys
import os

def test_imports():
    """Test that all required packages can be imported"""
    try:
        import colorlog
        print("✓ colorlog imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import colorlog: {e}")
        return False

    try:
        import requests
        print("✓ requests imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import requests: {e}")
        return False

    try:
        import yaml
        print("✓ pyyaml imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import pyyaml: {e}")
        return False

    try:
        import telegram
        print("✓ python-telegram-bot imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import python-telegram-bot: {e}")
        return False

    try:
        import talib
        print("✓ TA-Lib imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import TA-Lib: {e}")
        return False

    try:
        import pandas
        print("✓ pandas imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import pandas: {e}")
        return False

    try:
        import numpy
        print("✓ numpy imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import numpy: {e}")
        return False

    try:
        import matplotlib
        matplotlib.use('Agg')  # Use non-interactive backend
        print("✓ matplotlib imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import matplotlib: {e}")
        return False

    try:
        import plotly
        print("✓ plotly imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import plotly: {e}")
        return False

    try:
        import PIL
        print("✓ pillow imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import pillow: {e}")
        return False

    try:
        import pytz
        print("✓ pytz imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import pytz: {e}")
        return False

    try:
        import aiohttp
        print("✓ aiohttp imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import aiohttp: {e}")
        return False

    return True

def test_config():
    """Test that config.yml can be loaded"""
    try:
        import yaml
        config_path = os.path.join(os.path.dirname(__file__), 'config.yml')
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        print("✓ config.yml loaded successfully")
        print(f"  - API URL: {config.get('apiUrl', 'N/A')}")
        print(f"  - Telegram Token: {'*' * len(config.get('telegramToken', '')) if config.get('telegramToken') else 'N/A'}")
        return True
    except Exception as e:
        print(f"✗ Failed to load config.yml: {e}")
        return False

def main():
    print("Testing Docker container functionality...")
    print("=" * 50)

    all_good = True

    print("\nTesting package imports:")
    if not test_imports():
        all_good = False

    print("\nTesting configuration:")
    if not test_config():
        all_good = False

    print("\n" + "=" * 50)
    if all_good:
        print("✓ All tests passed! Docker container is ready.")
        return 0
    else:
        print("✗ Some tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
