#!/usr/bin/env python3
"""Regenerate album pages/integration from albums.js; keep the existing singles intact."""
from pathlib import Path
import subprocess
import sys
from album_support import build, seed_state
ROOT = Path(__file__).resolve().parent.parent
seed_state(ROOT)
build(ROOT)
subprocess.run([sys.executable, str(ROOT/'scripts/configure_site.py'), 'https://quietaccident.com/'], check=True)
