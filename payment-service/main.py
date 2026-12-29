import os
import httpx
import psycopg
from fastapi import FastAPI

app = FastAPI()
DB = os.environ.get("DATABASE_URL") or f"postgresql://postgres:{os.environ.get('DB_PASSWORD', 'learning123')}@db:5432/payments"

with psycopg.connect(DB) as conn:
    conn.execute("CREATE TABLE IF NOT EXISTS payments (id SERIAL PRIMARY KEY, amount INT, status TEXT)")
    conn.execute("ALTER TABLE payments ADD COLUMN IF NOT EXISTS idem_key TEXT UNIQUE")

@app.post("/pay")
def pay(amount: int, key: str):
    with psycopg.connect(DB) as conn:
        row = conn.execute("INSERT INTO payments (amount, status, idem_key) VALUES (%s, 'pending', %s) ON CONFLICT (idem_key) DO NOTHING RETURNING id", (amount, key)).fetchone()
        if row is None:
            old = conn.execute("SELECT id, status, amount FROM payments WHERE idem_key = %s", (key,)).fetchone()
            return {"id": old[0], "status": old[1], "amount": old[2], "duplicate": True}
    payment_id = row[0]
    try:
        bank = httpx.post(os.environ.get("BANK_URL", "http://mock-bank:8000") + "/charge", params={"amount": amount}, timeout=3)
        bank.raise_for_status()
        status = bank.json()["status"]
    except httpx.HTTPError:
        status = "pending"
    with psycopg.connect(DB) as conn:
        conn.execute("UPDATE payments SET status = %s WHERE id = %s", (status, payment_id))
    return {"id": payment_id, "status": status, "amount": amount, "duplicate": False}

@app.get("/payments")
def payments():
    with psycopg.connect(DB) as conn:
        return conn.execute("SELECT id, amount, status FROM payments ORDER BY id").fetchall()

from fastapi.responses import FileResponse

@app.get("/checkout")
def checkout():
    return FileResponse("checkout.html")

@app.get("/dashboard")
def dashboard():
    return FileResponse("dashboard.html")


@app.get("/send")
def send_page():
    return FileResponse("send.html")

@app.get("/style.css")
def style():
    return FileResponse("style.css")

@app.get("/shop")
def shop():
    return FileResponse("shop.html")

@app.get("/mypay.js")
def mypay():
    return FileResponse("mypay.js")

from gateway import router as gateway_router, protect
app.include_router(gateway_router)
app.middleware('http')(protect)

@app.get('/')
def home():
    return FileResponse('home.html')

@app.get('/nav.js')
def navjs():
    return FileResponse('nav.js')

@app.get('/health')
def health():
    with psycopg.connect(DB) as c:
        c.execute('SELECT 1')
    return {'ok': True}

from sandbox import router as sandbox_router
app.include_router(sandbox_router)

from features import router as features_router
app.include_router(features_router)
