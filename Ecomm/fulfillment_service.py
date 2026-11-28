"""Local warehouse sandbox; no actual shipments are created."""
import argparse
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import uvicorn

app = FastAPI(title="Warehouse sandbox")


class Reservation(BaseModel):
    request_key: str = Field(min_length=8)
    lines: list[dict] = Field(min_length=1)
    destination: dict


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/v1/reservations")
def reserve(reservation: Reservation):
    if os.environ.get("WAREHOUSE_ACCEPTING_ORDERS", "true").lower() != "true":
        raise HTTPException(503, "Warehouse reservations are temporarily unavailable.")
    return {"status": "reserved", "reference": reservation.request_key}


def main():
    parser = argparse.ArgumentParser(description="Run the local warehouse sandbox")
    parser.add_argument("--port", type=int, default=8091)
    args = parser.parse_args()
    uvicorn.run(app, host="0.0.0.0", port=args.port)


if __name__ == "__main__":
    main()
