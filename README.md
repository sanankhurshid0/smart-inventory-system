# 📦 StockMate — Smart Inventory & Sales Management System

> A full-stack web application for managing inventory, recording sales, and generating GST bills — built with Python, Flask, and SQLite.

Built as a placement-ready major project demonstrating OOP design, relational database management, session-based authentication, and a clean multi-page web interface.

---

## 🚀 Live Demo

Run locally at `http://127.0.0.1:5000` — setup instructions below.

**Default login:** `admin` / `admin123`

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔐 Authentication | Salted SHA-256 hashed passwords, session management |
| 📦 Product CRUD | Add, edit, delete, search with low-stock alerts |
| 🛒 Sales Recording | Atomic transactions that auto-reduce stock |
| 🧾 GST Bill Preview | 18% tax calculation before confirming a sale |
| 📊 Daily Summary | Revenue breakdown by product with date filter |
| 🏆 Top Sellers | SQL-aggregated product performance ranking |
| 🔑 Change Password | Secure update with old password verification |
| ❌ Error Pages | Custom 404 and 500 pages |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.x, Flask |
| Database | SQLite via `sqlite3` (standard library) |
| Frontend | HTML5, CSS3, Bootstrap Icons |
| Auth | Flask sessions + SHA-256 + salt |
| Templating | Jinja2 |

---

## 📁 Project Structure

```
stockmate/
│
├── app.py              # Flask routes — 15 endpoints
├── database.py         # SQLite layer — all queries + auth
├── models.py           # Product class + JSON CRUD (Phase 2 base)
├── sales.py            # Sale class + billing logic (Phase 3 base)
│
├── templates/
│   ├── base.html               # Shared layout + sidebar
│   ├── login.html              # Standalone login page
│   ├── dashboard.html          # Stats, alerts, top sellers
│   ├── products.html           # Product list + search
│   ├── add_product.html        # Add product form
│   ├── edit_product.html       # Edit product form
│   ├── product_detail.html     # Product info + sales history
│   ├── new_sale.html           # Record a sale
│   ├── bill_preview.html       # GST bill preview
│   ├── sales.html              # Full sales history table
│   ├── sales_summary.html      # Daily summary + date filter
│   ├── change_password.html    # Password update form
│   ├── 404.html
│   └── 500.html
│
├── static/             # CSS, images
├── inventory.db        # SQLite database (auto-created)
├── requirements.txt
├── .gitignore
└── README.md
```

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.8 or higher
- pip

### Steps

**1. Clone the repository**
```bash
git clone https://github.com/sanankhurshid0/stockmate.git
cd stockmate
```

**2. Create and activate a virtual environment**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Run the app**
```bash
python app.py
```

**5. Open in your browser**
```
http://127.0.0.1:5000
```

Login with `admin` / `admin123`, then change your password via **Account → Change Password**.

---

## 🗃️ Database Schema

Three tables with foreign key relationships:

```sql
-- Users table
CREATE TABLE users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT    UNIQUE NOT NULL,
    password   TEXT    NOT NULL,       -- format: salt:sha256hash
    role       TEXT    DEFAULT 'admin',
    created_at TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- Products table
CREATE TABLE products (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    UNIQUE NOT NULL,
    price      REAL    NOT NULL CHECK(price >= 0),
    quantity   INTEGER NOT NULL DEFAULT 0 CHECK(quantity >= 0),
    category   TEXT    DEFAULT 'General',
    created_at TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- Sales table
CREATE TABLE sales (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id   INTEGER NOT NULL,
    product_name TEXT    NOT NULL,     -- stored for historical accuracy
    qty_sold     INTEGER NOT NULL CHECK(qty_sold > 0),
    unit_price   REAL    NOT NULL,
    total_price  REAL    NOT NULL,
    sale_date    TEXT    DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (product_id) REFERENCES products(id)
);
```

---

## 🧠 Key Design Decisions

**Why Flask over Django?**
Flask is a micro-framework that gives full control over every layer — routing, templating, and database — without hidden magic. Better for learning and demonstrating understanding in interviews.

**Why SQLite?**
File-based, zero setup, built into Python's standard library. SQL syntax is identical to MySQL/PostgreSQL, so migrating later requires minimal changes.

**Why OOP for models?**
`Product` and `Sale` classes encapsulate data and behaviour together. `to_dict()` handles serialisation cleanly. Shows separation of business logic from the web layer.

**Atomic transactions in `db_sell_product()`**
`UPDATE products` (deduct stock) and `INSERT INTO sales` run inside a single transaction. If either fails, both roll back — no partial writes, no data inconsistency.

**Salted SHA-256 password hashing**
`os.urandom(16)` generates a unique salt per user. Stored format is `salt:hash`. Two users with the same password produce completely different stored values — defeats rainbow table attacks.

**Historical `product_name` in sales**
If a product is renamed or deleted in future, past sale records still show the correct name at time of purchase — not a broken FK or wrong name.

---

## 🎤 Interview Q&A

**Q: How is stock updated when a sale is recorded?**
`db_sell_product()` runs `UPDATE products SET quantity = quantity - ?` and `INSERT INTO sales` in one atomic transaction. If either statement fails, both roll back automatically.

**Q: How did you apply OOP in this project?**
`Product` and `Sale` are Python classes with `__init__` for initialisation and `to_dict()` for serialisation. The database functions mirror CRUD operations, keeping business logic separate from Flask route handlers.

**Q: How does authentication work?**
`db_check_user()` extracts the salt from the stored `salt:hash` string, re-hashes the input password with it, and compares. On success, the username is stored in Flask's server-side session. The `@login_required` decorator wraps every protected route.

**Q: How does the daily summary work?**
`db_daily_summary()` uses a single SQL query with `GROUP BY product_name` and `SUM(total_price)` — much faster than loading all records into Python and looping.

**Q: Why did you store `product_name` in the sales table when you already have `product_id`?**
For historical accuracy. If a product is renamed or deleted later, the sale record should preserve what was actually sold at that time.

---

## 🔮 Future Improvements

- [ ] Deploy to Render / Railway (free tier)
- [ ] Export sales report as CSV
- [ ] Multi-user roles (admin vs staff)
- [ ] Product image uploads
- [ ] Email alerts for low stock
- [ ] Barcode scanning

---

## 📋 Requirements

```
flask>=2.3.0
```

No external database drivers needed — `sqlite3` ships with Python.

---

## 👩‍💻 Author

**Sana Khurshid**

[![GitHub](https://img.shields.io/badge/GitHub-sanankhurshid0-181717?logo=github)](https://github.com/sanankhurshid0)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-sana--khurshid-0A66C2?logo=linkedin)](https://www.linkedin.com/in/sana-khurshid/)

---

## 📄 License

MIT License — free to use, modify, and distribute.
