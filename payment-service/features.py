import psycopg
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from gateway import DB

router = APIRouter()

with psycopg.connect(DB) as c:
    c.execute("CREATE TABLE IF NOT EXISTS products (id SERIAL PRIMARY KEY, name TEXT UNIQUE, price INT CHECK (price > 0))")
    c.execute("INSERT INTO products (name, price) VALUES ('T-shirt', 499), ('Mug', 199) ON CONFLICT DO NOTHING")

def new_order(amount):
    with psycopg.connect(DB) as c:
        oid = c.execute("INSERT INTO orders (amount, status) VALUES (%s, 'created') RETURNING id", (amount,)).fetchone()[0]
    return {"id": oid, "amount": amount}

@router.get("/products")
def products():
    with psycopg.connect(DB) as c:
        return c.execute("SELECT id, name, price FROM products ORDER BY id").fetchall()

@router.post("/products/{pid}/order")
def order_product(pid: int):
    with psycopg.connect(DB) as c:
        row = c.execute("SELECT price FROM products WHERE id=%s", (pid,)).fetchone()
    if not row:
        raise HTTPException(404, "Product not found")
    return new_order(row[0])

@router.get("/orders/{oid}")
def get_order(oid: int):
    with psycopg.connect(DB) as c:
        row = c.execute("SELECT amount, status FROM orders WHERE id=%s", (oid,)).fetchone()
    if not row:
        raise HTTPException(404, "Order not found")
    return {"id": oid, "amount": row[0], "status": row[1]}

# paths under /dashboard need the admin password
@router.post("/dashboard/products")
def add_product(name: str, price: int = Query(gt=0)):
    with psycopg.connect(DB) as c:
        c.execute("INSERT INTO products (name, price) VALUES (%s, %s) ON CONFLICT (name) DO UPDATE SET price = EXCLUDED.price", (name, price))
    return {"ok": True}

@router.post("/dashboard/links")
def add_link(amount: int = Query(gt=0)):
    return new_order(amount)

@router.get("/dashboard/manage")
def manage():
    return FileResponse("manage.html")

@router.get("/store")
def store():
    return FileResponse("store.html")

@router.get("/link/{oid}")
def link(oid: int):
    return FileResponse("link.html")

from fastapi.responses import Response

@router.get("/dashboard/export.csv")
def export_csv():
    with psycopg.connect(DB) as c:
        rows = c.execute("SELECT id, amount, status, refunded FROM payments ORDER BY id").fetchall()
    text = "id,amount,status,refunded\n" + "".join(f"{a},{b},{s},{r}\n" for a, b, s, r in rows)
    return Response(text, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=payments.csv"})

@router.get("/dashboard/webhooks/data")
def webhook_data():
    with psycopg.connect(DB) as c:
        return c.execute("SELECT id, body, attempts, delivered FROM webhooks ORDER BY id DESC LIMIT 50").fetchall()

@router.post("/dashboard/webhooks/{wid}/resend")
def resend(wid: int):
    with psycopg.connect(DB) as c:
        c.execute("UPDATE webhooks SET attempts = 0, delivered = FALSE WHERE id = %s", (wid,))
    return {"ok": True}

@router.get("/dashboard/webhooks")
def webhook_page():
    return FileResponse("webhooks.html")
