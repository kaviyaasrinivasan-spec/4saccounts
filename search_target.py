import os
import re
from google.cloud import documentai

PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'
LOCATION = 'us'

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def search_target(file_path, target):
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
    with open(file_path, "rb") as f:
        content = f.read()
    raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    
    text = result.document.text
    flat_text = " ".join(text.split()).upper().replace(',', '')
    
    print(f"File: {file_path}")
    if target in flat_text:
        print(f"✅ Found target string '{target}' in text!")
    else:
        print(f"❌ Target '{target}' NOT found.")
        # Print numbers found
        print(f"All decimal numbers: {re.findall(r'\d+\.\d{2}', flat_text)}")

if __name__ == "__main__":
    search_target('uploads/invoices/025G501734.pdf', '24393')
