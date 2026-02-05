import win32com.client
import os
import time
import zipfile
from datetime import datetime
import pandas as pd
from db_manager import add_job, init_db

# Configuration
DOWNLOAD_FOLDER = os.path.join(os.getcwd(), 'downloads')
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

def extract_customer_from_excel(path):
    try:
        df = pd.read_excel(path, header=None).astype(str)
        for _, row in df.iterrows():
            row_vals = [v.upper() for v in row.values]
            if "IMPORTER" in row_vals or "FAVOURING" in row_vals:
                return str(row_vals[1]) if len(row_vals) > 1 else "Unknown"
        return "Unknown"
    except: return "Unknown"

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

def fetch_emails_from_outlook():
    print(f"Connecting to Outlook...")
    try:
        outlook = win32com.client.Dispatch("Outlook.Application").GetNamespace("MAPI")
        inbox = outlook.GetDefaultFolder(6) 
        messages = inbox.Items
        messages.Sort("[ReceivedTime]", True)

        print(f"Checking last 20 messages for shipments...")
        
        # Check last 20 messages based on screenshot
        for i in range(1, 21):
            try:
                message = messages.Item(i)
                subject = str(message.Subject)
                print(f"Checking {i}/20: {subject}")
                sender = str(message.SenderEmailAddress).lower()
                
                # Matching logic based on screenshot
                is_relevant = "4S" in subject.upper() or "WORKBOOSTER" in sender or "DOCKET" in subject.upper()
                
                if is_relevant:
                    print(f"Checking Email: {subject} from {sender}")
                    attachments = message.Attachments
                    if attachments.Count == 0: continue

                    job_id_str = datetime.now().strftime("%Y%m%d_%H%M%S") + f"_{i}"
                    job_path = os.path.join(DOWNLOAD_FOLDER, job_id_str)
                    os.makedirs(job_path, exist_ok=True)

                    excel_path = None
                    invoice_paths = []

                    for j in range(1, attachments.Count + 1):
                        att = attachments.Item(j)
                        filename = att.FileName
                        save_path = os.path.abspath(os.path.join(job_path, filename))
                        att.SaveAsFile(save_path)
                        
                        if filename.lower().endswith(('.xlsx', '.xls')):
                            excel_path = save_path
                        elif filename.lower().endswith('.pdf'):
                            invoice_paths.append(save_path)
                        elif filename.lower().endswith('.zip'):
                            # Extract ZIP content
                            zip_docs = handle_zip(save_path, job_path)
                            if zip_docs["excel"]: excel_path = zip_docs["excel"]
                            invoice_paths.extend(zip_docs["invoices"])

                    if excel_path:
                        customer = extract_customer_from_excel(excel_path)
                        try:
                            job_id = add_job(excel_path, invoice_paths, customer)
                            print(f"✅ Job #{job_id} created for {customer}")
                            # message.UnRead = False # Optional: mark as read
                        except: pass
            except: continue
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    fetch_emails_from_outlook()
