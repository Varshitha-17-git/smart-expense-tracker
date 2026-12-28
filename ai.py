import json
import os
from datetime import date

from google import genai

CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]


def get_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError("Please add your GEMINI_API_KEY in the .env file first.")
    return genai.Client(api_key=api_key)


def parse_expense(user_text):
    """Turn plain English like 'spent 250 on lunch' into a Python dictionary."""
    client = get_client()
    today = date.today().isoformat()

    prompt = f"""
    Today is {today}.
    Extract ONE expense from this text: "{user_text}"

    Return ONLY valid JSON (no markdown, no backticks) with these exact keys:
    {{
        "amount": number,
        "category": one of {CATEGORIES},
        "description": short text (2-5 words),
        "date": "YYYY-MM-DD"
    }}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )

    # Remove ```json fences if the model adds them
    text = response.text.strip().replace("```json", "").replace("```", "").strip()
    data = json.loads(text)

    if data.get("category") not in CATEGORIES:
        data["category"] = "Other"
    if not data.get("date"):
        data["date"] = today

    return data


def get_saving_tips(category_totals, total, monthly_totals):
    """Ask Gemini for 3 short saving tips using SQL-calculated totals."""
    client = get_client()

    category_text = "\n".join(f"- {row['category']}: ₹{row['total']}" for row in category_totals)
    monthly_text = "\n".join(f"- {row['month']}: ₹{row['total']}" for row in monthly_totals)
    prompt = f"""
    A college student spent ₹{total:.2f} in total.

    Spending by category:
    {category_text}

    Spending by month:
    {monthly_text}

    Give exactly 3 short, practical money-saving tips (one line each).
    If there is more than one month, mention how spending changed compared to the previous month.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text.strip()
