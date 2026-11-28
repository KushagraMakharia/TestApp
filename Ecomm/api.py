import re
import os
import traceback
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from . import settings
from .cart import add_item, update_item
from .observability import logger, report
from .orders import place_order
from .pricing import quote
from .repository import Repository
from .seed import initialize


class CartItem(BaseModel):
    product_id: str = Field(min_length=1, max_length=80)
    sku: str = Field(min_length=1, max_length=80)
    quantity: int = Field(ge=1, le=99, strict=True)


class Quantity(BaseModel):
    quantity: int = Field(ge=0, le=99, strict=True)


class Promotion(BaseModel):
    code: str = Field(max_length=40)


class Checkout(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    street: str = Field(min_length=1, max_length=200)
    city: str = Field(min_length=1, max_length=100)
    postal_code: str = Field(pattern=r"^\d{5}$")
    request_key: str = Field(min_length=8, max_length=100)


def create_app(database=None, level=None, fulfillment_url=None):
    database = Path(database or settings.DATABASE)
    level = level or settings.LEVEL
    if level not in settings.LEVELS:
        raise ValueError("Unknown dataset")
    repository = Repository(database, fulfillment_url=fulfillment_url if fulfillment_url is not None else (os.environ.get("ECOMM_FULFILLMENT_URL") or None))

    @asynccontextmanager
    async def lifespan(app):
        initialize(database, level)
        yield

    app = FastAPI(title="Found & Field", lifespan=lifespan)
    app.state.repository = repository
    static = Path(__file__).parent / "static"
    app.mount("/static", StaticFiles(directory=static), name="static")

    @app.middleware("http")
    async def session(request: Request, call_next):
        cookie = request.cookies.get("ff_cart", "")
        request.state.cart_id = cookie if re.fullmatch(r"[a-f0-9]{32}", cookie) else uuid4().hex
        request.state.request_id = uuid4().hex
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.set_cookie("ff_cart", request.state.cart_id, httponly=True, samesite="lax", max_age=604800)
        logger.info("%s %s %s request_id=%s", request.method, request.url.path, response.status_code, request.state.request_id)
        return response

    @app.exception_handler(Exception)
    async def handle_error(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", uuid4().hex)
        trace = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        logger.error("Unhandled %s at %s request_id=%s\n%s", type(exc).__name__, request.url.path, request_id, trace)
        return JSONResponse(status_code=500, content={"detail": "We could not complete that request. Please try again.", "reference": request_id}, headers={"X-Request-ID": request_id}, background=BackgroundTask(report, type(exc).__name__, str(exc), trace, request_id, request.url.path))

    @app.get("/")
    def storefront():
        return FileResponse(static / "index.html")

    @app.get("/health")
    def health():
        return {"status": "healthy", "application": "ecomm"}

    @app.get("/api/products")
    def products():
        return {"products": repository.products(), "offer": next(iter(repository.promotions()), None)}

    @app.get("/api/cart")
    def cart(request: Request):
        return quote(repository, repository.cart(request.state.cart_id))

    @app.post("/api/cart/items")
    def add(request: Request, item: CartItem):
        add_item(repository, request.state.cart_id, item.product_id, item.sku, item.quantity)
        return quote(repository, repository.cart(request.state.cart_id))

    @app.patch("/api/cart/items/{sku}")
    def update(request: Request, sku: str, item: Quantity):
        update_item(repository, request.state.cart_id, sku, item.quantity)
        return quote(repository, repository.cart(request.state.cart_id))

    @app.delete("/api/cart")
    def clear(request: Request):
        repository.save_cart(request.state.cart_id, {"lines": [], "coupon": ""})
        return quote(repository, repository.cart(request.state.cart_id))

    @app.post("/api/cart/promotion")
    def promotion(request: Request, promotion: Promotion):
        code = promotion.code.strip().upper()
        if code and code not in repository.promotions():
            raise HTTPException(400, "That promotion code is not available.")
        with repository.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            cart = repository.cart(request.state.cart_id, db)
            cart["coupon"] = code
            repository.save_cart(request.state.cart_id, cart, db)
        return quote(repository, cart)

    @app.post("/api/orders", status_code=201)
    def checkout(request: Request, checkout: Checkout):
        address = checkout.model_dump(exclude={"request_key"})
        order = place_order(repository, request.state.cart_id, checkout.request_key, address)
        logger.info("Order confirmed order_id=%s request_id=%s", order["id"], request.state.request_id)
        return order

    @app.get("/api/orders/{order_id}")
    def receipt(request: Request, order_id: str):
        order = repository.order(request.state.cart_id, order_id)
        if order is None:
            raise HTTPException(404, "We could not find that order.")
        return order

    return app


app = create_app()
