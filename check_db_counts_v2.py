import psycopg2

def check_counts():
    dbs = ["accounts", "mydb", "postgres", "UAT"]
    results = []
    for db in dbs:
        config = {
            "host": "103.14.121.15",
            "database": db,
            "user": "sql_developer",
            "password": "Dev@123",
            "port": "5432"
        }
        try:
            conn = psycopg2.connect(**config)
            cur = conn.cursor()
            cur.execute("SELECT count(*) FROM mail_jobs;")
            count = cur.fetchone()[0]
            results.append(f"Database '{db}' -> mail_jobs has {count} rows.")
            cur.close()
            conn.close()
        except Exception as e:
            results.append(f"Database '{db}' -> Error: {e}")
    
    with open("db_report.txt", "w") as f:
        f.write("\n".join(results))

if __name__ == "__main__":
    check_counts()
