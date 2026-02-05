import os
import re
from google.cloud import documentai
from app import PROJECT_ID, LOCATION, PROCESSOR_ID

def analyze_ctl_invoice():
    file_path = r"C:\4saccounts\uploads\invoices\Invoice_SZCNN25173454_3012026101252.pdf"
    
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
    
    # Apply normalization
    norm_text = re.sub(r'(\d)\s+(?=\d)', r'\1', norm_text)
    norm_text = re.sub(r'(\d)\s*\.\s*(\d)', r'\1.\2', norm_text)
    norm_text = norm_text.replace(',', '')
    
    print("=== SEARCHING FOR AMOUNT KEYWORDS ===")
    keywords = ['TOTAL', 'AMOUNT', 'SUBTOTAL', 'SUB TOTAL', 'GRAND', 'NET', 'PAYABLE', 'DUE', 'BALANCE']
    for kw in keywords:
        if kw in norm_text:
            # Find all occurrences
            for match in re.finditer(kw, norm_text):
                context = norm_text[max(0, match.start()-50):match.end()+100]
                print(f"\n{kw} found at {match.start()}:")
                print(f"Context: ...{context}...")
    
    print("\n\n=== ALL DECIMAL NUMBERS IN DOCUMENT ===")
    all_nums = re.findall(r'(\d+\.\d{2})', norm_text)
    print(f"Found {len(all_nums)} decimal numbers:")
    # Show unique values > 1000
    unique_large = sorted(set([float(n) for n in all_nums if float(n) > 1000]), reverse=True)
    print(f"Large amounts (>1000): {unique_large[:10]}")

if __name__ == "__main__":
    analyze_ctl_invoice()
