import os
import re
from google.cloud import documentai

PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'
LOCATION = 'us'

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def test_extraction(file_path):
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
    with open(file_path, "rb") as f:
        content = f.read()
        
    raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    
    text = result.document.text
    # Flatten text: replace all whitespace (newlines, tabs) with a single space
    flat_text = " ".join(text.split())
    norm_text = flat_text.upper().replace('O', '0').replace(',', '')
    
    print("\n--- FLATTENED TEXT ---")
    print(flat_text[:2000]) # First 2000 chars
    
    # Try a very loose search
    matches = re.findall(r'TOTAL\s+AMOUNT\s+DUE.*?INR.*?ONLY\s+([\d]+\.?[\d]*)', norm_text)
    print(f"\nMatches Found: {matches}")
    
    # Let's see what's NEAR "INR"
    inr_matches = re.findall(r'.{20}INR.{20}', norm_text)
    print(f"Around INR: {inr_matches}")

if __name__ == "__main__":
    test_extraction('uploads/invoices/025G501734.pdf')
