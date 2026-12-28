# Smart Expense Tracker (Flask + SQLite + Gemini AI)

A simple, interview-friendly **AI Expense Tracker** built with **Python (Flask), SQLite, Bootstrap, Chart.js, and the Google Gemini API**.

## Features
- **Sign Up & Login:** Name (can repeat) + unique Email + Password (8+ chars with a number & confirm password). Passwords are hashed using `werkzeug.security`.
- **Natural-Language Expense Entry:** Type *"spent 250 on lunch today"* or *"paid 150 for auto yesterday"*—Gemini (`gemini-3.5-flash-lite`) extracts `amount`, `category`, `description`, and `date` as JSON.
- **Per-User Data Isolation:** Every expense query and delete filters by `user_id` from Flask `session`.
- **Monthly Budget & Alerts:** Color-coded progress bar (green `< 80%`, yellow warning `80–99%`, red alert `100%+`).
- **Interactive Charts:** Category pie chart + monthly spending comparison bar chart using **Chart.js** with month-over-month difference.
- **AI Saving Tips:** Sends only SQL-aggregated category and monthly totals to Gemini for 3 short saving tips.

## Project Files
```text
smart-expense-tracker/
├── app.py              # Flask routes (auth, dashboard, budget, AI tips)
├── db.py               # SQLite tables (users, expenses) & SQL queries
├── ai.py               # Gemini API helpers (parse_expense, get_saving_tips)
├── requirements.txt    # flask, google-genai, python-dotenv
├── .env.example        # API key template (real .env is gitignored)
└── templates/
    ├── login.html      # Email + password login page
    ├── register.html   # Name + email + password sign-up page
    └── index.html      # Main dashboard, budget bar, charts, expense table
```

## Setup & Run (Windows PowerShell)

```powershell
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and add your free Gemini API key from https://aistudio.google.com/apikey:
```env
GEMINI_API_KEY=your_actual_key_here
```

Start the app:
```powershell
python app.py
```

Open **http://127.0.0.1:5000**, click **Sign Up**, create an account, and log in!

## How to Explain It in an Interview
1. **Authentication & Security:** Uses `name` + unique `email`, salted password hashing (`generate_password_hash` / `check_password_hash`), Flask `session`, parameterized SQL queries (`?`), Jinja2 auto-escaping (XSS), and `.env` + `.gitignore` to keep the API key safe.
2. **Data Isolation:** Every expense stores a `user_id`, and all SQL reads/deletes check `WHERE user_id = ?`.
3. **AI Parsing:** Plain-English input goes to Gemini, which returns structured JSON (`amount`, `category`, `description`, `date`).
4. **SQL-First Analytics:** SQLite computes category and monthly totals via `GROUP BY` for Chart.js and sends only those totals to Gemini for saving tips—avoiding hallucinated math.
