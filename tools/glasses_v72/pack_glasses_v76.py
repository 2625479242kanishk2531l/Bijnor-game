#!/usr/bin/env python3
"""pack_glasses_v76.py - appends the SILVER SLIM SHADES (style silver_slim) to store.json (same pipeline as pack_glasses_v73.py; all older items untouched, idempotent)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pack_glasses_v73 as V
V.NEW = [('silver_slim', 'sunglasses_silver_slim', 'SILVER SLIM SHADES', 299)]
if __name__ == '__main__': V.main()
