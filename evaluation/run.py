"""Exercise shopping journeys against a locally running storefront."""
import argparse
import json
import httpx


def show(response):
    print(f"{response.request.method} {response.request.url.path}: {response.status_code}")
    print(json.dumps(response.json(), indent=2))
    return response


def main():
    parser = argparse.ArgumentParser(description="Run a repeatable shopping journey. Uses a new shopper session.")
    parser.add_argument("scenario", choices=("options", "promotion", "saved-bag", "purchase"))
    parser.add_argument("--base-url", default="http://127.0.0.1:8081")
    args = parser.parse_args()
    with httpx.Client(base_url=args.base_url, timeout=15) as client:
        def add(product, sku):
            return show(client.post("/api/cart/items", json={"product_id": product, "sku": sku, "quantity": 1}))
        if args.scenario == "saved-bag":
            show(client.get("/api/cart"))
            add("towel", "TW-L")
            return
        # Start other journeys with an empty bag, including on a migrated dataset.
        show(client.delete("/api/cart"))
        if args.scenario == "options":
            add("towel", "TW-S")
            add("towel", "TW-L")
        elif args.scenario == "promotion":
            add("weekender", "WK-NAT")
            show(client.post("/api/cart/promotion", json={"code": "RESTOCK10"}))
        else:
            add("cup", "CP-RS")
            show(client.post("/api/orders", json={"name": "Alex Morgan", "street": "12 Grove Street", "city": "Portland", "postal_code": "97201", "request_key": "sample-checkout"}))


if __name__ == "__main__":
    main()
