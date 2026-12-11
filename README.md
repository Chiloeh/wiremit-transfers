# USD transfer service

A small FastAPI service for recording USD transfers to saved recipients. The focus is data integrity. Amounts stay in whole cents, the database checks who owns each recipient, and a transfer can be cancelled only while it is pending.

## Start with Docker

From this directory, with Docker Desktop or Docker Engine and Compose v2 running:

```sh
docker compose up --build --wait
```

Open [the API console](http://127.0.0.1:8000/docs) to make requests or [the health endpoint](http://127.0.0.1:8000/health) to check connectivity. On the first start the container creates three tables and loads three customers, four recipients and ten transfers. SQLite runs inside the API process and stores its file in a named Docker volume. The default settings work as supplied. To change the filename, copy `.env.example` to `.env` and edit `DATABASE_PATH`.

`docker compose down` stops the service and keeps the data. For a fresh demonstration, `docker compose down -v` **deletes this project's demo database**. Run the start command again to recreate it.

## Run locally and test

Use Python 3.12 with SQLite 3.37 or newer. Create and activate a virtual environment. On Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux use `python3.12 -m venv .venv` and `source .venv/bin/activate`. Then:

```sh
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
python database.py
python -m uvicorn main:app --port 8000
```

Tests use temporary database files. Local runs default to `data/transfers.sqlite3`. To use another path, set `DATABASE_PATH` in your shell before initialization and startup. GitHub Actions runs the tests and starts the Compose stack on each push.

## Ten-minute demo

Use the API console's **Try it out** button. Keep the ID returned by the first POST.

| Time | Action | What to show |
| --- | --- | --- |
| 0-2 min | Start Compose and open `GET /health`. | A healthy database returns `{"status":"ok"}`. A missing database returns 503. |
| 2-4 min | `POST /transfers` with `{"customerId":1,"recipientId":2,"amount":"100.50"}`. | 201. The fee is 3.02, total is 103.52 and status is PENDING. Read the saved record with `GET /transfers/{id}`. |
| 4-5 min | Repeat the POST with recipient 3, then with recipient 2 and amount 9.99. | Both return 400. Recipient 3 belongs to customer 2. |
| 5-6 min | `PATCH /transfers/{id}/cancel` twice with the new ID. | First call returns CANCELLED. The second returns 409. Show it with `GET /customers/1/transfers?status=CANCELLED`. |
| 6-8 min | In another terminal run `docker compose exec api python reports.py`. For a local run use `python reports.py`. | Point out the stale pending transfers, monthly totals and customer 3 with no transfer history. |
| 8-10 min | Open `schema.sql`, `fees.py` and the cancel route in `main.py`. | Explain how the owner check, fee floor and conditional update work. |

## Decisions and assumptions

- **Fee.** The original used 30%, compared the minimum instead of assigning it, and rounded to whole dollars. In cents, 3% of 10,050 is 301.5 cents. Adding 50 to the numerator before integer division by 100 rounds half a cent up. The minimum fee is 200 cents. The USD 10 to 1,000 limits are inclusive and apply to the amount before fees. Send decimal strings for exact input. Responses use two-place USD strings.
- **Recipient ownership.** Two independent foreign keys would allow customer 1 and recipient 3 to appear together because both IDs exist. A composite foreign key requires the pair to exist together. `main.py` also checks the pair to return a clear 400.
- **Cancellation.** A single SQL update matches the ID and PENDING status together. When two cancellation requests compete, only one can change the record.
- **Reporting.** Dates are UTC. The monthly report counts PAID transfers created in the calendar month, includes customers with zero totals, and ranks by amount sent. The schema has no separate payment date. “Never sent” means no transfer was ever initiated, whatever its status.
- **Storage.** PostgreSQL was unavailable in the build environment. SQLite keeps setup small and supports the required constraints. Each request opens its own connection, enables foreign keys, and commits or rolls back before closing.

## With more time

The first addition would be an idempotency key for creating a transfer. If a client loses the 201 response and retries, this version creates another record. A unique key per customer, saved with the transfer in the same transaction, would let the API return the original result on a matching retry. Authentication and a settlement process would also be needed before connecting real accounts.

All five endpoints and three reports are implemented. The unit and API tests ran locally. Docker and hosted CI execution are pending verification on a Docker host.
