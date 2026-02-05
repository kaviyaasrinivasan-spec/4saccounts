import psycopg2

DB_CONFIG = {
    "host": "103.14.121.15",
    "database": "postgres", # Connect to default postgres first
    "user": "sql_developer",
    "password": "Dev@123",
    "port": "5432"
}

def list_dbs():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute("SELECT datname FROM pg_database WHERE datistemplate = false;")
        dbs = cur.fetchall()
        print("Available Databases on 103.14.121.15:")
        for db in dbs:
            print(f"- {db[0]}")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    list_dbs()
