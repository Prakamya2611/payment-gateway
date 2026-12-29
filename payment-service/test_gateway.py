import httpx

api = httpx.Client(base_url="http://localhost:8000")

def test_order_is_paid_only_once():
    order = api.post("/orders").json()
    assert order["amount"] == 499
    first = api.post(f"/orders/{order['id']}/pay").json()
    if first["status"] == "success":
        assert api.post(f"/orders/{order['id']}/pay").status_code == 400

def test_dashboard_needs_password():
    assert api.get("/dashboard").status_code == 401

def test_cannot_over_refund():
    assert api.post("/refunds/1?amount=999999", auth=("admin", "admin123")).status_code == 400
