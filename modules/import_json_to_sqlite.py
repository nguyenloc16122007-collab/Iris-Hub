import json
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# lùi 1 cấp từ modules → IRIS_test4
PROJECT_ROOT = os.path.dirname(BASE_DIR)

DATA_DIR = os.path.join(PROJECT_ROOT, "data")

PRODUCT_FILE = os.path.join(DATA_DIR, "products.json")
USER_FILE = os.path.join(DATA_DIR, "users.json")
ORDER_FILE = os.path.join(DATA_DIR, "orders.json")
DB_FILE = os.path.join(DATA_DIR, "database.db")

print("PRODUCT_FILE =", PRODUCT_FILE)
print("USER_FILE =", USER_FILE)
print("ORDER_FILE =", ORDER_FILE)
print("DB_FILE =", DB_FILE)

conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()

# ===== Tạo bảng =====
cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT,
    brand TEXT,
    price REAL,
    quantity INTEGER,
    skin_type TEXT,
    target_problem TEXT,
    category TEXT,
    expiry_date TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT,
    password TEXT,
    role TEXT,
    name TEXT,
    email TEXT,
    total_spent REAL,
    rank TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_id INTEGER,
    customer_name TEXT,
    customer_phone TEXT,
    customer_email TEXT,
    customer_address TEXT,
    total_price REAL,
    date TEXT,
    status TEXT,
    note TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT,
    product_id INTEGER,
    quantity INTEGER
)
""")

# ===== Xóa dữ liệu cũ =====
cursor.execute("DELETE FROM products")
cursor.execute("DELETE FROM users")
cursor.execute("DELETE FROM orders")
cursor.execute("DELETE FROM order_items")

# ===== Import products =====
with open(PRODUCT_FILE, "r", encoding="utf-8") as f:
    products = json.load(f)

print("Số products trong JSON:", len(products))

for p in products:
    cursor.execute("""
    INSERT INTO products
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        p.get("id"),
        p.get("name"),
        p.get("brand"),
        p.get("price", 0),
        p.get("quantity", 0),
        p.get("skin_type", ""),
        p.get("target_problem", ""),
        p.get("category", ""),
        p.get("expiry_date", "")
    ))

# ===== Import users =====
with open(USER_FILE, "r", encoding="utf-8") as f:
    users = json.load(f)

print("Số users trong JSON:", len(users))

for u in users:
    cursor.execute("""
    INSERT INTO users
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        u.get("id"),
        u.get("username", ""),
        u.get("password", ""),
        u.get("role", ""),
        u.get("name", ""),
        u.get("email", ""),
        u.get("total_spent", 0),
        u.get("rank", "Member")
    ))

# ===== Import orders + order_items =====
with open(ORDER_FILE, "r", encoding="utf-8") as f:
    orders = json.load(f)

print("Số orders trong JSON:", len(orders))

for o in orders:
    cursor.execute("""
    INSERT OR REPLACE INTO orders
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        o.get("order_id"),
        o.get("customer_id"),
        o.get("customer_name"),
        o.get("customer_phone"),
        o.get("customer_email"),
        o.get("customer_address"),
        o.get("total_price", 0),
        o.get("date", ""),
        o.get("status", ""),
        o.get("note", "")
    ))

    for item in o.get("list_items", []):
        cursor.execute("""
        INSERT INTO order_items (order_id, product_id, quantity)
        VALUES (?, ?, ?)
        """, (
            o.get("order_id"),
            item.get("product_id"),
            item.get("quantity", 1)
        ))

conn.commit()

cursor.execute("SELECT COUNT(*) FROM products")
print("Products in DB:", cursor.fetchone()[0])

cursor.execute("SELECT COUNT(*) FROM users")
print("Users in DB:", cursor.fetchone()[0])

cursor.execute("SELECT COUNT(*) FROM orders")
print("Orders in DB:", cursor.fetchone()[0])

cursor.execute("SELECT COUNT(*) FROM order_items")
print("Order items in DB:", cursor.fetchone()[0])

conn.close()

print("Import JSON → SQLite thành công.")
