import os
import re
from google.cloud import documentai

PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'
LOCATION = 'us'

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def analyze_fragments(file_path):
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
    with open(file_path, "rb") as f:
        content = f.read()
    raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    
    text = result.document.text
    flat_text = " ".join(text.split()).upper().replace(',', '')
    
    # Standardize O to 0 for search only
    search_text = flat_text.replace('O', '0')
    
    # Find all occurrences of "TOTAL AMOUNT DUE"
    pattern = r'T0TAL AM0UNT DUE.*?(INR)?'
    matches = list(re.finditer(pattern, search_text))
    
    print(f"File: {file_path}")
    print(f"Total 'TOTAL AMOUNT DUE' matches: {len(matches)}")
    
    for i, m in enumerate(matches):
        start = m.start()
        # Peek 200 characters ahead
        snippet = flat_text[start:start+250]
        print(f"\nMatch {i+1} at index {start}:")
        print(f"  Snippet: {snippet}")

if __name__ == "__main__":
    analyze_fragments('uploads/invoices/025G501734.pdf')
