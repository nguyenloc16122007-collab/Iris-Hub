#kiểm tra kết nối database và xác nhận dữ liệu được import thành công
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "database.db")

print("DB path:", DB_PATH)
print("Exists:", os.path.exists(DB_PATH))

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
print("Tables:", cursor.fetchall())

cursor.execute("SELECT COUNT(*) FROM products")
print("Products:", cursor.fetchone()[0])

cursor.execute("SELECT COUNT(*) FROM users")
print("Users:", cursor.fetchone()[0])

cursor.execute("SELECT * FROM products LIMIT 3")
print("Sample products:", cursor.fetchall())


conn.close()
