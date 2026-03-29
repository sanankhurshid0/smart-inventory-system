import json
import os
from datetime import datetime
from models import load_products, save_products, get_product_by_id

SALES_FILE = "sales.json"


# ──────────────────────────────────────────────
#  Sale Class
# ──────────────────────────────────────────────

class Sale:
    def __init__(self, id, product_id, product_name, qty_sold, unit_price, total_price):
        self.id           = id
        self.product_id   = product_id
        self.product_name = product_name
        self.qty_sold     = qty_sold
        self.unit_price   = float(unit_price)
        self.total_price  = float(total_price)
        self.sale_date    = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self):
        """Convert Sale object to dictionary for JSON storage."""
        return {
            "id":           self.id,
            "product_id":   self.product_id,
            "product_name": self.product_name,
            "qty_sold":     self.qty_sold,
            "unit_price":   self.unit_price,
            "total_price":  self.total_price,
            "sale_date":    self.sale_date
        }

    def __repr__(self):
        return (f"Sale(id={self.id}, product='{self.product_name}', "
                f"qty={self.qty_sold}, total=Rs.{self.total_price:.2f})")


# ──────────────────────────────────────────────
#  File Helpers
# ──────────────────────────────────────────────

def load_sales():
    """Load all sales from JSON file. Returns list of dicts."""
    if not os.path.exists(SALES_FILE):
        return []
    with open(SALES_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def save_sales(sales):
    """Save list of sale dicts to JSON file."""
    with open(SALES_FILE, "w") as f:
        json.dump(sales, f, indent=2)


def get_next_sale_id(sales):
    """Auto-generate the next sale ID."""
    if not sales:
        return 1
    return max(s["id"] for s in sales) + 1


# ──────────────────────────────────────────────
#  Core: sell_product
# ──────────────────────────────────────────────

def sell_product(product_id, qty_to_sell):
    """
    Record a sale for a product.

    Steps:
      1. Validate inputs
      2. Find the product
      3. Check sufficient stock
      4. Deduct stock from products
      5. Create Sale record and save to sales.json
      6. Print the bill

    Returns the Sale dict on success, or an error string.
    """
    # --- Validate qty ---
    try:
        qty_to_sell = int(qty_to_sell)
        if qty_to_sell <= 0:
            raise ValueError
    except ValueError:
        return "Error: Quantity must be a positive whole number."

    # --- Find product ---
    product = get_product_by_id(product_id)
    if not product:
        return f"Error: Product with ID {product_id} not found."

    # --- Check stock ---
    if product["quantity"] < qty_to_sell:
        return (f"Error: Insufficient stock for '{product['name']}'. "
                f"Available: {product['quantity']}, Requested: {qty_to_sell}.")

    # --- Deduct stock ---
    products = load_products()
    for p in products:
        if p["id"] == product_id:
            p["quantity"] -= qty_to_sell
            break
    save_products(products)

    # --- Record sale ---
    total = product["price"] * qty_to_sell
    sales = load_sales()
    new_sale = Sale(
        id=get_next_sale_id(sales),
        product_id=product_id,
        product_name=product["name"],
        qty_sold=qty_to_sell,
        unit_price=product["price"],
        total_price=total
    )
    sales.append(new_sale.to_dict())
    save_sales(sales)

    # --- Print bill ---
    print_bill(new_sale.to_dict())
    return new_sale.to_dict()


# ──────────────────────────────────────────────
#  Bill Generator
# ──────────────────────────────────────────────

def calculate_bill(product_id, qty):
    """
    Preview a bill WITHOUT recording the sale or changing stock.
    Useful for showing the customer a quote before confirming.
    Returns a bill dict or error string.
    """
    try:
        qty = int(qty)
        if qty <= 0:
            raise ValueError
    except ValueError:
        return "Error: Quantity must be a positive whole number."

    product = get_product_by_id(product_id)
    if not product:
        return f"Error: Product with ID {product_id} not found."

    if product["quantity"] < qty:
        return (f"Error: Only {product['quantity']} unit(s) of "
                f"'{product['name']}' available.")

    subtotal   = product["price"] * qty
    tax_rate   = 0.18                        # 18% GST
    tax_amount = round(subtotal * tax_rate, 2)
    grand_total = round(subtotal + tax_amount, 2)

    bill = {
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

    print_bill(bill, show_tax=True)
    return bill


def print_bill(sale, show_tax=False):
    """Print a formatted bill/receipt to the terminal."""
    width = 45
    print("\n" + "=" * width)
    print("        SMART INVENTORY SYSTEM")
    print("              RECEIPT")
    print("=" * width)
    print(f"  Date     : {sale.get('sale_date') or sale.get('generated_at')}")
    print(f"  Item     : {sale.get('product_name')}")
    print(f"  Unit Price: Rs. {sale.get('unit_price', sale.get('unit_price', 0)):.2f}")
    print(f"  Quantity : {sale.get('qty_sold') or sale.get('qty')}")
    print("-" * width)

    if show_tax:
        print(f"  Subtotal : Rs. {sale['subtotal']:.2f}")
        print(f"  GST ({sale['tax_rate']})  : Rs. {sale['tax_amount']:.2f}")
        print("-" * width)
        print(f"  TOTAL    : Rs. {sale['grand_total']:.2f}")
    else:
        total = sale.get("total_price", 0)
        print(f"  TOTAL    : Rs. {total:.2f}")

    print("=" * width)
    print("       Thank you for your purchase!")
    print("=" * width + "\n")


# ──────────────────────────────────────────────
#  Sales History & Summary
# ──────────────────────────────────────────────

def list_all_sales():
    """Print and return all sales records."""
    sales = load_sales()
    if not sales:
        print("No sales recorded yet.")
        return []

    print(f"\n{'ID':<5} {'Product':<18} {'Qty':>4} {'Unit Price':>12} {'Total':>12} {'Date':<20}")
    print("-" * 75)
    for s in sales:
        print(f"{s['id']:<5} {s['product_name']:<18} {s['qty_sold']:>4} "
              f"Rs.{s['unit_price']:>9.2f} Rs.{s['total_price']:>9.2f}  {s['sale_date']}")
    print("-" * 75)
    print(f"Total transactions: {len(sales)}\n")
    return sales


def daily_summary(date_str=None):
    """
    Show a summary of all sales for a given date.
    date_str format: 'YYYY-MM-DD'  (defaults to today)

    Returns a summary dict with total revenue, items sold, transactions.
    """
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")

    sales = load_sales()

    # Filter sales matching the date
    day_sales = [
        s for s in sales
        if s["sale_date"].startswith(date_str)
    ]

    print(f"\n{'=' * 50}")
    print(f"  DAILY SALES SUMMARY — {date_str}")
    print(f"{'=' * 50}")

    if not day_sales:
        print(f"  No sales recorded on {date_str}.")
        print(f"{'=' * 50}\n")
        return {}

    total_revenue  = sum(s["total_price"] for s in day_sales)
    total_items    = sum(s["qty_sold"]    for s in day_sales)
    total_transactions = len(day_sales)

    # Group by product
    product_totals = {}
    for s in day_sales:
        name = s["product_name"]
        if name not in product_totals:
            product_totals[name] = {"qty": 0, "revenue": 0.0}
        product_totals[name]["qty"]     += s["qty_sold"]
        product_totals[name]["revenue"] += s["total_price"]

    print(f"\n  {'Product':<20} {'Units Sold':>10} {'Revenue':>14}")
    print(f"  {'-' * 46}")
    for name, data in product_totals.items():
        print(f"  {name:<20} {data['qty']:>10} Rs.{data['revenue']:>10.2f}")

    print(f"\n  {'─' * 46}")
    print(f"  Transactions  : {total_transactions}")
    print(f"  Items sold    : {total_items}")
    print(f"  Total revenue : Rs. {total_revenue:.2f}")
    print(f"{'=' * 50}\n")

    return {
        "date":              date_str,
        "transactions":      total_transactions,
        "total_items_sold":  total_items,
        "total_revenue":     round(total_revenue, 2),
        "breakdown":         product_totals
    }


def get_sales_by_product(product_id):
    """Return all sales for a specific product ID."""
    sales = load_sales()
    result = [s for s in sales if s["product_id"] == product_id]
    if not result:
        print(f"No sales found for product ID {product_id}.")
    return result


def top_selling_products(limit=3):
    """Show the top N best-selling products by revenue."""
    sales = load_sales()
    if not sales:
        print("No sales data available.")
        return []

    totals = {}
    for s in sales:
        name = s["product_name"]
        if name not in totals:
            totals[name] = {"qty": 0, "revenue": 0.0}
        totals[name]["qty"]     += s["qty_sold"]
        totals[name]["revenue"] += s["total_price"]

    ranked = sorted(totals.items(), key=lambda x: x[1]["revenue"], reverse=True)

    print(f"\n  Top {limit} Selling Products")
    print(f"  {'─' * 40}")
    for i, (name, data) in enumerate(ranked[:limit], 1):
        print(f"  {i}. {name:<20} "
              f"Qty: {data['qty']:>4}   Revenue: Rs.{data['revenue']:.2f}")
    print()
    return ranked[:limit]


# ──────────────────────────────────────────────
#  Quick Test
# ──────────────────────────────────────────────

if __name__ == "__main__":
    print("=== Testing sales.py ===\n")

    # Preview a bill (no stock change)
    print("--- Bill Preview (calculate_bill) ---")
    calculate_bill(product_id=1, qty=2)

    # Record actual sales
    print("--- Recording Sales ---")
    sell_product(product_id=1, qty_to_sell=2)   # Laptop x2
    sell_product(product_id=2, qty_to_sell=5)   # Mouse x5
    sell_product(product_id=1, qty_to_sell=1)   # Laptop x1

    # Try selling more than available stock (should fail)
    print("--- Testing stock error ---")
    result = sell_product(product_id=3, qty_to_sell=999)
    print(result)

    # List all sales
    print("--- All Sales ---")
    list_all_sales()

    # Daily summary for today
    print("--- Daily Summary ---")
    daily_summary()

    # Top sellers
    print("--- Top Sellers ---")
    top_selling_products(limit=3)