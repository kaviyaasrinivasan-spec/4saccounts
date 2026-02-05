import psycopg2
from psycopg2.extras import RealDictCursor

config = {
    "host": "103.14.121.15",
    "database": "accounts",
    "user": "sql_developer",
    "password": "Dev@123",
    "port": "5432"
}

def view_data():
    try:
        conn = psycopg2.connect(**config)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT id, customer_name, invoice_no, excel_path, invoice_path FROM mail_jobs ORDER BY id DESC LIMIT 5;")
        rows = cur.fetchall()
        print("Latest Data in ACCOUNTS database:")
        for r in rows:
            print(f"ID: {r['id']} | Customer: {r['customer_name']} | Inv: {r['invoice_no']}")
            print(f"  Excel: {r['excel_path']}")
            print(f"  Invoice: {r['invoice_path']}")
            print("-" * 50)
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    view_data()
