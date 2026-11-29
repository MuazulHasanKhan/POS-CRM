from database import SessionLocal

# Insert three columns from products.csv
import csv
from models import Product

session = SessionLocal()

with open('data/products_with_prices.csv', newline='') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        product = Product(
            id=row['product_id'],
            name=row['product_name'],
            price=row['price_usd']
        )
        session.add(product)

session.commit()
session.close()

# product_id,product_name,aisle_id,department_id,price_usd