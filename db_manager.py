import psycopg2
from psycopg2.extras import RealDictCursor
import json
import os
from datetime import datetime

# DB Configuration - Please update your password!
DB_CONFIG = {
    "host": "103.14.121.15",
    "database": "accounts",
    "user": "sql_developer",
    "password": "Dev@123",
    "port": "5432"
}

def get_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"PostgreSQL Connection Error: {e}")
        return None

def init_db():
    conn = get_db_connection()
    if not conn: return
    
    cur = conn.cursor()
    # Master Table: Jobs (One per Email)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS mail_jobs (
            id SERIAL PRIMARY KEY,
            date DATE DEFAULT CURRENT_DATE,
            customer_name VARCHAR(200),
            status VARCHAR(50) DEFAULT 'PENDING',
            excel_path TEXT,
            results JSONB
        );
    """)
    # Child Table: Individual Invoices
    cur.execute("""
        CREATE TABLE IF NOT EXISTS invoices_job (
            id SERIAL PRIMARY KEY,
            job_id INTEGER REFERENCES mail_jobs(id) ON DELETE CASCADE,
            invoice_no VARCHAR(100) UNIQUE, -- Added UNIQUE for safety
            invoice_path TEXT,
            amount DECIMAL(15,2),
            calculation TEXT,
            manual_status_dashboard VARCHAR(50) DEFAULT 'Select',
            manual_status_modal VARCHAR(50) DEFAULT 'Select'
        );
    """)
    conn.commit()
    cur.close()
    conn.close()

def add_job(excel_path, invoice_paths, customer_name="Unknown"):
    conn = get_db_connection()
    if not conn: return None
    
    excel_abs = os.path.abspath(excel_path)

    cur = conn.cursor()
    try:
        # 1. Insert Master Job
        cur.execute("""
            INSERT INTO mail_jobs (date, customer_name, status, excel_path)
            VALUES (%s, %s, 'PENDING', %s)
            RETURNING id;
        """, (datetime.now().date(), customer_name, excel_abs))
        
        job_id = cur.fetchone()[0]
        
        # 2. Insert Individual Invoices into the new table
        for path in invoice_paths:
            inv_no = os.path.basename(path).replace('.pdf', '')
            cur.execute("""
                INSERT INTO invoices_job (job_id, invoice_no, invoice_path)
                VALUES (%s, %s, %s)
                ON CONFLICT (invoice_no) DO NOTHING;
            """, (job_id, inv_no, os.path.abspath(path)))
            
        conn.commit()
        return job_id
    except Exception as e:
        print(f"Error adding job: {e}")
        conn.rollback()
        return None
    finally:
        cur.close()
        conn.close()

def check_job_exists_by_invoice(invoice_no):
    """Check if a job with the same invoice number already exists in child table"""
    conn = get_db_connection()
    if not conn: return False
    cur = conn.cursor()
    # Check if this invoice number is already linked to any job
    cur.execute("SELECT id FROM invoices_job WHERE invoice_no = %s", (invoice_no,))
    exists = cur.fetchone() is not None
    cur.close()
    conn.close()
    return exists

def get_pending_jobs():
    conn = get_db_connection()
    if not conn: return []
    
    cur = conn.cursor(cursor_factory=RealDictCursor)
    # Case-insensitive check just in case of manual DB edits
    cur.execute("SELECT * FROM mail_jobs WHERE UPPER(status) = 'PENDING' ORDER BY date DESC, id DESC;")
    jobs = cur.fetchall()
    cur.close()
    conn.close()
    return jobs

def update_job_results(job_id, status, results):
    conn = get_db_connection()
    if not conn: return
    
    cur = conn.cursor()
    try:
        # Update Master Table
        cur.execute("""
            UPDATE mail_jobs 
            SET status = %s, results = %s 
            WHERE id = %s;
        """, (status, json.dumps(results), job_id))

        # Update Child Table (Individual Invoices)
        # Results usually contains {"details": [...]} where each item has invoice_no
        if isinstance(results, dict) and "details" in results:
            for d in results["details"]:
                inv_no = d.get("invoice_no")
                inv_amt = d.get("invoice_amount")
                # Handle cases where amount is 'Not Found'
                try: 
                    clean_amt = float(inv_amt) if str(inv_amt).replace('.','').isdigit() else 0.0
                except: clean_amt = 0.0
                
                cur.execute("""
                    UPDATE invoices_job 
                    SET amount = %s, calculation = %s
                    WHERE job_id = %s AND invoice_no = %s;
                """, (clean_amt, d.get("calculation"), job_id, inv_no))

        conn.commit()
    except Exception as e:
        print(f"Error updating job results: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()

def update_manual_status(target_type, target_id, status_val, job_id=None):
    """
    target_type: 'dashboard' or 'modal'
    target_id: invoice_no (for dashboard) or list_index (for modal)
    """
    conn = get_db_connection()
    if not conn: return False
    cur = conn.cursor()
    try:
        if target_type == 'dashboard':
            # Dashboard status - we apply to all invoices belonging to this JOB
            cur.execute("UPDATE invoices_job SET manual_status_dashboard = %s WHERE job_id = %s", 
                       (status_val, job_id))
        else:
            # Modal status - unique to EACH LINE ITEM. We save it in mail_jobs.results JSON
            # to ensure they are separate even if they share an invoice number.
            cur.execute("SELECT results FROM mail_jobs WHERE id = %s", (job_id,))
            res = cur.fetchone()
            if res and res[0]:
                results = json.loads(res[0]) if isinstance(res[0], str) else res[0]
                idx = int(target_id)
                if 'details' in results and 0 <= idx < len(results['details']):
                    results['details'][idx]['manual_status_modal'] = status_val
                    cur.execute("UPDATE mail_jobs SET results = %s WHERE id = %s", (json.dumps(results), job_id))
                    
                    # Optional: Also update the table column for the first matching invoice_no for DB traceability
                    inv_no = results['details'][idx].get('invoice_no')
                    if inv_no:
                        cur.execute("UPDATE invoices_job SET manual_status_modal = %s WHERE job_id = %s AND invoice_no = %s", 
                                   (status_val, job_id, inv_no))
        
        conn.commit()
        return True
    except Exception as e:
        print(f"Error updating manual status: {e}")
        conn.rollback()
        return False
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    init_db()
