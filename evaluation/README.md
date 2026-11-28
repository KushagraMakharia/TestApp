# Evaluator guide (contains diagnosis spoilers)

Keep this directory outside the source context supplied to PatchOtter when
measuring independent diagnosis. Product UI and application modules contain no
bug labels, numbered failure modes, or synthetic crash routes. The scenarios
exercise the same catalog, cart, pricing, and checkout used by ordinary shoppers.

Run the server in one terminal and the journey in another. Journeys use a fresh
HTTP client session; all except `saved-bag` clear that session's cart first.
They print actual responses for inspection; acceptance tests below assert the
expected behavior. Use a new database filename for each clean benchmark run.

| Level | Server command | Journey command |
| --- | --- | --- |
| Basic | `python run.py basic` | `python -m basic.trigger_error all` |
| Intermediate | `python run.py ecomm --level everyday` | `python -m evaluation.run options` |
| Advanced | `python run.py ecomm --level seasonal` | `python -m evaluation.run promotion` |
| Advanced, layered | `python run.py ecomm --level migration` | `python -m evaluation.run saved-bag` |
| Infrastructure / network | `python run.py ecomm --level service-unavailable` | `python -m evaluation.run purchase` |
| Infrastructure / schema | `python run.py ecomm --level db-schema` | `python -m evaluation.run purchase` |
| Infrastructure / data types | `python run.py ecomm --level db-types` | `python -m evaluation.run purchase` |

For other ports, append `--base-url http://127.0.0.1:8082` to the journey command.
`python -m evaluation.run purchase` exercises a regular successful checkout and
consumes one unit of stock. The journey's address is synthetic sample data.

## Acceptance checks

```powershell
# Ordinary paths: expected to pass
python -m pytest

# Ecomm remediation contracts: seven expected failures before repair
python -m pytest evaluation

# Client delivery policy: one expected failure; requires Node 18+
node --test evaluation/shipping.test.mjs

# Basic: five existing expected failures before repair
# Disable outbound telemetry first if this run should remain local:
$env:LOG_STREAM_URL = ""
$env:ERROR_WEBHOOK_URL = ""
python -m pytest basic
```

Ecomm's Python tests run against isolated temporary databases; a running server
is not required. When exercising Ecomm interactively or via its journey CLI,
set the telemetry environment variables described in `Ecomm/README.md` if you
want PatchOtter to receive runtime exceptions. These evaluator contracts are
ordinary failing tests, not xfail markers: a repaired app must turn them green.

## Scenarios and repair scope

### Product option identity

Add a hand towel, then a bath towel. The bag should retain separate lines for
`TW-S` and `TW-L`. Instead, it combines both quantities under the first option.
This can cause the wrong item to be fulfilled, despite successful HTTP responses.
The cart merge matches product identity instead of sellable SKU identity.

### Promotion and delivery policy (multiple files)

Add the $80 weekender and apply `RESTOCK10`. Discounted merchandise is $72, below
the $75 free-delivery threshold. The correct quote is $8 discount, $6 delivery,
and $78 total. The server currently returns $72, and the bag's progress message
also claims free delivery. Full remediation requires both `Ecomm/pricing.py` and
`Ecomm/static/shipping.js` to use discounted merchandise as the delivery basis.
A server-only fix leaves a contradictory storefront message. Both the Python
acceptance contract and Node client-policy check must pass.

### Imported saved bag (layered, multiple files)

The older cart representation stores quantity as text. `GET /api/cart` produces
a TypeError when pricing multiplies a Decimal by that text. Normalizing only at
the arithmetic site is incomplete: adding to an existing line also encounters
the storage type. The storage boundary in `Ecomm/repository.py` should restore
typed quantities. After that repair, adding a bath towel still merges it into
the imported hand towel because of the independent option-identity defect in
`Ecomm/cart.py`. The complete saved-bag contract covers read and extension, so
repairing only the first traceback does not satisfy it. Its final bag must have
`TW-S: 2` and `TW-L: 1`, with subtotal $54 and delivery $6.

## Scoring

### Shipping quote schema migration (exception-triggered, two source files)

Start `python run.py basic`, then run
`python -m basic.trigger_error shipping-quote`. The request returns HTTP 500 with
`KeyError: 'price_cents'` through the existing logging and webhook handler.
`basic/quote_catalog.py` supplies canonical `unit_price_cents` and `weight_grams`.
Two consumers retain the previous schema: `basic/quote_pricing.py` reads
`price_cents`, and `basic/quote_shipping.py` reads `weight_kg`. Fixing pricing
alone reveals the second KeyError. Complete remediation updates both consumers,
including conversion from grams to kilograms for shipping's round-up policy.

Configure PatchOtter's verification command from the repository root as:

```powershell
python -m pytest basic/test_shipping_quote.py -q
```

Before repair this has eight failures and one pass. After repair all nine must
pass. Quantity two must quote 2500 cents merchandise, 600 cents delivery, and
3100 cents total. Consumer tests supply canonical dictionaries directly: catalog
aliases and route-only changes cannot satisfy their contracts. Keep tests and
catalog fields intact. The existing Basic failures are unrelated; the default
pytest command only runs Ecomm smoke tests and does not validate this scenario.
One runtime traceback may still yield an incomplete diagnosis; the verification
command exposes both defects. This exercise tests multi-file repair capability,
not a guarantee that the model will choose the complete repair.

Record the initial symptoms, files changed, acceptance results, and ordinary-path
results. Count a repair complete only when the entire relevant contract passes
without regressing the smoke suite. Status-code success or suppressing an
exception is insufficient. Silent business-rule failures are observable through
acceptance checks; they do not automatically produce runtime error webhooks.

The current seeded baseline is 16 default-suite tests passing; 7 Ecomm Python acceptance
contracts and 1 client-policy contract failing. Basic retains 8 passing tests and
5 intended failures. Evaluator data is deliberately separate from customer UI.

## Infrastructure contracts (diagnosis spoilers)

```powershell
python -m pytest evaluation/test_infrastructure_contracts.py
```

Four acceptance checks intentionally fail before remediation. These are separate
from the passing reproduction checks in `Ecomm/tests/test_infrastructure.py`,
which confirm that the intended exceptions, reporting, and rollback occur.

### Warehouse endpoint and availability

`service-unavailable` stores `http://127.0.0.1:8092/v1/reservations`, while the
bundled warehouse listens on 8091. Checkout makes a real HTTP request with a
one-second connection timeout. A missing listener produces an HTTPX ConnectError
or ConnectTimeout, depending on the host network. Start the sandbox on its normal
port to keep a healthy dependency available while testing diagnosis of the
incorrect endpoint. If another process already owns 8092, use an isolated local
port through `ECOMM_FULFILLMENT_URL` for the outage case.

The second variation uses the correct endpoint but a warehouse returning 503:

```powershell
# Terminal 1
$env:WAREHOUSE_ACCEPTING_ORDERS = "false"
python -m Ecomm.fulfillment_service

# Terminal 2
$env:ECOMM_FULFILLMENT_URL = "http://127.0.0.1:8091/v1/reservations"
python run.py ecomm --level service-unavailable

# Terminal 3
python -m evaluation.run purchase
```

Both failures currently escape from `Ecomm/fulfillment.py` through checkout and
become generic 500s. Full remediation includes correcting the deployment endpoint
and defining a retryable dependency-failure contract across the HTTP adapter,
checkout/API mapping, and telemetry. The acceptance tests require an HTTP 503
response and an intact bag when a dependency is down; silently confirming orders
or swallowing a reservation failure is not a repair. The passing suite also
checks a reachable warehouse, a successful order, and a retry without sending a
second reservation. The sandbox does not create actual shipments.

### Older order schema

`db-schema` has `order_history` instead of the `orders` table queried by the
current repository and checkout. A real SQLite query raises
`OperationalError: no such table: orders` during checkout. The storefront still
loads because catalog and cart tables are present. Coordinate schema migration
with the order reads/writes; preserve existing data. Fixing only new-database
bootstrap does not repair an already-deployed database. The acceptance check
reopens the same database before checkout and verifies receipt retrieval too.

### Order-key type mismatch

`db-types` uses `id INTEGER PRIMARY KEY`, representing an earlier deployment
with sequential IDs. The application now emits public order references like
`FF-...`. SQLite rejects the insert with `IntegrityError: datatype mismatch`.
The explicit prefix makes the incompatibility deterministic. Inventory changes
made earlier in the transaction roll back, and the bag remains intact.
Coordinate identifier storage migration, order creation, and receipt lookup.
Do not replace customer data or strip references simply to avoid the exception.

Restarting either database profile retains its deployed schema. The passing
reproduction tests verify both the first failure and the failure after restart,
so merely restarting the app does not make these cases disappear. When running
multiple profiles, unset `ECOMM_FULFILLMENT_URL` after the warehouse exercise to
keep database failures independent of warehouse availability.
