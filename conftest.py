"""
conftest.py — pytest configuration for KageTrade.

Adds the project root (kage_trade/) to sys.path so that `from bot.xxx`
imports resolve correctly without requiring an editable install.
"""
import sys
import os

# Insert the project root into sys.path so `bot` is importable directly.
sys.path.insert(0, os.path.dirname(__file__))
