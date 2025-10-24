import sqlite3
from datetime import datetime

# -----------------------------
# Database Setup
# -----------------------------
conn = sqlite3.connect("warehouse.db")
cursor = conn.cursor()

# Warehouses table
cursor.execute('''CREATE TABLE IF NOT EXISTS Warehouses (
    warehouse_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    location TEXT
)''')

# Products table
cursor.execute('''CREATE TABLE IF NOT EXISTS Products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    warehouse_id INTEGER,
    price REAL,
    stock INTEGER,
    FOREIGN KEY(warehouse_id) REFERENCES Warehouses(warehouse_id)
)''')

# Orders table
cursor.execute('''CREATE TABLE IF NOT EXISTS Orders (
    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER,
    quantity INTEGER,
    order_date TEXT,
    status TEXT,
    FOREIGN KEY(product_id) REFERENCES Products(product_id)
)''')

# Shipments table
cursor.execute('''CREATE TABLE IF NOT EXISTS Shipments (
    shipment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER,
    shipped_date TEXT,
    delivered_date TEXT,
    FOREIGN KEY(order_id) REFERENCES Orders(order_id)
)''')

conn.commit()

# -----------------------------
# CRUD FUNCTIONS
# -----------------------------

# Warehouses
def add_warehouse():
    name = input("Warehouse Name: ")
    location = input("Location: ")
    cursor.execute("INSERT INTO Warehouses (name, location) VALUES (?, ?)", (name, location))
    conn.commit()
    print("✅ Warehouse added")

def view_warehouses():
    cursor.execute("SELECT * FROM Warehouses")
    for w in cursor.fetchall():
        print(w)

def update_warehouse():
    view_warehouses()
    warehouse_id = int(input("Enter Warehouse ID to update: "))
    name = input("New Name: ")
    location = input("New Location: ")
    cursor.execute("UPDATE Warehouses SET name=?, location=? WHERE warehouse_id=?", (name, location, warehouse_id))
    conn.commit()
    print("✅ Warehouse updated")

def delete_warehouse():
    view_warehouses()
    warehouse_id = int(input("Enter Warehouse ID to delete: "))
    cursor.execute("DELETE FROM Warehouses WHERE warehouse_id=?", (warehouse_id,))
    conn.commit()
    print("✅ Warehouse deleted")

# Products
def add_product():
    view_warehouses()
    warehouse_id = int(input("Enter Warehouse ID: "))
    name = input("Product Name: ")
    price = float(input("Price per unit: "))
    stock = int(input("Initial Stock: "))
    cursor.execute("INSERT INTO Products (name, warehouse_id, price, stock) VALUES (?, ?, ?, ?)", 
                   (name, warehouse_id, price, stock))
    conn.commit()
    print("✅ Product added")

def view_products():
    cursor.execute('''SELECT p.product_id, p.name, p.stock, p.price, w.name
                      FROM Products p
                      LEFT JOIN Warehouses w ON p.warehouse_id = w.warehouse_id''')
    for p in cursor.fetchall():
        print(p)

def update_product():
    view_products()
    product_id = int(input("Enter Product ID to update: "))
    name = input("New Name: ")
    price = float(input("New Price: "))
    stock = int(input("New Stock: "))
    cursor.execute("UPDATE Products SET name=?, price=?, stock=? WHERE product_id=?", 
                   (name, price, stock, product_id))
    conn.commit()
    print("✅ Product updated")

def delete_product():
    view_products()
    product_id = int(input("Enter Product ID to delete: "))
    cursor.execute("DELETE FROM Products WHERE product_id=?", (product_id,))
    conn.commit()
    print("✅ Product deleted")

# Orders
def place_order():
    view_products()
    product_id = int(input("Enter Product ID to order: "))
    quantity = int(input("Quantity: "))
    
    # Check stock
    cursor.execute("SELECT stock FROM Products WHERE product_id=?", (product_id,))
    stock = cursor.fetchone()[0]
    if stock < quantity:
        print("❌ Not enough stock!")
        return
    
    order_date = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("INSERT INTO Orders (product_id, quantity, order_date, status) VALUES (?, ?, ?, ?)", 
                   (product_id, quantity, order_date, "Pending"))
    # Update stock
    cursor.execute("UPDATE Products SET stock = stock - ? WHERE product_id=?", (quantity, product_id))
    conn.commit()
    print("✅ Order placed and stock updated")
    if stock - quantity < 5:
        print(f"⚠️ Stock for product {product_id} is low!")

def view_orders():
    cursor.execute('''SELECT o.order_id, p.name, o.quantity, o.order_date, o.status
                      FROM Orders o
                      JOIN Products p ON o.product_id = p.product_id''')
    for o in cursor.fetchall():
        print(o)

def update_order_status():
    view_orders()
    order_id = int(input("Enter Order ID to update status: "))
    status = input("Enter new status (Pending/Shipped/Delivered/Cancelled): ")
    cursor.execute("UPDATE Orders SET status=? WHERE order_id=?", (status, order_id))
    conn.commit()
    print("✅ Order status updated")

def cancel_order():
    view_orders()
    order_id = int(input("Enter Order ID to cancel: "))
    # Restore stock
    cursor.execute("SELECT product_id, quantity FROM Orders WHERE order_id=?", (order_id,))
    product_id, quantity = cursor.fetchone()
    cursor.execute("UPDATE Products SET stock = stock + ? WHERE product_id=?", (quantity, product_id))
    cursor.execute("UPDATE Orders SET status='Cancelled' WHERE order_id=?", (order_id,))
    conn.commit()
    print("✅ Order cancelled and stock restored")

# Shipments
def add_shipment():
    view_orders()
    order_id = int(input("Enter Order ID to ship: "))
    shipped_date = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("INSERT INTO Shipments (order_id, shipped_date) VALUES (?, ?)", (order_id, shipped_date))
    cursor.execute("UPDATE Orders SET status='Shipped' WHERE order_id=?", (order_id,))
    conn.commit()
    print("✅ Shipment recorded")

def deliver_shipment():
    cursor.execute('''SELECT s.shipment_id, o.order_id, p.name, s.shipped_date, s.delivered_date
                      FROM Shipments s
                      JOIN Orders o ON s.order_id = o.order_id
                      JOIN Products p ON o.product_id = p.product_id
                      WHERE s.delivered_date IS NULL''')
    rows = cursor.fetchall()
    for r in rows:
        print(r)
    shipment_id = int(input("Enter Shipment ID to mark as delivered: "))
    delivered_date = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("UPDATE Shipments SET delivered_date=? WHERE shipment_id=?", (delivered_date, shipment_id))
    cursor.execute('''UPDATE Orders SET status='Delivered' 
                      WHERE order_id=(SELECT order_id FROM Shipments WHERE shipment_id=?)''', (shipment_id,))
    conn.commit()
    print("✅ Shipment delivered")

# -----------------------------
# REPORTS
# -----------------------------
def pending_vs_delivered_orders():
    cursor.execute('''SELECT status, COUNT(*) FROM Orders GROUP BY status''')
    for r in cursor.fetchall():
        print(r)

def stock_alerts():
    cursor.execute("SELECT product_id, name, stock FROM Products WHERE stock < 5")
    for r in cursor.fetchall():
        print(f"⚠️ Low Stock Alert: {r}")

def popular_products():
    cursor.execute('''SELECT p.name, SUM(o.quantity) as total_sold
                      FROM Orders o
                      JOIN Products p ON o.product_id = p.product_id
                      WHERE o.status='Delivered'
                      GROUP BY p.name
                      ORDER BY total_sold DESC
                      LIMIT 5''')
    for r in cursor.fetchall():
        print(r)

# -----------------------------
# MENU
# -----------------------------
def menu():
    while True:
        print("\n--- Warehouse Order & Delivery Management ---")
        print("1. Manage Warehouses")
        print("2. Manage Products")
        print("3. Manage Orders")
        print("4. Manage Shipments")
        print("5. Reports")
        print("6. Exit")
        choice = input("Enter Choice: ")

        if choice == "1":
            print("a. Add Warehouse\nb. View Warehouses\nc. Update Warehouse\nd. Delete Warehouse")
            sub = input("Choice: ")
            if sub == "a": add_warehouse()
            elif sub == "b": view_warehouses()
            elif sub == "c": update_warehouse()
            elif sub == "d": delete_warehouse()
        elif choice == "2":
            print("a. Add Product\nb. View Products\nc. Update Product\nd. Delete Product")
            sub = input("Choice: ")
            if sub == "a": add_product()
            elif sub == "b": view_products()
            elif sub == "c": update_product()
            elif sub == "d": delete_product()
        elif choice == "3":
            print("a. Place Order\nb. View Orders\nc. Update Order Status\nd. Cancel Order")
            sub = input("Choice: ")
            if sub == "a": place_order()
            elif sub == "b": view_orders()
            elif sub == "c": update_order_status()
            elif sub == "d": cancel_order()
        elif choice == "4":
            print("a. Add Shipment\nb. Deliver Shipment")
            sub = input("Choice: ")
            if sub == "a": add_shipment()
            elif sub == "b": deliver_shipment()
        elif choice == "5":
            print("a. Pending vs Delivered Orders\nb. Stock Alerts\nc. Popular Products")
            sub = input("Choice: ")
            if sub == "a": pending_vs_delivered_orders()
            elif sub == "b": stock_alerts()
            elif sub == "c": popular_products()
        elif choice == "6":
            print("Exiting...")
            break
        else:
            print("❌ Invalid Choice")

# -----------------------------
# RUN SYSTEM
# -----------------------------
if __name__ == "__main__":
    menu()
