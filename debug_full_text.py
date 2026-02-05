import os
import re
from google.cloud import documentai

PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'
LOCATION = 'us'

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def debug_full_text(file_path):
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
    with open(file_path, "rb") as f:
        content = f.read()
        
    raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    
    text = result.document.text
    flat_text = " ".join(text.split())
    norm_text = flat_text.upper().replace('O', '0').replace(',', '')
    
    print("\n--- DETAILED SEARCH ---")
    # Search for anything looking like a total
    all_numbers = re.findall(r'(\d+\.\d{2})', norm_text)
    print(f"All possible decimal numbers found: {all_numbers}")
    
    # Check around keywords
    keywords = ["TOTAL AMOUNT DUE", "INR", "ONLY", "TOTAL"]
    for kw in keywords:
        matches = re.findall(f".{{0,30}}{kw}.{{0,30}}", norm_text)
        print(f"\nContext around '{kw}':")
        for m in matches[:10]:
            print(f"  ...{m}...")

    # Current regex check
    current_pattern = r'TOTAL\s+AMOUNT\s+DUE.*?INR.*?ONLY\s*([\d]+\.?[\d]*)'
    test_matches = re.findall(current_pattern, norm_text, re.IGNORECASE)
    print(f"\nCurrent Pattern Matches: {test_matches}")

if __name__ == "__main__":
    test_file = 'uploads/invoices/025G501734.pdf'
    if os.path.exists(test_file):
        debug_full_text(test_file)
    else:
        print("File not found")
