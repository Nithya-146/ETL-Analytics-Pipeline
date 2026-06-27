import os
import csv
import random
from datetime import datetime, timedelta

def generate_synthetic_data(num_customers=200, num_orders=5000):
    # Ensure directory structure
    os.makedirs('data/raw', exist_ok=True)
    os.makedirs('data/processed', exist_ok=True)
    os.makedirs('report', exist_ok=True)

    # 1. Generate Products
    products = [
        # Electronics
        {"product_id": "PROD-0001", "product_name": "Smartphone X1", "category": "Electronics", "price": 799.00, "cost": 450.00},
        {"product_id": "PROD-0002", "product_name": "Pro Laptop 15", "category": "Electronics", "price": 1299.00, "cost": 800.00},
        {"product_id": "PROD-0003", "product_name": "Noise-Cancelling Headphones", "category": "Electronics", "price": 199.00, "cost": 90.00},
        {"product_id": "PROD-0004", "product_name": "Smart Fitness Watch", "category": "Electronics", "price": 249.00, "cost": 120.00},
        # Apparel
        {"product_id": "PROD-0005", "product_name": "Classic Fleece Hoodie", "category": "Apparel", "price": 59.00, "cost": 20.00},
        {"product_id": "PROD-0006", "product_name": "All-Terrain Running Shoes", "category": "Apparel", "price": 120.00, "cost": 50.00},
        {"product_id": "PROD-0007", "product_name": "Slim Fit Denim Jeans", "category": "Apparel", "price": 79.00, "cost": 30.00},
        {"product_id": "PROD-0008", "product_name": "Organic Cotton T-Shirt", "category": "Apparel", "price": 25.00, "cost": 8.00},
        # Home & Kitchen
        {"product_id": "PROD-0009", "product_name": "Drip Coffee Maker", "category": "Home & Kitchen", "price": 89.00, "cost": 40.00},
        {"product_id": "PROD-0010", "product_name": "Digital Air Fryer 5qt", "category": "Home & Kitchen", "price": 129.00, "cost": 60.00},
        {"product_id": "PROD-0011", "product_name": "Robot Vacuum Cleaner", "category": "Home & Kitchen", "price": 299.00, "cost": 150.00},
        {"product_id": "PROD-0012", "product_name": "High-Speed Countertop Blender", "category": "Home & Kitchen", "price": 49.00, "cost": 20.00},
        # Sports & Outdoors
        {"product_id": "PROD-0013", "product_name": "Non-Slip Yoga Mat", "category": "Sports & Outdoors", "price": 29.00, "cost": 10.00},
        {"product_id": "PROD-0014", "product_name": "Adjustable Dumbbells Set", "category": "Sports & Outdoors", "price": 189.00, "cost": 95.00},
        {"product_id": "PROD-0015", "product_name": "4-Person Camping Tent", "category": "Sports & Outdoors", "price": 149.00, "cost": 70.00},
        {"product_id": "PROD-0016", "product_name": "Insulated Water Bottle 32oz", "category": "Sports & Outdoors", "price": 24.00, "cost": 6.00},
        # Office Supplies
        {"product_id": "PROD-0017", "product_name": "Ergonomic Mesh Office Chair", "category": "Office Supplies", "price": 249.00, "cost": 110.00},
        {"product_id": "PROD-0018", "product_name": "LED Desk Lamp with USB", "category": "Office Supplies", "price": 39.00, "cost": 15.00},
        {"product_id": "PROD-0019", "product_name": "A5 Dotted Journal Notebook", "category": "Office Supplies", "price": 12.00, "cost": 3.00},
        {"product_id": "PROD-0020", "product_name": "Magnetic Dry-Erase Whiteboard", "category": "Office Supplies", "price": 59.00, "cost": 22.00}
    ]

    with open('data/raw/products.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["product_id", "product_name", "category", "price", "cost"])
        writer.writeheader()
        writer.writerows(products)

    # 2. Generate Customers
    first_names = ["John", "Jane", "Michael", "Sarah", "David", "Emily", "James", "Jessica", "Robert", "Amanda", 
                   "William", "Ashley", "Joseph", "Olivia", "Charles", "Sophia", "Daniel", "Isabella", "Matthew", "Mia"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia", "Rodriguez", "Wilson",
                  "Martinez", "Anderson", "Taylor", "Thomas", "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White"]
    countries = ["United States", "United Kingdom", "Germany", "Canada", "Australia", "France", "Japan"]
    country_weights = [0.45, 0.15, 0.15, 0.10, 0.05, 0.05, 0.05]
    segments = ["SMB", "Mid-Market", "Enterprise"]
    segment_weights = [0.60, 0.25, 0.15]

    customers = []
    start_date = datetime(2024, 1, 1)
    
    for i in range(1, num_customers + 1):
        cust_id = f"CUST-{i:04d}"
        fn = random.choice(first_names)
        ln = random.choice(last_names)
        name = f"{fn} {ln}"
        email = f"{fn.lower()}.{ln.lower()}{random.randint(10, 99)}@example.com"
        segment = random.choices(segments, weights=segment_weights, k=1)[0]
        country = random.choices(countries, weights=country_weights, k=1)[0]
        
        # Signups spread across 2024 and 2025
        signup_days = random.randint(0, 729)
        signup_date = start_date + timedelta(days=signup_days)
        
        customers.append({
            "customer_id": cust_id,
            "name": name,
            "email": email,
            "segment": segment,
            "country": country,
            "signup_date": signup_date.strftime("%Y-%m-%d")
        })

    with open('data/raw/customers.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["customer_id", "name", "email", "segment", "country", "signup_date"])
        writer.writeheader()
        writer.writerows(customers)

    # 3. Generate Orders
    # Start orders from 2025-01-01 to 2026-06-25
    order_start = datetime(2025, 1, 1)
    order_end = datetime(2026, 6, 25)
    delta_days = (order_end - order_start).days

    orders = []
    discount_choices = [0.0, 0.0, 0.0, 0.0, 0.0, 0.05, 0.10, 0.15, 0.20, 0.30]

    for i in range(1, num_orders + 1):
        order_id = f"ORD-{i:06d}"
        # Pick a random customer
        customer = random.choice(customers)
        cust_signup = datetime.strptime(customer["signup_date"], "%Y-%m-%d")
        
        # Order date must be on or after signup date
        latest_start = max(order_start, cust_signup)
        if latest_start >= order_end:
            order_days = 0
        else:
            order_days = random.randint(0, (order_end - latest_start).days)
        
        order_dt = latest_start + timedelta(
            days=order_days,
            hours=random.randint(8, 20),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59)
        )
        
        # Decide how many items they buy in this transaction (1 to 4 distinct products)
        num_items = random.choices([1, 2, 3, 4], weights=[0.60, 0.25, 0.10, 0.05], k=1)[0]
        chosen_products = random.sample(products, num_items)
        
        for prod in chosen_products:
            # Quantity depends on customer segment
            if customer["segment"] == "Enterprise":
                quantity = random.randint(5, 25)
            elif customer["segment"] == "Mid-Market":
                quantity = random.randint(2, 10)
            else:
                quantity = random.randint(1, 4)
                
            discount = random.choice(discount_choices)
            
            orders.append({
                "order_id": order_id,
                "customer_id": customer["customer_id"],
                "product_id": prod["product_id"],
                "order_date": order_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "quantity": quantity,
                "discount": discount
            })

    # Sort orders by date
    orders.sort(key=lambda x: x["order_date"])

    with open('data/raw/orders.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["order_id", "customer_id", "product_id", "order_date", "quantity", "discount"])
        writer.writeheader()
        writer.writerows(orders)

    print(f"Successfully generated dataset:")
    print(f"  - Products: {len(products)} records written to data/raw/products.csv")
    print(f"  - Customers: {len(customers)} records written to data/raw/customers.csv")
    print(f"  - Orders: {len(orders)} order line-items written to data/raw/orders.csv")

if __name__ == "__main__":
    generate_synthetic_data()
