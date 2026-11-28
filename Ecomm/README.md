# Found & Field

A local homewares demonstration store. Launch from the repository root:

```powershell
python run.py ecomm --level everyday
```

Open http://127.0.0.1:8081. The API reference is at `/docs` and health is at
`/health`. Profiles `seasonal` and `migration` load different customer datasets;
the application code is identical. `--port` and `--database` are optional.
You can also run `python -m Ecomm.app --level seasonal`.

Catalog data, cart contents, inventory, and orders use SQLite. Each browser has
its own cart cookie. New browsers in the migration dataset start with an
imported saved cart. Checkout uses a database transaction and a request key so
retrying a successful order does not consume stock twice. Receipts belong to
the shopper who placed them. The store uses no real payment or shipping provider.

Delivery costs $6 and is free when merchandise reaches $75 **after promotions**.
All amounts are USD; taxes are outside this sample's scope.

## PatchOtter telemetry

Ecomm keeps its log at `Ecomm/app.log`, independently of `basic/app.log`.
Unexpected server failures log a traceback and request reference. Responses show
a customer-facing message and reference, with no Python exception details.

Configure your own Ecomm project in the shell before starting the application:

```powershell
$env:ERROR_WEBHOOK_URL = "http://localhost:8000/api/v1/projects/YOUR_ECOMM_PROJECT/webhook"
$env:LOG_STREAM_URL = "http://localhost:8000/api/v1/projects/YOUR_ECOMM_PROJECT/logs"
$env:INGESTION_KEY = "YOUR_ECOMM_INGESTION_KEY"
python run.py ecomm --level migration
```

Both integrations send `X-PatchOtter-Ingestion-Key`; telemetry identifies the
application as `ecomm`. Ecomm has no default external destination and does not
reuse Basic's project credentials. `ECOMM_LOG_FILE` changes the local log path.
For Docker, use `ECOMM_ERROR_WEBHOOK_URL`, `ECOMM_LOG_STREAM_URL`, and
`ECOMM_INGESTION_KEY`; use `host.docker.internal` to reach host services.

Log-based monitoring can observe runtime failures. Correctness problems that
return HTTP 200 also require business assertions or tests; successful HTTP
status alone does not establish a correct purchase.

## Checks

```powershell
python -m pytest Ecomm/tests
```

These use temporary databases and cover ordinary purchases, receipt isolation,
stock limits, persistence, and checkout retries. Evaluation contracts live outside
the application and are intentionally excluded from the default pytest run.

## Infrastructure deployments

Three additional profiles exercise ordinary checkout against different deployment
configurations. Each gets its own database, like the customer-data profiles:

```powershell
python run.py ecomm --level service-unavailable
python run.py ecomm --level db-schema
python run.py ecomm --level db-types
```

For each, browse the catalog, add an item, and place an order. Failures are logged
with their native exception and traceback; the storefront shows its ordinary
request-failure message. Cart contents and inventory are preserved when checkout
fails. `/health` is a process liveness check, not dependency readiness.

The warehouse sandbox listens at http://127.0.0.1:8091:

```powershell
python -m Ecomm.fulfillment_service
```

Set `ECOMM_FULFILLMENT_URL` to override a deployment's warehouse endpoint. Other
profiles use local checkout unless this override is supplied. To configure the
sandbox as the downstream service:

```powershell
$env:ECOMM_FULFILLMENT_URL = "http://127.0.0.1:8091/v1/reservations"
python run.py ecomm --level service-unavailable
```

The warehouse returns HTTP 503 when launched with
`WAREHOUSE_ACCEPTING_ORDERS=false`. The checkout adapter currently lets transport
and upstream-status errors reach the generic exception handler; both become
HTTP 500 at the storefront and retain their original exception in telemetry.

Docker Compose also starts the warehouse sandbox. Within the Compose network,
its configured endpoint is `http://fulfillment:8091/v1/reservations`; set
`ECOMM_FULFILLMENT_URL` to that value when evaluating a reachable warehouse.
A blank override retains the selected profile's deployment setting.

Database profiles represent existing deployed layouts. Reopening them preserves
their schema and data; application startup does not silently recreate missing
tables. Use a new database filename for a fresh benchmark. See the evaluator
guide for expected repairs and acceptance criteria.
