import os
import re
from google.cloud import documentai
from app import PROJECT_ID, LOCATION, PROCESSOR_ID

def debug_ctl_numbers():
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
    
    print("=== SEARCHING FOR TOTAL AMOUNT ===")
    ta_match = re.search(r'T[O0]TAL\s+AM[O0]UNT', norm_text)
    if ta_match:
        print(f"Found at position: {ta_match.start()}")
        window = norm_text[ta_match.end():ta_match.end()+500]
        print(f"\nWindow (500 chars):\n{window}\n")
        
        nums = re.findall(r'(\d+\.\d{1,2})', window)
        print(f"All numbers found: {nums}")
        
        valid_nums = [float(n) for n in nums if 100 < float(n) < 500000]
        print(f"Valid numbers (100-500000): {valid_nums}")
        
        if len(valid_nums) >= 2:
            sorted_nums = sorted(valid_nums, reverse=True)
            print(f"\nTop 2: {sorted_nums[0]}, {sorted_nums[1]}")

if __name__ == "__main__":
    debug_ctl_numbers()
