\# StockMate — Smart Inventory \& Sales Management System



A full-stack inventory management web application built with \*\*Python\*\* and \*\*Flask\*\*, featuring OOP-based design, SQLite persistence, session authentication, real-time stock updates, and GST billing.



> Built as a placement-ready major project demonstrating core Python, web development, and database skills.



\---



\## Screenshots



| Dashboard | Products | Bill Preview |

|-----------|----------|--------------|

| Live stats, low stock alerts, top sellers | CRUD with search and stock badges | GST calculation with receipt |



\---



\## Features



\- \*\*Admin Authentication\*\* — Secure login with salted SHA-256 hashed passwords

\- \*\*Product Management\*\* — Add, edit, delete, search products with category support

\- \*\*Sales Recording\*\* — Atomic transactions that auto-reduce stock on every sale

\- \*\*GST Bill Preview\*\* — Preview bills with 18% tax before confirming a sale

\- \*\*Daily Summary\*\* — Revenue breakdown by product with date filtering

\- \*\*Low Stock Alerts\*\* — Automatic warnings when stock falls below threshold

\- \*\*Top Sellers\*\* — Revenue-ranked product performance using SQL aggregation

\- \*\*Change Password\*\* — Secure password update with old password verification

\- \*\*Error Pages\*\* — Custom 404 and 500 error pages



\---



\## Tech Stack



| Layer      | Technology                        |

|------------|-----------------------------------|

| Backend    | Python 3.x, Flask                 |

| Database   | SQLite (via Python `sqlite3`)     |

| Frontend   | HTML, CSS, Bootstrap Icons        |

| Auth       | Session-based, SHA-256 + salt     |

| Templating | Jinja2                            |



\---



\## Project Structure



```

stockmate/

│

├── app.py          # Flask routes and application entry point

├── database.py     # All SQLite queries and DB logic

├── models.py       # Product class and JSON-based CRUD (Phase 2)

├── sales.py        # Sale class and billing logic (Phase 3)

├── inventory.db    # SQLite database (auto-created on first run)

│

├── templates/

│   ├── base.html           # Shared layout, sidebar, flash messages

│   ├── login.html          # Login page (standalone)

│   ├── dashboard.html      # Stats, low stock, today's sales, top sellers

│   ├── products.html       # Product list with search

│   ├── add\_product.html    # Add product form

│   ├── edit\_product.html   # Edit product form

│   ├── product\_detail.html # Product info + its sales history

│   ├── new\_sale.html       # Record a sale

│   ├── bill\_preview.html   # GST bill preview

│   ├── sales.html          # Full sales history table

│   ├── sales\_summary.html  # Daily summary with date filter

│   ├── change\_password.html

│   ├── 404.html

│   └── 500.html

│

├── static/         # CSS, images (if any)

├── requirements.txt

└── README.md

```



\---



\## Setup \& Installation



\### 1. Clone the repository



```bash

git clone https://github.com/YOUR\_USERNAME/stockmate.git

cd stockmate

```



\### 2. Create a virtual environment (recommended)



```bash

python -m venv venv



\# Windows

venv\\Scripts\\activate



\# Mac / Linux

source venv/bin/activate

```



\### 3. Install dependencies



```bash

pip install -r requirements.txt

```



\### 4. Run the application



```bash

python app.py

```



\### 5. Open in browser



```

http://127.0.0.1:5000

```



\*\*Default credentials:\*\*

\- Username: `admin`

\- Password: `admin123`



> Change your password immediately after first login via Account → Change Password.



\---



\## Database Schema



```sql

users (

&#x20;   id          INTEGER PRIMARY KEY AUTOINCREMENT,

&#x20;   username    TEXT UNIQUE NOT NULL,

&#x20;   password    TEXT NOT NULL,          -- salted SHA-256 hash

&#x20;   role        TEXT DEFAULT 'admin',

&#x20;   created\_at  TEXT

)



products (

&#x20;   id          INTEGER PRIMARY KEY AUTOINCREMENT,

&#x20;   name        TEXT UNIQUE NOT NULL,

&#x20;   price       REAL NOT NULL,

&#x20;   quantity    INTEGER NOT NULL,

&#x20;   category    TEXT DEFAULT 'General',

&#x20;   created\_at  TEXT

)



sales (

&#x20;   id           INTEGER PRIMARY KEY AUTOINCREMENT,

&#x20;   product\_id   INTEGER NOT NULL,      -- FK → products.id

&#x20;   product\_name TEXT NOT NULL,

&#x20;   qty\_sold     INTEGER NOT NULL,

&#x20;   unit\_price   REAL NOT NULL,

&#x20;   total\_price  REAL NOT NULL,

&#x20;   sale\_date    TEXT

)

```



\---



\## Key Design Decisions



\### Why Flask?

Flask is a lightweight micro-framework — it gives full control over routing, templating, and database without the overhead of Django. Ideal for projects where you want to understand every layer.



\### Why SQLite?

SQLite is file-based (no separate server), built into Python's standard library, and uses standard SQL syntax identical to MySQL/PostgreSQL. Easy to migrate later.



\### Why OOP for models?

The `Product` and `Sale` classes encapsulate data and behaviour together. `to\_dict()` handles JSON serialisation. This demonstrates clean separation of concerns before introducing the database layer.



\### Atomic transactions in `db\_sell\_product()`

Stock deduction (`UPDATE`) and sale recording (`INSERT`) happen inside a single SQLite transaction. If either fails, both roll back — preventing data inconsistency.



\### Salted password hashing

Passwords are never stored as plain text. `os.urandom(16)` generates a unique salt per user. The stored format is `salt:hash`, which means two users with identical passwords have completely different stored values — defeating rainbow table attacks.



\---



\## Interview Q\&A



\*\*Q: How is stock updated when a sale is made?\*\*

`db\_sell\_product()` runs `UPDATE products SET quantity = quantity - ?` and `INSERT INTO sales` inside one transaction. If either fails, both roll back.



\*\*Q: How did you apply OOP?\*\*

`Product` and `Sale` are Python classes with `\_\_init\_\_` for initialisation and `to\_dict()` for serialisation. The database layer uses functions that mirror CRUD operations, keeping business logic separate from route handlers.



\*\*Q: How does authentication work?\*\*

Login checks credentials via `db\_check\_user()`, which re-hashes the input with the stored salt and compares. On success, the username is stored in Flask's server-side `session`. The `@login\_required` decorator protects every route.



\*\*Q: Why store `product\_name` in the sales table if you have `product\_id`?\*\*

Historical accuracy. If a product is renamed or deleted later, past sale records should still show what was sold at that time — not a broken foreign key or wrong name.



\*\*Q: How does the daily summary work?\*\*

`db\_daily\_summary()` uses `GROUP BY product\_name` with `SUM()` in a single SQL query — much faster than loading all records into Python and looping.



\---



\## Future Improvements



\- \[ ] Deploy to Render / Railway (free hosting)

\- \[ ] Export sales report as CSV or PDF

\- \[ ] Multi-user roles (admin vs staff)

\- \[ ] Product images

\- \[ ] Barcode scanning support

\- \[ ] Email low-stock notifications



\---



\## Requirements



```

flask>=2.3.0

```



No external database drivers needed — SQLite is part of Python's standard library.



\---



\## Author



Sana Khurshid

GitHub: https://github.com/sanankhurshid0

LinkedIn:https://www.linkedin.com/in/sana-khurshid/



\---



\## License



MIT License — free to use, modify, and distribute.



