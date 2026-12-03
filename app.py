import os
from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime
import urllib.parse
import requests

app = Flask(__name__)
DB_NAME = "/sdcard/Documents/AccountingApp/store_pro.db"
CURRENT_VERSION = "2.0"
UPDATE_URL = "https://githubusercontent.com"

def init_db():
    conn = sqlite3.connect('cashier_pro.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('store_name', 'كاشير برو - Cashier Pro')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('exchange_rate', '15000')")
    c.execute('''CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, cost_usd REAL NOT NULL, price_usd REAL NOT NULL, stock INTEGER NOT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, type TEXT NOT NULL, client_name TEXT, client_phone TEXT, details TEXT NOT NULL, amount_usd REAL NOT NULL, profit_usd REAL DEFAULT 0, date TEXT NOT NULL)''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    conn = sqlite3.connect('cashier_pro.db')
    c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE key='store_name'")
    store_name = c.fetchone()[0]
    c.execute("SELECT value FROM settings WHERE key='exchange_rate'")
    rate = float(c.fetchone()[0])
    c.execute("SELECT * FROM products ORDER BY id DESC")
    products = c.fetchall()
    c.execute("SELECT * FROM transactions ORDER BY id DESC")
    transactions = c.fetchall()

    total_sales = sum(t[5] for t in transactions if t[1] == 'بيع_نقدي')
    total_debts = sum(t[5] for t in transactions if t[1] == 'دين_زبون')
    total_expenses = sum(t[5] for t in transactions if t[1] == 'مصروف')
    total_profit = sum(t[6] for t in transactions if t[1] in ['بيع_نقدي', 'دين_زبون']) - total_expenses

    conn.close()
    return render_template('index.html', store_name=store_name, rate=rate, products=products, transactions=transactions, sales=round(total_sales, 2), debts=round(total_debts, 2), expenses=round(total_expenses, 2), profit=round(total_profit, 2), urllib=urllib)

@app.route('/update_settings', methods=['POST'])
def update_settings():
    conn = sqlite3.connect('cashier_pro.db')
    c = conn.cursor()
    c.execute("UPDATE settings SET value=? WHERE key='store_name'", (request.form['store_name'],))
    c.execute("UPDATE settings SET value=? WHERE key='exchange_rate'", (request.form['exchange_rate'],))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/add_product', methods=['POST'])
def add_product():
    conn = sqlite3.connect('cashier_pro.db')
    c = conn.cursor()
    c.execute("INSERT INTO products (name, cost_usd, price_usd, stock) VALUES (?, ?, ?, ?)", (request.form['name'], float(request.form['cost_usd']), float(request.form['price_usd']), int(request.form['stock'])))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/sell_product', methods=['POST'])
def sell_product():
    product_id, qty = int(request.form['product_id']), int(request.form['qty'])
    conn = sqlite3.connect('cashier_pro.db')
    c = conn.cursor()
    c.execute("SELECT name, cost_usd, price_usd, stock FROM products WHERE id=?", (product_id,))
    prod = c.fetchone()
    if prod and prod[3] >= qty:
        name, cost, price, stock = prod
        c.execute("UPDATE products SET stock = stock - ? WHERE id=?", (qty, product_id))
        c.execute("INSERT INTO transactions (type, client_name, client_phone, details, amount_usd, profit_usd, date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  (request.form['sale_type'], request.form['client_name'] or "زبون نقدي", request.form['client_phone'] or "", f"بيع {qty} × {name}", round(price * qty, 2), round((price - cost) * qty, 2), datetime.now().strftime("%Y-%m-%d %I:%M %p").replace("AM", "ص").replace("PM", "م")))
        conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/add_expense', methods=['POST'])
def add_expense():
    conn = sqlite3.connect('cashier_pro.db')
    c = conn.cursor()
    c.execute("INSERT INTO transactions (type, client_name, client_phone, details, amount_usd, profit_usd, date) VALUES ('مصروف', 'المحل', '', ?, ?, 0, ?)", (request.form['details'], float(request.form['amount_usd']), datetime.now().strftime("%Y-%m-%d %I:%M %p").replace("AM", "ص").replace("PM", "م")))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/delete_tx/<int:id>')
def delete_tx(id):
    conn = sqlite3.connect('cashier_pro.db')
    c = conn.cursor()
    c.execute("DELETE FROM transactions WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/check_update')
def check_update():
    try:
        data = requests.get(UPDATE_URL, timeout=5).json()
        if float(data.get("version", CURRENT_VERSION)) > float(CURRENT_VERSION):
            return {"update_available": True, "version": data.get("version"), "notes": data.get("notes", ""), "url": data.get("apk_url", "")}
        return {"update_available": False}
    except Exception:
        return {"update_available": False, "error": "لا يوجد اتصال بالسحابة حالياً"}



from flask import send_file

@app.route('/backup')
def backup_db():
    return send_file(DB_NAME, as_attachment=True, download_name="store_backup.db")

@app.route('/restore', methods=['POST'])
def restore_db():
    file = request.files.get('db_file')
    if file and file.filename.endswith('.db'):
        file.save(DB_NAME)
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000)
