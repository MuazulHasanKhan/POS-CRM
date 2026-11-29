# This is where the API is defined, exposing endpoints for the end user
# Denotes the entry point for the API server
# Defines the endpoints and their corresponding request handler
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from database import SessionLocal, engine, Base
import models, schemas, crud
from typing import List

Base.metadata.create_all(bind=engine)

app = FastAPI()

# allow the frontend (opened from a different address) to call this API
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # fine for local development; list real origins in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# create dependency with the database
def get_db():
    db = SessionLocal()
    try:
        yield db  # generator
    finally:
        db.close()


# ---------------- Customers ----------------

# 1. create a customer
@app.post("/customers", response_model=schemas.CustomerRead)
def create_customer(customer: schemas.CustomerCreate, db: Session = Depends(get_db)):
    return crud.create_customer(db=db, customer=customer)

# 2. get all customers
@app.get("/customers", response_model=List[schemas.CustomerRead])
def get_customers(db: Session = Depends(get_db)):
    return crud.get_customers(db=db)

# 3. get customer by id
@app.get("/customers/{customer_id}", response_model=schemas.CustomerRead)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    db_customer = crud.get_customer(db=db, customer_id=customer_id)
    if db_customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return db_customer

# 4. update customer by id
@app.put("/customers/{customer_id}", response_model=schemas.CustomerRead)
def update_customer(customer_id: int, customer: schemas.CustomerCreate, db: Session = Depends(get_db)):
    db_customer = crud.update_customer(db=db, customer_id=customer_id, customer=customer)
    if db_customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return db_customer

# 5. delete customer by id
@app.delete("/customers/{customer_id}", response_model=dict)
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
    try:
        db_customer = crud.delete_customer(db=db, customer_id=customer_id)
    except IntegrityError:
        # other rows still point at this one (foreign key)
        db.rollback()
        raise HTTPException(status_code=409, detail="Cannot delete: this customer has orders")
    if db_customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return {"message": "Customer deleted successfully"}


# ---------------- Products ----------------

# 6. create a product
@app.post("/products", response_model=schemas.ProductRead)
def create_product(product: schemas.ProductCreate, db: Session = Depends(get_db)):
    return crud.create_product(db=db, product=product)

# 7. get all products
@app.get("/products", response_model=List[schemas.ProductRead])
def get_products(db: Session = Depends(get_db)):
    return crud.get_products(db=db)

# 8. get product by id
@app.get("/products/{product_id}", response_model=schemas.ProductRead)
def get_product(product_id: int, db: Session = Depends(get_db)):
    db_product = crud.get_product(db=db, product_id=product_id)
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return db_product

# 9. update product by id
@app.put("/products/{product_id}", response_model=schemas.ProductRead)
def update_product(product_id: int, product: schemas.ProductCreate, db: Session = Depends(get_db)):
    db_product = crud.update_product(db=db, product_id=product_id, product=product)
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return db_product

# 10. delete product by id
@app.delete("/products/{product_id}", response_model=dict)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    try:
        db_product = crud.delete_product(db=db, product_id=product_id)
    except IntegrityError:
        # other rows still point at this one (foreign key)
        db.rollback()
        raise HTTPException(status_code=409, detail="Cannot delete: this product is used in orders")
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted successfully"}


# ---------------- Orders ----------------
# no update endpoint: crud has no update_order (orders are immutable once placed)

# 11. create an order
@app.post("/orders", response_model=schemas.OrderRead)
def create_order(order: schemas.OrderCreate, db: Session = Depends(get_db)):
    db_order = crud.create_order(db=db, order=order)
    if db_order is None:
        raise HTTPException(status_code=404, detail="Customer or product not found")
    return db_order

# 12. get all orders
@app.get("/orders", response_model=List[schemas.OrderRead])
def get_orders(db: Session = Depends(get_db)):
    return crud.get_orders(db=db)

# 13. get order by id
@app.get("/orders/{order_id}", response_model=schemas.OrderRead)
def get_order(order_id: int, db: Session = Depends(get_db)):
    db_order = crud.get_order(db=db, order_id=order_id)
    if db_order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return db_order

# 14. delete order by id
@app.delete("/orders/{order_id}", response_model=dict)
def delete_order(order_id: int, db: Session = Depends(get_db)):
    try:
        db_order = crud.delete_order(db=db, order_id=order_id)
    except IntegrityError:
        # other rows still point at this one (foreign key)
        db.rollback()
        raise HTTPException(status_code=409, detail="Cannot delete: this order has returns")
    if db_order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return {"message": "Order deleted successfully"}


# ---------------- Returns ----------------
# only create and read: crud has no update/delete for returns

# 15. create a return
@app.post("/returns", response_model=schemas.ReturnRead)
def create_return(ret: schemas.ReturnCreate, db: Session = Depends(get_db)):
    try:
        db_return = crud.create_return(db=db, ret=ret)
    except ValueError as e:
        # returning more than was ordered is a bad request, not a missing row
        raise HTTPException(status_code=400, detail=str(e))
    if db_return is None:
        raise HTTPException(status_code=404, detail="Order item not found")
    return db_return

# 16. get all returns
@app.get("/returns", response_model=List[schemas.ReturnRead])
def get_returns(db: Session = Depends(get_db)):
    return crud.get_returns(db=db)

# 17. get return by id
@app.get("/returns/{return_id}", response_model=schemas.ReturnRead)
def get_return(return_id: int, db: Session = Depends(get_db)):
    db_return = crud.get_return(db=db, return_id=return_id)
    if db_return is None:
        raise HTTPException(status_code=404, detail="Return not found")
    return db_return