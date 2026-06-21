import os
import ast
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from datetime import datetime
import io
import contextlib


app = Flask(__name__)

# --- SESSION CONFIGURATION ---
# Necessary for Flask to securely encrypt session data
app.secret_key = "codescope_secure_session_key_2026"

# --- SECURE FIXED PATHS FOR BOTH DATABASES ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGIN_DB_PATH = os.path.join(BASE_DIR, "database.db")      # Your login database
ANALYSIS_DB_PATH = os.path.join(BASE_DIR, "codescope.db")  # Your analysis metrics database

def init_analysis_db():
    """Ensures the analysis_history table exists in codescope.db"""
    try:
        conn = sqlite3.connect(ANALYSIS_DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                filename TEXT,
                lines INTEGER,
                functions INTEGER,
                classes INTEGER,
                loops INTEGER,
                conditions INTEGER,
                imports INTEGER,
                recursion TEXT,
                complexity TEXT,
                suggestion TEXT,
                analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Database setup notice: {e}")

# Run analysis table setup
init_analysis_db()


# --- AST CODE ANALYZER CLASS ---
class CodeAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.metrics = {
            "functions": 0,
            "classes": 0,
            "loops": 0,
            "conditions": 0,
            "imports": 0,
            "recursion": "No",
            "max_loop_depth": 0
        }
        self.current_loop_depth = 0

    def visit_FunctionDef(self, node):
        self.metrics["functions"] += 1
        for child in ast.walk(node):
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Name):
                if child.func.id == node.name:
                    self.metrics["recursion"] = "Yes"
        self.generic_visit(node)

    def visit_ClassDef(self, node):
        self.metrics["classes"] += 1
        self.generic_visit(node)

    def visit_For(self, node):
        self.metrics["loops"] += 1
        self.current_loop_depth += 1
        if self.current_loop_depth > self.metrics["max_loop_depth"]:
            self.metrics["max_loop_depth"] = self.current_loop_depth
        self.generic_visit(node)
        self.current_loop_depth -= 1

    def visit_While(self, node):
        self.metrics["loops"] += 1
        self.current_loop_depth += 1
        if self.current_loop_depth > self.metrics["max_loop_depth"]:
            self.metrics["max_loop_depth"] = self.current_loop_depth
        self.generic_visit(node)
        self.current_loop_depth -= 1

    def visit_If(self, node):
        self.metrics["conditions"] += 1
        self.generic_visit(node)

    def visit_Import(self, node):
        self.metrics["imports"] += len(node.names)
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        self.metrics["imports"] += len(node.names)
        self.generic_visit(node)


def save_to_database(username, filename, lines, metrics, complexity, suggestions):
    suggestion_str = " | ".join(suggestions)
    safe_username = username if username else "Anonymous"
    try:
        conn = sqlite3.connect(ANALYSIS_DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO analysis_history (
                username, filename, lines, functions, classes, loops,
                conditions, imports, recursion, complexity, suggestion
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            safe_username, filename, lines, metrics["functions"],
            metrics["classes"], metrics["loops"], metrics["conditions"],
            metrics["imports"], metrics["recursion"], complexity, suggestion_str
        ))
        conn.commit()
        conn.close()
        print(f"📁 SQLite Saved data successfully into: {ANALYSIS_DB_PATH} for user: {safe_username}")
        return True
    except Exception as e:
        print(f"❌ Database save error: {e}")
        return False


# --- YOUR ORIGINAL HOME PAGE & AUTHENTICATION (WITH SESSION ADDED) ---

@app.route('/')
def home():
    msg = request.args.get('msg')
    return render_template("index.html", msg=msg)

@app.route('/signup', methods=['POST'])
def signup():
    name = request.form['name']
    email = request.form['email']
    password = request.form['password']

    conn = sqlite3.connect(LOGIN_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                   (name, email, password))
    conn.commit()
    conn.close()

    return redirect(url_for('dashboard', msg="Signup successful"))

@app.route('/signin', methods=['POST'])
def signin():
    email = request.form['email']
    password = request.form['password']

    conn = sqlite3.connect(LOGIN_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, email FROM users WHERE email=? AND password=?", (email, password))
    user = cursor.fetchone()
    conn.close()

    if user:
        session['username'] = user[0]  
        print(f"👤 USER SIGNED IN: Active session set for '{user[0]}'")
        return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('home', msg="Invalid email or password"))


# --- YOUR ORIGINAL PAGE TEMPLATES (UNTOUCHED) ---

@app.route('/dashboard')
def dashboard(): return render_template("dashboard.html")

@app.route('/analyze')
def analyze(): return render_template("analyze.html")

@app.route('/learn')
def learn(): return render_template("learn.html")

@app.route('/lessons')
def lessons(): return render_template("lessons.html")

@app.route('/lesson/<topic>')
def lesson(topic): return render_template("lesson-details.html", topic=topic)

@app.route('/graph')
def graph(): return render_template("graph.html")

@app.route('/quiz')
def quiz(): return render_template("quiz.html")




@app.route('/reports')
@app.route('/report')
def report():
    username = session.get('username')
    if not username:
        return redirect(url_for('home', msg="Please sign in to view analytics."))

    # Initializing default database fallback counts
    records = []
    total_quizzes = 0
    avg_score_val = "0%"
    highest_quiz_score = 0
    time_spent_val = "00:00 mins"

    try:
        # Pulling your live code analyses
        conn = sqlite3.connect("codescope.db")
        cursor = conn.cursor()
        cursor.execute("""
            SELECT filename, analyzed_at, complexity
            FROM analysis_history
            WHERE username = ?
            ORDER BY analyzed_at DESC
        """, (username,))
        records = cursor.fetchall()
       
        # Pulling your live quiz entries to extract true metrics
        cursor.execute("""
            SELECT score, total_questions, duration_seconds
            FROM quiz_attempts
            WHERE username = ?
        """, (username,))
        quiz_records = cursor.fetchall()
        conn.close()

        if quiz_records:
            total_quizzes = len(quiz_records)
            running_pct_sum = 0
            accumulated_seconds = 0
           
            for score, total_q, duration in quiz_records:
                if total_q > 0:
                    running_pct_sum += (score / total_q) * 100
                accumulated_seconds += duration if duration else 0
                if score > highest_quiz_score:
                    highest_quiz_score = score
           
            avg_score_val = f"{round(running_pct_sum / total_quizzes, 1)}%"
            avg_seconds = accumulated_seconds // total_quizzes
            time_spent_val = f"{avg_seconds // 60:02d}:{avg_seconds % 60:02d} mins"

    except Exception as e:
        print(f"Database sync notice: {e}")

    # Explicitly matching ALL variable aliases Jinja template files use
    return render_template(
        "report.html",
        records=records,
        quiz_score=highest_quiz_score,
        total=total_quizzes,
        total_quizzes=total_quizzes,
        avg=avg_score_val,                # 💡 This fixes 'avg' is undefined!
        avg_score_string=avg_score_val,   # 💡 Backup reference string wrapper
        time_spent=time_spent_val
    )

@app.route('/save_quiz', methods=['POST'])
def save_quiz():
    print("SAVE_QUIZ ROUTE HIT")
    username = session.get('username')
    if not username:
        return jsonify({"status": "error", "message": "User not logged in"}), 401

    try:
        data = request.get_json()
        score = data.get('score')
        total_questions = data.get('total_questions', 30)
        # Assuming a default duration if not tracked yet
        duration_seconds = data.get('duration_seconds', 102)

        conn = sqlite3.connect("codescope.db")
        cursor = conn.cursor()
       
        # 💡 CRITICAL: Ensure this table exists!
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                score INTEGER,
                total_questions INTEGER,
                duration_seconds INTEGER,
                completed_at TEXT
            )
        """)
       
        # Insert the fresh quiz entry
        cursor.execute("""
            INSERT INTO quiz_attempts (username, score, total_questions, duration_seconds, completed_at)
            VALUES (?, ?, ?, ?, ?)
        """, (username, score, total_questions, duration_seconds, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
       
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "Quiz metrics saved successfully!"})

    except Exception as e:
        print(f"❌ Error saving quiz: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

 


 


@app.route('/analyze_code', methods=['POST'])
def analyze_code():
    data = request.get_json()
    if not data or 'code' not in data:
        return jsonify({"error": "No code snippet was supplied."}), 400

    code = data.get("code", "")
   
    # 👈 Grabs the active user's name from session, defaults to 'Anonymous' if missing
    username = session.get('username', 'Anonymous')

    if not code.strip():
        return jsonify({"error": "The code editor workspace is empty!"}), 400

    try:
        tree = ast.parse(code)
        analyzer = CodeAnalyzer()
        analyzer.visit(tree)
      
        metrics = analyzer.metrics
        depth = metrics["max_loop_depth"]

        if depth == 0: complexity = "O(1)"
        elif depth == 1: complexity = "O(n)"
        elif depth == 2: complexity = "O(n²)"
        else: complexity = f"O(n^{depth})"

        suggestions = []
        if depth >= 2:
            suggestions.append(f"Nested loops detected (Depth: {depth}). Consider optimizing to drop down from {complexity}.")
        if metrics["recursion"] == "Yes":
            suggestions.append("Recursion detected. Ensure a base case is present to prevent runtime stack overflows.")
        if metrics["conditions"] > 6:
            suggestions.append("High amount of conditional branches. Consider mapping logic patterns to dictionaries.")
      
        if not suggestions:
            suggestions.append("Code structure is clean and optimized efficiently!")

        total_lines = len(code.splitlines())
        save_to_database(username, "editor_snippet.py", total_lines, metrics, complexity, suggestions)
        output_buffer = io.StringIO()
        with contextlib.redirect_stdout(output_buffer):
            exec(code)
            program_output = output_buffer.getvalue()
        return jsonify({
            "lines": total_lines,
            "functions": metrics["functions"],
            "classes": metrics["classes"],
            "loops": metrics["loops"],
            "conditions": metrics["conditions"],
            "imports": metrics["imports"],
            "recursion": metrics["recursion"],
            "complexity": complexity,
            "suggestion": suggestions,
            "output":program_output
        })
    except SyntaxError as e:
        return jsonify({"error": f"Python Syntax Error: {e.msg} on line {e.lineno}."}), 400


@app.route("/upload_py", methods=["POST"])
def upload_py():
    if "file" not in request.files:
        return jsonify({"error": "No file part in the request"}), 400

    file = request.files["file"]
   
    # 👈 Grabs the active user's name from session, defaults to 'Anonymous' if missing
    username = session.get('username', 'Anonymous')

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    try:
        code = file.read().decode("utf-8")
        tree = ast.parse(code)

        analyzer = CodeAnalyzer()
        analyzer.visit(tree)

        metrics = analyzer.metrics
        depth = metrics["max_loop_depth"]

        if depth == 0: complexity = "O(1)"
        elif depth == 1: complexity = "O(n)"
        elif depth == 2: complexity = "O(n²)"
        else: complexity = f"O(n^{depth})"

        suggestions = ["Code structure is clean and optimized efficiently!"]
        total_lines = len(code.splitlines())

        save_to_database(username, file.filename, total_lines, metrics, complexity, suggestions)
        output_buffer = io.StringIO()
        with contextlib.redirect_stdout(output_buffer):
            exec(code)
            program_output = output_buffer.getvalue()
        return jsonify({
            "lines": total_lines,
            "functions": metrics["functions"],
            "classes": metrics["classes"],
            "loops": metrics["loops"],
            "conditions": metrics["conditions"],
            "imports": metrics["imports"],
            "recursion": metrics["recursion"],
            "complexity": complexity,
            "suggestion": suggestions,
            "output":program_output
        })
    except SyntaxError as e:
        return jsonify({"error": f"Python Syntax Error: {e.msg} on line {e.lineno}."}), 400


if __name__ == "__main__":
    app.run(debug=True)

 
