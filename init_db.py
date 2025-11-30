import sqlite3

DB_NAME = "users.db"

conn = sqlite3.connect(DB_NAME)

# ---------------- USERS ----------------
conn.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fullname TEXT NOT NULL,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    bio TEXT DEFAULT '',
    points INTEGER DEFAULT 0,
    projects INTEGER DEFAULT 0,
    profile_pic TEXT DEFAULT '/static/default-pfp.png',
    is_private INTEGER DEFAULT 0,
    member_since TEXT DEFAULT (DATE('now'))
);
""")

# ---------------- STORIES ----------------
conn.execute("""
CREATE TABLE IF NOT EXISTS stories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT DEFAULT (DATETIME('now')),
    FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
);
""")

# ---------------- FOLLOWERS ----------------
conn.execute("""
CREATE TABLE IF NOT EXISTS followers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    follower_username TEXT NOT NULL,
    following_username TEXT NOT NULL,
    UNIQUE(follower_username, following_username),
    FOREIGN KEY (follower_username) REFERENCES users(username) ON DELETE CASCADE,
    FOREIGN KEY (following_username) REFERENCES users(username) ON DELETE CASCADE
);
""")

# ---------------- LIBRARY (Saved Stories) ----------------
conn.execute("""
CREATE TABLE IF NOT EXISTS library (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    story_id INTEGER NOT NULL,
    UNIQUE(username, story_id),
    FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE,
    FOREIGN KEY (story_id) REFERENCES stories(id) ON DELETE CASCADE
);
""")

conn.commit()
conn.close()

print("Database and tables created successfully!")
