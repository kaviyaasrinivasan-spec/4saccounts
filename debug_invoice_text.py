import pdfplumber
import os
import re

upload_dir = 'uploads'
files = [f for f in os.listdir(upload_dir) if f.endswith('.pdf')]

with open('debug_log.txt', 'w', encoding='utf-8') as log:
    for filename in files:
        filepath = os.path.join(upload_dir, filename)
        log.write(f"--- Processing {filename} ---\n")
        try:
            with pdfplumber.open(filepath) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text()
                    if not text:
                        log.write(f"  Page {i+1}: [No digital text found]\n")
                        continue
                    
                    log.write(f"  Page {i+1} Text Snippet:\n")
                    log.write(text[-1000:] + "\n") 
                    
                    norm_text = str(text).upper().replace('O', '0').replace(',', '')
                    match = re.search(r'TOTAL\s+AMOUNT\s+DUE\s+FROM\s+YOU\s*\(IN\s+FIGURE\).*?([\d\.]+\d)', norm_text, re.IGNORECASE | re.DOTALL)
                    if match:
                        log.write(f"  [MATCH] Found Total: {match.group(1)}\n")
                    else:
                        log.write(f"  [NO MATCH] Could not find strict keyword.\n")
                        
        except Exception as e:
            log.write(f"  Error: {e}\n")
        log.write("\n" + "="*30 + "\n")
