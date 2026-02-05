import psycopg2
from db_manager import DB_CONFIG

def reset_error_jobs():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("UPDATE mail_jobs SET status = 'PENDING', results = NULL WHERE status = 'ERROR' OR status = 'NOT APPROVED'")
    conn.commit()
    print("Jobs reset to PENDING.")
    cur.close()
    conn.close()

if __name__ == "__main__":
    reset_error_jobs()
