from app import process_single_job
import time
import psycopg2
from psycopg2.extras import RealDictCursor
from db_manager import DB_CONFIG

def force_ctl_job():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    # Find the job ID for CTL Logistics invoice
    cur.execute("SELECT id FROM mail_jobs WHERE results::text LIKE '%SZCNN25173454%' OR results::text LIKE '%CTL LOGISTICS%' ORDER BY id DESC LIMIT 1")
    job = cur.fetchone()
    
    if job:
        job_id = job['id']
        print(f"Found CTL Job ID: {job_id}. Reprocessing...")
        process_single_job(job_id)
        print("Done reprocessing.")
    else:
        print("Could not find CTL Logistics job in database.")
        
    cur.close()
    conn.close()

if __name__ == "__main__":
    force_ctl_job()
