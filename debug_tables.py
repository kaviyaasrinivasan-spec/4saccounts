import psycopg2

def check_table(db_name):
    config = {
        "host": "103.14.121.15",
        "database": db_name,
        "user": "sql_developer",
        "password": "Dev@123",
        "port": "5432"
    }
    try:
        conn = psycopg2.connect(**config)
        cur = conn.cursor()
        cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';")
        tables = cur.fetchall()
        print(f"Tables in {db_name}:")
        for t in tables:
            print(f"- {t[0]}")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error in {db_name}: {e}")

if __name__ == "__main__":
    for db in ["mydb", "accounts", "4s_logistics", "postgres"]:
        check_table(db)
