from fastapi import HTTPException
from .catalog import resolve_variant


def add_item(repository, cart_id, product_id, sku, quantity):
    product, variant = resolve_variant(repository, product_id, sku)
    with repository.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        cart = repository.cart(cart_id, db)
        existing = next((line for line in cart["lines"] if line["product_id"] == product["id"]), None)
        new_quantity = quantity + (existing["quantity"] if existing else 0)
        if new_quantity > variant["stock"]:
            raise HTTPException(409, "There is not enough stock for that quantity.")
        if existing:
            existing["quantity"] = new_quantity
        else:
            cart["lines"].append({"product_id": product_id, "sku": sku, "quantity": quantity})
        repository.save_cart(cart_id, cart, db)


def update_item(repository, cart_id, sku, quantity):
    with repository.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        cart = repository.cart(cart_id, db)
        for line in cart["lines"]:
            if line["sku"] == sku:
                _, variant = resolve_variant(repository, line["product_id"], sku)
                if quantity > variant["stock"]:
                    raise HTTPException(409, "There is not enough stock for that quantity.")
                line["quantity"] = quantity
                cart["lines"] = [entry for entry in cart["lines"] if entry["quantity"] != 0]
                repository.save_cart(cart_id, cart, db)
                return
    raise HTTPException(404, "This item is no longer in your bag.")
