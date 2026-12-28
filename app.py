from datetime import date

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import ai
import db

load_dotenv()  # loads GEMINI_API_KEY from .env

app = Flask(__name__)
app.secret_key = "simple-secret-key"

db.init_db()


def get_dashboard_data(user_id):
    """Load expenses, totals, and chart lists for the logged-in user."""
    expenses = db.get_expenses(user_id)
    category_rows = db.get_category_totals(user_id)
    monthly_rows = db.get_monthly_totals(user_id)

    total = round(sum(row["amount"] for row in expenses), 2)
    labels = [row["category"] for row in category_rows]
    values = [row["total"] for row in category_rows]
    month_labels = [row["month"] for row in monthly_rows]
    month_values = [row["total"] for row in monthly_rows]

    month_diff = None
    if len(monthly_rows) >= 2:
        month_diff = round(monthly_rows[-1]["total"] - monthly_rows[-2]["total"], 2)

    current_month = date.today().strftime("%Y-%m")
    month_spent = db.get_month_total(user_id, current_month)
    budget = db.get_budget(user_id)
    budget_pct = round((month_spent / budget) * 100, 1) if budget > 0 else 0

    return {
        "expenses": expenses,
        "category_rows": category_rows,
        "monthly_rows": monthly_rows,
        "total": total,
        "labels": labels,
        "values": values,
        "month_labels": month_labels,
        "month_values": month_values,
        "month_diff": month_diff,
        "current_month": current_month,
        "month_spent": month_spent,
        "budget": budget,
        "budget_pct": budget_pct,
    }


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(name) < 2:
            flash("Please enter your name.", "warning")
            return render_template("register.html")
        if "@" not in email or "." not in email:
            flash("Please enter a valid email address.", "warning")
            return render_template("register.html")
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "warning")
            return render_template("register.html")
        if not any(ch.isdigit() for ch in password):
            flash("Password must include at least one number.", "warning")
            return render_template("register.html")
        if password != confirm_password:
            flash("Passwords do not match.", "warning")
            return render_template("register.html")

        password_hash = generate_password_hash(password)
        if db.create_user(name, email, password_hash):
            flash("Account created! Please log in with your email.", "success")
            return redirect(url_for("login"))

        flash("An account with this email already exists.", "danger")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = db.get_user_by_email(email)
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("index"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))


@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))

    data = get_dashboard_data(session["user_id"])
    return render_template("index.html", **data, tips=None, user_name=session.get("user_name", "User"))


@app.route("/add", methods=["POST"])
def add():
    if "user_id" not in session:
        return redirect(url_for("login"))

    text = request.form.get("expense_text", "").strip()
    if not text:
        flash("Please type an expense first.", "warning")
        return redirect(url_for("index"))

    try:
        data = ai.parse_expense(text)
        db.add_expense(
            user_id=session["user_id"],
            amount=float(data["amount"]),
            category=data["category"],
            description=data["description"],
            date=data["date"],
        )
        flash(f"Added ₹{data['amount']} under {data['category']}!", "success")
    except Exception as error:
        flash(f"Could not add expense: {error}", "danger")

    return redirect(url_for("index"))


@app.route("/budget", methods=["POST"])
def budget():
    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        amount = round(float(request.form.get("budget", "0")), 2)
        if amount < 0:
            raise ValueError("Budget cannot be negative.")
        db.set_budget(session["user_id"], amount)
        flash(f"Monthly budget saved: ₹{amount:.2f}", "success")
    except ValueError:
        flash("Please enter a valid budget amount.", "warning")

    return redirect(url_for("index"))


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete(expense_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    db.delete_expense(expense_id, session["user_id"])
    flash("Expense deleted.", "info")
    return redirect(url_for("index"))


@app.route("/tips")
def tips():
    if "user_id" not in session:
        return redirect(url_for("login"))

    data = get_dashboard_data(session["user_id"])

    ai_tips = None
    if not data["category_rows"]:
        flash("Add some expenses first to get AI tips.", "warning")
    else:
        try:
            ai_tips = ai.get_saving_tips(
                data["category_rows"],
                data["total"],
                data["monthly_rows"],
            )
        except Exception as error:
            flash(f"Could not get AI tips: {error}", "danger")

    return render_template("index.html", **data, tips=ai_tips, user_name=session.get("user_name", "User"))


if __name__ == "__main__":
    app.run(debug=True)
