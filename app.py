from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime

app = Flask(__name__)


@app.route("/")
def home():

    connection = sqlite3.connect("expenses.db")
    cursor = connection.cursor()

    cursor.execute("SELECT SUM(amount) FROM transactions WHERE type = 'income'")
    total_income = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(amount) FROM transactions WHERE type = 'expense'")
    total_expenses = cursor.fetchone()[0] or 0

    balance = total_income - total_expenses

    cursor.execute("""
        SELECT id, type, amount, category, date, description
        FROM transactions
        ORDER BY date DESC, id DESC
        LIMIT 5
    """)

    recent_transactions = cursor.fetchall()
    cursor.execute("""
        SELECT category, SUM(amount)
        FROM transactions
        WHERE type = 'expense'
        GROUP BY category
    """)

    category_expenses = cursor.fetchall()
    cursor.execute("""
        SELECT strftime('%Y-%m', date), SUM(amount)
        FROM transactions
        WHERE type = 'expense'
        GROUP BY strftime('%Y-%m', date)
        ORDER BY strftime('%Y-%m', date)
    """)

    monthly_expenses = cursor.fetchall()
    current_month = datetime.now().strftime("%Y-%m")

    cursor.execute("""
        SELECT SUM(amount)
        FROM transactions
        WHERE type = 'expense'
        AND strftime('%Y-%m', date) = ?
    """, (current_month,))

    monthly_spent = cursor.fetchone()[0] or 0

    cursor.execute(
        "SELECT amount FROM budgets WHERE month = ?",
        (current_month,)
    )

    budget_row = cursor.fetchone()
    monthly_budget = budget_row[0] if budget_row else 0

    remaining_budget = monthly_budget - monthly_spent

    
    connection.close()

    return render_template(
        "index.html",
        total_income=total_income,
        total_expenses=total_expenses,
        balance=balance,
        recent_transactions=recent_transactions,
        category_expenses=category_expenses,
        monthly_expenses=monthly_expenses,
        monthly_budget=monthly_budget,
        monthly_spent=monthly_spent,
        remaining_budget=remaining_budget
    )
    





@app.route("/add-transaction", methods=["GET", "POST"])
def add_transaction():

    if request.method == "POST":

        transaction_type = request.form["type"]
        amount = request.form["amount"]
        category = request.form["category"]
        date = request.form["date"]
        description = request.form["description"]

        connection = sqlite3.connect("expenses.db")
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO transactions
            (type, amount, category, date, description)
            VALUES (?, ?, ?, ?, ?)
        """, (
            transaction_type,
            amount,
            category,
            date,
            description
        ))

        connection.commit()
        connection.close()

        return redirect("/")

    return render_template("add_transaction.html")

@app.route("/edit-transaction/<int:transaction_id>", methods=["GET", "POST"])
def edit_transaction(transaction_id):

    connection = sqlite3.connect("expenses.db")
    cursor = connection.cursor()

    if request.method == "POST":

        transaction_type = request.form["type"]
        amount = request.form["amount"]
        category = request.form["category"]
        date = request.form["date"]
        description = request.form["description"]

        cursor.execute("""
            UPDATE transactions
            SET type = ?, amount = ?, category = ?, date = ?, description = ?
            WHERE id = ?
        """, (
            transaction_type,
            amount,
            category,
            date,
            description,
            transaction_id
        ))

        connection.commit()
        connection.close()

        return redirect("/")

    cursor.execute("""
        SELECT type, amount, category, date, description
        FROM transactions
        WHERE id = ?
    """, (transaction_id,))

    transaction = cursor.fetchone()

    connection.close()

    return render_template(
    "edit_transaction.html",
    transaction=transaction,
    transaction_id=transaction_id
)
    
@app.route("/delete-transaction/<int:transaction_id>")
def delete_transaction(transaction_id):

    connection = sqlite3.connect("expenses.db")
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM transactions WHERE id = ?",
        (transaction_id,)
    )

    connection.commit()
    connection.close()

    return redirect("/")

@app.route("/set-budget", methods=["POST"])
def set_budget():

    current_month = datetime.now().strftime("%Y-%m")
    amount = request.form["amount"]

    connection = sqlite3.connect("expenses.db")
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO budgets (month, amount)
        VALUES (?, ?)
        ON CONFLICT(month) DO UPDATE SET amount = excluded.amount
    """, (current_month, amount))

    connection.commit()
    connection.close()

    return redirect("/")
if __name__ == "__main__":
    app.run(debug=True)

