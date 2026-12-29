import time, uuid
import psycopg
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from gateway import DB, notify

router = APIRouter()
OUTCOMES = {"success": "success", "failed": "failed", "delay": "success", "down": "pending"}

@router.post("/orders/{oid}/simulate")
def simulate(oid: int, outcome: str):
    if outcome not in OUTCOMES:
        raise HTTPException(400, "Unknown outcome")
    with psycopg.connect(DB) as c:
        row = c.execute("UPDATE orders SET status='processing' WHERE id=%s AND status IN ('created','failed') RETURNING amount", (oid,)).fetchone()
    if not row:
        raise HTTPException(400, "Order already paid or in progress")
    if outcome == "delay":
        time.sleep(5)
    status = OUTCOMES[outcome]
    with psycopg.connect(DB) as c:
        pid = c.execute("INSERT INTO payments (amount, status, idem_key) VALUES (%s,%s,%s) RETURNING id", (row[0], status, str(uuid.uuid4()))).fetchone()[0]
        c.execute("UPDATE orders SET status=%s, payment_id=%s WHERE id=%s", (status, pid, oid))
        notify(c, {"event": "payment", "order": oid, "status": status})
    return {"id": pid, "status": status, "amount": row[0]}

@router.get("/receipt/{pid}")
def receipt(pid: int):
    with psycopg.connect(DB) as c:
        row = c.execute("SELECT amount, status FROM payments WHERE id=%s", (pid,)).fetchone()
    if not row:
        raise HTTPException(404, "Receipt not found")
    return HTMLResponse(f'<link rel="stylesheet" href="/style.css"><h2>Test receipt #{pid}</h2><p>Amount: Rs {row[0]}</p><p>Status: {row[1]}</p><p>No real money was moved.</p><button onclick="print()">Print</button>')

@router.get("/guide")
def guide():
    return FileResponse("guide.html")
