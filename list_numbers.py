import os
import re
from google.cloud import documentai

PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'
LOCATION = 'us'

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def list_all_numbers(file_path):
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
    with open(file_path, "rb") as f:
        content = f.read()
    raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    
    text = result.document.text
    flat_text = " ".join(text.split()).upper().replace(',', '')
    
    # Find all sequences of digits (with optional decimal)
    numbers = re.findall(r'(\d+\.?\d*)', flat_text)
    print(f"All digits/numbers in {file_path}:")
    print(numbers)

if __name__ == "__main__":
    list_all_numbers('uploads/invoices/025G501734.pdf')
