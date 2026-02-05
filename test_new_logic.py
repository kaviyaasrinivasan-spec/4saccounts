import os
import re
from google.cloud import documentai

# Document AI Config
PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'
LOCATION = 'us'

# Set Google Credentials
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def extract_amounts_docai(file_path):
    """Processes PDF with DocAI and sums all 'TOTAL AMOUNT DUE' matches with robust patterns"""
    print(f"\n--- Processing {file_path} ---")
    try:
        client = documentai.DocumentProcessorServiceClient()
        name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
        
        with open(file_path, "rb") as f:
            content = f.read()
            
        raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
        request = documentai.ProcessRequest(name=name, raw_document=raw_document)
        result = client.process_document(request=request)
        
        text = result.document.text
        # FLATTEN text (replace newlines/tabs with space) for robust matching across lines
        flat_text = " ".join(text.split())
        # Normalize: Upper, Replace O with 0, remove commas
        norm_text = flat_text.upper().replace('O', '0').replace(',', '')
        
        amounts = []
        
        # Pattern 1: User's Original Strict Pattern (Most Accurate)
        # Includes OCR tolerance for O/0
        # Looks for: TOTAL AMOUNT DUE ... INR ... ONLY <Number>
        amounts = []
        
        # Pattern 1: Screenshot Based (Priority)
        # FORCE DECIMAL MATCH (\d+\.\d+) to extract 19991.56 and avoid HSN 996711
        print("Checking Screenshot Pattern 'In Figure'...")
        figure_matches = re.findall(r'T[O0]TAL\s+AM[O0]UNT\s+DUE.*?\([1ln][nN]\s+F[1lI]GURE\)\s*[:;]?\s*.*?([\d,]+\.\d+)', norm_text, re.IGNORECASE)
        for m in figure_matches:
             try:
                 val = float(m.replace(',', ''))
                 if val > 100 and val not in amounts: amounts.append(val)
             except: pass

        # --- Pattern 2: Strict Pattern (Original) ---
        if not amounts:
            print("Checking Strict Pattern...")
             # FORCE DECIMAL MATCH
            strict_matches = re.findall(r'T[O0]TAL\s+AM[O0]UNT\s+DUE.*?INR.*?[O0]NLY\s*([\d,]+\.\d+)', norm_text, re.IGNORECASE)
            for m in strict_matches:
                 try:
                     val = float(m.replace(',', ''))
                     if val > 100 and val not in amounts: amounts.append(val)
                 except: pass

        # --- Pattern 3: "ONLY" Pattern (End of Line) ---
        if not amounts:
            print("Checking 'ONLY' Pattern (Backup)...")
             # FORCE DECIMAL MATCH
            only_matches = re.findall(r'O[N0]LY\s*.*?([\d,]+\.\d+)', norm_text, re.IGNORECASE)
            for m in only_matches:
                 try:
                    val = float(m.replace(',', ''))
                    # Filter: Only accept if it looks like an invoice total (e.g. has decimals, > 100)
                    if val > 100 and val not in amounts: 
                        # Extra check: Is it near "Total"?
                        idx = norm_text.find(m)
                        if idx != -1 and "TOTAL" in norm_text[max(0, idx-200):idx+200]:
                            amounts.append(val)
                 except: pass

        # --- Pattern 4: Generic Relaxed Pattern (Last Resort) ---
        if not amounts:
            print("⚠️ All specific patterns failed. Trying GENERIC relaxed pattern...")
            # Look for TOTAL AMOUNT DUE, then look ahead 150 chars for ANY decimal number > 100
            # We skip integer-like numbers to avoid HSN codes
            for match in re.finditer(r'T[O0]TAL\s+AM[O0]UNT\s+DUE', norm_text):
                start = match.end()
                window = norm_text[start:start+150] 
                print(f"   Window near 'TOTAL AMOUNT DUE': '{window[:50]}...'")
                
                # Regex: Find number with decimal (e.g. 19,991.56)
                num_matches = re.findall(r'(\d{1,3}(?:,\d{3})*\.\d{2})', window)
                for nm in num_matches:
                    val = float(nm.replace(',', ''))
                    if val > 100 and val not in amounts:
                        amounts.append(val)
                        print(f"   -> Found Potential Amount: {val}")

        if amounts:
            print(f"✅ Found amounts: {amounts}")
        else:
             print(f"❌ No amounts found in {file_path}")
             return 0.0, "N/A"

        total_sum = sum(amounts)
        
        if not amounts:
             print(f"❌ No amounts found in {file_path}")
             return 0.0, "N/A" # This line is redundant due to the check above, but kept as per original.
             
        # DEBUG DISTANCE
        target_val = '19991'
        if target_val in norm_text:
            t_idx = norm_text.find(target_val)
            print(f"\n🔍 DEBUG: {target_val} found at index {t_idx}")
            
            # Find nearest TOTAL AMOUNT DUE
            nearest_diff = 9999
            nearest_start = -1
            for match in re.finditer(r'T[O0]TAL\s+AM[O0]UNT\s+DUE', norm_text):
                diff = t_idx - match.end()
                if diff > 0 and diff < nearest_diff:
                    nearest_diff = diff
                    nearest_start = match.end()
            
            if nearest_start != -1:
                print(f"   Distance from 'TOTAL AMOUNT DUE' to '{target_val}': {nearest_diff} chars")
                print(f"   Text between: '{norm_text[nearest_start:t_idx]}'")
            else:
                 print("   No 'TOTAL AMOUNT DUE' found before the value.")

        total_sum = sum(amounts)
        calc_str = " + ".join([f"{a:.2f}" for a in amounts]) + f" = {total_sum:.2f}" if len(amounts) > 1 else f"{total_sum:.2f}"
        
        print(f"\n🎯 FINAL EXTRACTED RESULT:")
        print(f"Total: {total_sum}")
        print(f"Calculation: {calc_str}")
        return total_sum, calc_str
    except Exception as e:
        print(f"DocAI Error for {file_path}: {e}")
        return 0.0, "Error"

if __name__ == "__main__":
    # Check uploads/invoices for a file
    folder = 'uploads/invoices'
    if os.path.exists(folder):
        files = [f for f in os.listdir(folder) if f.endswith('.pdf')]
        if files:
            target = os.path.join(folder, files[0])
            extract_amounts_docai(target)
        else:
            print("No invoices found in uploads/invoices to test.")
    else:
        print("uploads/invoices directory not found.")
