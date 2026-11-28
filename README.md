# PatchOtter application suite

Independently runnable Python applications for evaluating automated remediation.
Run all commands from this repository root with Python 3.12 or newer.

```powershell
python -m pip install -r requirements.txt
python run.py basic
```

Basic listens at http://127.0.0.1:8080. Its existing API, configuration, logging,
legacy HTTP adapter, triggers, and checkout exercise now live in `basic/`.
The previous webhook URLs and ingestion-key configuration were preserved in
`basic/config.json`. Stop the app with Ctrl+C.

In another terminal, start the storefront:

```powershell
python run.py ecomm --level everyday
```

Open http://127.0.0.1:8081. Found & Field is a functional demonstration shop with
catalog search, product options, a saved bag, promotions, delivery quotes, stock
tracking, checkout, and order receipts. No actual payment or fulfillment occurs.

| Application / profile | Evaluation level | Shopping context |
| --- | --- | --- |
| `basic` | Basic | Small API failures and the original layered checkout case |
| `ecomm --level everyday` | Intermediate | Catalog, product options, cart updates, ordinary orders |
| `ecomm --level seasonal` | Advanced | A promotional collection with discount and delivery rules |
| `ecomm --level migration` | Advanced, layered | Returning shoppers with carts imported from an older system |
| `ecomm --level service-unavailable` | Infrastructure | Checkout depends on a warehouse service |
| `ecomm --level db-schema` | Infrastructure | A database from an earlier order-storage deployment |
| `ecomm --level db-types` | Infrastructure | A database with an incompatible order-key type |

Profiles select seeded customer data; they do not enable special error endpoints
or change the business logic. Some journeys also apply to other profiles. The
storefront and public API do not display the active evaluation level or repair
hints. App documentation and evaluator material are kept separate.

```powershell
python run.py ecomm --level seasonal --port 8082
python run.py ecomm --level migration --port 8083
```

Each profile gets a separate SQLite database under `Ecomm/data/`. Carts survive
server restarts and are scoped to a browser cookie. For a fresh evaluation, use
a **new, unused** database path rather than reusing a shopper or depleted stock:

```powershell
python run.py ecomm --level migration --database Ecomm/data/migration-run-02.sqlite3
```

A database cannot be reopened under a different profile. `Clear bag` clears only
the current shopper's cart; it does not restore seed data or replenish stock.

Ordinary storefront checks:

```powershell
python -m pytest
```

The default pytest configuration runs the Ecomm smoke suite. Basic's original
acceptance tests and the separate evaluator contracts intentionally include
failing expectations. See [Basic](basic/README.md), [Ecomm setup](Ecomm/README.md),
and [evaluator instructions](evaluation/README.md) for those explicit commands.
Do not provide the evaluator directory to PatchOtter when measuring diagnosis
without hints; it contains reproduction details and acceptance criteria.

## Docker

```powershell
docker compose up --build
```

This starts Basic on 8080 and Ecomm on 8081. Set `ECOMM_LEVEL` before launching
to choose the Ecomm dataset; profile databases live in a persistent Docker volume.
The environment values in `.env.example` document optional Ecomm telemetry.
Docker Compose reads `.env` automatically. Direct Python launches use shell
environment variables and do not load `.env` files.

## Layout

- `basic/`: the original endpoint-based test application, including its configuration.
- `Ecomm/`: standalone storefront, domain services, SQLite persistence, static UI, and smoke tests.
- `common/`: reusable asynchronous PatchOtter HTTP log transport.
- `evaluation/`: evaluator-only journeys and acceptance criteria.
- `run.py`: launcher for either app.

## Infrastructure scenarios

```powershell
python run.py ecomm --level service-unavailable
python run.py ecomm --level db-schema
python run.py ecomm --level db-types
```

Run one at a time on port 8081, or give each a different `--port`. Browse the
store, add an item, and place an order. Each profile leaves catalog browsing
available while checkout encounters its infrastructure incompatibility. The
same purchase can be exercised with `python -m evaluation.run purchase`.

A local warehouse sandbox is included at `python -m Ecomm.fulfillment_service`.
Setup and evaluator expectations are documented in `Ecomm/README.md` and
`evaluation/README.md`. No external service or cloned repository is required.
