import sqlite3

DB_FILE = "inventory.db"


# ============================================================
# PRODUCTS
# ============================================================

products = [
    # Electronics
    ("Bluetooth Speaker", 1499, 20, "Electronics"),
    ("Wireless Earbuds", 2499, 18, "Electronics"),
    ("Power Bank", 1199, 22, "Electronics"),
    ("Webcam", 1799, 12, "Electronics"),
    ("USB Hub", 699, 30, "Electronics"),
    ("HDMI Cable", 499, 35, "Electronics"),
    ("Laptop Charger", 1599, 10, "Electronics"),

    # Furniture
    ("Office Chair", 5999, 7, "Furniture"),
    ("Study Table", 4999, 6, "Furniture"),
    ("Bookshelf", 3299, 9, "Furniture"),
    ("Desk Lamp", 899, 14, "Furniture"),

    # Stationery
    ("Ball Pen Pack", 99, 60, "Stationery"),
    ("Marker Set", 199, 35, "Stationery"),
    ("Sticky Notes", 79, 45, "Stationery"),
    ("A4 Paper Pack", 299, 25, "Stationery"),
    ("File Folder", 129, 40, "Stationery"),

    # Clothing
    ("Cotton T-Shirt", 599, 20, "Clothing"),
    ("Casual Shirt", 999, 15, "Clothing"),
    ("Jeans", 1499, 12, "Clothing"),
    ("Cap", 399, 25, "Clothing"),

    # Food
    ("Instant Coffee", 249, 30, "Food"),
    ("Green Tea", 199, 25, "Food"),
    ("Biscuits Pack", 99, 50, "Food"),
    ("Chocolate Bar", 149, 40, "Food"),
    ("Dry Fruits Pack", 499, 18, "Food"),

    # General
    ("Backpack", 1299, 15, "General"),
    ("Umbrella", 599, 20, "General"),
    ("Wall Clock", 799, 10, "General"),
    ("Phone Holder", 299, 30, "General"),
]


# ============================================================
# DEMO SALES
# ============================================================
# Format:
# ("Product Name", quantity sold)
#
# These are additional demo sales.
# Existing sales will NOT be duplicated.
# ============================================================

demo_sales = [
    ("HDMI Cable", 5),
    ("Laptop Charger", 3),
    ("Office Chair", 2),
    ("Desk Lamp", 4),
    ("Ball Pen Pack", 10),
    ("Marker Set", 6),
    ("Sticky Notes", 8),
    ("File Folder", 7),
    ("Cotton T-Shirt", 4),
    ("Casual Shirt", 3),
    ("Jeans", 2),
    ("Cap", 5),
    ("Instant Coffee", 6),
    ("Green Tea", 5),
    ("Biscuits Pack", 12),
    ("Chocolate Bar", 8),
    ("Dry Fruits Pack", 3),
    ("Backpack", 4),
    ("Umbrella", 5),
    ("Wall Clock", 3),
    ("Phone Holder", 7),
]


# ============================================================
# CONNECT TO DATABASE
# ============================================================

db = sqlite3.connect(DB_FILE)
db.row_factory = sqlite3.Row


try:

    # ========================================================
    # 1. ADD PRODUCTS
    # ========================================================

    products_added = 0
    products_skipped = 0

    print("\n================================")
    print("Adding Demo Products")
    print("================================")

    for name, price, quantity, category in products:

        existing = db.execute(
            """
            SELECT id
            FROM products
            WHERE name = ?
            """,
            (name,)
        ).fetchone()

        if existing:

            # IMPORTANT:
            # Do NOT change existing product stock.
            print(f"Already exists - skipped: {name}")
            products_skipped += 1

        else:

            db.execute(
                """
                INSERT INTO products
                (name, price, quantity, category)
                VALUES (?, ?, ?, ?)
                """,
                (name, price, quantity, category)
            )

            print(f"Added product: {name}")
            products_added += 1


    # Save product additions before processing sales.
    db.commit()


    # ========================================================
    # 2. ADD DEMO SALES
    # ========================================================

    sales_added = 0
    sales_skipped = 0

    print("\n================================")
    print("Adding Demo Sales")
    print("================================")

    for product_name, quantity in demo_sales:

        # ----------------------------------------------------
        # Find the product
        # ----------------------------------------------------

        product = db.execute(
            """
            SELECT *
            FROM products
            WHERE name = ?
            """,
            (product_name,)
        ).fetchone()

        if not product:

            print(
                f"Product not found - skipped: {product_name}"
            )

            sales_skipped += 1
            continue


        # ----------------------------------------------------
        # Check whether this product already has a sale
        # ----------------------------------------------------

        existing_sale = db.execute(
            """
            SELECT id
            FROM sales
            WHERE product_id = ?
            LIMIT 1
            """,
            (product["id"],)
        ).fetchone()

        if existing_sale:

            print(
                f"Sale already exists - skipped: {product_name}"
            )

            sales_skipped += 1
            continue


        # ----------------------------------------------------
        # Check available stock
        # ----------------------------------------------------

        if product["quantity"] < quantity:

            print(
                f"Insufficient stock - skipped: {product_name} "
                f"(available: {product['quantity']}, "
                f"needed: {quantity})"
            )

            sales_skipped += 1
            continue


        # ----------------------------------------------------
        # Calculate total sale amount
        # ----------------------------------------------------

        total_price = product["price"] * quantity


        # ----------------------------------------------------
        # Reduce product stock
        # ----------------------------------------------------

        db.execute(
            """
            UPDATE products
            SET quantity = quantity - ?
            WHERE id = ?
            """,
            (quantity, product["id"])
        )


        # ----------------------------------------------------
        # Insert sale
        # ----------------------------------------------------

        db.execute(
            """
            INSERT INTO sales
            (
                product_id,
                product_name,
                qty_sold,
                unit_price,
                total_price
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                product["id"],
                product["name"],
                quantity,
                product["price"],
                total_price
            )
        )


        print(
            f"Sale added: {product_name} | "
            f"Qty: {quantity} | "
            f"Total: Rs. {total_price:,.2f}"
        )

        sales_added += 1


    # ========================================================
    # 3. SAVE SALES + STOCK CHANGES
    # ========================================================

    db.commit()


except Exception as error:

    # If something goes wrong, undo unsaved changes.
    db.rollback()

    print("\n================================")
    print("ERROR")
    print("================================")
    print(error)
    print("\nNo unsaved changes were kept.")


finally:

    db.close()


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n================================")
print(" StockMate Demo Data Complete")
print("================================")

print(f"Products added   : {products_added}")
print(f"Products skipped : {products_skipped}")

print(f"Sales added      : {sales_added}")
print(f"Sales skipped    : {sales_skipped}")

print("================================\n")