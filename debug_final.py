
import os
import io
import fitz
from google.cloud import vision
from google.cloud import documentai

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'

def get_text_from_document_ai(file_path):
    try:
        client = documentai.DocumentProcessorServiceClient()
        name = client.processor_path(PROJECT_ID, 'us', PROCESSOR_ID)
        with open(file_path, "rb") as f:
            image_content = f.read()
        mime_type = "application/pdf" if file_path.lower().endswith(".pdf") else "image/png"
        raw_document = documentai.RawDocument(content=image_content, mime_type=mime_type)
        request = documentai.ProcessRequest(name=name, raw_document=raw_document)
        result = client.process_document(request=request)
        return result.document.text.upper()
    except Exception as e:
        return f"ERROR: {e}"

def extract_amounts(text):
    import re
    if not text: return []
    cleaned_text = str(text).replace('O', '0').replace('o', '0')
    spaced_patterns = re.findall(r'\b\d(?:\s\d)+\b', cleaned_text)
    for p in spaced_patterns:
        cleaned_text = cleaned_text.replace(p, p.replace(' ', ''))
    pattern = r'\d{1,3}(?:[,\s]?\d{3})*(?:\.\d{2})?'
    matches = re.findall(pattern, cleaned_text)
    amounts = []
    for match in matches:
        try:
            clean_match = match.replace(',', '').replace(' ', '')
            if clean_match:
                val = float(clean_match)
                if val > 0: amounts.append(val)
        except:
            continue
    return list(set(amounts))

test_file = 'uploads/2554_001.pdf'
if os.path.exists(test_file):
    print(f"Testing {test_file}...")
    full_text = get_text_from_document_ai(test_file)
    print("--- RAW TEXT (FIRST 5000) ---")
    print(full_text[:5000])
    print("--- EXTRACTED AMOUNTS ---")
    print(extract_amounts(full_text))
else:
    print(f"File {test_file} not found.")
