import psycopg2
import json

def check_results():
    conn = psycopg2.connect(host='103.14.121.15', database='accounts', user='sql_developer', password='Dev@123', port='5432')
    cur = conn.cursor()
    cur.execute("SELECT id, invoice_no, results->>'details' FROM mail_jobs ORDER BY id DESC LIMIT 3")
    rows = cur.fetchall()
    for row in rows:
        jid, inv, details_str = row
        print(f"\n--- Job ID: {jid} | Invoice: {inv} ---")
        if details_str:
            details = json.loads(details_str)
            for d in details:
                print(f"  Customer: {d.get('customer')}")
                print(f"  Excel Amt: {d.get('excel_amount')}")
                print(f"  Invoice Amt: {d.get('invoice_amount')}")
                print(f"  Calculation: {d.get('calculation')}")
                print(f"  Status: {d.get('status')}")
        else:
            print("  No details found in results.")
    cur.close()
    conn.close()

if __name__ == "__main__":
    check_results()
