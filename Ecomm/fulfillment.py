"""HTTP adapter for warehouse reservations."""
import httpx


def reserve(endpoint, cart, address, request_key):
    if not endpoint:
        return
    with httpx.Client(timeout=httpx.Timeout(3.0, connect=1.0), trust_env=False) as client:
        response = client.post(endpoint, json={"request_key": request_key, "lines": cart["lines"], "destination": {"city": address["city"], "postal_code": address["postal_code"]}})
        response.raise_for_status()
