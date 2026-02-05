import psycopg2
from psycopg2.extras import RealDictCursor
from db_manager import DB_CONFIG
import os

def find_ctl_invoice():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT invoice_path FROM invoices_job WHERE invoice_no LIKE '%25173454%' LIMIT 1")
    r = cur.fetchone()
    if r:
        path = r['invoice_path']
        print(f"Invoice Path: {path}")
        print(f"File exists: {os.path.exists(path)}")
        
        # Also check uploads folder
        if not os.path.exists(path):
            # Try to find in uploads
            invoice_name = os.path.basename(path)
            alt_path = os.path.join("uploads", "invoices", invoice_name)
            print(f"Alternative path: {alt_path}")
            print(f"Alt exists: {os.path.exists(alt_path)}")
    else:
        print("Invoice not found in database")
    cur.close()
    conn.close()

if __name__ == "__main__":
    find_ctl_invoice()
