"""Database layouts used by deployed customer installations."""


def create_schema(db, deployment):
    table = "order_history" if deployment == "db-schema" else "orders"
    order_key = "INTEGER PRIMARY KEY" if deployment == "db-types" else "TEXT PRIMARY KEY"
    db.executescript(f"""
        CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE products (id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE inventory (sku TEXT PRIMARY KEY, available INTEGER NOT NULL);
        CREATE TABLE carts (id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE {table} (id {order_key}, cart_id TEXT NOT NULL, request_key TEXT NOT NULL, fingerprint TEXT NOT NULL, payload TEXT NOT NULL, UNIQUE(cart_id, request_key));
    """)
