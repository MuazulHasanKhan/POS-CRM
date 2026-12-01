from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal
from typing import Annotated


# Reusable money type: exact Decimal, max 10 digits, 2 after the point
Money = Annotated[Decimal, Field(max_digits=10, decimal_places=2, ge=0)]

# Annotated alows us to add metadata to types, such as validation constraints for Pydantic fields


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr                      # needs: pip install "pydantic[email]"
    phone: Optional[str] = None

class CustomerRead(CustomerCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int 


class ProductCreate(BaseModel):
    name: str = Field(min_length=1)
    price: Money

class ProductRead(ProductCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    # no unit_price: the server looks it up from Product

class OrderCreate(BaseModel):
    customer_id: int
    items: list[OrderItemCreate] = Field(min_length=1)

class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    quantity: int
    unit_price: Money

class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_id: int
    created_at: datetime
    items: list[OrderItemRead]   
    
class OrderTotal(BaseModel):
    order_id: int
    total: Money        # filled from the Order.items relationship


class ReturnCreate(BaseModel):
    order_item_id: int
    quantity: int = Field(gt=0)

class ReturnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_item_id: int
    quantity: int
    refund_amount: Money
    created_at: datetime