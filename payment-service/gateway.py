import base64, hashlib, hmac, json, os, uuid
import psycopg
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response

router = APIRouter()
DB = os.environ.get("DATABASE_URL") or f"postgresql://postgres:{os.environ.get('DB_PASSWORD', 'learning123')}@db:5432/payments"
SECRET = os.environ.get("WEBHOOK_SECRET", "demo-webhook-secret").encode()
ADMIN = "Basic " + base64.b64encode(f"admin:{os.environ.get('ADMIN_PASSWORD', 'admin123')}".encode()).decode()

with psycopg.connect(DB) as c:
    c.execute("CREATE TABLE IF NOT EXISTS orders (id SERIAL PRIMARY KEY, amount INT, status TEXT, payment_id INT)")
    c.execute("CREATE TABLE IF NOT EXISTS webhooks (id SERIAL PRIMARY KEY, body TEXT, attempts INT DEFAULT 0, delivered BOOLEAN DEFAULT FALSE)")
    c.execute("ALTER TABLE payments ADD COLUMN IF NOT EXISTS refunded INT DEFAULT 0")

async def protect(request: Request, call_next):
    if request.url.path.startswith(("/dashboard", "/payments", "/refunds")):
        if request.headers.get("authorization") != ADMIN:
            return Response(status_code=401, headers={"WWW-Authenticate": "Basic"})
    return await call_next(request)

def notify(c, event):
    c.execute("INSERT INTO webhooks (body) VALUES (%s)", (json.dumps(event),))

@router.post("/orders")
def create_order():
    with psycopg.connect(DB) as c:
        oid = c.execute("INSERT INTO orders (amount, status) VALUES (499, 'created') RETURNING id").fetchone()[0]
    return {"id": oid, "amount": 499}

@router.post("/orders/{oid}/pay")
def pay_order(oid: int):
    import main
    with psycopg.connect(DB) as c:
        row = c.execute("UPDATE orders SET status='processing' WHERE id=%s AND status IN ('created','failed') RETURNING amount", (oid,)).fetchone()
    if not row:
        raise HTTPException(400, "Order already paid or in progress")
    p = main.pay(row[0], f"order-{oid}-{uuid.uuid4()}")
    with psycopg.connect(DB) as c:
        c.execute("UPDATE orders SET status=%s, payment_id=%s WHERE id=%s", (p["status"], p["id"], oid))
        notify(c, {"event": "payment", "order": oid, "status": p["status"]})
    return p

@router.get("/refunds")
def refund_list():
    with psycopg.connect(DB) as c:
        return c.execute("SELECT id, amount, status, refunded FROM payments ORDER BY id DESC").fetchall()

@router.post("/refunds/{pid}")
def refund(pid: int, amount: int):
    with psycopg.connect(DB) as c:
        ok = amount > 0 and c.execute("UPDATE payments SET refunded = refunded + %s WHERE id=%s AND status='success' AND refunded + %s <= amount RETURNING id", (amount, pid, amount)).fetchone()
        if not ok:
            raise HTTPException(400, "Refund not allowed")
        notify(c, {"event": "refund", "payment": pid, "amount": amount})
    return {"message": "Refunded"}

@router.post("/shop/webhook")
async def receive(request: Request):
    body = await request.body()
    expected = hmac.new(SECRET, body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, request.headers.get("x-signature", "")):
        raise HTTPException(401, "Bad signature")
    print("Shop received:", body.decode(), flush=True)
    return {"ok": True}

@router.get("/shop")
def shop():
    return FileResponse("shop.html")

@router.get("/mypay.js")
def mypay():
    return FileResponse("mypay.js")
