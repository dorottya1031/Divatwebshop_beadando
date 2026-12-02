from dataclasses import astuple
from datetime import datetime, time


SCHEMA = {
    "WEBSHOP_CUSTOMERS": """
        CREATE TABLE webshop_customers (
            customer_id NUMBER(10) PRIMARY KEY,
            name VARCHAR2(200 CHAR) NOT NULL,
            email VARCHAR2(254 CHAR) NOT NULL,
            address VARCHAR2(500 CHAR) NOT NULL
        )
    """,
    "WEBSHOP_PRODUCTS": """
        CREATE TABLE webshop_products (
            product_id NUMBER(10) PRIMARY KEY,
            name VARCHAR2(200 CHAR) NOT NULL,
            brand VARCHAR2(100 CHAR) NOT NULL,
            price NUMBER(12) NOT NULL CHECK (price > 0),
            category VARCHAR2(100 CHAR) NOT NULL
        )
    """,
    "WEBSHOP_ORDERS": """
        CREATE TABLE webshop_orders (
            order_id NUMBER(10) PRIMARY KEY,
            customer_id NUMBER(10) NOT NULL REFERENCES webshop_customers (customer_id),
            product_id NUMBER(10) NOT NULL REFERENCES webshop_products (product_id),
            quantity NUMBER(10) NOT NULL CHECK (quantity > 0),
            order_date DATE NOT NULL
        )
    """,
}


EXPECTED_KEYS = {
    ("WEBSHOP_CUSTOMERS", "P", "CUSTOMER_ID", None, None),
    ("WEBSHOP_PRODUCTS", "P", "PRODUCT_ID", None, None),
    ("WEBSHOP_ORDERS", "P", "ORDER_ID", None, None),
    ("WEBSHOP_ORDERS", "R", "CUSTOMER_ID", "WEBSHOP_CUSTOMERS", "CUSTOMER_ID"),
    ("WEBSHOP_ORDERS", "R", "PRODUCT_ID", "WEBSHOP_PRODUCTS", "PRODUCT_ID"),
}


SAMPLE_COLUMNS = (
    ("customers", "WEBSHOP_CUSTOMERS", ("customer_id", "name", "email", "address")),
    ("products", "WEBSHOP_PRODUCTS", ("product_id", "name", "brand", "price", "category")),
    ("orders", "WEBSHOP_ORDERS", ("order_id", "customer_id", "product_id", "quantity", "order_date")),
)


def _connect(*, user: str, password: str, dsn: str):
    import oracledb

    connection = oracledb.connect(user=user, password=password, dsn=dsn)
    print("  [OK] Sikeresen kapcsolódott az Oracle-szerverhez.", flush=True)
    return connection


def create_schema(*, user: str, password: str, dsn: str) -> None:
    with _connect(user=user, password=password, dsn=dsn) as connection:
        with connection.cursor() as cursor:
            for table_name, statement in SCHEMA.items():
                cursor.execute(
                    "SELECT table_name FROM user_tables WHERE table_name = :name",
                    name=table_name,
                )
                if cursor.fetchone() is None:
                    cursor.execute(statement)

            cursor.execute("""
                SELECT k.table_name, k.constraint_type, c.column_name,
                       parent.table_name, parent_col.column_name
                FROM user_constraints k
                JOIN user_cons_columns c ON c.constraint_name = k.constraint_name
                LEFT JOIN user_constraints parent
                    ON k.r_owner = USER AND parent.constraint_name = k.r_constraint_name
                LEFT JOIN user_cons_columns parent_col
                    ON parent_col.constraint_name = parent.constraint_name
                    AND parent_col.position = c.position
                WHERE k.table_name IN ('WEBSHOP_CUSTOMERS', 'WEBSHOP_PRODUCTS', 'WEBSHOP_ORDERS')
                    AND k.constraint_type IN ('P', 'R')
                    AND k.status = 'ENABLED'
                    AND k.validated = 'VALIDATED'
                    AND (SELECT COUNT(*) FROM user_cons_columns key_col
                         WHERE key_col.constraint_name = k.constraint_name) = 1
            """)
            if not EXPECTED_KEYS.issubset(cursor.fetchall()):
                raise RuntimeError("A webshop Oracle-sémájából hiányzik legalább egy szükséges kulcs.")


def load_samples(dataset, *, user: str, password: str, dsn: str) -> dict[str, int]:
    customer_ids = {customer.customer_id for customer in dataset["customers"]}
    product_ids = {product.product_id for product in dataset["products"]}
    for order in dataset["orders"]:
        if order.customer_id not in customer_ids or order.product_id not in product_ids:
            raise ValueError(f"A(z) {order.order_id} rendeléshez hiányzik a vásárló vagy a termék a CSV-kből.")

    counts = {}
    with _connect(user=user, password=password, dsn=dsn) as connection:
        with connection.cursor() as cursor:
            for name, table, columns in SAMPLE_COLUMNS:
                values = [astuple(record) for record in dataset[name]]
                if name == "orders":
                    values = [(*row[:-1], datetime.combine(row[-1], time.min)) for row in values]
                if len({row[0] for row in values}) != len(values):
                    raise ValueError(f"A(z) {name}.csv fájl ismétlődő azonosítót tartalmaz.")

                column_list = ", ".join(columns)
                cursor.execute(f"SELECT {column_list} FROM {table}")
                existing = {row[0]: row for row in cursor}
                missing = []
                for row in values:
                    if row[0] not in existing:
                        missing.append(row)
                    elif row != existing[row[0]]:
                        raise ValueError(f"A(z) {table} táblában a(z) {row[0]} azonosítóhoz eltérő adat tartozik.")

                if missing:
                    placeholders = ", ".join(f":{index}" for index in range(1, len(columns) + 1))
                    cursor.executemany(f"INSERT INTO {table} ({column_list}) VALUES ({placeholders})", missing)
                counts[table] = len(missing)
        connection.commit()
    return counts
