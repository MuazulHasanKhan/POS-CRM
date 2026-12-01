# encapsulates all database operations for Customer, Product, Order and Return
# keeps db logic separate from the API routes, so it is reusable and easy to test
# convention: functions return None when a row is not found; the route turns that into a 404

from sqlalchemy import func
from sqlalchemy.orm import Session
import models, schemas


# Customers

def get_customers(db: Session):
    return db.query(models.Customer).all()

def get_customer(db: Session, customer_id: int):
    return db.query(models.Customer).filter(models.Customer.id == customer_id).first()

def create_customer(db: Session, customer: schemas.CustomerCreate):
    db_customer = models.Customer(**customer.model_dump())  # copies name, email, phone
    db.add(db_customer)
    db.commit()
    db.refresh(db_customer)
    return db_customer

def update_customer(db: Session, customer_id: int, customer: schemas.CustomerCreate):
    db_customer = get_customer(db, customer_id)
    if db_customer:
        for field, value in customer.model_dump().items():
            setattr(db_customer, field, value)
        db.commit()
        db.refresh(db_customer)
    return db_customer

def delete_customer(db: Session, customer_id: int):
    db_customer = get_customer(db, customer_id)
    if db_customer:
        db.delete(db_customer)
        db.commit()
    return db_customer


# Products

def get_products(db: Session):
    return db.query(models.Product).all()

def get_product(db: Session, product_id: int):
    return db.query(models.Product).filter(models.Product.id == product_id).first()

def create_product(db: Session, product: schemas.ProductCreate):
    db_product = models.Product(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

def update_product(db: Session, product_id: int, product: schemas.ProductCreate):
    # changing the price does not affect old orders: each order item stores its own unit_price
    db_product = get_product(db, product_id)
    if db_product:
        db_product.name = product.name
        db_product.price = product.price
        db.commit()
        db.refresh(db_product)
    return db_product

def delete_product(db: Session, product_id: int):
    db_product = get_product(db, product_id)
    if db_product:
        db.delete(db_product)
        db.commit()
    return db_product


# Orders 

def get_orders(db: Session):
    return db.query(models.Order).all()

def get_order(db: Session, order_id: int):
    return db.query(models.Order).filter(models.Order.id == order_id).first()

def create_order(db: Session, order: schemas.OrderCreate):
    # returns None if the customer or any product does not exist
    if not get_customer(db, order.customer_id):
        return None

    db_order = models.Order(customer_id=order.customer_id)
    for item in order.items:
        product = get_product(db, item.product_id)
        if not product:
            return None
        # the server copies the current price, the client never sends it
        db_order.items.append(
            models.OrderItem(product_id=item.product_id, quantity=item.quantity, unit_price=product.price)
        )

    db.add(db_order)  # adding the order also adds its items (cascade)
    db.commit()
    db.refresh(db_order)
    return db_order

def delete_order(db: Session, order_id: int):
    db_order = get_order(db, order_id)
    if db_order:
        db.delete(db_order)  
        db.commit()
    return db_order


# Returns

def get_returns(db: Session):
    return db.query(models.Return).all()

def get_return(db: Session, return_id: int):
    return db.query(models.Return).filter(models.Return.id == return_id).first()

def create_return(db: Session, ret: schemas.ReturnCreate):
    order_item = db.query(models.OrderItem).filter(models.OrderItem.id == ret.order_item_id).first()
    if not order_item:
        return None

    # how many of this item have already been returned
    already_returned = (
        db.query(func.coalesce(func.sum(models.Return.quantity), 0))
        .filter(models.Return.order_item_id == order_item.id)
        .scalar()
    )
    if already_returned + ret.quantity > order_item.quantity:
        raise ValueError("Return quantity is more than what was ordered")

    db_return = models.Return(
        order_item_id=order_item.id,
        quantity=ret.quantity,
        refund_amount=order_item.unit_price * ret.quantity,  # refund at the price actually paid
    )
    db.add(db_return)
    db.commit()
    db.refresh(db_return)
    return db_return

def order_total(db: Session, order_id: int):
    order = get_order(db, order_id)
    if not order:
        return None
    total = sum(item.unit_price * item.quantity for item in order.items)
    return total