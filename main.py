import sqlite3
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from database import connect
from fees import calculate_fee

app = FastAPI(title="USD transfer service")
MAX_ID = 2**63 - 1  # SQLite's largest signed integer
BodyId = Annotated[int, Field(strict=True, gt=0, le=MAX_ID)]
PathId = Annotated[int, Path(gt=0, le=MAX_ID)]
Status = Literal["PENDING", "PAID", "FAILED", "CANCELLED"]


class NewTransfer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    customerId: BodyId
    recipientId: BodyId
    amount: Decimal = Field(ge=10, le=1000, decimal_places=2, allow_inf_nan=False)


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    error = exc.errors()[0]
    field = ".".join(str(part) for part in error["loc"])
    return JSONResponse({"detail": f"{field}: {error['msg']}"}, status_code=400)


@app.exception_handler(sqlite3.OperationalError)
async def database_error(request: Request, exc: sqlite3.OperationalError):
    return JSONResponse({"detail": "Transfer database unavailable"}, status_code=503)


def transfer_response(row):
    def usd(cents):
        return f"{cents // 100}.{cents % 100:02d}"

    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": usd(row["amount_cents"]),
        "fee": usd(row["fee_cents"]),
        "total": usd(row["total_cents"]),
        "status": row["status"],
        "createdAt": row["created_at"].replace(" ", "T") + "Z",
    }


@app.get("/health")
def health():
    with connect() as db:
        db.execute("SELECT id FROM transfers LIMIT 1").fetchone()
    return {"status": "ok"}


def customer_exists(db, customer_id):
    return db.execute("SELECT 1 FROM customers WHERE id = ?", (customer_id,)).fetchone() is not None


@app.post("/transfers", status_code=201)
def create_transfer(body: NewTransfer):
    with connect() as db:
        if not customer_exists(db, body.customerId):
            raise HTTPException(400, "Customer does not exist")
        recipient = db.execute(
            "SELECT 1 FROM recipients WHERE id = ? AND customer_id = ?",
            (body.recipientId, body.customerId),
        ).fetchone()
        if not recipient:
            raise HTTPException(400, "Recipient is not saved for this customer")
        amount = int(body.amount * 100)
        fee = calculate_fee(amount)
        row = db.execute(
            """INSERT INTO transfers (customer_id, recipient_id, amount_cents, fee_cents, total_cents)
               VALUES (?, ?, ?, ?, ?) RETURNING *""",
            (body.customerId, body.recipientId, amount, fee, amount + fee),
        ).fetchone()
    return transfer_response(row)


@app.get("/transfers/{id}")
def get_transfer(id: PathId):
    with connect() as db:
        row = db.execute("SELECT * FROM transfers WHERE id = ?", (id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Transfer not found")
    return transfer_response(row)


@app.patch("/transfers/{id}/cancel")
def cancel_transfer(id: PathId):
    with connect() as db:
        row = db.execute(
            "UPDATE transfers SET status = 'CANCELLED' WHERE id = ? AND status = 'PENDING' RETURNING *",
            (id,),
        ).fetchone()
        if row is None:
            if not db.execute("SELECT 1 FROM transfers WHERE id = ?", (id,)).fetchone():
                raise HTTPException(404, "Transfer not found")
            raise HTTPException(409, "Only a PENDING transfer can be cancelled")
    return transfer_response(row)


@app.get("/customers/{id}/transfers")
def list_transfers(id: PathId, status: Status | None = None):
    sql = "SELECT * FROM transfers WHERE customer_id = ?"
    params = [id]
    if status is not None:
        sql += " AND status = ?"
        params.append(status)
    with connect() as db:
        if not customer_exists(db, id):
            raise HTTPException(404, "Customer not found")
        rows = db.execute(sql + " ORDER BY created_at DESC, id DESC", params).fetchall()
    return [transfer_response(row) for row in rows]
