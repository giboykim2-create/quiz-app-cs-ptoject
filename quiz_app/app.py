from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"


# ---------------- DATABASE ----------------
def get_db():
    return sqlite3.connect("database.db", timeout=10)


def init_db():
    db = get_db()
    c = db.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS tests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        user_id INTEGER
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_id INTEGER,
        question TEXT,
        option1 TEXT,
        option2 TEXT,
        option3 TEXT,
        option4 TEXT,
        correct_answer INTEGER
    )
    """)

    # ✅ РЕЗУЛЬТАТЫ ТЕСТОВ
    c.execute("""
    CREATE TABLE IF NOT EXISTS results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        test_id INTEGER,
        score INTEGER,
        total INTEGER
    )
    """)

    db.commit()
    db.close()


# ---------------- HOME ----------------
@app.route("/")
def index():
    db = get_db()
    tests = db.execute("SELECT * FROM tests").fetchall()
    db.close()
    return render_template("index.html", tests=tests)


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        db = get_db()
        db.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (request.form["username"], request.form["password"])
        )
        db.commit()
        db.close()
        return redirect("/login")

    return render_template("register.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (request.form["username"], request.form["password"])
        ).fetchone()
        db.close()

        if user:
            session["user_id"] = user[0]
            return redirect("/")

    return render_template("login.html")


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ---------------- CREATE TEST ----------------
@app.route("/create_test", methods=["GET", "POST"])
def create_test():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        db = get_db()
        c = db.cursor()

        c.execute(
            "INSERT INTO tests (title, user_id) VALUES (?, ?)",
            (request.form["title"], session["user_id"])
        )

        test_id = c.lastrowid
        session["current_test"] = test_id

        db.commit()
        db.close()

        return redirect("/add_question")

    return render_template("create_test.html")


# ---------------- ADD QUESTION ----------------
@app.route("/add_question", methods=["GET", "POST"])
def add_question():
    test_id = session.get("current_test")

    if not test_id:
        return redirect("/")

    if request.method == "POST":
        db = get_db()

        db.execute("""
        INSERT INTO questions 
        (test_id, question, option1, option2, option3, option4, correct_answer)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            test_id,
            request.form["question"],
            request.form["option1"],
            request.form["option2"],
            request.form["option3"],
            request.form["option4"],
            int(request.form["correct"])
        ))

        db.commit()
        db.close()

        return redirect("/add_question")

    return render_template("add_question.html")


# ---------------- TAKE TEST ----------------
@app.route("/test/<int:test_id>", methods=["GET", "POST"])
def take_test(test_id):
    db = get_db()

    questions = db.execute(
        "SELECT * FROM questions WHERE test_id=?",
        (test_id,)
    ).fetchall()

    if not questions:
        db.close()
        return "❌ В этом тесте нет вопросов"

    if request.method == "POST":
        score = 0

        for q in questions:
            ans = request.form.get(str(q[0]))
            if ans and int(ans) == q[7]:
                score += 1

        # ✅ СОХРАНЕНИЕ РЕЗУЛЬТАТА
        db.execute("""
        INSERT INTO results (user_id, test_id, score, total)
        VALUES (?, ?, ?, ?)
        """, (
            session.get("user_id"),
            test_id,
            score,
            len(questions)
        ))

        db.commit()
        db.close()

        return render_template("result.html", score=score, total=len(questions))

    db.close()
    return render_template("take_test.html", questions=questions)

@app.route("/results")
def results():
    db = get_db()

    results = db.execute("""
    SELECT results.id, users.username, results.test_id, results.score, results.total
    FROM results
    LEFT JOIN users ON results.user_id = users.id
    ORDER BY results.id DESC
    """).fetchall()

    db.close()

    return render_template("results.html", results=results)


# ---------------- START ----------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)