# Basic test application

The original small API application, moved into this package. Run commands from
the repository root:

```powershell
python run.py basic
# Equivalent: python -m basic.app
```

Default port: 8080. Override with `python run.py basic --port 8082`.
The interactive API reference is at http://127.0.0.1:8080/docs.

```powershell
python -m basic.trigger_error calculate
python -m basic.trigger_error users
python -m basic.trigger_error items
python -m basic.trigger_error checkout
python -m basic.trigger_error all
```

Set `TARGET_APP_URL` to target another port. Existing paths remain `/calculate`,
`/users`, `/items`, `/checkout`, `/health`, and the project log/webhook routes.
`config.json` and `app.log` now live alongside the Basic modules. Existing
configuration values and the PatchOtter ingestion-key header were preserved.
Shell variables `ERROR_WEBHOOK_URL`, `LOG_STREAM_URL`, `INGESTION_KEY`, and
`APP_NAME` override configured values.

The original checkout exercise retains its two layered defects: persisted string
quantities cause a TypeError; after normalization, percentage arithmetic still
drops the discount. Three units at $19.95 with 10% off should total $53.87.

```powershell
python -m pytest basic
```

There are five intended failing acceptance checks (division, missing user,
missing item, and two checkout contracts), plus eight passing checks. To run the
tests without outbound telemetry, first set `LOG_STREAM_URL` and
`ERROR_WEBHOOK_URL` to empty strings in the shell.

The legacy `http.server` adapter remains importable as
`basic.standalone_server.StandaloneRequestHandler`; it does not expose checkout.
The normal launcher serves FastAPI. `common/log_stream.py` holds the reusable
HTTP log transport used by both applications.

## Shipping quote exercise

Start Basic, then run `python -m basic.trigger_error shipping-quote` to request
`/shipping-quote?quantity=2`. This uses the existing exception logging and webhook
handler. See the evaluator guide for the repair contract and verification command.
