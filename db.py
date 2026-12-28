import sqlite3

DB_NAME = "expenses.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # lets us use row["amount"] instead of row[1]
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            monthly_budget REAL DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            category TEXT,
            description TEXT,
            date TEXT
        )
    """)

    # Safely add new columns if an older expenses.db already exists
    user_columns = [row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "monthly_budget" not in user_columns:
        conn.execute("ALTER TABLE users ADD COLUMN monthly_budget REAL DEFAULT 0")
    if "email" not in user_columns:
        conn.execute("ALTER TABLE users RENAME TO users_old")
        conn.execute("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                monthly_budget REAL DEFAULT 0
            )
        """)
        conn.execute("""
            INSERT INTO users (id, name, email, password_hash, monthly_budget)
            SELECT id, username, username || '@old.local', password_hash, monthly_budget
            FROM users_old
        """)
        conn.execute("DROP TABLE users_old")

    expense_columns = [row["name"] for row in conn.execute("PRAGMA table_info(expenses)").fetchall()]
    if "user_id" not in expense_columns:
        conn.execute("ALTER TABLE expenses ADD COLUMN user_id INTEGER")

    conn.commit()
    conn.close()


def create_user(name, email, password_hash):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, password_hash),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # email already exists
    finally:
        conn.close()


def get_user_by_email(email):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row


def add_expense(user_id, amount, category, description, date):
    conn = get_db()
    conn.execute(
        "INSERT INTO expenses (user_id, amount, category, description, date) VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, category, description, date),
    )
    conn.commit()
    conn.close()


def get_expenses(user_id):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM expenses WHERE user_id = ? ORDER BY date DESC, id DESC",
        (user_id,),
    ).fetchall()
    conn.close()
    return rows


def delete_expense(expense_id, user_id):
    conn = get_db()
    conn.execute(
        "DELETE FROM expenses WHERE id = ? AND user_id = ?",
        (expense_id, user_id),
    )
    conn.commit()
    conn.close()


def get_category_totals(user_id):
    conn = get_db()
    rows = conn.execute("""
        SELECT category, ROUND(SUM(amount), 2) AS total
        FROM expenses
        WHERE user_id = ?
        GROUP BY category
        ORDER BY total DESC
    """, (user_id,)).fetchall()
    conn.close()
    return rows


def get_monthly_totals(user_id):
    conn = get_db()
    rows = conn.execute("""
        SELECT substr(date, 1, 7) AS month, ROUND(SUM(amount), 2) AS total
        FROM expenses
        WHERE user_id = ?
        GROUP BY month
        ORDER BY month ASC
    """, (user_id,)).fetchall()
    conn.close()
    return rows


def set_budget(user_id, amount):
    conn = get_db()
    conn.execute("UPDATE users SET monthly_budget = ? WHERE id = ?", (amount, user_id))
    conn.commit()
    conn.close()


def get_budget(user_id):
    conn = get_db()
    row = conn.execute("SELECT monthly_budget FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return float(row["monthly_budget"] or 0) if row else 0.0


def get_month_total(user_id, month):
    conn = get_db()
    row = conn.execute(
        "SELECT COALESCE(ROUND(SUM(amount), 2), 0) AS total FROM expenses WHERE user_id = ? AND substr(date, 1, 7) = ?",
        (user_id, month),
    ).fetchone()
    conn.close()
    return float(row["total"])
