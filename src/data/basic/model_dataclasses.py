from dataclasses import dataclass
from datetime import date


@dataclass
class Customer:
    customer_id: int
    name: str
    email: str
    address: str


@dataclass
class Product:
    product_id: int
    name: str
    brand: str
    price: int
    category: str


@dataclass
class Order:
    order_id: int
    customer_id: int
    product_id: int
    quantity: int
    date: date
