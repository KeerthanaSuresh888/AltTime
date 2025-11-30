import sqlite3

DB_NAME = "users.db"

def check_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row

    # Check users
    print("\n=== USERS ===")
    users = conn.execute("SELECT id, username, email FROM users").fetchall()
    if users:
        for u in users:
            print(f"ID: {u['id']}, Username: {u['username']}, Email: {u['email']}")
    else:
        print("No users found.")

    # Check stories
    print("\n=== STORIES ===")
    stories = conn.execute("SELECT id, username, title FROM stories").fetchall()
    if stories:
        for s in stories:
            print(f"ID: {s['id']}, User: {s['username']}, Title: {s['title']}")
    else:
        print("No stories found.")

    conn.close()

if __name__ == "__main__":
    check_db()
