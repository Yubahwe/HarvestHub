from utils.database import get_db_connection

print("Testing database connection...")
conn = get_db_connection()

if conn:
    print("✅ Connection successful!")
    cursor = conn.cursor()
    cursor.execute("SELECT @@VERSION")
    print(cursor.fetchone()[0][:100])
    conn.close()
else:
    print("❌ Connection failed")