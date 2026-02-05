import psycopg2

conn = psycopg2.connect(
    host='103.14.121.15',
    database='accounts',
    user='sql_developer',
    password='Dev@123',
    port='5432'
)

cur = conn.cursor()
cur.execute("UPDATE mail_jobs SET customer_name = 'WANHAI LINES LTD' WHERE id = 15;")
conn.commit()
print('✅ Updated customer name for Job ID 15')

cur.close()
conn.close()
