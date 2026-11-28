import argparse
import os
import uvicorn
from .seed import LEVELS


def main():
    parser = argparse.ArgumentParser(description="Run the Found & Field storefront")
    parser.add_argument("--level", choices=LEVELS, default=os.environ.get("ECOMM_LEVEL", "everyday"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8081")))
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--database", help="Optional SQLite database path")
    args = parser.parse_args()
    os.environ["ECOMM_LEVEL"] = args.level
    if args.database:
        os.environ["ECOMM_DATABASE"] = args.database
    from .api import create_app
    uvicorn.run(create_app(level=args.level), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
