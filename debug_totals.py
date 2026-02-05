import os
import re
from google.cloud import documentai

PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'
LOCATION = 'us'

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def find_all_totals(file_path):
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
    with open(file_path, "rb") as f:
        content = f.read()
    raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    
    text = result.document.text
    flat_text = " ".join(text.split()).upper().replace(',', '')
    
    # Try a regex that handles O and 0 interchangeably for the keywords
    # [TO0]TAL [AM0O]UNT DUE .*? INR .*? [0O]NLY \s* (\d+\.?\d*)
    pattern = r'[TO0]{2}TAL\s+[AM0O]{2}UNT\s+DUE.*?INR.*?[0O]NLY\s*([\d]+\.?[\d]*)'
    matches = re.findall(pattern, flat_text)
    
    print(f"File: {file_path}")
    print(f"Flattened Text Snippet: {flat_text[:500]}...")
    print(f"Matches found: {matches}")
    
    # Also just find any number after "INR"
    inr_pattern = r'INR.*?([\d]+\.?[\d]*)'
    inr_matches = re.findall(inr_pattern, flat_text)
    print(f"Numbers after INR: {inr_matches}")

if __name__ == "__main__":
    test_file = 'uploads/invoices/025G501734.pdf'
    if os.path.exists(test_file):
        find_all_totals(test_file)
    else:
        print("File not found")
