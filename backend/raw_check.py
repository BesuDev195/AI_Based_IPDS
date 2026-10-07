import sqlite3
conn = sqlite3.connect('ai_nidps.db')
cursor = conn.cursor()
cursor.execute("SELECT id, status, last_heartbeat FROM agents")
for row in cursor.fetchall():
    print(row)
conn.close()
