import sqlite3

DB_NAME = "users.db"
conn = sqlite3.connect(DB_NAME)

try:
    conn.execute("ALTER TABLE users ADD COLUMN bio TEXT DEFAULT ''")
    print("Added column: bio")
except:
    print("bio column already exists")

try:
    conn.execute("ALTER TABLE users ADD COLUMN is_private INTEGER DEFAULT 0")
    print("Added column: is_private")
except:
    print("is_private column already exists")

conn.commit()
conn.close()

print("Database updated successfully!")
