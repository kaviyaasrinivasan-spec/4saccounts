import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
from db_manager import DB_CONFIG
import os

def debug_job(job_id):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT excel_path FROM mail_jobs WHERE id = %s", (job_id,))
    job = cur.fetchone()
    if not job:
        print("Job not found")
        return

    path = job['excel_path']
    print(f"Excel Path: {path}")
    
    raw_df = pd.read_excel(path, header=None)
    header_idx = 0
    for i, row in raw_df.iterrows():
        row_vals = [str(v).upper() for v in row.values]
        if any("FAVOURING NAME" in v or "IMPORTER" in v for v in row_vals):
            header_idx = i; break
    
    df = pd.read_excel(path, header=header_idx)
    df.columns = [str(c).strip().upper() for c in df.columns]
    print(f"Columns: {df.columns.tolist()}")
    
    # Identify Approval Column
    appr_cols = [c for c in df.columns if "APPROVAL STATUS" in c or "APPROVAL STTAUS" in c]
    if not appr_cols:
        appr_cols = [c for c in df.columns if "APPROVAL" in c]
    print(f"Selected Approval Column: {appr_cols[0] if appr_cols else 'None'}")
    
    if appr_cols:
        print("First 5 rows of Approval Column:")
        print(df[appr_cols[0]].head())

    cur.close()
    conn.close()

if __name__ == "__main__":
    debug_job(11)
