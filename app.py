from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)

@app.route("/")
def home():

    conn = sqlite3.connect("inventory.db")
    cur = conn.cursor()

    # Inventory
    cur.execute("SELECT * FROM inventory")
    inventory = cur.fetchall()

    inventory_count = len(inventory)

    # Low stock
    cur.execute("SELECT * FROM inventory WHERE stock < 10")
    lowstock = cur.fetchall()

    lowstock_count = len(lowstock)

    # Credit
    cur.execute("SELECT * FROM credit")
    credits = cur.fetchall()

    cur.execute("SELECT * FROM credit WHERE days_pending > 30")
    high_risk = cur.fetchall()

    high_risk_count = len(high_risk)

    cur.execute("SELECT SUM(amount) FROM credit")
    total_credit = cur.fetchone()[0]

    if total_credit is None:
        total_credit = 0

    # Sales
    cur.execute("SELECT * FROM sales")
    sales = cur.fetchall()

    # AI Prediction
    predictions = []

    max_sold = -1
    fastest_item = "No Sales Yet"

    for item in inventory:

        item_name = item[1]
        current_stock = item[2]

        cur.execute(
            "SELECT SUM(quantity) FROM sales WHERE item=?",
            (item_name,)
        )

        total_sold = cur.fetchone()[0]

        if total_sold is None:
            total_sold = 0

        if total_sold > max_sold:
            max_sold = total_sold
            fastest_item = item_name

        predicted_demand = total_sold + 10

        recommended_restock = max(
            predicted_demand - current_stock,
            0
        )

        predictions.append({
            "item": item_name,
            "stock": current_stock,
            "sold": total_sold,
            "prediction": predicted_demand,
            "restock": recommended_restock
        })

    products_to_restock = 0

    for p in predictions:
        if p["restock"] > 0:
            products_to_restock += 1

    conn.close()

    return render_template(
        "index.html",
        inventory=inventory,
        lowstock=lowstock,
        credits=credits,
        total_credit=total_credit,
        high_risk=high_risk,
        inventory_count=inventory_count,
        lowstock_count=lowstock_count,
        high_risk_count=high_risk_count,
        sales=sales,
        predictions=predictions,
        fastest_item=fastest_item,
        products_to_restock=products_to_restock
    )

@app.route("/add", methods=["POST"])
def add():

    item = request.form["item"]
    stock = request.form["stock"]

    conn = sqlite3.connect("inventory.db")
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO inventory(item,stock) VALUES (?,?)",
        (item, stock)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('home'))

@app.route("/delete/<int:id>")
def delete(id):

    conn = sqlite3.connect("inventory.db")
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM inventory WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('home'))

@app.route("/add_credit", methods=["POST"])
def add_credit():

    customer = request.form["customer"]
    amount = request.form["amount"]
    days_pending = request.form["days_pending"]

    conn = sqlite3.connect("inventory.db")
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO credit(customer, amount, days_pending)
        VALUES (?, ?, ?)
        """,
        (customer, amount, days_pending)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('home'))

@app.route("/add_sale", methods=["POST"])
def add_sale():

    item = request.form["item"]
    quantity = int(request.form["quantity"])

    conn = sqlite3.connect("inventory.db")
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO sales(item, quantity) VALUES (?, ?)",
        (item, quantity)
    )

    cur.execute(
        "UPDATE inventory SET stock = stock - ? WHERE item = ?",
        (quantity, item)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('home'))

if __name__ == "__main__":
    app.run(debug=True)
