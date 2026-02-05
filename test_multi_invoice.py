import pdfplumber
import re

# Test the exact file that has 2 invoices
pdf_path = 'uploads/025G501734.pdf'

with open('test_output.txt', 'w', encoding='utf-8') as out:
    out.write(f"Testing {pdf_path}...\n")
    invoice_total = 0.0

    try:
        with pdfplumber.open(pdf_path) as pdf:
            out.write(f"Total pages: {len(pdf.pages)}\n")
            
            for page_num, page in enumerate(pdf.pages):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    out.write(f"\n--- Page {page_num+1} ---\n")
                    
                    # Show last 800 chars
                    out.write("Last 800 chars of page:\n")
                    out.write(page_text[-800:])
                    out.write("\n\n")
                    
                    # Try the corrected pattern
                    norm_text = str(page_text).upper().replace('O', '0').replace(',', '')
                    
                    # Debug: Show the relevant section
                    if 'INR' in norm_text:
                        idx = norm_text.find('T0TAL AM0UNT DUE')  # After O->0 replacement
                        if idx < 0:
                            idx = norm_text.find('TOTAL AMOUNT DUE')
                        if idx >= 0:
                            snippet = norm_text[idx:idx+350]
                            out.write(f"Normalized snippet:\n{snippet}\n\n")
                    
                    # Pattern: Look for "only" followed by the number
                    kw_match = re.search(r'TOTAL\s+AMOUNT\s+DUE\s+FROM\s+YOU.*?INR.*?ONLY\s+([\d]+\.[\d]+)', norm_text, re.IGNORECASE | re.DOTALL)
                    if kw_match:
                        val = float(kw_match.group(1))
                        invoice_total += val
                        out.write(f"✅ MATCH: {val}\n")
                    else:
                        out.write("❌ NO MATCH\n")
                        
    except Exception as e:
        out.write(f"Error: {e}\n")

    out.write(f"\n🎯 FINAL TOTAL: {invoice_total}\n")

print("Done! Check test_output.txt")
