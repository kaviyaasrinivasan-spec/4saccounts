import os
import re
from google.cloud import documentai
from app import extract_amounts_docai, PROJECT_ID, LOCATION, PROCESSOR_ID

def test_extraction(file_path):
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
    
    with open(file_path, "rb") as f:
        content = f.read()
        
    raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    
    text = result.document.text
    flat_text = " ".join(text.split())
    norm_text = flat_text.upper().replace('O', '0')
    norm_text = re.sub(r'(\d)\s+(?=\d)', r'\1', norm_text)
    norm_text = re.sub(r'(\d)\s*\.\s*(\d)', r'\1.\2', norm_text)
    norm_text = norm_text.replace(',', '')

    print(f"NORM TEXT Snippet: {norm_text[norm_text.find('SUBT'):norm_text.find('SUBT')+200]}")
    
    sb_matches = re.findall(r'SUBT[O0]TAL\s*[:;]?\s*(\d+\.\d+)', norm_text)
    print(f"SUBTOTAL Matches: {sb_matches}")

if __name__ == "__main__":
    # Find the path for IN26SINFIS03215
    import psycopg2
    from psycopg2.extras import RealDictCursor
    from db_manager import DB_CONFIG
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT invoice_path FROM invoices_job WHERE invoice_no LIKE '%IN26SINFIS03215%' LIMIT 1")
    r = cur.fetchone()
    if r:
        test_extraction(r['invoice_path'])
    else:
        print("Invoice path not found")
    cur.close()
    conn.close()
