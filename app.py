from flask import (Flask, render_template, request,
                   redirect, url_for, flash, session)
from functools import wraps
from database import (
    init_db,
    db_get_all_products, db_get_product, db_add_product,
    db_update_product, db_delete_product, db_search_products, db_low_stock,
    db_sell_product, db_get_all_sales, db_get_sales_by_product,
    db_daily_summary, db_top_selling_products, db_calculate_bill,
    db_check_user, db_create_user, db_change_password, db_get_all_users
)

app = Flask(__name__)
app.secret_key = "inventory_secret_key_2024"

with app.app_context():
    init_db()


# ──────────────────────────────────────────────
#  Helpers
# ──────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def is_error(result):
    return isinstance(result, str) and result.startswith("Error")


# ──────────────────────────────────────────────
#  Auth
# ──────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        # Validate empty fields
        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("login.html")

        user = db_check_user(username, password)
        if user:
            session["user"] = user["username"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    name = session.pop("user", None)
    session.pop("role", None)
    flash(f"Goodbye, {name}!", "info")
    return redirect(url_for("login"))


@app.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        old_pw  = request.form.get("old_password", "")
        new_pw  = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")

        # Validation
        if not old_pw or not new_pw or not confirm:
            flash("All fields are required.", "danger")
        elif new_pw != confirm:
            flash("New passwords do not match.", "danger")
        elif len(new_pw) < 6:
            flash("New password must be at least 6 characters.", "danger")
        else:
            result = db_change_password(session["user"], old_pw, new_pw)
            if result is True:
                flash("Password changed successfully!", "success")
                return redirect(url_for("dashboard"))
            else:
                flash(result, "danger")

    return render_template("change_password.html")


# ──────────────────────────────────────────────
#  Dashboard
# ──────────────────────────────────────────────

@app.route("/")
@login_required
def dashboard():
    products      = db_get_all_products()
    sales         = db_get_all_sales()
    low_stock     = db_low_stock(threshold=5)
    summary       = db_daily_summary()
    top           = db_top_selling_products(limit=3)
    total_revenue = sum(s["total_price"] for s in sales)
    total_stock   = sum(p["quantity"]    for p in products)

    return render_template(
        "dashboard.html",
        total_products=len(products),
        total_sales=len(sales),
        total_revenue=total_revenue,
        total_stock=total_stock,
        low_stock=low_stock,
        summary=summary,
        top_products=top
    )


# ──────────────────────────────────────────────
#  Products
# ──────────────────────────────────────────────

@app.route("/products")
@login_required
def products():
    keyword = request.args.get("search", "").strip()
    items   = db_search_products(keyword) if keyword else db_get_all_products()
    low_ids = [p["id"] for p in db_low_stock(threshold=5)]
    return render_template("products.html", products=items,
                           search=keyword, low_stock_ids=low_ids)


@app.route("/products/add", methods=["GET", "POST"])
@login_required
def add_product_route():
    if request.method == "POST":
        name     = request.form.get("name", "").strip()
        price    = request.form.get("price", "").strip()
        quantity = request.form.get("quantity", "").strip()
        category = request.form.get("category", "General")

        # Front-end style validation before hitting the DB
        if not name:
            flash("Product name is required.", "danger")
        elif not price or not quantity:
            flash("Price and quantity are required.", "danger")
        else:
            result = db_add_product(name, price, quantity, category)
            if is_error(result):
                flash(result, "danger")
            else:
                flash(f"'{result['name']}' added successfully!", "success")
                return redirect(url_for("products"))

    return render_template("add_product.html")


@app.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
@login_required
def edit_product(product_id):
    product = db_get_product(product_id)
    if not product:
        flash(f"Product ID {product_id} not found.", "danger")
        return redirect(url_for("products"))

    if request.method == "POST":
        name     = request.form.get("name", "").strip()
        price    = request.form.get("price", "").strip()
        quantity = request.form.get("quantity", "").strip()
        category = request.form.get("category", "General")

        if not name or not price or not quantity:
            flash("All fields are required.", "danger")
        else:
            result = db_update_product(product_id, name=name, price=price,
                                       quantity=quantity, category=category)
            if is_error(result):
                flash(result, "danger")
            else:
                flash(f"'{result['name']}' updated successfully!", "success")
                return redirect(url_for("products"))

    return render_template("edit_product.html", product=product)


@app.route("/products/delete/<int:product_id>", methods=["POST"])
@login_required
def delete_product_route(product_id):
    product = db_get_product(product_id)
    if not product:
        flash(f"Product ID {product_id} not found.", "danger")
        return redirect(url_for("products"))
    result = db_delete_product(product_id)
    flash(f"'{product['name']}' deleted." if result is True else result,
          "success" if result is True else "danger")
    return redirect(url_for("products"))


@app.route("/products/<int:product_id>")
@login_required
def product_detail(product_id):
    product = db_get_product(product_id)
    if not product:
        flash(f"Product ID {product_id} not found.", "danger")
        return redirect(url_for("products"))
    return render_template("product_detail.html",
                           product=product,
                           sales=db_get_sales_by_product(product_id))


# ──────────────────────────────────────────────
#  Sales
# ──────────────────────────────────────────────

@app.route("/sales")
@login_required
def sales():
    return render_template("sales.html", sales=db_get_all_sales())


@app.route("/sales/new", methods=["GET", "POST"])
@login_required
def new_sale():
    all_products = db_get_all_products()

    if request.method == "POST":
        raw_id   = request.form.get("product_id", "").strip()
        quantity = request.form.get("quantity",   "").strip()

        if not raw_id or not quantity:
            flash("Please select a product and enter a quantity.", "danger")
        else:
            try:
                product_id = int(raw_id)
            except ValueError:
                flash("Invalid product selection.", "danger")
                return render_template("new_sale.html", products=all_products)

            result = db_sell_product(product_id, quantity)
            if is_error(result):
                flash(result, "danger")
            else:
                flash(
                    f"Sale recorded! {result['qty_sold']} × "
                    f"{result['product_name']} = Rs. {result['total_price']:.2f}",
                    "success"
                )
                return redirect(url_for("sales"))

    return render_template("new_sale.html", products=all_products)


@app.route("/sales/bill", methods=["GET", "POST"])
@login_required
def bill_preview():
    all_products = db_get_all_products()
    bill         = None

    if request.method == "POST":
        raw_id   = request.form.get("product_id", "").strip()
        quantity = request.form.get("quantity",   "").strip()

        if not raw_id or not quantity:
            flash("Please select a product and enter a quantity.", "danger")
        else:
            try:
                product_id = int(raw_id)
            except ValueError:
                flash("Invalid product selection.", "danger")
                return render_template("bill_preview.html",
                                       products=all_products, bill=None)

            result = db_calculate_bill(product_id, quantity)
            if is_error(result):
                flash(result, "danger")
            else:
                bill = result

    return render_template("bill_preview.html", products=all_products, bill=bill)


@app.route("/sales/summary")
@login_required
def sales_summary():
    date_str      = request.args.get("date") or None
    all_sales     = db_get_all_sales()
    total_revenue = sum(s["total_price"] for s in all_sales)

    return render_template(
        "sales_summary.html",
        summary=db_daily_summary(date_str),
        top_products=db_top_selling_products(limit=5),
        total_revenue=total_revenue,
        selected_date=date_str or ""
    )


# ──────────────────────────────────────────────
#  Error handlers
# ──────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404

@app.errorhandler(500)
def server_error(e):
    return render_template("500.html"), 500


if __name__ == "__main__":
    app.run(debug=True)