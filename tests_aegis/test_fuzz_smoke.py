import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))


def test_parsers_fail_closed_on_random_input():
    """Short in-process fuzz smoke (1000 iterations). The full run is tools/fuzz_parsers.py."""
    import fuzz_parsers
    assert fuzz_parsers.random_mode(1000, seed=1234) == 0
