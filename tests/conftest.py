"""Tests run on the processor: thousands of tiny steps are slow on a graphics card. Use MOT_CPU= (empty) to test the card."""
import os

os.environ.setdefault("MOT_CPU", "1")
