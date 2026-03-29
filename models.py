import json
import os
from datetime import datetime

DATA_FILE = "data.json"


# ──────────────────────────────────────────────
#  Product Class
# ──────────────────────────────────────────────

class Product:
    def __init__(self, id, name, price, quantity, category="General"):
        self.id       = id
        self.name     = name
        self.price    = float(price)
        self.quantity = int(quantity)
        self.category = category
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self):
        """Convert product object to dictionary (for saving to JSON)."""
        return {
            "id":         self.id,
            "name":       self.name,
            "price":      self.price,
            "quantity":   self.quantity,
            "category":   self.category,
            "created_at": self.created_at
        }

    def __repr__(self):
        return (f"Product(id={self.id}, name={self.name!r}, "
                f"price={self.price}, qty={self.quantity})")


# ──────────────────────────────────────────────
#  File Helpers  (load / save JSON)
# ──────────────────────────────────────────────

def load_products():
    """Load all products from JSON file. Returns a list of dicts."""
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def save_products(products):
    """Save list of product dicts to JSON file."""
    with open(DATA_FILE, "w") as f:
        json.dump(products, f, indent=2)


def get_next_id(products):
    """Auto-generate the next product ID."""
    if not products:
        return 1
    return max(p["id"] for p in products) + 1


# ──────────────────────────────────────────────
#  CRUD Functions
# ──────────────────────────────────────────────

def add_product(name, price, quantity, category="General"):
    """
    Add a new product.
    Returns the new product as a dict, or an error string.
    """
    # --- Validation ---
    if not name.strip():
        return "Error: Product name cannot be empty."
    try:
        price = float(price)
        if price < 0:
            raise ValueError
    except ValueError:
        return "Error: Price must be a positive number."
    try:
        quantity = int(quantity)
        if quantity < 0:
            raise ValueError
    except ValueError:
        return "Error: Quantity must be a positive whole number."

    products = load_products()

    # Check for duplicate name (case-insensitive)
    for p in products:
        if p["name"].lower() == name.strip().lower():
            return f"Error: Product '{name}' already exists."

    new_product = Product(
        id=get_next_id(products),
        name=name.strip(),
        price=price,
        quantity=quantity,
        category=category.strip() or "General"
    )

    products.append(new_product.to_dict())
    save_products(products)
    print(f"[OK] Product '{new_product.name}' added with ID {new_product.id}.")
    return new_product.to_dict()


def list_products():
    """
    Return all products.
    Prints a formatted table to terminal.
    """
    products = load_products()
    if not products:
        print("No products found.")
        return []

    print(f"\n{'ID':<5} {'Name':<20} {'Price':>10} {'Qty':>6} {'Category':<15}")
    print("-" * 60)
    for p in products:
        print(f"{p['id']:<5} {p['name']:<20} "
              f"Rs.{p['price']:>8.2f} {p['quantity']:>6}  {p['category']:<15}")
    print("-" * 60)
    print(f"Total products: {len(products)}\n")
    return products


def get_product_by_id(product_id):
    """
    Find a single product by ID.
    Returns the product dict or None.
    """
    products = load_products()
    for p in products:
        if p["id"] == product_id:
            return p
    return None


def update_product(product_id, name=None, price=None, quantity=None, category=None):
    """
    Update one or more fields of a product by ID.
    Pass only the fields you want to change.
    Returns updated product dict or error string.
    """
    products = load_products()

    for i, p in enumerate(products):
        if p["id"] == product_id:

            if name is not None:
                if not name.strip():
                    return "Error: Name cannot be empty."
                products[i]["name"] = name.strip()

            if price is not None:
                try:
                    price = float(price)
                    if price < 0:
                        raise ValueError
                    products[i]["price"] = price
                except ValueError:
                    return "Error: Price must be a positive number."

            if quantity is not None:
                try:
                    quantity = int(quantity)
                    if quantity < 0:
                        raise ValueError
                    products[i]["quantity"] = quantity
                except ValueError:
                    return "Error: Quantity must be a positive whole number."

            if category is not None:
                products[i]["category"] = category.strip()

            save_products(products)
            print(f"[OK] Product ID {product_id} updated.")
            return products[i]

    return f"Error: Product with ID {product_id} not found."


def delete_product(product_id):
    """
    Delete a product by ID.
    Returns True if deleted, error string if not found.
    """
    products = load_products()
    original_count = len(products)

    products = [p for p in products if p["id"] != product_id]

    if len(products) == original_count:
        return f"Error: Product with ID {product_id} not found."

    save_products(products)
    print(f"[OK] Product ID {product_id} deleted.")
    return True


def search_products(keyword):
    """
    Search products by name or category (case-insensitive).
    Returns list of matching product dicts.
    """
    products = load_products()
    keyword = keyword.lower()
    results = [
        p for p in products
        if keyword in p["name"].lower() or keyword in p["category"].lower()
    ]
    if not results:
        print(f"No products found matching '{keyword}'.")
    return results


def low_stock_alert(threshold=5):
    """
    Return products whose quantity is at or below the threshold.
    """
    products = load_products()
    low = [p for p in products if p["quantity"] <= threshold]
    if low:
        print(f"\n[ALERT] {len(low)} product(s) low on stock (threshold={threshold}):")
        for p in low:
            print(f"  - {p['name']} | Qty: {p['quantity']}")
    return low


# ──────────────────────────────────────────────
#  Quick Test  (run this file directly to test)
# ──────────────────────────────────────────────

if __name__ == "__main__":
    print("=== Testing models.py ===\n")

    # Add products
    add_product("Laptop",      45000, 10, "Electronics")
    add_product("Mouse",         500, 50, "Electronics")
    add_product("Desk Chair",   8000,  3, "Furniture")
    add_product("Notebook",      100, 200, "Stationery")
    add_product("Pen",            20, 500, "Stationery")

    # List all
    list_products()

    # Get one
    p = get_product_by_id(1)
    print("Fetched:", p)

    # Update
    update_product(1, price=43000, quantity=8)

    # Search
    results = search_products("electronics")
    print("Search results:", results)

    # Low stock alert
    low_stock_alert(threshold=5)

    # Delete
    delete_product(5)

    # Final list
    list_products()