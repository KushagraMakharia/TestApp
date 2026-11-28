from fastapi import HTTPException


def resolve_variant(repository, product_id, sku):
    for product in repository.products():
        if product["id"] == product_id:
            for variant in product["variants"]:
                if variant["sku"] == sku:
                    return product, variant
    raise HTTPException(404, "This product option is no longer available.")
