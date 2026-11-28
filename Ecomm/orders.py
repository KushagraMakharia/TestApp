import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import HTTPException
from .pricing import quote
from .fulfillment import reserve


def place_order(repository, cart_id, request_key, address):
    fingerprint = hashlib.sha256(json.dumps(address, sort_keys=True).encode()).hexdigest()
    with repository.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("SELECT payload, fingerprint FROM orders WHERE cart_id=? AND request_key=?", (cart_id, request_key)).fetchone()
        if previous:
            if previous["fingerprint"] != fingerprint:
                raise HTTPException(409, "This checkout request was already used for another address.")
            return json.loads(previous["payload"])
        cart = repository.cart(cart_id, db)
        if not cart["lines"]:
            raise HTTPException(400, "Add something to your bag before placing an order.")
        receipt = quote(repository, cart)
        reserve(repository.fulfillment_endpoint(db), cart, address, f"{cart_id}:{request_key}")
        for line in cart["lines"]:
            result = db.execute("UPDATE inventory SET available=available-? WHERE sku=? AND available>=?", (line["quantity"], line["sku"], line["quantity"]))
            if result.rowcount != 1:
                raise HTTPException(409, "An item has just sold out. Please review your bag.")
        order = {"id": f"FF-{uuid4().hex[:12]}", "placed_at": datetime.now(timezone.utc).isoformat(), "status": "confirmed", "address": address, **receipt}
        db.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", (order["id"], cart_id, request_key, fingerprint, json.dumps(order)))
        repository.save_cart(cart_id, {"lines": [], "coupon": ""}, db)
        return order
