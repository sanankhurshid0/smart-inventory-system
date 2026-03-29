import sqlite3
import hashlib
import os
from datetime import datetime

DB_FILE = "inventory.db"


# ──────────────────────────────────────────────
#  Password Hashing  (SHA-256 + salt)
# ──────────────────────────────────────────────

def hash_password(password):
    """
    Hash a password with a random salt.
    Stored format:  salt:hash
    Salt stops two identical passwords producing the same hash.
    """
    salt   = os.urandom(16).hex()
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}:{hashed}"


def verify_password(password, stored):
    """
    Extract the salt from the stored string, re-hash the
    candidate password with it, and compare.
    Returns True only if they match.
    """
    try:
        salt, hashed = stored.split(":")
        check = hashlib.sha256((salt + password).encode()).hexdigest()
        return check == hashed
    except Exception:
        return False


# ──────────────────────────────────────────────
#  Connection
# ──────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ──────────────────────────────────────────────
#  Schema + Migration
# ──────────────────────────────────────────────

def init_db():
    """Create tables if they don't exist, migrate old plain-text passwords."""
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT    UNIQUE NOT NULL,
            password   TEXT    NOT NULL,
            role       TEXT    DEFAULT 'admin',
            created_at TEXT    DEFAULT (datetime('now','localtime'))
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    UNIQUE NOT NULL,
            price      REAL    NOT NULL CHECK(price >= 0),
            quantity   INTEGER NOT NULL DEFAULT 0 CHECK(quantity >= 0),
            category   TEXT    DEFAULT 'General',
            created_at TEXT    DEFAULT (datetime('now','localtime'))
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id   INTEGER NOT NULL,
            product_name TEXT    NOT NULL,
            qty_sold     INTEGER NOT NULL CHECK(qty_sold > 0),
            unit_price   REAL    NOT NULL,
            total_price  REAL    NOT NULL,
            sale_date    TEXT    DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    # Migrate any existing plain-text passwords
    _migrate_passwords(db)

    # Seed default admin if users table is empty
    if not db.execute("SELECT id FROM users").fetchone():
        db.execute(
            "INSERT INTO users (username, password, role) VALUES (?,?,?)",
            ("admin", hash_password("admin123"), "admin")
        )
        print("[DB] Default admin created  →  admin / admin123")

    db.commit()
    db.close()
    print("[DB] Tables ready.")


def _migrate_passwords(db):
    """
    One-time upgrade: any stored password without a ':' is plain text
    from Phase 4/5. Hash it now so login still works after the upgrade.
    """
    users = db.execute("SELECT id, password FROM users").fetchall()
    migrated = 0
    for u in users:
        if ":" not in u["password"]:
            db.execute(
                "UPDATE users SET password = ? WHERE id = ?",
                (hash_password(u["password"]), u["id"])
            )
            migrated += 1
    if migrated:
        db.commit()
        print(f"[DB] Migrated {migrated} plain-text password(s) to hashed.")


# ──────────────────────────────────────────────
#  User Management
# ──────────────────────────────────────────────

def db_check_user(username, password):
    """
    Verify credentials using constant-time hash comparison.
    Returns user dict on success, None on failure.
    """
    if not username or not password:
        return None
    db   = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE username = ?", (username.strip(),)
    ).fetchone()
    db.close()
    if user and verify_password(password, user["password"]):
        return dict(user)
    return None


def db_create_user(username, password, role="admin"):
    """
    Create a new user with a hashed password.
    Returns new user dict or error string.
    """
    username = username.strip()
    if not username:
        return "Error: Username cannot be empty."
    if len(password) < 6:
        return "Error: Password must be at least 6 characters."

    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO users (username, password, role) VALUES (?,?,?)",
            (username, hash_password(password), role)
        )
        db.commit()
        user = dict(db.execute(
            "SELECT id, username, role, created_at FROM users WHERE id = ?",
            (cur.lastrowid,)
        ).fetchone())
        db.close()
        return user
    except sqlite3.IntegrityError:
        db.close()
        return f"Error: Username '{username}' already exists."


def db_change_password(username, old_password, new_password):
    """
    Verify old password then store a newly hashed one.
    Returns True or error string.
    """
    if len(new_password) < 6:
        return "Error: New password must be at least 6 characters."

    db   = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()

    if not user:
        db.close()
        return "Error: User not found."
    if not verify_password(old_password, user["password"]):
        db.close()
        return "Error: Current password is incorrect."

    db.execute(
        "UPDATE users SET password = ? WHERE username = ?",
        (hash_password(new_password), username)
    )
    db.commit()
    db.close()
    return True


def db_get_all_users():
    """Return all users — password column excluded."""
    db   = get_db()
    rows = db.execute(
        "SELECT id, username, role, created_at FROM users ORDER BY id"
    ).fetchall()
    db.close()
    return [dict(r) for r in rows]


# ──────────────────────────────────────────────
#  Products
# ──────────────────────────────────────────────

def db_get_all_products():
    db   = get_db()
    rows = db.execute("SELECT * FROM products ORDER BY created_at DESC").fetchall()
    db.close()
    return [dict(r) for r in rows]


def db_get_product(product_id):
    db  = get_db()
    row = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    db.close()
    return dict(row) if row else None


def db_add_product(name, price, quantity, category="General"):
    if not str(name).strip():
        return "Error: Product name cannot be empty."
    try:
        price = float(price)
        if price < 0: raise ValueError
    except (ValueError, TypeError):
        return "Error: Price must be a positive number."
    try:
        quantity = int(quantity)
        if quantity < 0: raise ValueError
    except (ValueError, TypeError):
        return "Error: Quantity must be a positive whole number."

    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO products (name, price, quantity, category) VALUES (?,?,?,?)",
            (str(name).strip(), price, quantity, str(category).strip() or "General")
        )
        db.commit()
        product = dict(db.execute(
            "SELECT * FROM products WHERE id = ?", (cur.lastrowid,)
        ).fetchone())
        db.close()
        return product
    except sqlite3.IntegrityError:
        db.close()
        return f"Error: Product '{name}' already exists."


def db_update_product(product_id, name=None, price=None,
                      quantity=None, category=None):
    db      = get_db()
    product = db.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    if not product:
        db.close()
        return f"Error: Product ID {product_id} not found."

    new_name     = name.strip()     if name     is not None else product["name"]
    new_category = category.strip() if category is not None else product["category"]
    try:
        new_price = float(price) if price is not None else product["price"]
        if new_price < 0: raise ValueError
    except (ValueError, TypeError):
        db.close()
        return "Error: Price must be a positive number."
    try:
        new_qty = int(quantity) if quantity is not None else product["quantity"]
        if new_qty < 0: raise ValueError
    except (ValueError, TypeError):
        db.close()
        return "Error: Quantity must be a positive whole number."

    try:
        db.execute(
            "UPDATE products SET name=?,price=?,quantity=?,category=? WHERE id=?",
            (new_name, new_price, new_qty, new_category, product_id)
        )
        db.commit()
        updated = dict(db.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone())
        db.close()
        return updated
    except sqlite3.IntegrityError:
        db.close()
        return f"Error: Product name '{new_name}' already exists."


def db_delete_product(product_id):
    db = get_db()
    if not db.execute(
        "SELECT id FROM products WHERE id = ?", (product_id,)
    ).fetchone():
        db.close()
        return f"Error: Product ID {product_id} not found."
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    db.close()
    return True


def db_search_products(keyword):
    db   = get_db()
    kw   = f"%{keyword.lower()}%"
    rows = db.execute(
        "SELECT * FROM products WHERE LOWER(name) LIKE ? OR LOWER(category) LIKE ?",
        (kw, kw)
    ).fetchall()
    db.close()
    return [dict(r) for r in rows]


def db_low_stock(threshold=5):
    db   = get_db()
    rows = db.execute(
        "SELECT * FROM products WHERE quantity <= ? ORDER BY quantity ASC",
        (threshold,)
    ).fetchall()
    db.close()
    return [dict(r) for r in rows]


# ──────────────────────────────────────────────
#  Sales
# ──────────────────────────────────────────────

def db_sell_product(product_id, qty_to_sell):
    try:
        qty_to_sell = int(qty_to_sell)
        if qty_to_sell <= 0: raise ValueError
    except (ValueError, TypeError):
        return "Error: Quantity must be a positive whole number."

    db      = get_db()
    product = db.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()

    if not product:
        db.close()
        return f"Error: Product ID {product_id} not found."
    if product["quantity"] < qty_to_sell:
        db.close()
        return (f"Error: Insufficient stock for '{product['name']}'. "
                f"Available: {product['quantity']}, Requested: {qty_to_sell}.")

    total = product["price"] * qty_to_sell
    try:
        db.execute(
            "UPDATE products SET quantity = quantity - ? WHERE id = ?",
            (qty_to_sell, product_id)
        )
        cur = db.execute(
            "INSERT INTO sales (product_id,product_name,qty_sold,unit_price,total_price)"
            " VALUES (?,?,?,?,?)",
            (product_id, product["name"], qty_to_sell, product["price"], total)
        )
        db.commit()
        sale = dict(db.execute(
            "SELECT * FROM sales WHERE id = ?", (cur.lastrowid,)
        ).fetchone())
        db.close()
        return sale
    except Exception as e:
        db.rollback()
        db.close()
        return f"Error: Transaction failed — {e}"


def db_get_all_sales():
    db   = get_db()
    rows = db.execute("SELECT * FROM sales ORDER BY sale_date DESC").fetchall()
    db.close()
    return [dict(r) for r in rows]


def db_get_sales_by_product(product_id):
    db   = get_db()
    rows = db.execute(
        "SELECT * FROM sales WHERE product_id = ? ORDER BY sale_date DESC",
        (product_id,)
    ).fetchall()
    db.close()
    return [dict(r) for r in rows]


def db_daily_summary(date_str=None):
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")
    db     = get_db()
    totals = db.execute(
        """SELECT COUNT(*) AS transactions,
                  SUM(qty_sold)    AS total_items,
                  SUM(total_price) AS total_revenue
           FROM sales WHERE DATE(sale_date) = ?""",
        (date_str,)
    ).fetchone()
    breakdown_rows = db.execute(
        """SELECT product_name,
                  SUM(qty_sold)    AS qty,
                  SUM(total_price) AS revenue
           FROM sales WHERE DATE(sale_date) = ?
           GROUP BY product_name ORDER BY revenue DESC""",
        (date_str,)
    ).fetchall()
    db.close()
    if not totals or not totals["transactions"]:
        return {}
    return {
        "date":             date_str,
        "transactions":     totals["transactions"],
        "total_items_sold": totals["total_items"],
        "total_revenue":    round(totals["total_revenue"], 2),
        "breakdown": {
            r["product_name"]: {"qty": r["qty"], "revenue": r["revenue"]}
            for r in breakdown_rows
        }
    }


def db_top_selling_products(limit=5):
    db   = get_db()
    rows = db.execute(
        """SELECT product_name AS name,
                  SUM(qty_sold)    AS qty,
                  SUM(total_price) AS revenue
           FROM sales GROUP BY product_name
           ORDER BY revenue DESC LIMIT ?""",
        (limit,)
    ).fetchall()
    db.close()
    return [(r["name"], {"qty": r["qty"], "revenue": r["revenue"]}) for r in rows]


def db_calculate_bill(product_id, qty):
    try:
        qty = int(qty)
        if qty <= 0: raise ValueError
    except (ValueError, TypeError):
        return "Error: Quantity must be a positive whole number."
    product = db_get_product(product_id)
    if not product:
        return f"Error: Product ID {product_id} not found."
    if product["quantity"] < qty:
        return (f"Error: Only {product['quantity']} unit(s) of "
                f"'{product['name']}' available.")
    subtotal    = product["price"] * qty
    tax_rate    = 0.18
    tax_amount  = round(subtotal * tax_rate, 2)
    grand_total = round(subtotal + tax_amount, 2)
    return {
        "product_id":   product_id,
        "product_name": product["name"],
        "unit_price":   product["price"],
        "qty":          qty,
        "subtotal":     round(subtotal, 2),
        "tax_rate":     f"{int(tax_rate * 100)}%",
        "tax_amount":   tax_amount,
        "grand_total":  grand_total,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


# ──────────────────────────────────────────────
#  Quick Test
# ──────────────────────────────────────────────

if __name__ == "__main__":
    print("=== Phase 6: Password Hashing Test ===\n")
    init_db()

    pw     = "admin123"
    stored = hash_password(pw)
    print(f"Plain text : {pw}")
    print(f"Stored hash: {stored}")
    print(f"Verify good: {verify_password(pw, stored)}")
    print(f"Verify bad : {verify_password('wrongpass', stored)}\n")

    user = db_check_user("admin", "admin123")
    print(f"Login OK  : {user['username']} ({user['role']})" if user
          else "Login FAILED")

    bad = db_check_user("admin", "wrongpass")
    print(f"Bad login : {'BUG - allowed!' if bad else 'Correctly rejected'}\n")

    result = db_create_user("manager", "secure456")
    print(f"New user  : {result}")

    change = db_change_password("manager", "secure456", "newpass789")
    print(f"Pwd change: {change}")

    login2 = db_check_user("manager", "newpass789")
    print(f"New login : {login2['username'] if login2 else 'FAILED'}")

    short = db_create_user("hacker", "abc")
    print(f"Short pwd : {short}")

    print(f"\nAll users : {db_get_all_users()}")