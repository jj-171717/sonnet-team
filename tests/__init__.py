"""Expose the same flat runtime modules used in a Claude installation."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'skill'), str(ROOT/'benchmarks')]
