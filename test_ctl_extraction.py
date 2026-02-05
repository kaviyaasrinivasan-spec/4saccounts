import os
import re
from google.cloud import documentai
from app import PROJECT_ID, LOCATION, PROCESSOR_ID

def test_ctl_invoice():
    file_path = r"C:\4saccounts\uploads\invoices\Invoice_SZCNN25173454_3012026101252.pdf"
    
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return
    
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
    
    print("=== SEARCHING FOR SUBTOTAL ===")
    sb_keywords = r'(S\s*U\s*B\s*T\s*O\s*T\s*A\s*L|SUB-T[O0]TAL|SUBT[O0]TAL)'
    for match in re.finditer(sb_keywords, norm_text):
        window = norm_text[match.end():match.end()+250]
        print(f"Found SUBTOTAL at position {match.start()}")
        print(f"Window: {window[:100]}")
        nums = re.findall(r'(\d+\.\d{1,2})', window)
        print(f"Numbers found: {nums}")
        if nums:
            print(f"Selected SUBTOTAL: {nums[0]}")
            break
    
    print("\n=== SEARCHING FOR TOTAL INR ===")
    ti_keywords = r'(T\s*O\s*T\s*A\s*L\s*I\s*N\s*R|T[O0]TAL\s+INR|T[O0]TAL\s+CHARGES)'
    for match in re.finditer(ti_keywords, norm_text):
        window = norm_text[match.end():match.end()+250]
        print(f"Found TOTAL INR at position {match.start()}")
        print(f"Window: {window[:100]}")
        nums = re.findall(r'(\d+\.\d{1,2})', window)
        print(f"Numbers found: {nums}")
        if nums:
            print(f"Selected TOTAL INR: {nums[-1]}")
            break
    
    print("\n=== FULL TEXT SNIPPET (first 500 chars) ===")
    print(norm_text[:500])

if __name__ == "__main__":
    test_ctl_invoice()
