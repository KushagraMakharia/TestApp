import json
import sqlite3
from contextlib import closing
from .schema import create_schema

LEVELS = ("everyday", "seasonal", "migration", "service-unavailable", "db-schema", "db-types")

PRODUCTS = [
    {"id": "weekender", "name": "Canvas weekender", "category": "Travel", "description": "Heavy cotton canvas. Room for a slower weekend.", "price": "80.00", "color": "#c7a77d", "shape": "bag", "variants": [{"sku": "WK-NAT", "label": "Natural", "stock": 24}]},
    {"id": "carafe", "name": "Glass carafe", "category": "Table", "description": "A generous pour, from breakfast to the last guest.", "price": "28.00", "color": "#97bbc9", "shape": "bottle", "variants": [{"sku": "CR-CLR", "label": "Clear", "stock": 18}]},
    {"id": "towel", "name": "Waffle hand towel", "category": "Bath", "description": "Soft, quick-drying cotton with a little texture.", "price": "18.00", "color": "#b6bd92", "shape": "cloth", "variants": [{"sku": "TW-S", "label": "Hand / 40 cm", "stock": 30}, {"sku": "TW-L", "label": "Bath / 80 cm", "stock": 12}]},
    {"id": "cup", "name": "Everyday stoneware", "category": "Table", "description": "A weighty ceramic cup for your morning ritual.", "price": "16.00", "color": "#bd8679", "shape": "cup", "variants": [{"sku": "CP-RS", "label": "Rose", "stock": 36}]},
]


def initialize(path, level):
    path.parent.mkdir(parents=True, exist_ok=True)
    if level not in LEVELS:
        raise ValueError("Unknown customer dataset")
    with closing(sqlite3.connect(path)) as db, db:
        has_metadata = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='metadata'").fetchone()
        if has_metadata:
            existing = db.execute("SELECT value FROM metadata WHERE key='level'").fetchone()
            if not existing or existing[0] != level:
                raise ValueError("This database belongs to a different customer dataset")
            return
        create_schema(db, level)
        for product in PRODUCTS:
            db.execute("INSERT INTO products VALUES (?, ?)", (product["id"], json.dumps(product)))
            for variant in product["variants"]:
                db.execute("INSERT INTO inventory VALUES (?, ?)", (variant["sku"], variant["stock"]))
        cart = {"lines": [], "coupon": ""}
        if level == "migration":
            cart["lines"] = [{"product_id": "towel", "sku": "TW-S", "quantity": "2"}]
        db.execute("INSERT INTO metadata VALUES ('level', ?)", (level,))
        db.execute("INSERT INTO metadata VALUES ('initial_cart', ?)", (json.dumps(cart),))
        promotions = {"RESTOCK10": 10} if level in ("seasonal", "migration") else {}
        db.execute("INSERT INTO metadata VALUES ('promotions', ?)", (json.dumps(promotions),))
        fulfillment_url = "http://127.0.0.1:8092/v1/reservations" if level == "service-unavailable" else ""
        db.execute("INSERT INTO metadata VALUES ('fulfillment_url', ?)", (fulfillment_url,))
