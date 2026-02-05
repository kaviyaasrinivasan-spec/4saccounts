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
    
    # Just print the keywords it find
    print(f"Contains 'TOTAL AMOUNT DUE': {'TOTAL AMOUNT DUE' in flat_text}")
    print(f"Contains 'T0TAL AM0UNT DUE': {'T0TAL AM0UNT DUE' in flat_text}")
    print(f"Contains 'INR': {'INR' in flat_text}")
    print(f"Contains 'ONLY': {'ONLY' in flat_text}")
    print(f"Contains '0NLY': {'0NLY' in flat_text}")

    # Very loose regex
    loose = re.findall(r'TOTAL.*?DUE.*?([\d]+\.?[\d]*)', flat_text)
    print(f"Loose matches (TOTAL...DUE...NUM): {loose}")

    # Show text around 'DUE'
    due_context = re.findall(r'.{20}DUE.{50}', flat_text)
    print(f"Near DUE: {due_context}")

if __name__ == "__main__":
    find_all_totals('uploads/invoices/025G501734.pdf')
