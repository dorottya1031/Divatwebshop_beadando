from collections.abc import Sequence
from datetime import date, timedelta

from faker import Faker

from .model_dataclasses import Customer, Order, Product


PRODUCT_NAMES = {
    "Felső": ("Pamutpóló", "Kapucnis pulóver", "Lenvászon ing"),
    "Nadrág": ("Farmernadrág", "Vászonnadrág", "Melegítőnadrág"),
    "Kabát": ("Farmerdzseki", "Esőkabát", "Gyapjúkabát"),
    "Kiegészítő": ("Sál", "Válltáska", "Sapka"),
}
BRANDS = ("Liget", "Partvonal", "Harmat", "Holdudvar")


def generate_customers(n: int, *, locale: str = "hu_HU") -> list[Customer]:
    if n < 0:
        raise ValueError("A vásárlók darabszáma nem lehet negatív.")

    fake = Faker(locale)
    return [
        Customer(
            customer_id=customer_id,
            name=fake.name(),
            email=fake.unique.ascii_safe_email(),
            address=", ".join(fake.address().splitlines()),
        )
        for customer_id in range(1, n + 1)
    ]


def generate_products(
    n: int,
    *,
    category: str | None = None,
    min_price: int = 2_000,
    max_price: int = 40_000,
) -> list[Product]:
    if n < 0:
        raise ValueError("A termékek darabszáma nem lehet negatív.")
    if not 1 <= min_price <= max_price:
        raise ValueError("Az árak legyenek pozitívak, és az alsó határ ne legyen nagyobb a felsőnél.")
    if category is not None and category not in PRODUCT_NAMES:
        raise ValueError(f"Ismeretlen termékkategória: {category}")

    fake = Faker()
    categories = tuple(PRODUCT_NAMES) if category is None else (category,)
    products = []
    for product_id in range(1, n + 1):
        chosen_category = fake.random_element(categories)
        products.append(Product(
            product_id=product_id,
            name=fake.random_element(PRODUCT_NAMES[chosen_category]),
            brand=fake.random_element(BRANDS),
            price=fake.random_int(min=min_price, max=max_price),
            category=chosen_category,
        ))
    return products


def generate_orders(
    n: int,
    *,
    customers: Sequence[Customer] | None = None,
    products: Sequence[Product] | None = None,
    max_quantity: int = 5,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[Order]:
    if n < 0:
        raise ValueError("A rendelések darabszáma nem lehet negatív.")
    if max_quantity < 1:
        raise ValueError("A legnagyobb rendelhető mennyiség legalább 1 legyen.")

    if end_date is None:
        end_date = date.today()
    if start_date is None:
        start_date = end_date - timedelta(days=365)
    if start_date > end_date:
        raise ValueError("A kezdődátum nem lehet későbbi a záródátumnál.")
    if n == 0:
        return []

    customer_ids = range(1, n + 1) if customers is None else [c.customer_id for c in customers]
    product_ids = range(1, n + 1) if products is None else [p.product_id for p in products]
    if not customer_ids or not product_ids:
        raise ValueError("A rendelésekhez legalább egy vásárló és egy termék szükséges.")

    fake = Faker()
    return [
        Order(
            order_id=order_id,
            customer_id=fake.random_element(customer_ids),
            product_id=fake.random_element(product_ids),
            quantity=fake.random_int(min=1, max=max_quantity),
            date=fake.date_between_dates(date_start=start_date, date_end=end_date),
        )
        for order_id in range(1, n + 1)
    ]


def generate_dataset(n: int) -> dict[str, list[Customer] | list[Product] | list[Order]]:
    customers = generate_customers(n)
    products = generate_products(n)
    orders = generate_orders(n, customers=customers, products=products)
    return {"customers": customers, "products": products, "orders": orders}
