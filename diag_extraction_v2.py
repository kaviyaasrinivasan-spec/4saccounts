import os
import re
import json
from google.cloud import documentai

# Load config from app.py context
PROJECT_ID = 'silken-obelisk-468109-i6'
LOCATION = 'us'
PROCESSOR_ID = '91a3ccbac8c501f8'
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def extract_amounts_docai_diag(file_path):
    print(f"DEBUG: Processing {file_path}")
    try:
        client = documentai.DocumentProcessorServiceClient()
        name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
        
        with open(file_path, "rb") as f:
            content = f.read()
            
        raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
        request = documentai.ProcessRequest(name=name, raw_document=raw_document)
        result = client.process_document(request=request)
        
        text = result.document.text
        if not text:
            print("ERROR: No text extracted from Document AI!")
            return 0.0, "No Text", ""
            
        flat_text = " ".join(text.split())
        norm_text = flat_text.upper().replace('O', '0').replace(',', '')
        
        print(f"DEBUG: Normalized Text Sample (200 chars): {norm_text[:200]}")
        
        amounts = []
        
        # --- Pattern 1: Screenshot Based (Priority) ---
        print("DEBUG: Checking Pattern 1 (In Figure)")
        figure_matches = re.findall(r'T[O0]TAL\s+AM[O0]UNT\s+DUE.*?\([1ln][nN]\s+F[1lI]GURE\)\s*[:;]?\s*.*?([\d,]+\.\d+)', norm_text, re.IGNORECASE)
        print(f"DEBUG: Pattern 1 Matches: {figure_matches}")
        for m in figure_matches:
             try:
                 val = float(m.replace(',', ''))
                 if val > 100 and val not in amounts: amounts.append(val)
             except: pass

        # --- Pattern 2: Strict Pattern (Original) ---
        if not amounts:
            print("DEBUG: Checking Pattern 2 (Strict)")
            strict_matches = re.findall(r'T[O0]TAL\s+AM[O0]UNT\s+DUE.*?INR.*?[O0]NLY\s*([\d,]+\.\d+)', norm_text, re.IGNORECASE)
            print(f"DEBUG: Pattern 2 Matches: {strict_matches}")
            for m in strict_matches:
                 try:
                     val = float(m.replace(',', ''))
                     if val > 100 and val not in amounts: amounts.append(val)
                 except: pass

        # --- Pattern 3: "ONLY" Pattern (End of Line) ---
        if not amounts:
            print("DEBUG: Checking Pattern 3 (ONLY)")
            only_matches = re.findall(r'O[N0]LY\s*.*?([\d,]+\.\d+)', norm_text, re.IGNORECASE)
            print(f"DEBUG: Pattern 3 Matches: {only_matches}")
            for m in only_matches:
                 try:
                    val = float(m.replace(',', ''))
                    if val > 100 and val not in amounts: 
                        idx = norm_text.find(m)
                        if idx != -1 and "TOTAL" in norm_text[max(0, idx-200):idx+200]:
                            amounts.append(val)
                 except: pass

        # --- Pattern 4: Generic Relaxed Pattern ---
        if not amounts:
            print("DEBUG: Checking Pattern 4 (Relaxed 300)")
            for match in re.finditer(r'T[O0]TAL\s+AM[O0]UNT\s+DUE', norm_text):
                start = match.end()
                window = norm_text[start:start+300] 
                num_matches = re.findall(r'(\d{1,3}(?:,\d{3})*\.\d{2})', window)
                print(f"DEBUG: Pattern 4 Window: {window[:50]}... | Matches: {num_matches}")
                for nm in num_matches:
                    val = float(nm.replace(',', ''))
                    if val > 100 and val not in amounts:
                        amounts.append(val)
        
        # --- ULTIMATE FALLBACK ---
        if not amounts:
             print("DEBUG: Checking Ultimate Fallback")
             all_decimals = re.findall(r'(\d{1,3}(?:,\d{3})*\.\d{2})', norm_text)
             print(f"DEBUG: All Decimals Found: {all_decimals}")
             candidates = []
             for d in all_decimals:
                 try: candidates.append(float(d.replace(',', '')))
                 except: pass
             
             if candidates:
                 largest = max(candidates)
                 if largest < 10000000: 
                     amounts.append(largest)
                     print(f"DEBUG: Ultimate Fallback Used: {largest}")

        if not amounts:
             print("DEBUG: NO AMOUNTS FOUND AT ALL")
             return 0.0, "0.00 (Not Found)", text

        total_sum = sum(amounts)
        print(f"DEBUG: Final Sum: {total_sum}")
        return total_sum, str(total_sum), text
    except Exception as e:
        print(f"DEBUG: Exception: {e}")
        return 0.0, "Error", ""

if __name__ == "__main__":
    test_path = 'uploads/invoices/025G501734.pdf'
    if os.path.exists(test_path):
        res = extract_amounts_docai_diag(test_path)
        print(f"\nRESULT: {res[0]} | Calculation: {res[1]}")
    else:
        print(f"File not found: {test_path}")
