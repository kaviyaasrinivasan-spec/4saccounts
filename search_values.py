
import os
import re
import pdfplumber
from google.cloud import documentai

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'
PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'

def search_for_value(file_path):
    print(f"\n--- Searching in: {file_path} ---")
    
    # Try pdfplumber
    try:
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                if text:
                    # Look for 37730 or 38500
                    if "37730" in text or "38500" in text:
                        print(f"Found on Page {i+1} (pdfplumber):")
                        # Print snippet around the match
                        match = re.search(r'.{1,50}(37730|38500).{1,50}', text)
                        if match: print(f"Context: ...{match.group(0)}...")
    except: pass

    # Try DocAI logic
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, 'us', PROCESSOR_ID)
    with open(file_path, "rb") as f:
        content = f.read()
    raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    
    text = result.document.text
    if "37730" in text or "38500" in text:
        print(f"Found in Document AI:")
        match = re.search(r'.{1,50}(37,730|38,500|37730|38500).{1,50}', text)
        if match: print(f"Context: ...{match.group(0)}...")

# Get list of uploads
uploads = [os.path.join('uploads', f) for f in os.listdir('uploads') if f.endswith('.pdf')]
for u in uploads:
    search_for_value(u)
