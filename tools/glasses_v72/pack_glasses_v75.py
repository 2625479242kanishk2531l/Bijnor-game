#!/usr/bin/env python3
"""pack_glasses_v75.py - appends the BLUE CAT-EYE SHADES (style blue_cateye) to store.json (same pipeline as pack_glasses_v73.py; all older items untouched, idempotent)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pack_glasses_v73 as V
V.NEW = [('blue_cateye', 'sunglasses_blue_cateye', 'BLUE CAT-EYE SHADES', 299)]
if __name__ == '__main__': V.main()
