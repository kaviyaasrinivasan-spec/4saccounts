import pdfplumber

def check_pdfplumber(path):
    print(f"--- Checking {path} with pdfplumber ---")
    with pdfplumber.open(path) as pdf:
        full_text = ""
        for page in pdf.pages:
            full_text += page.extract_text() or ""
            
    print(full_text[:2000]) # Print Start
    
    if "24393" in full_text:
        print("\n✅ FOUND '24393' using pdfplumber!")
    elif "24,393" in full_text:
        print("\n✅ FOUND '24,393' using pdfplumber!")
    else:
        print("\n❌ NOT FOUND in pdfplumber either.")

if __name__ == "__main__":
    import os
    fs = [f for f in os.listdir('uploads/invoices') if f.endswith('.pdf')]
    if fs:
        check_pdfplumber(os.path.join('uploads/invoices', fs[0]))
