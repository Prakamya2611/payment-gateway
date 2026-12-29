import hashlib, hmac, os, time
import httpx, psycopg
from gateway import DB, SECRET

while True:
    with psycopg.connect(DB) as c:
        rows = c.execute("SELECT id, body FROM webhooks WHERE NOT delivered AND attempts < 5").fetchall()
    for wid, body in rows:
        sig = hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()
        try:
            ok = httpx.post(os.environ.get("WEBHOOK_URL", "http://payment-service:8000/shop/webhook"), content=body, headers={"X-Signature": sig}, timeout=3).is_success
        except httpx.HTTPError:
            ok = False
        with psycopg.connect(DB) as c:
            c.execute("UPDATE webhooks SET attempts = attempts + 1, delivered = %s WHERE id = %s", (ok, wid))
    time.sleep(5)
