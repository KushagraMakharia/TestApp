import json
import sqlite3
from contextlib import contextmanager


class Repository:
    def __init__(self, path, fulfillment_url=None):
        self.path = path
        self.fulfillment_url = fulfillment_url

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def products(self):
        with self.connection() as db:
            products = [json.loads(row[0]) for row in db.execute("SELECT payload FROM products ORDER BY id")]
            stock = dict(db.execute("SELECT sku, available FROM inventory"))
        for product in products:
            for variant in product["variants"]:
                variant["stock"] = stock[variant["sku"]]
        return products

    def cart(self, cart_id, db=None):
        if db is None:
            with self.connection() as connection:
                return self.cart(cart_id, connection)
        row = db.execute("SELECT payload FROM carts WHERE id=?", (cart_id,)).fetchone()
        if row is None:
            row = db.execute("SELECT value FROM metadata WHERE key='initial_cart'").fetchone()
        return json.loads(row[0])

    def save_cart(self, cart_id, cart, db=None):
        if db is None:
            with self.connection() as connection:
                return self.save_cart(cart_id, cart, connection)
        db.execute("INSERT INTO carts VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload", (cart_id, json.dumps(cart)))

    def promotions(self):
        with self.connection() as db:
            return json.loads(db.execute("SELECT value FROM metadata WHERE key='promotions'").fetchone()[0])

    def order(self, cart_id, order_id):
        with self.connection() as db:
            row = db.execute("SELECT payload FROM orders WHERE id=? AND cart_id=?", (order_id, cart_id)).fetchone()
            return json.loads(row[0]) if row else None

    def fulfillment_endpoint(self, db):
        if self.fulfillment_url is not None:
            return self.fulfillment_url
        row = db.execute("SELECT value FROM metadata WHERE key='fulfillment_url'").fetchone()
        return row[0] if row else ""
