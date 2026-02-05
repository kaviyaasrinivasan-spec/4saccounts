import imaplib
import email
import os
import zipfile
from datetime import datetime
import pandas as pd
import re
from db_manager import add_job, init_db

# ZOHO MAIL CONFIGURATION
EMAIL_USER = "kaviya.s@workboosterai.com"
EMAIL_PASS = "H1FXgw3Eab6z" # <--- Unga Zoho password illana App Password kudunga
IMAP_SERVER = "imap.zoho.in"

# Folder Config (User Request: Put in uploads/)
BASE_UPLOAD = 'uploads'
EXCEL_DIR = os.path.join(BASE_UPLOAD, 'excel')
INVOICE_DIR = os.path.join(BASE_UPLOAD, 'invoices')

# Ensure folders exist
os.makedirs(EXCEL_DIR, exist_ok=True)
os.makedirs(INVOICE_DIR, exist_ok=True)

def sanitize_filename(filename):
    if not filename: return "unknown_" + datetime.now().strftime("%H%M%S")
    # Remove \r, \n and illegal characters for Windows filenames
    return re.sub(r'[\\/*?:"<>|\r\n\t]', '_', filename).strip()

def handle_zip(zip_path, extract_to):
    """Extracts ZIP and sorts files into excel/invoices"""
    extracted_excel = None
    extracted_invoices = []
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for file in zip_ref.namelist():
                ext = file.lower()
                if ext.endswith(('.xlsx', '.xls')):
                    dest = os.path.join(EXCEL_DIR, os.path.basename(file))
                    with open(dest, "wb") as f: f.write(zip_ref.read(file))
                    extracted_excel = os.path.abspath(dest)
                elif ext.endswith('.pdf'):
                    dest = os.path.join(INVOICE_DIR, os.path.basename(file))
                    with open(dest, "wb") as f: f.write(zip_ref.read(file))
                    extracted_invoices.append(os.path.abspath(dest))
    except Exception as e: print(f"ZIP Error: {e}")
    return {"excel": extracted_excel, "invoices": extracted_invoices}

def extract_customer_from_excel(path):
    try:
        # Read without header first to find the header row
        df = pd.read_excel(path, header=None).astype(str)
        
        # Common keywords to skip (headers, labels, etc.)
        skip_keywords = ['s.no', 'sno', 'amount', 'total', 'favouring', 'name', 
                        'date', 'invoice', 'description', 'particulars', 'remarks']
        
        target_col_idx = -1
        header_row_idx = -1
        
        # Step 1: Find the "FAVOURING" Header
        for row_idx, row in df.iterrows():
            row_vals = [str(v).strip().upper() for v in row.values]
            for col_idx, val in enumerate(row_vals):
                if "FAVOURING" in val:
                    target_col_idx = col_idx
                    header_row_idx = row_idx
                    print(f"🔍 Found Header 'FAVOURING' at Row {row_idx}, Col {col_idx}")
                    break
            if target_col_idx != -1: break
            
        # Step 2: Extract Value from Rows BELOW the Header
        if target_col_idx != -1:
            # Check next 5 rows
            for i in range(1, 6):
                if header_row_idx + i < len(df):
                    val = str(df.iloc[header_row_idx + i, target_col_idx]).strip()
                    if val and val.lower() not in ['nan', 'none', ''] and len(val) > 2:
                        print(f"✅ Extracted Customer (Table Format): {val}")
                        return val
        
        # Fallback
        return "Unknown"
    except Exception as e:
        print(f"❌ Error extracting customer: {e}")
        return "Unknown"

def fetch_from_zoho():
    try:
        init_db()
        from db_manager import check_job_exists_by_invoice
        print(f"Connecting to Zoho Mail ({EMAIL_USER})...")
        mail = imaplib.IMAP4_SSL(IMAP_SERVER, 993)
        mail.login(EMAIL_USER, EMAIL_PASS)
        mail.select("INBOX")

        # Search for all recent emails
        status, messages = mail.search(None, 'ALL')
        if status != 'OK' or not messages[0]: return print("No emails found.")
        
        msg_ids = messages[0].split()
        print(f"Scanning emails for Subject: 'accounts approval' (No Time Filter)...")
        
        for i in msg_ids[-30:]: # Checking last 30 emails
            res, msg_data = mail.fetch(i, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    # Time Filter REMOVED
                    
                    subject = str(msg["Subject"]).lower()
                    
                    # STRICT SUBJECT CHECK
                    if "accounts approval" not in subject:
                        continue
                        
                    print(f"🎯 Found Matching Mail: '{msg['Subject']}'")
                    temp_excel = None
                    temp_pdfs = []
                    
                    # Walk through attachments
                    for part in msg.walk():
                        if part.get_content_maintype() == 'multipart': continue
                        if part.get('Content-Disposition') is None: continue
                        
                        filename = part.get_filename()
                        if filename:
                            fn_lower = filename.lower()
                            
                            safe_fn = sanitize_filename(filename)
                            # Sort and move files
                            if fn_lower.endswith(('.xlsx', '.xls')):
                                save_path = os.path.abspath(os.path.join(EXCEL_DIR, safe_fn))
                                with open(save_path, "wb") as f:
                                    f.write(part.get_payload(decode=True))
                                temp_excel = save_path
                            elif fn_lower.endswith('.pdf'):
                                save_path = os.path.abspath(os.path.join(INVOICE_DIR, safe_fn))
                                with open(save_path, "wb") as f:
                                    f.write(part.get_payload(decode=True))
                                temp_pdfs.append(save_path)
                            elif fn_lower.endswith('.zip'):
                                zip_temp = os.path.abspath(os.path.join(BASE_UPLOAD, safe_fn))
                                with open(zip_temp, "wb") as f:
                                    f.write(part.get_payload(decode=True))
                                zip_docs = handle_zip(zip_temp, BASE_UPLOAD)
                                if zip_docs["excel"]: temp_excel = zip_docs["excel"]
                                temp_pdfs.extend(zip_docs["invoices"])
                                try: os.remove(zip_temp) # Cleanup ZIP
                                except: pass

                    # STRICT CHECK: Must have both Excel and PDF
                    if temp_excel and temp_pdfs:
                        customer = extract_customer_from_excel(temp_excel)
                        
                        # Extract ALL invoice numbers from PDF filenames
                        all_inv_nos = [os.path.basename(p).replace('.pdf', '').strip() for p in temp_pdfs]
                        
                        # Simplified duplicate check: if first invoice already exists, we skip the whole mail
                        if not check_job_exists_by_invoice(all_inv_nos[0]):
                            job_id = add_job(temp_excel, temp_pdfs, customer)
                            print(f"✅ SUCCESS: Saved 1 Job with {len(temp_pdfs)} invoices | ID: #{job_id}")
                        else:
                            print(f"⏭️ DUPLICATE SKIPPED: Invoice {all_inv_nos[0]} already exists in DB.")

        mail.close()
        mail.logout()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    fetch_from_zoho()
