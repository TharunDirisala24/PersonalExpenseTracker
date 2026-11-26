
from flask import Flask, render_template, request, redirect
from database import get_connection

# Create Flask application first
app = Flask(__name__)


@app.route("/")
def home():
    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM expenses ORDER BY expense_date DESC")
    expenses = cursor.fetchall()

    cursor.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM expenses")
    total = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT COALESCE(SUM(amount), 0) AS month_total
        FROM expenses
        WHERE MONTH(expense_date) = MONTH(CURDATE())
        AND YEAR(expense_date) = YEAR(CURDATE())
    """)
    month_total = cursor.fetchone()["month_total"]

    cursor.execute("""
        SELECT category, SUM(amount) AS amount
        FROM expenses
        GROUP BY category
    """)
    categories = cursor.fetchall()

    category_labels = [row["category"] for row in categories]
    category_values = [float(row["amount"]) for row in categories]

    cursor.execute("""
        SELECT DATE_FORMAT(expense_date, '%b %Y') AS month,
        SUM(amount) AS amount
        FROM expenses
        WHERE expense_date >= DATE_FORMAT(
            DATE_SUB(CURDATE(), INTERVAL 5 MONTH), '%Y-%m-01'
        )
        GROUP BY YEAR(expense_date), MONTH(expense_date),
        DATE_FORMAT(expense_date, '%b %Y')
        ORDER BY YEAR(expense_date), MONTH(expense_date)
    """)
    monthly = cursor.fetchall()

    month_labels = [row["month"] for row in monthly]
    month_values = [float(row["amount"]) for row in monthly]

    cursor.close()
    db.close()

    return render_template(
        "index.html",
        expenses=expenses,
        total=total,
        month_total=month_total,
        category_labels=category_labels,
        category_values=category_values,
        month_labels=month_labels,
        month_values=month_values
    )


@app.route("/add", methods=["GET", "POST"])
def add_expense():
    if request.method == "POST":
        db = get_connection()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO expenses
            (title, amount, category, expense_date, description)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            request.form["title"],
            request.form["amount"],
            request.form["category"],
            request.form["date"],
            request.form["description"]
        ))

        db.commit()
        cursor.close()
        db.close()

        return redirect("/")

    return render_template("add_expense.html")


@app.route("/delete/<int:id>")
def delete_expense(id):
    db = get_connection()
    cursor = db.cursor()

    cursor.execute("DELETE FROM expenses WHERE id = %s", (id,))
    db.commit()

    cursor.close()
    db.close()

    return redirect("/")


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_expense(id):
    db = get_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        cursor.execute("""
            UPDATE expenses
            SET title=%s, amount=%s, category=%s,
                expense_date=%s, description=%s
            WHERE id=%s
        """, (
            request.form["title"],
            request.form["amount"],
            request.form["category"],
            request.form["date"],
            request.form["description"],
            id
        ))

        db.commit()
        cursor.close()
        db.close()

        return redirect("/")

    cursor.execute("SELECT * FROM expenses WHERE id=%s", (id,))
    expense = cursor.fetchone()

    cursor.close()
    db.close()

    if expense is None:
        return "Expense not found", 404

    return render_template("edit_expense.html", expense=expense)


if __name__ == "__main__":
    app.run(debug=True)
