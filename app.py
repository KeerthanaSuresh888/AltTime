from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
from passlib.hash import scrypt
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret123"

# ---------------- CONFIG ----------------
UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ---------------- DATABASE ----------------
DB_NAME = "users.db"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# ---------------- AUTH ROUTES ----------------
@app.route("/")
def login_page():
    return render_template("login.html")

@app.route("/signup")
def signup_page():
    return render_template("signup.html")

@app.route("/login", methods=["POST"])
def login():
    username = request.form["username"]
    password = request.form["password"]
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    conn.close()
    if user and scrypt.verify(password, user["password"]):
        session["username"] = username
        return redirect(url_for("homepage"))
    flash("Invalid username or password")
    return redirect(url_for("login_page"))

@app.route("/register", methods=["POST"])
def register():
    fullname = request.form["fullname"]
    username = request.form["username"]
    password = request.form["password"]
    confirm = request.form["confirm_password"]

    if password != confirm:
        flash("Passwords do not match")
        return redirect(url_for("signup_page"))

    conn = get_db_connection()
    existing = conn.execute(
        "SELECT * FROM users WHERE username=?", (username,)
    ).fetchone()

    if existing:
        flash("Username already exists")
        conn.close()
        return redirect(url_for("signup_page"))

    hashed = scrypt.hash(password)
    conn.execute(
        "INSERT INTO users (fullname, username,password, points, is_private) VALUES (?, ?, ?, 0, 0)",
        (fullname, username,hashed)
    )
    conn.commit()
    conn.close()
    session["username"] = username
    return redirect(url_for("homepage"))

# ---------------- PROFILE ----------------
@app.route("/profile")
def profile_page():
    if "username" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username=?", (session["username"],)).fetchone()
    stories = conn.execute("SELECT * FROM stories WHERE username=? ORDER BY id DESC", (session["username"],)).fetchall()
    story_count = len(stories)
    followers_count = conn.execute("SELECT COUNT(*) as count FROM followers WHERE following_username=?", (session["username"],)).fetchone()["count"]
    following_count = conn.execute("SELECT COUNT(*) as count FROM followers WHERE follower_username=?", (session["username"],)).fetchone()["count"]
    conn.close()

    return render_template(
        "profile.html",
        user=user,
        stories=stories,
        story_count=story_count,
        followers_count=followers_count,
        following_count=following_count
    )

# ---------------- HOMEPAGE ----------------
@app.route("/homepage")
def homepage():
    if "username" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    stories = conn.execute("SELECT * FROM stories ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("homepage.html", stories=stories, username=session["username"])

# ---------------- CREATE STORY ----------------
@app.route("/create", methods=["GET", "POST"])
def create_page():
    if "username" not in session:
        return redirect(url_for("login_page"))

    if request.method == "POST":
        title = request.form["title"].strip()
        content = request.form["content"].strip()
        if not title or not content:
            flash("Please fill in all fields.")
            return redirect(url_for("create_page"))

        conn = get_db_connection()
        conn.execute("INSERT INTO stories (username, title, content) VALUES (?, ?, ?)", (session["username"], title, content))
        conn.commit()
        conn.close()
        return redirect(url_for("homepage"))

    return render_template("create.html")

# ---------------- STORY PAGE ----------------
@app.route("/story/<int:story_id>")
def story_page(story_id):
    if "username" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    story = conn.execute("SELECT * FROM stories WHERE id=?", (story_id,)).fetchone()

    if not story:
        conn.close()
        return "Story not found", 404

    author = conn.execute("SELECT * FROM users WHERE username=?", (story["username"],)).fetchone()

    # Is this my own story?
    is_owner = (session["username"] == story["username"])

    # If not owner → check follow status
    if not is_owner:
        follow = conn.execute(
            "SELECT * FROM followers WHERE follower_username=? AND following_username=?",
            (session["username"], story["username"])
        ).fetchone()
        following = bool(follow)
    else:
        following = False  # No follow button for yourself

    # Saved?
    saved = conn.execute(
        "SELECT * FROM library WHERE username=? AND story_id=?",
        (session["username"], story_id)
    ).fetchone()

    conn.close()

    return render_template(
        "story.html",
        story=story,
        author=author,
        is_owner=is_owner,   # <-- IMPORTANT
        following=following,
        saved=bool(saved),
        username=session["username"]
    )

# ---------------- FOLLOW / UNFOLLOW ----------------
@app.route("/follow/<string:username>")
def follow_user(username):
    if "username" not in session:
        return redirect(url_for("login_page"))
    if session["username"] == username:
        flash("You cannot follow yourself.")
        return redirect(request.referrer)

    conn = get_db_connection()
    conn.execute("INSERT OR IGNORE INTO followers (follower_username, following_username) VALUES (?, ?)", (session["username"], username))
    conn.execute("UPDATE users SET points = points + 10 WHERE username=?", (username,))
    conn.commit()
    conn.close()
    return redirect(request.referrer)

@app.route("/unfollow/<string:username>")
def unfollow_user(username):
    if "username" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    conn.execute("DELETE FROM followers WHERE follower_username=? AND following_username=?", (session["username"], username))
    conn.execute("UPDATE users SET points = points - 10 WHERE username=?", (username,))
    conn.commit()
    conn.close()
    return redirect(request.referrer)

# ---------------- LIBRARY ----------------
@app.route("/library")
def library_page():
    if "username" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    stories = conn.execute("""SELECT stories.* FROM library
                              JOIN stories ON stories.id = library.story_id
                              WHERE library.username=? ORDER BY library.id DESC""", (session["username"],)).fetchall()
    conn.close()
    return render_template("library.html", stories=stories)

@app.route("/save/<int:story_id>")
def save_story(story_id):
    if "username" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    conn.execute("INSERT OR IGNORE INTO library (username, story_id) VALUES (?, ?)", (session["username"], story_id))
    author = conn.execute("SELECT username FROM stories WHERE id=?", (story_id,)).fetchone()
    if author:
        conn.execute("UPDATE users SET points = points + 5 WHERE username=?", (author["username"],))
    conn.commit()
    conn.close()
    return redirect(request.referrer)

@app.route("/unsave/<int:story_id>")
def unsave_story(story_id):
    if "username" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    conn.execute("DELETE FROM library WHERE username=? AND story_id=?", (session["username"], story_id))
    author = conn.execute("SELECT username FROM stories WHERE id=?", (story_id,)).fetchone()
    if author:
        conn.execute("UPDATE users SET points = points - 5 WHERE username=?", (author["username"],))
    conn.commit()
    conn.close()
    return redirect(request.referrer)

# ---------------- EDIT PROFILE ----------------
@app.route("/edit-pfp", methods=["GET", "POST"])
def edit_pfp():
    if "username" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username=?", (session["username"],)).fetchone()
    if request.method == "POST":
        file = request.files.get("pfp")
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            conn.execute("UPDATE users SET profile_pic=? WHERE username=?", (f"/static/uploads/{filename}", session["username"]))
            conn.commit()
            return redirect(url_for("profile_page"))
    conn.close()
    return render_template("edit-pfp.html", user=user)

@app.route("/edit-username", methods=["GET", "POST"])
def edit_username():
    if "username" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    if request.method == "POST":
        new_username = request.form["new_username"].strip()
        existing = conn.execute("SELECT * FROM users WHERE username=?", (new_username,)).fetchone()
        if existing:
            flash("That username is already taken.")
            return redirect(request.url)
        conn.execute("UPDATE users SET username=? WHERE username=?", (new_username, session["username"]))
        conn.commit()
        session["username"] = new_username
        return redirect(url_for("profile_page"))

    user = conn.execute("SELECT * FROM users WHERE username=?", (session["username"],)).fetchone()
    conn.close()
    return render_template("edit-username.html", user=user)

# ---------------- SETTINGS PAGE ----------------
@app.route("/settings", methods=["GET"])
def settings_page():
    if "username" not in session:
        return redirect(url_for("login_page"))
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username=?", (session["username"],)).fetchone()
    conn.close()
    return render_template("settings.html", user=user)

@app.route("/save-settings", methods=["POST"])
def save_settings():
    if "username" not in session:
        return redirect(url_for("login_page"))

    new_username = request.form.get("username").strip()
    bio = request.form.get("bio", "").strip()
    file = request.files.get("profile_pic")

    conn = get_db_connection()
    
    # Update username if changed
    if new_username and new_username != session["username"]:
        existing = conn.execute("SELECT * FROM users WHERE username=?", (new_username,)).fetchone()
        if existing:
            flash("That username is already taken.")
            conn.close()
            return redirect(url_for("settings_page"))
        conn.execute("UPDATE users SET username=? WHERE username=?", (new_username, session["username"]))
        session["username"] = new_username

    # Update bio
    conn.execute("UPDATE users SET bio=? WHERE username=?", (bio, session["username"]))

    # Update profile picture if uploaded
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
        conn.execute("UPDATE users SET profile_pic=? WHERE username=?", (f"/static/uploads/{filename}", session["username"]))

    conn.commit()
    conn.close()
    
    return redirect(url_for("profile_page"))

# ---------------- DELETE ACCOUNT ----------------
@app.route("/delete-account")
def delete_account():
    if "username" not in session:
        return redirect(url_for("login_page"))

    username = session["username"]
    conn = get_db_connection()
    conn.execute("DELETE FROM users WHERE username=?", (username,))
    conn.execute("DELETE FROM stories WHERE username=?", (username,))
    conn.execute("DELETE FROM library WHERE username=?", (username,))
    conn.execute("DELETE FROM followers WHERE follower_username=? OR following_username=?", (username, username))
    conn.commit()
    conn.close()

    session.clear()
    flash("Your account has been deleted.")
    return redirect(url_for("login_page"))

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login_page"))

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)
