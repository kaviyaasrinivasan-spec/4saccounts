import psycopg2
from psycopg2.extras import RealDictCursor
from db_manager import DB_CONFIG

def check_invoice():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT invoice_path, amount, calculation FROM invoices_job WHERE invoice_no LIKE '%SZCNN25173454%' LIMIT 1")
    r = cur.fetchone()
    if r:
        print(f"Invoice Path: {r['invoice_path']}")
        print(f"Amount: {r['amount']}")
        print(f"Calculation: {r['calculation']}")
    else:
        print("Invoice not found")
    cur.close()
    conn.close()

if __name__ == "__main__":
    check_invoice()
