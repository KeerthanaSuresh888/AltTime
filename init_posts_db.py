import sqlite3

conn = sqlite3.connect("users.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT CHECK(category IN ('story', 'poem')) NOT NULL,
    date_posted TEXT DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (username) REFERENCES users(username)
)
""")

conn.commit()
conn.close()
print("Posts table created successfully!")
