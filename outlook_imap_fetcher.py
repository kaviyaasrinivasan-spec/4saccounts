import imaplib
import email
import os
import zipfile
from datetime import datetime
import pandas as pd
from db_manager import add_job, init_db

# EMAIL CONFIGURATION
EMAIL_USER = "kaviya.s@workboosterai.com"
EMAIL_PASS = "YOUR_EMAIL_PASSWORD_HERE" # <--- ENTER YOUR EMAIL PASSWORD
IMAP_SERVER = "outlook.office365.com"

# FOLDER CONFIG
DOWNLOAD_FOLDER = os.path.join(os.getcwd(), 'downloads')
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

def handle_zip(zip_path, extract_to):
    docs = {"excel": None, "invoices": []}
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
            for filename in zip_ref.namelist():
                full_path = os.path.abspath(os.path.join(extract_to, filename))
                if filename.lower().endswith(('.xlsx', '.xls')):
                    docs["excel"] = full_path
                elif filename.lower().endswith('.pdf'):
                    docs["invoices"].append(full_path)
    except: pass
    return docs

def extract_customer_from_excel(path):
    try:
        df = pd.read_excel(path, header=None).astype(str)
        for _, row in df.iterrows():
            row_vals = [v.upper() for v in row.values]
            if "IMPORTER" in row_vals or "FAVOURING" in row_vals:
                return str(row_vals[1]) if len(row_vals) > 1 else "Unknown"
        return "Unknown"
    except: return "Unknown"

def fetch_via_imap():
    try:
        init_db()
        print(f"Connecting to {IMAP_SERVER}...")
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_USER, EMAIL_PASS)
        mail.select("inbox")

        # Search for relevant emails (last 20)
        # We search for "4S" in subject or emails from "workboosterai"
        status, messages = mail.search(None, '(OR SUBJECT "4S" FROM "workboosterai")')
        
        if status != 'OK':
            print("No matching emails found.")
            return

        msg_ids = messages[0].split()
        for i in msg_ids[-10:]: # Look at last 10 matches
            res, msg_data = mail.fetch(i, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    subject = str(msg["Subject"])
                    sender = str(msg["From"])
                    print(f"Checking: {subject} from {sender}")

                    excel_path = None
                    invoice_paths = []
                    job_id_str = datetime.now().strftime("%Y%m%d_%H%M%S") + f"_{i.decode()}"
                    job_path = os.path.join(DOWNLOAD_FOLDER, job_id_str)
                    os.makedirs(job_path, exist_ok=True)

                    for part in msg.walk():
                        if part.get_content_maintype() == 'multipart': continue
                        if part.get('Content-Disposition') is None: continue

                        filename = part.get_filename()
                        if filename:
                            save_path = os.path.abspath(os.path.join(job_path, filename))
                            with open(save_path, "wb") as f:
                                f.write(part.get_payload(decode=True))
                            print(f"Downloaded: {filename}")

                            if filename.lower().endswith(('.xlsx', '.xls')):
                                excel_path = save_path
                            elif filename.lower().endswith('.pdf'):
                                invoice_paths.append(save_path)
                            elif filename.lower().endswith('.zip'):
                                zip_docs = handle_zip(save_path, job_path)
                                if zip_docs["excel"]: excel_path = zip_docs["excel"]
                                invoice_paths.extend(zip_docs["invoices"])

                    if excel_path:
                        customer = extract_customer_from_excel(excel_path)
                        job_id = add_job(excel_path, invoice_paths, customer)
                        print(f"✅ Job #{job_id} stored in DB for {customer}")

        mail.close()
        mail.logout()
    except Exception as e:
        print(f"IMAP Error: {e}")

if __name__ == "__main__":
    fetch_via_imap()
