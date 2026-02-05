import os
import sys
sys.path.insert(0, '.')
from app import get_docket_data_from_doc_ai

# Test docket extraction
docket_files = ['Docket 2604.pdf', 'docket 2677.pdf', 'docket front page_2545.pdf']

for fname in docket_files:
    fpath = os.path.join('uploads', fname)
    if os.path.exists(fpath):
        print(f"\n{'='*60}")
        print(f"Testing: {fname}")
        print('='*60)
        amounts, text = get_docket_data_from_doc_ai(fpath)
        print(f"Extracted amounts: {amounts}")
        print(f"Text preview (first 500 chars):\n{text[:500]}")
    else:
        print(f"File not found: {fname}")
