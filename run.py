"""Launch an application from the repository root."""
import argparse
import os
import subprocess
import sys
from pathlib import Path
from Ecomm.seed import LEVELS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("application", choices=("basic", "ecomm"))
    parser.add_argument("--level", choices=LEVELS)
    parser.add_argument("--port", type=int)
    parser.add_argument("--database")
    args = parser.parse_args()
    environment = os.environ.copy()
    if args.port:
        environment["PORT"] = str(args.port)
    command = [sys.executable, "-m", f"{args.application if args.application == 'basic' else 'Ecomm'}.app"]
    if args.application == "ecomm":
        command += ["--level", args.level or environment.get("ECOMM_LEVEL", "everyday")]
        if args.database:
            command += ["--database", args.database]
    elif args.database or args.level:
        parser.error("--database and --level apply only to ecomm")
    try:
        return subprocess.call(command, cwd=Path(__file__).resolve().parent, env=environment)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
